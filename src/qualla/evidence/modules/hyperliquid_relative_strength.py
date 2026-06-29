from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from datetime import timedelta
from typing import Any, Mapping

import numpy as np
import pandas as pd

from ..contracts import (
    CalibrationStatus,
    EVIDENCE_FINDING_SCHEMA_VERSION,
    EvidenceContext,
    EvidenceFinding,
    EvidenceVerdict,
    FindingStatus,
)
from ..features.relative_strength import (
    RelativeStrengthConfig,
    RelativeStrengthFeatures,
    compute_relative_strength_features,
    normalize_candle_frame,
)
from ..queries import CalibrationQuery, CandleQuery


@dataclass(frozen=True)
class HyperliquidRelativeStrengthModule:
    config: RelativeStrengthConfig = RelativeStrengthConfig()

    module_id = "hyperliquid.relative_strength.v1"
    module_version = "1.0.0"
    feature_version = "relative-strength-candle-v1"
    correlation_group = "market-relative"

    def evaluate(self, context: EvidenceContext) -> EvidenceFinding:
        try:
            return self._evaluate(context)
        except Exception as exc:
            return _error_finding(context, self, exc)

    def _evaluate(self, context: EvidenceContext) -> EvidenceFinding:
        interval = context.analysis_interval or self.config.interval
        config = (
            self.config
            if self.config.interval == interval
            else RelativeStrengthConfig(
                **{
                    **self.config.__dict__,
                    "interval": interval,
                }
            )
        )
        frames: dict[str, pd.DataFrame] = {}
        source_details: dict[str, Any] = {}
        missing: list[str] = []
        for role, symbol, code in (
            ("target", context.symbol, "target_history_missing"),
            ("btc", "BTC", "btc_history_missing"),
            ("eth", "ETH", "eth_history_missing"),
        ):
            frame, details = _load_candles(context, symbol=symbol, interval=interval, role=role)
            frames[role] = frame
            source_details[role] = details
            if frame.empty:
                missing.append(code)
        if missing:
            return self._unavailable(
                context,
                interval=interval,
                missing=tuple(missing),
                source_details=source_details,
                summary="Insufficient completed Hyperliquid target or benchmark history.",
            )

        features = compute_relative_strength_features(
            frames["target"],
            frames["btc"],
            frames["eth"],
            evaluation_at=context.evaluation_at,
            bounce_start_at=context.bounce_start_at,
            feature_freeze_at=context.feature_freeze_at,
            config=config,
        )
        freshness, stale_seconds = _freshness(
            context.evaluation_at,
            features.last_complete_close_time,
            interval,
        )
        unavailable = (
            features.feature_coverage < config.minimum_feature_coverage
            or stale_seconds > _interval_seconds(interval) + 300
        )
        if stale_seconds > _interval_seconds(interval) + 300:
            missing.append("target_stale")
            missing.append("benchmark_stale")
        missing.extend(features.missing)
        status = (
            FindingStatus.UNAVAILABLE
            if unavailable
            else FindingStatus.PARTIAL
            if features.missing
            else FindingStatus.AVAILABLE
        )
        failure_score = 0.0 if status == FindingStatus.UNAVAILABLE else features.failure_score
        quality = 0.0 if status == FindingStatus.UNAVAILABLE else float(
            np.clip(features.feature_coverage * _alignment_quality(frames, features), 0.0, 1.0)
        )
        calibration = _resolve_calibration(
            context,
            self,
            feature_mask=features.feature_mask,
            interval=interval,
            failure_score=failure_score,
        )
        drivers, contradictions = _explain(features, failure_score)
        summary = _summary(context.symbol, failure_score, status)
        input_hash = _input_hash(frames)
        metrics = _json_mapping(features.metrics)
        metrics["feature_coverage"] = features.feature_coverage
        return EvidenceFinding(
            schema_version=EVIDENCE_FINDING_SCHEMA_VERSION,
            module_id=self.module_id,
            module_name="Hyperliquid Relative Strength",
            correlation_group=self.correlation_group,
            status=status,
            evaluated_at=context.evaluation_at,
            subject=context.symbol,
            verdict=EvidenceVerdict.NEUTRAL,
            failure_score=failure_score,
            calibration_status=calibration["status"],
            reliability=calibration["reliability"],
            freshness=freshness if status != FindingStatus.UNAVAILABLE else 0.0,
            confidence=min(0.5, quality * freshness * 0.5)
            if calibration["status"] == CalibrationStatus.PROVISIONAL
            else quality * freshness * calibration["reliability"],
            raw_log_likelihood_ratio=calibration["raw_llr"],
            log_likelihood_ratio=0.0,
            odds_multiplier=1.0,
            sample_size=calibration["sample_size"],
            effective_sample_size=calibration["effective_sample_size"],
            source={
                "venue": context.venue,
                "dex": context.dex,
                "instrument": context.symbol,
                "interval": interval,
                "benchmark": "BTC 70% / ETH 30%",
                "inputs": _json_mapping(source_details),
            },
            window={
                "bounce_start_at": _iso(context.bounce_start_at),
                "last_complete_close_time": _iso(features.last_complete_close_time),
                "aligned_bars": features.aligned_bars,
            },
            metrics=metrics,
            data_quality={
                "score": quality,
                "coverage": features.feature_coverage,
                "alignment_quality": _alignment_quality(frames, features),
                "completed_bars": features.aligned_bars,
                "stale_seconds": stale_seconds,
                "last_complete_close_time": _iso(features.last_complete_close_time),
                "missing_features": tuple(features.missing),
            },
            summary=summary,
            drivers=drivers,
            contradictions=contradictions,
            missing=tuple(dict.fromkeys(missing + list(calibration["missing"]))),
            module_version=self.module_version,
            feature_version=self.feature_version,
            feature_mask=features.feature_mask,
            calibration_version=calibration["version"],
            versions={
                "benchmark_version": str(
                    features.metrics.get("benchmark_version", "btc70-eth30-v1")
                ),
                "source_version": "hl-candles-v1",
                "normalizer_version": "provisional-fixed-scales-v1",
            },
            snapshot_id=None,
            input_hash=input_hash,
            error_code=None,
            trace_id=None,
        )

    def _unavailable(
        self,
        context: EvidenceContext,
        *,
        interval: str,
        missing: tuple[str, ...],
        source_details: Mapping[str, Any],
        summary: str,
    ) -> EvidenceFinding:
        return EvidenceFinding(
            schema_version=EVIDENCE_FINDING_SCHEMA_VERSION,
            module_id=self.module_id,
            module_name="Hyperliquid Relative Strength",
            correlation_group=self.correlation_group,
            status=FindingStatus.UNAVAILABLE,
            evaluated_at=context.evaluation_at,
            subject=context.symbol,
            verdict=EvidenceVerdict.INSUFFICIENT_EVIDENCE,
            failure_score=0.0,
            calibration_status=CalibrationStatus.NOT_APPLICABLE,
            reliability=0.0,
            freshness=0.0,
            confidence=0.0,
            raw_log_likelihood_ratio=0.0,
            log_likelihood_ratio=0.0,
            odds_multiplier=1.0,
            sample_size=0,
            effective_sample_size=0.0,
            source={
                "venue": context.venue,
                "dex": context.dex,
                "instrument": context.symbol,
                "interval": interval,
                "inputs": _json_mapping(source_details),
            },
            window={"bounce_start_at": _iso(context.bounce_start_at)},
            metrics={},
            data_quality={"score": 0.0, "coverage": 0.0},
            summary=summary,
            drivers=(),
            contradictions=(),
            missing=missing,
            module_version=self.module_version,
            feature_version=self.feature_version,
            feature_mask="insufficient-history",
            calibration_version=None,
            versions={
                "benchmark_version": "btc70-eth30-v1",
                "source_version": "hl-candles-v1",
                "normalizer_version": "provisional-fixed-scales-v1",
            },
            snapshot_id=None,
            input_hash=None,
            error_code=None,
            trace_id=None,
        )


def _load_candles(
    context: EvidenceContext,
    *,
    symbol: str,
    interval: str,
    role: str,
) -> tuple[pd.DataFrame, Mapping[str, Any]]:
    legacy = _legacy_candle_value(context.metadata, symbol=symbol, role=role)
    if legacy is not None:
        frame = _as_frame(legacy)
        if "coin" in frame.columns:
            selected = frame.loc[frame["coin"].astype(str).str.upper() == symbol.upper()]
            if not selected.empty:
                frame = selected
        return normalize_candle_frame(
            frame,
            evaluation_at=context.evaluation_at,
            feature_freeze_at=context.feature_freeze_at,
        ), {"adapter": "context.metadata", "row_count": len(frame)}

    repository = getattr(context, "market_data", None)
    if repository is None or not hasattr(repository, "candles"):
        return pd.DataFrame(), {"adapter": "unavailable", "row_count": 0}
    lookback_days = 400 if interval.endswith("d") else 120
    query = CandleQuery(
        evaluation_at=context.evaluation_at,
        feature_freeze_at=context.feature_freeze_at,
        data_mode=context.data_mode,
        start_at=context.evaluation_at - timedelta(days=lookback_days),
        end_at=context.evaluation_at,
        limit=500,
        symbol=symbol,
        interval=interval,
        venue=context.venue,
        dex=context.dex,
        require_final=True,
    )
    result = repository.candles(query)
    frame = _slice_frame(result)
    details = {
        "adapter": "market_data.candles",
        "row_count": len(frame),
        "source_version": getattr(result, "source_version", None),
        "parser_version": getattr(result, "parser_version", None),
    }
    return normalize_candle_frame(
        frame,
        evaluation_at=context.evaluation_at,
        feature_freeze_at=context.feature_freeze_at,
    ), details


def _legacy_candle_value(metadata: Mapping[str, Any], *, symbol: str, role: str) -> Any:
    for key in (f"{role}_candles", f"{symbol.lower()}_candles", f"{symbol}_candles"):
        if key in metadata:
            return metadata[key]
    for key in ("candles_by_symbol", "candles"):
        if key not in metadata:
            continue
        value = metadata.get(key)
        if isinstance(value, Mapping):
            for candidate in (symbol, symbol.upper(), symbol.lower(), role):
                if candidate in value:
                    return value[candidate]
            return ()
        elif value is not None and role == "target":
            return value
    return None


def _resolve_calibration(
    context: EvidenceContext,
    module: HyperliquidRelativeStrengthModule,
    *,
    feature_mask: str,
    interval: str,
    failure_score: float,
) -> dict[str, Any]:
    repository = getattr(context, "calibrations", None)
    if repository is None or not hasattr(repository, "module_artifact"):
        return _provisional()
    query = CalibrationQuery(
        module_id=module.module_id,
        module_version=module.module_version,
        feature_version=module.feature_version,
        feature_mask=feature_mask,
        strategy_id=context.strategy_id,
        strategy_version=context.strategy_version,
        setup_side=context.setup_side,
        outcome_version=context.outcome_version,
        data_mode=context.data_mode,
        calibration_as_of=context.calibration_as_of,
        analysis_interval=interval,
        market_regime=context.market_regime,
        compatibility={"benchmark_version": f"btc70-eth30-{interval}-v1"},
    )
    try:
        artifact = repository.module_artifact(query)
    except Exception:
        return _provisional()
    if artifact is None:
        return _provisional()
    llr = _artifact_llr(artifact, failure_score)
    status_value = getattr(artifact, "calibration_status", getattr(artifact, "status", ""))
    status_value = getattr(status_value, "value", status_value)
    if status_value != CalibrationStatus.WALK_FORWARD_CALIBRATED.value or llr is None:
        return _provisional()
    return {
        "status": CalibrationStatus.WALK_FORWARD_CALIBRATED,
        "reliability": float(np.clip(getattr(artifact, "reliability", 0.0), 0.0, 1.0)),
        "raw_llr": llr,
        "sample_size": int(getattr(artifact, "sample_size", 0)),
        "effective_sample_size": float(getattr(artifact, "effective_sample_size", 0.0)),
        "version": str(getattr(artifact, "calibration_version", getattr(artifact, "version", ""))) or None,
        "missing": (),
    }


def _artifact_llr(artifact: Any, failure_score: float) -> float | None:
    for method_name in ("log_likelihood_ratio", "score_to_llr", "predict_llr"):
        method = getattr(artifact, method_name, None)
        if callable(method):
            value = float(method(failure_score))
            return value if math.isfinite(value) else None
    value = getattr(artifact, "raw_log_likelihood_ratio", None)
    if value is None:
        return None
    value = float(value)
    return value if math.isfinite(value) else None


def _provisional() -> dict[str, Any]:
    return {
        "status": CalibrationStatus.PROVISIONAL,
        "reliability": 0.0,
        "raw_llr": 0.0,
        "sample_size": 0,
        "effective_sample_size": 0.0,
        "version": None,
        "missing": ("calibration_missing",),
    }


def _explain(
    features: RelativeStrengthFeatures,
    failure_score: float,
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    observations: list[tuple[float, str]] = []
    for key, label in (
        ("residual_3d", "Three-day beta-adjusted performance"),
        ("down_residual", "Down-market resilience"),
        ("up_residual", "Up-market participation"),
        ("bounce_residual", "Current bounce participation"),
        ("relative_trend", "Relative trend"),
    ):
        value = features.metrics.get(key)
        if value is not None:
            observations.append((float(value), f"{label} is {float(value):+.2%}"))
    if failure_score >= 0:
        drivers = [text for value, text in sorted(observations) if value < 0][:3]
        contradictions = [text for value, text in sorted(observations, reverse=True) if value > 0][:2]
    else:
        drivers = [text for value, text in sorted(observations, reverse=True) if value > 0][:3]
        contradictions = [text for value, text in sorted(observations) if value < 0][:2]
    return tuple(drivers), tuple(contradictions)


def _summary(symbol: str, score: float, status: FindingStatus) -> str:
    if status == FindingStatus.UNAVAILABLE:
        return "Insufficient completed Hyperliquid history for relative-strength evidence."
    if score >= 0.20:
        return f"{symbol} is recovering less than BTC and ETH after beta adjustment."
    if score <= -0.20:
        return f"{symbol} is holding up better than its BTC/ETH beta would imply."
    return f"{symbol}'s market-relative behavior is mixed or near neutral."


def _alignment_quality(
    frames: Mapping[str, pd.DataFrame],
    features: RelativeStrengthFeatures,
) -> float:
    expected = max((len(frame) for frame in frames.values()), default=0)
    return float(features.aligned_bars / expected) if expected else 0.0


def _freshness(
    evaluation_at: Any,
    last_close: pd.Timestamp | None,
    interval: str,
) -> tuple[float, float]:
    if last_close is None:
        return 0.0, float("inf")
    stale = max(0.0, (pd.Timestamp(evaluation_at) - last_close).total_seconds())
    return math.exp(-math.log(2.0) * stale / _interval_seconds(interval)), stale


def _interval_seconds(interval: str) -> int:
    unit = interval[-1]
    amount = int(interval[:-1])
    return amount * {"m": 60, "h": 3_600, "d": 86_400}[unit]


def _slice_frame(value: Any) -> pd.DataFrame:
    if isinstance(value, pd.DataFrame):
        return value.copy()
    frame = getattr(value, "frame", None)
    if isinstance(frame, pd.DataFrame):
        return frame.copy()
    rows = getattr(value, "rows", value)
    return _as_frame(rows)


def _as_frame(value: Any) -> pd.DataFrame:
    if isinstance(value, pd.DataFrame):
        return value.copy()
    if isinstance(value, Mapping):
        return pd.DataFrame([dict(value)])
    if isinstance(value, (list, tuple)):
        return pd.DataFrame(list(value))
    return pd.DataFrame()


def _input_hash(frames: Mapping[str, pd.DataFrame]) -> str:
    digest = hashlib.sha256()
    for role in sorted(frames):
        digest.update(role.encode())
        digest.update(pd.util.hash_pandas_object(frames[role], index=True).values.tobytes())
    return digest.hexdigest()


def _json_mapping(value: Mapping[str, Any]) -> dict[str, Any]:
    return {str(key): _json_value(item) for key, item in value.items()}


def _json_value(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, Mapping):
        return _json_mapping(value)
    if isinstance(value, (list, tuple)):
        return tuple(_json_value(item) for item in value)
    return value


def _iso(value: Any) -> str | None:
    if value is None:
        return None
    return pd.Timestamp(value).isoformat()


def _error_finding(
    context: EvidenceContext,
    module: HyperliquidRelativeStrengthModule,
    exc: Exception,
) -> EvidenceFinding:
    return EvidenceFinding(
        schema_version=EVIDENCE_FINDING_SCHEMA_VERSION,
        module_id=module.module_id,
        module_name="Hyperliquid Relative Strength",
        correlation_group=module.correlation_group,
        status=FindingStatus.ERROR,
        evaluated_at=context.evaluation_at,
        subject=context.symbol,
        verdict=EvidenceVerdict.INSUFFICIENT_EVIDENCE,
        failure_score=0.0,
        calibration_status=CalibrationStatus.NOT_APPLICABLE,
        reliability=0.0,
        freshness=0.0,
        confidence=0.0,
        raw_log_likelihood_ratio=0.0,
        log_likelihood_ratio=0.0,
        odds_multiplier=1.0,
        sample_size=0,
        effective_sample_size=0.0,
        source={"venue": context.venue, "network_io_during_evaluation": False},
        window={"evaluation_at": context.evaluation_at.isoformat()},
        metrics={},
        data_quality={"score": 0.0},
        summary="Relative-strength evaluation failed safely and contributed neutral odds.",
        drivers=(),
        contradictions=(),
        missing=("relative_strength_evaluation_error",),
        module_version=module.module_version,
        feature_version=module.feature_version,
        feature_mask="error-v1",
        calibration_version=None,
        versions={"exception_type": type(exc).__name__},
        snapshot_id=None,
        input_hash=None,
        error_code=f"relative_strength:{type(exc).__name__}",
        trace_id=None,
    )


HyperliquidRelativeStrengthEvidenceModule = HyperliquidRelativeStrengthModule

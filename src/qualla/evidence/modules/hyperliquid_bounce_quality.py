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
from ..features.bounce_quality import (
    BounceQualityConfig,
    BounceQualityFeatures,
    compute_bounce_quality_features,
    validate_candle_frame,
)
from ..queries import CalibrationQuery, CandleQuery


@dataclass(frozen=True)
class HyperliquidBounceQualityModule:
    config: BounceQualityConfig = BounceQualityConfig()

    module_id = "hyperliquid.bounce_quality.v1"
    module_version = "1.0.0"
    feature_version = "bounce-quality-candle-v1"
    correlation_group = "price-structure"

    def evaluate(self, context: EvidenceContext) -> EvidenceFinding:
        try:
            return self._evaluate(context)
        except Exception as exc:
            return _error_finding(context, self, exc)

    def _evaluate(self, context: EvidenceContext) -> EvidenceFinding:
        interval = context.analysis_interval or context.setup_interval or "1d"
        if context.bounce_start_at is None:
            return self._unavailable(
                context,
                interval,
                ("bounce_start_missing",),
                "The setup does not provide a frozen bounce anchor.",
            )
        frame, source_details = _load_target_candles(context, interval)
        if frame.empty:
            return self._unavailable(
                context,
                interval,
                ("target_candles_missing",),
                "No completed Hyperliquid candles are available.",
                source_details,
            )
        features = compute_bounce_quality_features(
            frame,
            evaluation_at=context.evaluation_at,
            bounce_start_at=context.bounce_start_at,
            bounce_anchor_price=(
                None
                if context.bounce_anchor_price is None
                else float(context.bounce_anchor_price)
            ),
            feature_freeze_at=context.feature_freeze_at,
            interval=interval,
            config=self.config,
        )
        if features.window is None or features.feature_mask == "insufficient-v1":
            if features.window is not None and "minimum_bounce_bars" in features.missing:
                return self._early_bounce_partial(
                    context,
                    interval,
                    features,
                    source_details,
                )
            return self._unavailable(
                context,
                interval,
                tuple(features.missing or ("minimum_feature_coverage",)),
                "Insufficient finalized candles or pre-bounce scale for bounce-quality evidence.",
                source_details,
                metrics=features.metrics,
            )

        last_close = pd.Timestamp(features.window.measurement["close_time"].iloc[-1])
        freshness, stale_seconds = _freshness(context.evaluation_at, last_close, interval)
        stale = stale_seconds > _interval_seconds(interval) + 300
        status = (
            FindingStatus.UNAVAILABLE
            if stale
            else FindingStatus.AVAILABLE
            if features.feature_mask == "full-v1"
            else FindingStatus.PARTIAL
        )
        failure_score = 0.0 if stale else features.failure_score
        missing = list(features.missing)
        if stale:
            missing.append("target_candles_stale")
        quality = (
            0.0
            if stale
            else float(
                np.clip(
                    features.window.coverage * features.feature_coverage,
                    0.0,
                    1.0,
                )
            )
        )
        calibration = _resolve_calibration(
            context,
            self,
            feature_mask=features.feature_mask,
            interval=interval,
            failure_score=failure_score,
        )
        drivers, contradictions = _explain(features, failure_score)
        metrics = _json_mapping(features.metrics)
        metrics["family_scores"] = _json_mapping(features.family_scores)
        metrics["feature_coverage"] = features.feature_coverage
        window = features.window
        return EvidenceFinding(
            schema_version=EVIDENCE_FINDING_SCHEMA_VERSION,
            module_id=self.module_id,
            module_name="Hyperliquid Bounce Quality",
            correlation_group=self.correlation_group,
            status=status,
            evaluated_at=context.evaluation_at,
            subject=context.symbol,
            verdict=EvidenceVerdict.NEUTRAL,
            failure_score=failure_score,
            calibration_status=calibration["status"],
            reliability=calibration["reliability"],
            freshness=0.0 if stale else freshness,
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
                "source_mode": (
                    "candle_full"
                    if features.feature_mask == "full-v1"
                    else "candle_partial"
                ),
                "anchor_kind": context.bounce_anchor_kind,
                "anchor_policy_version": "exclude-anchor-candle-v1",
                **_json_mapping(source_details),
            },
            window={
                "bounce_start_at": _iso(context.bounce_start_at),
                "anchor_open_time": _iso(window.anchor_open_time),
                "anchor_close_time": _iso(window.anchor_close_time),
                "anchor_price": window.anchor_price,
                "first_measurement_open_time": _iso(
                    window.measurement["open_time"].iloc[0]
                ),
                "last_complete_close_time": _iso(last_close),
                "bounce_bars": window.observed_bars,
                "expected_bars": window.expected_bars,
                "observed_bars": window.observed_bars,
            },
            metrics=metrics,
            data_quality={
                "score": quality,
                "coverage": window.coverage,
                "feature_coverage": features.feature_coverage,
                "completed_bars": window.observed_bars,
                "baseline_bars": len(window.baseline),
                "zero_range_bars": int(features.metrics.get("zero_range_bars", 0) or 0),
                "stale_seconds": stale_seconds,
                "last_complete_close_time": _iso(last_close),
                "missing_features": tuple(features.missing),
            },
            summary=_summary(failure_score, status),
            drivers=drivers,
            contradictions=contradictions,
            missing=tuple(dict.fromkeys(missing + list(calibration["missing"]))),
            module_version=self.module_version,
            feature_version=self.feature_version,
            feature_mask=features.feature_mask,
            calibration_version=calibration["version"],
            versions={
                "source_version": "hl-candles-v1",
                "anchor_policy_version": "exclude-anchor-candle-v1",
                "normalizer_version": "provisional-fixed-scales-v1",
            },
            snapshot_id=None,
            input_hash=_input_hash(frame),
            error_code=None,
            trace_id=None,
        )

    def _early_bounce_partial(
        self,
        context: EvidenceContext,
        interval: str,
        features: BounceQualityFeatures,
        source_details: Mapping[str, Any],
    ) -> EvidenceFinding:
        window = features.window
        assert window is not None
        if window.measurement.empty:
            return self._unavailable(
                context,
                interval,
                tuple(features.missing or ("minimum_bounce_bars",)),
                "The bounce anchor is present, but no finalized post-anchor candle is available yet.",
                source_details,
                metrics=features.metrics,
            )
        last_close = pd.Timestamp(window.measurement["close_time"].iloc[-1])
        freshness, stale_seconds = _freshness(context.evaluation_at, last_close, interval)
        bar_quality = min(float(window.observed_bars) / max(float(self.config.minimum_core_bars), 1.0), 1.0)
        quality = float(np.clip(bar_quality * freshness * 0.35, 0.0, 0.20))
        metrics = _json_mapping(features.metrics)
        metrics["bounce_bars"] = window.observed_bars
        metrics["minimum_core_bars"] = self.config.minimum_core_bars
        metrics["stale_seconds"] = stale_seconds
        payload = {
            "module_id": self.module_id,
            "subject": context.symbol,
            "evaluation_at": context.evaluation_at.isoformat(),
            "feature_mask": "early-bounce-window-v1",
            "metrics": metrics,
        }
        return EvidenceFinding(
            schema_version=EVIDENCE_FINDING_SCHEMA_VERSION,
            module_id=self.module_id,
            module_name="Hyperliquid Bounce Quality",
            correlation_group=self.correlation_group,
            status=FindingStatus.PARTIAL,
            evaluated_at=context.evaluation_at,
            subject=context.symbol,
            verdict=EvidenceVerdict.NEUTRAL,
            failure_score=0.0,
            calibration_status=CalibrationStatus.PROVISIONAL,
            reliability=0.0,
            freshness=freshness,
            confidence=quality,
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
                "source_mode": "early_bounce_candles",
                **_json_mapping(source_details or {}),
            },
            window={
                "bounce_start_at": _iso(context.bounce_start_at),
                "last_close_at": _iso(last_close),
            },
            metrics=metrics,
            data_quality={
                "score": quality,
                "bar_coverage": bar_quality,
                "stale_seconds": stale_seconds,
            },
            summary=(
                "The bounce has too few finalized candles for full bounce-quality scoring, "
                "but the early window is now tracked as low-confidence partial evidence."
            ),
            drivers=("Early bounce candles are available",),
            contradictions=("Full bounce-quality scoring needs more finalized bars",),
            missing=tuple(dict.fromkeys((*features.missing, "early_bounce_window", "calibration_missing"))),
            module_version=self.module_version,
            feature_version=self.feature_version,
            feature_mask="early-bounce-window-v1",
            calibration_version=None,
            versions={
                "source_version": "hl-candles-v1",
                "anchor_policy_version": "exclude-anchor-candle-v1",
                "normalizer_version": "provisional-fixed-scales-v1",
            },
            snapshot_id=None,
            input_hash=_finding_hash(payload),
            error_code=None,
            trace_id=None,
        )

    def _unavailable(
        self,
        context: EvidenceContext,
        interval: str,
        missing: tuple[str, ...],
        summary: str,
        source_details: Mapping[str, Any] | None = None,
        *,
        metrics: Mapping[str, Any] | None = None,
    ) -> EvidenceFinding:
        return EvidenceFinding(
            schema_version=EVIDENCE_FINDING_SCHEMA_VERSION,
            module_id=self.module_id,
            module_name="Hyperliquid Bounce Quality",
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
                **_json_mapping(source_details or {}),
            },
            window={"bounce_start_at": _iso(context.bounce_start_at)},
            metrics=_json_mapping(metrics or {}),
            data_quality={"score": 0.0, "coverage": 0.0},
            summary=summary,
            drivers=(),
            contradictions=(),
            missing=missing,
            module_version=self.module_version,
            feature_version=self.feature_version,
            feature_mask="insufficient-v1",
            calibration_version=None,
            versions={
                "source_version": "hl-candles-v1",
                "anchor_policy_version": "exclude-anchor-candle-v1",
                "normalizer_version": "provisional-fixed-scales-v1",
            },
            snapshot_id=None,
            input_hash=None,
            error_code=None,
            trace_id=None,
        )


def _load_target_candles(
    context: EvidenceContext,
    interval: str,
) -> tuple[pd.DataFrame, Mapping[str, Any]]:
    metadata = context.metadata
    value = None
    found = False
    for key in ("target_candles", f"{context.symbol}_candles", "candles"):
        if key in metadata:
            value = metadata[key]
            found = True
            break
    if isinstance(value, Mapping) and not isinstance(value, pd.DataFrame):
        value = value.get(context.symbol, value.get(context.symbol.upper(), ()))
    if found:
        frame = _as_frame(value)
        if "coin" in frame.columns:
            selected = frame.loc[
                frame["coin"].astype(str).str.upper() == context.symbol.upper()
            ]
            if not selected.empty:
                frame = selected
        normalized = validate_candle_frame(
            frame,
            evaluation_at=context.evaluation_at,
            feature_freeze_at=context.feature_freeze_at,
        )
        return normalized, {"adapter": "context.metadata", "row_count": len(normalized)}

    repository = getattr(context, "market_data", None)
    if repository is None or not hasattr(repository, "candles"):
        return pd.DataFrame(), {"adapter": "unavailable", "row_count": 0}
    query = CandleQuery(
        evaluation_at=context.evaluation_at,
        feature_freeze_at=context.feature_freeze_at,
        data_mode=context.data_mode,
        start_at=context.evaluation_at - timedelta(days=500),
        end_at=context.evaluation_at,
        limit=600,
        symbol=context.symbol,
        interval=interval,
        venue=context.venue,
        dex=context.dex,
        require_final=True,
    )
    result = repository.candles(query)
    normalized = validate_candle_frame(
        _slice_frame(result),
        evaluation_at=context.evaluation_at,
        feature_freeze_at=context.feature_freeze_at,
    )
    return normalized, {
        "adapter": "market_data.candles",
        "row_count": len(normalized),
        "source_version": getattr(result, "source_version", None),
        "parser_version": getattr(result, "parser_version", None),
    }


def _resolve_calibration(
    context: EvidenceContext,
    module: HyperliquidBounceQualityModule,
    *,
    feature_mask: str,
    interval: str,
    failure_score: float,
) -> dict[str, Any]:
    repository = getattr(context, "calibrations", None)
    if repository is None or not hasattr(repository, "module_artifact"):
        return _provisional()
    try:
        artifact = repository.module_artifact(
            CalibrationQuery(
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
            compatibility={
                "anchor_policy_version": "exclude-anchor-candle-v1",
                "normalizer_version": "provisional-fixed-scales-v1",
            },
            )
        )
    except Exception:
        return _provisional()
    if artifact is None:
        return _provisional()
    llr = _artifact_llr(artifact, failure_score)
    status = getattr(
        getattr(artifact, "calibration_status", getattr(artifact, "status", "")),
        "value",
        getattr(artifact, "calibration_status", getattr(artifact, "status", "")),
    )
    if status != CalibrationStatus.WALK_FORWARD_CALIBRATED.value or llr is None:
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


def _artifact_llr(artifact: Any, score: float) -> float | None:
    for name in ("log_likelihood_ratio", "score_to_llr", "predict_llr"):
        method = getattr(artifact, name, None)
        if callable(method):
            value = float(method(score))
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
    features: BounceQualityFeatures,
    score: float,
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    observations: list[tuple[float, str]] = []
    for name, label in (
        ("path", "Close-path efficiency"),
        ("volume_progress", "Volume consumed per unit of progress"),
        ("close_location", "Recent close location"),
        ("rejection", "Upper-wick rejection"),
        ("ma_reclaim", "Moving-average reclaim behavior"),
        ("pullback", "Retained progress after the peak"),
    ):
        value = features.family_scores.get(name)
        if value is not None:
            observations.append((float(value), f"{label} contributes {float(value):+.2f}"))
    if score >= 0:
        drivers = [text for value, text in sorted(observations, reverse=True) if value > 0][:3]
        contradictions = [text for value, text in sorted(observations) if value < 0][:2]
    else:
        drivers = [text for value, text in sorted(observations) if value < 0][:3]
        contradictions = [text for value, text in sorted(observations, reverse=True) if value > 0][:2]
    return tuple(drivers), tuple(contradictions)


def _summary(score: float, status: FindingStatus) -> str:
    if status == FindingStatus.UNAVAILABLE:
        return "The latest completed bounce candle is stale; candle-structure evidence is unavailable."
    if score >= 0.20:
        return "The bounce shows inefficient progress, weak retention, or rejection in completed candles."
    if score <= -0.20:
        return "The bounce shows efficient progress and comparatively healthy close retention."
    return "Bounce quality is mixed or near neutral across the available candle features."


def _freshness(evaluation_at: Any, last_close: pd.Timestamp, interval: str) -> tuple[float, float]:
    stale = max(0.0, (pd.Timestamp(evaluation_at) - last_close).total_seconds())
    return math.exp(-math.log(2.0) * stale / _interval_seconds(interval)), stale


def _interval_seconds(interval: str) -> int:
    return int(interval[:-1]) * {"m": 60, "h": 3_600, "d": 86_400}[interval[-1]]


def _slice_frame(value: Any) -> pd.DataFrame:
    if isinstance(value, pd.DataFrame):
        return value.copy()
    frame = getattr(value, "frame", None)
    if isinstance(frame, pd.DataFrame):
        return frame.copy()
    return _as_frame(getattr(value, "rows", value))


def _as_frame(value: Any) -> pd.DataFrame:
    if isinstance(value, pd.DataFrame):
        return value.copy()
    if isinstance(value, Mapping):
        return pd.DataFrame([dict(value)])
    if isinstance(value, (tuple, list)):
        return pd.DataFrame(list(value))
    return pd.DataFrame()


def _input_hash(frame: pd.DataFrame) -> str:
    return hashlib.sha256(
        pd.util.hash_pandas_object(frame, index=True).values.tobytes()
    ).hexdigest()


def _finding_hash(payload: Mapping[str, Any]) -> str:
    return hashlib.sha256(
        repr(sorted((str(key), _json_value(value)) for key, value in payload.items())).encode("utf-8")
    ).hexdigest()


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
    return None if value is None else pd.Timestamp(value).isoformat()


def _error_finding(
    context: EvidenceContext,
    module: HyperliquidBounceQualityModule,
    exc: Exception,
) -> EvidenceFinding:
    return EvidenceFinding(
        schema_version=EVIDENCE_FINDING_SCHEMA_VERSION,
        module_id=module.module_id,
        module_name="Hyperliquid Bounce Quality",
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
        summary="Bounce-quality evaluation failed safely and contributed neutral odds.",
        drivers=(),
        contradictions=(),
        missing=("bounce_quality_evaluation_error",),
        module_version=module.module_version,
        feature_version=module.feature_version,
        feature_mask="error-v1",
        calibration_version=None,
        versions={"exception_type": type(exc).__name__},
        snapshot_id=None,
        input_hash=None,
        error_code=f"bounce_quality:{type(exc).__name__}",
        trace_id=None,
    )


HyperliquidBounceQualityEvidenceModule = HyperliquidBounceQualityModule

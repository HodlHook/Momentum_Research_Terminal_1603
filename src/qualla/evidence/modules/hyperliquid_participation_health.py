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
from ..features.participation import (
    PROFILES,
    BaselinePolicy,
    ParticipationFeatures,
    ParticipationIntervalProfile,
    ParticipationStateThresholds,
    compute_participation_features,
    prepare_participation_buckets,
)
from ..queries import CalibrationQuery, CandleQuery


@dataclass(frozen=True)
class HyperliquidParticipationHealthModule:
    profile_name: str | None = None
    baseline_policy: BaselinePolicy = BaselinePolicy()
    state_thresholds: ParticipationStateThresholds = ParticipationStateThresholds()

    module_id = "hyperliquid.participation_health.v1"
    module_version = "1.0.0"
    feature_version = "participation-candle-v1"
    correlation_group = "participation"

    def evaluate(self, context: EvidenceContext) -> EvidenceFinding:
        try:
            return self._evaluate(context)
        except Exception as exc:
            return _error_finding(context, self, exc)

    def _evaluate(self, context: EvidenceContext) -> EvidenceFinding:
        interval = context.analysis_interval or context.setup_interval or "4h"
        profile_name = self.profile_name or f"{interval}-v1"
        profile = PROFILES.get(profile_name)
        if profile is None:
            return self._unavailable(
                context,
                interval,
                ("interval_profile_unsupported",),
                f"Participation interval profile {profile_name!r} is unsupported.",
            )
        frame, source_details = _load_target_candles(context, profile)
        if frame.empty:
            return self._unavailable(
                context,
                interval,
                ("candles_missing",),
                "No finalized candle activity is available.",
                source_details,
            )
        features = compute_participation_features(
            frame,
            evaluation_at=context.evaluation_at,
            feature_freeze_at=context.feature_freeze_at,
            bounce_start_at=context.bounce_start_at,
            profile=profile,
            baseline_policy=self.baseline_policy,
            state_thresholds=self.state_thresholds,
        )
        if features.windows is None or features.feature_mask == "insufficient-v1":
            return self._unavailable(
                context,
                interval,
                tuple(features.missing or ("minimum_feature_coverage",)),
                "Participation windows or pre-window baseline are insufficient.",
                source_details,
                metrics=features.metrics,
            )

        last_close = pd.Timestamp(frame["close_time"].iloc[-1])
        freshness, stale_seconds = _freshness(context.evaluation_at, last_close, interval)
        stale = stale_seconds > _interval_seconds(interval) + 300
        feature_mask = features.feature_mask
        missing = list(features.missing)
        if context.bounce_start_at is None:
            feature_mask = "no-anchor-candle-core-v1"
            missing.append("bounce_anchor_missing")
        status = (
            FindingStatus.UNAVAILABLE
            if stale
            else FindingStatus.PARTIAL
            if missing
            else FindingStatus.AVAILABLE
        )
        if stale:
            missing.append("stale_latest_bucket")
        failure_score = 0.0 if stale else features.failure_score
        recent_count = len(features.windows.recent)
        prior_count = len(features.windows.prior)
        medium_count = len(features.windows.medium)
        baseline_count = len(features.windows.baseline)
        profile_coverage = min(
            recent_count / profile.recent_bars,
            prior_count / profile.prior_bars,
            medium_count / profile.medium_bars,
            baseline_count / profile.minimum_baseline_bars,
        )
        source_quality = (
            0.92
            if feature_mask == "candle-volume-count-v1"
            else 0.85
        )
        quality = (
            0.0
            if stale
            else float(
                np.clip(
                    source_quality * profile_coverage * features.feature_coverage,
                    0.0,
                    1.0,
                )
            )
        )
        calibration = _resolve_calibration(
            context,
            self,
            feature_mask=feature_mask,
            profile=profile,
            failure_score=failure_score,
        )
        drivers, contradictions = _explain(features, failure_score)
        metrics = _json_mapping(features.metrics)
        metrics["feature_mask"] = feature_mask
        metrics["feature_coverage"] = features.feature_coverage
        return EvidenceFinding(
            schema_version=EVIDENCE_FINDING_SCHEMA_VERSION,
            module_id=self.module_id,
            module_name="Hyperliquid Participation Health",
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
                "source_mode": features.metrics.get("source_mode"),
                "interval_profile": profile.name,
                "quote_notional_kind": "candle_hlc3_proxy",
                **_json_mapping(source_details),
            },
            window={
                "bounce_start_at": _iso(context.bounce_start_at),
                "recent_start_at": _iso(features.windows.recent["open_time"].iloc[0]),
                "recent_end_at": _iso(features.windows.recent["close_time"].iloc[-1]),
                "last_complete_close_time": _iso(last_close),
            },
            metrics=metrics,
            data_quality={
                "score": quality,
                "coverage": profile_coverage,
                "feature_coverage": features.feature_coverage,
                "baseline_bucket_count": baseline_count,
                "recent_bucket_count": recent_count,
                "prior_bucket_count": prior_count,
                "medium_bucket_count": medium_count,
                "trade_count_coverage": (
                    1.0
                    if feature_mask == "candle-volume-count-v1"
                    else 0.0
                ),
                "last_complete_close_time": _iso(last_close),
                "stale_seconds": stale_seconds,
                "quote_notional_kind": "candle_hlc3_proxy",
                "missing_features": tuple(features.missing),
            },
            summary=_summary(context.symbol, features, failure_score, status),
            drivers=drivers,
            contradictions=contradictions,
            missing=tuple(dict.fromkeys(missing + list(calibration["missing"]))),
            module_version=self.module_version,
            feature_version=self.feature_version,
            feature_mask=feature_mask,
            calibration_version=calibration["version"],
            versions={
                "source_version": "hl-candle-parser-v1",
                "interval_profile_version": profile.name,
                "state_version": "participation-states-v1",
                "liquidity_policy_version": "own-history-v1",
                "normalizer_version": "provisional-fixed-scales-v1",
            },
            snapshot_id=None,
            input_hash=_input_hash(frame),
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
            module_name="Hyperliquid Participation Health",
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
                "source_version": "hl-candle-parser-v1",
                "interval_profile_version": f"{interval}-v1",
                "state_version": "participation-states-v1",
                "normalizer_version": "provisional-fixed-scales-v1",
            },
            snapshot_id=None,
            input_hash=None,
            error_code=None,
            trace_id=None,
        )


def _load_target_candles(
    context: EvidenceContext,
    profile: ParticipationIntervalProfile,
) -> tuple[pd.DataFrame, Mapping[str, Any]]:
    value = None
    found = False
    for key in ("target_candles", f"{context.symbol}_candles", "candles"):
        if key in context.metadata:
            value = context.metadata[key]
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
        normalized = prepare_participation_buckets(
            frame,
            evaluation_at=context.evaluation_at,
            feature_freeze_at=context.feature_freeze_at,
        )
        return normalized, {"adapter": "context.metadata", "row_count": len(normalized)}
    repository = getattr(context, "market_data", None)
    if repository is None or not hasattr(repository, "candles"):
        return pd.DataFrame(), {"adapter": "unavailable", "row_count": 0}
    required_bars = (
        profile.baseline_bars
        + profile.prior_bars
        + profile.recent_bars
        + profile.medium_bars
    )
    result = repository.candles(
        CandleQuery(
            evaluation_at=context.evaluation_at,
            feature_freeze_at=context.feature_freeze_at,
            data_mode=context.data_mode,
            start_at=context.evaluation_at
            - timedelta(seconds=required_bars * _interval_seconds(profile.interval)),
            end_at=context.evaluation_at,
            limit=required_bars + 10,
            symbol=context.symbol,
            interval=profile.interval,
            venue=context.venue,
            dex=context.dex,
            require_final=True,
        )
    )
    normalized = prepare_participation_buckets(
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
    module: HyperliquidParticipationHealthModule,
    *,
    feature_mask: str,
    profile: ParticipationIntervalProfile,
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
            analysis_interval=profile.interval,
            market_regime=context.market_regime,
            compatibility={
                "source_mode": "hl_candle_volume_v1",
                "interval_profile_version": profile.name,
                "state_version": "participation-states-v1",
            },
            )
        )
    except Exception:
        return _provisional()
    if artifact is None:
        return _provisional()
    llr = _artifact_llr(artifact, failure_score)
    raw_status = getattr(artifact, "calibration_status", getattr(artifact, "status", ""))
    status = getattr(raw_status, "value", raw_status)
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
    features: ParticipationFeatures,
    score: float,
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    metrics = features.metrics
    observations = [
        (
            -float(metrics.get("quote_recent_prior_log_change") or 0.0),
            f"Recent quote activity ratio is {float(metrics.get('quote_recent_prior_ratio') or 0.0):.2f}",
        ),
        (
            -float(metrics.get("quote_slope_scaled") or 0.0),
            f"Medium-window activity slope is {float(metrics.get('quote_slope_scaled') or 0.0):+.2f}",
        ),
        (
            float(metrics.get("quote_hhi_normalized") or 0.0) - 0.35,
            f"Recent activity concentration is {float(metrics.get('quote_hhi_normalized') or 0.0):.2f}",
        ),
        (
            float(metrics.get("quote_effort_per_progress") or 0.0) / 5.0 - 1.0,
            "High activity produced limited volatility-normalized progress",
        ),
    ]
    if score >= 0:
        drivers = [text for value, text in sorted(observations, reverse=True) if value > 0][:3]
        contradictions = [text for value, text in sorted(observations) if value < 0][:2]
    else:
        drivers = [text for value, text in sorted(observations) if value < 0][:3]
        contradictions = [text for value, text in sorted(observations, reverse=True) if value > 0][:2]
    return tuple(drivers), tuple(contradictions)


def _summary(
    symbol: str,
    features: ParticipationFeatures,
    score: float,
    status: FindingStatus,
) -> str:
    if status == FindingStatus.UNAVAILABLE:
        return "The latest required participation bucket is stale."
    state = features.states.combined_state.replace("_", " ")
    if score >= 0.20:
        return f"{symbol}'s candle-derived participation is fragile: {state}."
    if score <= -0.20:
        return f"{symbol}'s candle-derived participation is constructive: {state}."
    return f"{symbol}'s candle-derived participation is mixed: {state}."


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
    module: HyperliquidParticipationHealthModule,
    exc: Exception,
) -> EvidenceFinding:
    return EvidenceFinding(
        schema_version=EVIDENCE_FINDING_SCHEMA_VERSION,
        module_id=module.module_id,
        module_name="Hyperliquid Participation Health",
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
        summary="Participation-health evaluation failed safely and contributed neutral odds.",
        drivers=(),
        contradictions=(),
        missing=("participation_evaluation_error",),
        module_version=module.module_version,
        feature_version=module.feature_version,
        feature_mask="error-v1",
        calibration_version=None,
        versions={"exception_type": type(exc).__name__},
        snapshot_id=None,
        input_hash=None,
        error_code=f"participation:{type(exc).__name__}",
        trace_id=None,
    )


HyperliquidParticipationHealthEvidenceModule = HyperliquidParticipationHealthModule

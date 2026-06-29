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
from ..features.anchored_vwap import (
    AnchoredVWAPFeatures,
    compute_overhead_avwap_features,
)
from ..features.relative_strength import normalize_candle_frame
from ..queries import CalibrationQuery, CandleQuery


@dataclass(frozen=True)
class HyperliquidOverheadSupplyModule:
    module_id = "hyperliquid.overhead_supply.v1"
    module_version = "1.0.0"
    feature_version = "overhead-supply-candle-proxy-v1"
    correlation_group = "price-structure"

    def evaluate(self, context: EvidenceContext) -> EvidenceFinding:
        try:
            return self._evaluate(context)
        except Exception as exc:
            return _error_finding(context, self, exc)

    def _evaluate(self, context: EvidenceContext) -> EvidenceFinding:
        interval = context.analysis_interval or context.setup_interval or "4h"
        frame, source_details = _load_target_candles(context, interval)
        if frame.empty:
            return self._unavailable(
                context,
                interval,
                ("target_history_missing",),
                "No finalized candle history is available for candle-derived overhead supply.",
                source_details,
            )
        anchors = _select_anchors(context)
        if not anchors:
            return self._unavailable(
                context,
                interval,
                ("eligible_anchor_missing",),
                "No point-in-time eligible anchor is available.",
                source_details,
            )
        features = compute_overhead_avwap_features(
            frame,
            evaluation_at=context.evaluation_at,
            anchors=anchors,
            feature_freeze_at=context.feature_freeze_at,
            interval=interval,
        )
        if not features.anchors:
            return self._unavailable(
                context,
                interval,
                tuple(features.missing or ("anchor_source_history_missing",)),
                "Eligible anchors do not have sufficient finalized candle history.",
                source_details,
                metrics=features.metrics,
            )

        last_close = pd.Timestamp(frame["close_time"].iloc[-1])
        freshness, stale_seconds = _freshness(context.evaluation_at, last_close, interval)
        stale = stale_seconds > _interval_seconds(interval) + 300
        has_primary_overhead = any(
            row.get("role") != "bounce_cost_basis" for row in features.anchors
        )
        status = (
            FindingStatus.UNAVAILABLE
            if stale
            else FindingStatus.AVAILABLE
            if has_primary_overhead and not features.missing
            else FindingStatus.PARTIAL
        )
        failure_score = 0.0 if stale else features.failure_score
        missing = list(features.missing)
        if not has_primary_overhead:
            missing.append("decline_anchor_missing")
        if stale:
            missing.append("target_candles_stale")
        quality = (
            0.0
            if stale
            else float(
                np.clip(
                    features.feature_coverage * (1.0 if has_primary_overhead else 0.75),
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
        metrics["anchors"] = tuple(_json_mapping(row) for row in features.anchors)
        metrics["feature_coverage"] = features.feature_coverage
        return EvidenceFinding(
            schema_version=EVIDENCE_FINDING_SCHEMA_VERSION,
            module_id=self.module_id,
            module_name="Hyperliquid Overhead Supply",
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
                "source_mode": "hl_candle_proxy",
                "avwap_source": "candles",
                "profile_source": None,
                "label": "Candle AVWAP proxy",
                **_json_mapping(source_details),
            },
            window={
                "decline_start_at": _iso(context.decline_start_at),
                "bounce_start_at": _iso(context.bounce_start_at),
                "last_complete_close_time": _iso(last_close),
                "anchor_count": len(features.anchors),
            },
            metrics=metrics,
            data_quality={
                "score": quality,
                "coverage": features.feature_coverage,
                "candle_coverage": features.feature_coverage,
                "anchor_provenance_quality": 1.0 if has_primary_overhead else 0.75,
                "profile_coverage": None,
                "stale_seconds": stale_seconds,
                "last_complete_close_time": _iso(last_close),
            },
            summary=_summary(failure_score, status, features),
            drivers=drivers,
            contradictions=contradictions,
            missing=tuple(dict.fromkeys(missing + list(calibration["missing"]))),
            module_version=self.module_version,
            feature_version=self.feature_version,
            feature_mask=features.feature_mask,
            calibration_version=calibration["version"],
            versions={
                "source_version": "hl-candles-v1",
                "anchor_policy_version": "setup-anchors-candle-v1",
                "profile_version": "not-available-candle-avwap-only-v1",
                "state_version": "reclaim-state-candle-v1",
            },
            snapshot_id=None,
            input_hash=_input_hash(frame, anchors),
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
            module_name="Hyperliquid Overhead Supply",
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
                "source_mode": None,
                **_json_mapping(source_details or {}),
            },
            window={
                "decline_start_at": _iso(context.decline_start_at),
                "bounce_start_at": _iso(context.bounce_start_at),
            },
            metrics=_json_mapping(metrics or {}),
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
                "source_version": "hl-candles-v1",
                "anchor_policy_version": "setup-anchors-candle-v1",
                "profile_version": "not-available-candle-avwap-only-v1",
                "state_version": "reclaim-state-candle-v1",
            },
            snapshot_id=None,
            input_hash=None,
            error_code=None,
            trace_id=None,
        )


def _select_anchors(context: EvidenceContext) -> dict[str, Any]:
    anchors: dict[str, Any] = {}
    if context.decline_start_at is not None:
        anchors["decline_cost_basis"] = context.decline_start_at
    for anchor in context.structure_anchors:
        if anchor.known_at <= context.evaluation_at and len(anchors) < 2:
            role = (
                "break_cost_basis"
                if "break" in anchor.anchor_type.lower()
                else f"structure_{len(anchors) + 1}"
            )
            anchors.setdefault(role, anchor.anchor_at)
    if context.bounce_start_at is not None:
        anchors["bounce_cost_basis"] = context.bounce_start_at
    return anchors


def _load_target_candles(
    context: EvidenceContext,
    interval: str,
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
        normalized = normalize_candle_frame(
            frame,
            evaluation_at=context.evaluation_at,
            feature_freeze_at=context.feature_freeze_at,
        )
        return normalized, {"adapter": "context.metadata", "row_count": len(normalized)}
    repository = getattr(context, "market_data", None)
    if repository is None or not hasattr(repository, "candles"):
        return pd.DataFrame(), {"adapter": "unavailable", "row_count": 0}
    result = repository.candles(
        CandleQuery(
            evaluation_at=context.evaluation_at,
            feature_freeze_at=context.feature_freeze_at,
            data_mode=context.data_mode,
            start_at=context.evaluation_at - timedelta(days=180),
            end_at=context.evaluation_at,
            limit=1000,
            symbol=context.symbol,
            interval=interval,
            venue=context.venue,
            dex=context.dex,
            require_final=True,
        )
    )
    normalized = normalize_candle_frame(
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
    module: HyperliquidOverheadSupplyModule,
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
                "source_mode": "hl_candle_proxy",
                "anchor_policy_version": "setup-anchors-candle-v1",
                "profile_version": "not-available-candle-avwap-only-v1",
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
    features: AnchoredVWAPFeatures,
    score: float,
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    positive_states = {"failed_reclaim", "rejected", "approaching_below"}
    negative_states = {"reclaimed", "accepted_above", "invalidated"}
    positive = [
        f"{row['role']} is {str(row['state']).replace('_', ' ')}"
        for row in features.anchors
        if row.get("state") in positive_states
    ]
    negative = [
        f"{row['role']} is {str(row['state']).replace('_', ' ')}"
        for row in features.anchors
        if row.get("state") in negative_states
    ]
    if score >= 0:
        return tuple(positive[:3]), tuple(negative[:2])
    return tuple(negative[:3]), tuple(positive[:2])


def _summary(
    score: float,
    status: FindingStatus,
    features: AnchoredVWAPFeatures,
) -> str:
    if status == FindingStatus.UNAVAILABLE:
        return "The candle-derived AVWAP reference is stale or unavailable."
    primary = features.metrics.get("primary_interaction_state", "mixed")
    if score >= 0.20:
        return f"The bounce remains constrained by candle-derived anchored cost basis ({primary})."
    if score <= -0.20:
        return f"Price has reclaimed or accepted above its candle-derived anchored cost basis ({primary})."
    return "Candle-derived anchored VWAP evidence is mixed or unresolved."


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


def _input_hash(frame: pd.DataFrame, anchors: Mapping[str, Any]) -> str:
    digest = hashlib.sha256(
        pd.util.hash_pandas_object(frame, index=True).values.tobytes()
    )
    for role, anchor in sorted(anchors.items()):
        digest.update(role.encode())
        digest.update(_iso(anchor).encode())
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
    return None if value is None else pd.Timestamp(value).isoformat()


def _error_finding(
    context: EvidenceContext,
    module: HyperliquidOverheadSupplyModule,
    exc: Exception,
) -> EvidenceFinding:
    return EvidenceFinding(
        schema_version=EVIDENCE_FINDING_SCHEMA_VERSION,
        module_id=module.module_id,
        module_name="Hyperliquid Overhead Supply",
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
        summary="Overhead-supply evaluation failed safely and contributed neutral odds.",
        drivers=(),
        contradictions=(),
        missing=("overhead_supply_evaluation_error",),
        module_version=module.module_version,
        feature_version=module.feature_version,
        feature_mask="error-v1",
        calibration_version=None,
        versions={"exception_type": type(exc).__name__},
        snapshot_id=None,
        input_hash=None,
        error_code=f"overhead_supply:{type(exc).__name__}",
        trace_id=None,
    )


HyperliquidOverheadSupplyEvidenceModule = HyperliquidOverheadSupplyModule

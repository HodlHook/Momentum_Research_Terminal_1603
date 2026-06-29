from __future__ import annotations

import math
from typing import Any, Mapping

import numpy as np
import pandas as pd

from ..contracts import CalibrationStatus, EVIDENCE_FINDING_SCHEMA_VERSION, EvidenceContext, EvidenceFinding, EvidenceVerdict, FindingStatus
from ..features.sector_breadth import (
    SectorBreadthConfig,
    SectorBreadthFeatures,
    compute_sector_breadth_features,
)
from ..hashing import hash_input
from ..queries import CalibrationQuery


class HyperliquidSectorBreadthModule:
    module_id = "hyperliquid.sector_breadth.v1"
    module_name = "Hyperliquid Sector Breadth"
    module_version = "1.0.0"
    feature_version = "sector-residual-breadth-v1"
    correlation_group = "market-relative"

    def evaluate(self, context: EvidenceContext) -> EvidenceFinding:
        try:
            candles, universe, details = _inputs(context.metadata)
            if candles is None or universe is None:
                return self._unavailable(context, ("sector_candles_or_universe_missing",), "Point-in-time sector candles or universe records were not supplied.")
            features = compute_sector_breadth_features(
                candles, universe, target_symbol=context.symbol, evaluation_at=context.evaluation_at,
                feature_freeze_at=context.feature_freeze_at, bounce_start_at=context.bounce_start_at,
                config=SectorBreadthConfig(interval=context.analysis_interval or "1d"),
            )
            if features.feature_mask == "insufficient-v1":
                return self._unavailable(context, tuple(features.missing or ("sector_feature_coverage",)), "Sector residual and breadth inputs are insufficient for a directional finding.", metrics=features.metrics)
            freshness, stale = _freshness(context.evaluation_at, features.last_complete_close_time, context.analysis_interval or "4h")
            if stale > _interval_seconds(context.analysis_interval or "4h") + 300:
                return self._unavailable(context, tuple(dict.fromkeys((*features.missing, "sector_candles_stale"))), "The latest sector candle is stale.", metrics=features.metrics)
            peer_quality = min(1.0, float(features.metrics.get("peer_effective_count") or 0.0) / 4.0)
            quality = float(np.clip(features.feature_coverage * peer_quality, 0.0, 1.0))
            calibration = _resolve_calibration(context, self, features.feature_mask, features.failure_score)
            status = FindingStatus.PARTIAL if features.missing else FindingStatus.AVAILABLE
            effective_llr = calibration["raw_llr"] * quality * freshness * calibration["reliability"]
            payload = {"module_id": self.module_id, "metrics": _json_mapping(features.metrics), "peers": features.peer_symbols, "evaluation_at": context.evaluation_at.isoformat()}
            return EvidenceFinding(
                schema_version=EVIDENCE_FINDING_SCHEMA_VERSION, module_id=self.module_id, module_name=self.module_name,
                correlation_group=self.correlation_group, status=status, evaluated_at=context.evaluation_at, subject=context.symbol,
                verdict=EvidenceVerdict.NEUTRAL, failure_score=features.failure_score, calibration_status=calibration["status"],
                reliability=calibration["reliability"], freshness=freshness,
                confidence=min(0.50, quality * freshness * 0.50) if calibration["status"] == CalibrationStatus.PROVISIONAL else quality * freshness * calibration["reliability"],
                raw_log_likelihood_ratio=calibration["raw_llr"], log_likelihood_ratio=effective_llr, odds_multiplier=1.0,
                sample_size=calibration["sample_size"], effective_sample_size=calibration["effective_sample_size"],
                source={"venue": context.venue, "dataset": "point-in-time-sector-universe-and-candles", "network_io_during_evaluation": False, **details},
                window={"bounce_start_at": _iso(context.bounce_start_at), "last_complete_close_time": _iso(features.last_complete_close_time), "peer_count": len(features.peer_symbols)},
                metrics=_json_mapping(features.metrics), data_quality={"score": quality, "feature_coverage": features.feature_coverage, "peer_effective_count": features.metrics.get("peer_effective_count"), "stale_seconds": stale},
                summary=_summary(features), drivers=_drivers(features), contradictions=_contradictions(features),
                missing=tuple(dict.fromkeys((*features.missing, *calibration["missing"]))), module_version=self.module_version,
                feature_version=self.feature_version, feature_mask=features.feature_mask, calibration_version=calibration["version"],
                versions={"benchmark": "btc70-eth30-sector-loo-v1", "breadth": "beta-binomial-v1", "taxonomy": "metadata-point-in-time-v1"},
                snapshot_id=None, input_hash=hash_input(payload), error_code=None, trace_id=None,
            )
        except Exception as exc:
            return self._error(context, exc)

    def _unavailable(self, context: EvidenceContext, missing: tuple[str, ...], summary: str, *, metrics: Mapping[str, Any] | None = None) -> EvidenceFinding:
        return _empty(context, self, FindingStatus.UNAVAILABLE, missing, summary, metrics=metrics)

    def _error(self, context: EvidenceContext, exc: Exception) -> EvidenceFinding:
        return _empty(context, self, FindingStatus.ERROR, ("sector_breadth_evaluation_error",), "Sector-breadth evaluation failed safely and contributed neutral odds.", error_code=f"sector_breadth:{type(exc).__name__}")


def _inputs(metadata: Mapping[str, Any]) -> tuple[Any | None, Any | None, dict[str, Any]]:
    root = _first(metadata, "hyperliquid_sector_breadth", "sector_breadth")
    source: Mapping[str, Any] = root if isinstance(root, Mapping) else metadata
    candles = _first(source, "candles_by_symbol", "sector_candles", "candles")
    universe = _first(source, "universe", "sector_universe", "instrument_snapshots", "taxonomy")
    if candles is None:
        candles = _first(metadata, "candles_by_symbol", "sector_candles")
    if universe is None:
        universe = _first(metadata, "sector_universe", "hyperliquid_instrument_snapshots")
    return candles, universe, {"adapter": "context.metadata"}


def _resolve_calibration(context: EvidenceContext, module: HyperliquidSectorBreadthModule, mask: str, score: float) -> dict[str, Any]:
    repository = getattr(context, "calibrations", None)
    if repository is None or not hasattr(repository, "module_artifact"):
        return _provisional()
    try:
        artifact = repository.module_artifact(CalibrationQuery(
            module_id=module.module_id, module_version=module.module_version, feature_version=module.feature_version, feature_mask=mask,
            strategy_id=context.strategy_id, strategy_version=context.strategy_version, setup_side=context.setup_side,
            outcome_version=context.outcome_version, data_mode=context.data_mode, calibration_as_of=context.calibration_as_of,
            analysis_interval=context.analysis_interval or "4h", market_regime=context.market_regime,
            compatibility={"benchmark_version": "btc70-eth30-sector-loo-v1", "breadth_version": "beta-binomial-v1", "taxonomy_policy": "metadata-point-in-time-v1"},
        ))
    except Exception:
        return _provisional()
    if artifact is None:
        return _provisional()
    status = getattr(getattr(artifact, "calibration_status", getattr(artifact, "status", "")), "value", getattr(artifact, "calibration_status", getattr(artifact, "status", "")))
    llr = _artifact_llr(artifact, score)
    if status != CalibrationStatus.WALK_FORWARD_CALIBRATED.value or llr is None:
        return _provisional()
    return {"status": CalibrationStatus.WALK_FORWARD_CALIBRATED, "reliability": float(np.clip(getattr(artifact, "reliability", 0.0), 0.0, 1.0)), "raw_llr": llr, "sample_size": int(getattr(artifact, "sample_size", 0)), "effective_sample_size": float(getattr(artifact, "effective_sample_size", 0.0)), "version": str(getattr(artifact, "calibration_version", getattr(artifact, "version", ""))) or None, "missing": ()}


def _artifact_llr(artifact: Any, score: float) -> float | None:
    for name in ("log_likelihood_ratio", "score_to_llr", "predict_llr"):
        method = getattr(artifact, name, None)
        if callable(method):
            value = float(method(score)
            )
            return value if math.isfinite(value) else None
    value = getattr(artifact, "raw_log_likelihood_ratio", None)
    return float(value) if value is not None and math.isfinite(float(value)) else None


def _provisional() -> dict[str, Any]:
    return {"status": CalibrationStatus.PROVISIONAL, "reliability": 0.0, "raw_llr": 0.0, "sample_size": 0, "effective_sample_size": 0.0, "version": None, "missing": ("calibration_missing",)}


def _drivers(features: SectorBreadthFeatures) -> tuple[str, ...]:
    metrics = features.metrics
    candidates = [
        (metrics.get("sector_residual_3d"), "Target three-day sector residual is weak"),
        (metrics.get("sector_factor_3d"), "Market-neutral sector factor is weak"),
        (metrics.get("residual_breadth_3d_centered"), "Sector residual breadth is below half"),
        (metrics.get("breadth_change"), "Sector breadth is narrowing"),
    ]
    if features.failure_score >= 0:
        return tuple(text for value, text in candidates if value is not None and float(value) < 0)[:3]
    return tuple(text for value, text in candidates if value is not None and float(value) > 0)[:3]


def _contradictions(features: SectorBreadthFeatures) -> tuple[str, ...]:
    metrics = features.metrics
    result: list[str] = []
    if metrics.get("sector_residual_3d") is not None and metrics.get("sector_factor_3d") is not None and float(metrics["sector_residual_3d"]) * float(metrics["sector_factor_3d"]) < 0:
        result.append("Target-specific residual and sector factor point in opposite directions")
    if metrics.get("residual_breadth_3d") is not None and metrics.get("sector_factor_3d") is not None and float(metrics["residual_breadth_3d"]) > 0.5 and float(metrics["sector_factor_3d"]) < 0:
        result.append("Residual breadth is positive despite a negative sector factor")
    return tuple(result[:2])


def _summary(features: SectorBreadthFeatures) -> str:
    if features.failure_score >= 0.20:
        return "Target residual and sector participation are provisionally failure-supportive, but odds remain neutral without compatible calibration."
    if features.failure_score <= -0.20:
        return "Target residual and sector participation are provisionally constructive, but odds remain neutral without compatible calibration."
    return "Sector residual strength and breadth are mixed, so odds remain neutral without compatible calibration."


def _empty(context: EvidenceContext, module: HyperliquidSectorBreadthModule, status: FindingStatus, missing: tuple[str, ...], summary: str, *, metrics: Mapping[str, Any] | None = None, error_code: str | None = None) -> EvidenceFinding:
    return EvidenceFinding(
        schema_version=EVIDENCE_FINDING_SCHEMA_VERSION, module_id=module.module_id, module_name=module.module_name,
        correlation_group=module.correlation_group, status=status, evaluated_at=context.evaluation_at, subject=context.symbol,
        verdict=EvidenceVerdict.INSUFFICIENT_EVIDENCE, failure_score=0.0, calibration_status=CalibrationStatus.NOT_APPLICABLE,
        reliability=0.0, freshness=0.0, confidence=0.0, raw_log_likelihood_ratio=0.0, log_likelihood_ratio=0.0,
        odds_multiplier=1.0, sample_size=0, effective_sample_size=0.0, source={"network_io_during_evaluation": False},
        window={"evaluation_at": _iso(context.evaluation_at)}, metrics=_json_mapping(metrics or {}), data_quality={"score": 0.0},
        summary=summary, drivers=(), contradictions=(), missing=missing, module_version=module.module_version,
        feature_version=module.feature_version, feature_mask="error-v1" if status == FindingStatus.ERROR else "insufficient-v1",
        calibration_version=None, versions={"feature": module.feature_version}, snapshot_id=None, input_hash=None, error_code=error_code, trace_id=None,
    )


def _freshness(evaluation_at: Any, last: pd.Timestamp | None, interval: str) -> tuple[float, float]:
    if last is None:
        return 0.0, float("inf")
    seconds = max(0.0, (pd.Timestamp(evaluation_at) - last).total_seconds())
    return float(math.exp(-math.log(2.0) * seconds / _interval_seconds(interval))), seconds


def _interval_seconds(interval: str) -> int:
    return int(interval[:-1]) * {"m": 60, "h": 3600, "d": 86400}[interval[-1]]


def _first(mapping: Mapping[str, Any], *keys: str) -> Any | None:
    return next((mapping[key] for key in keys if key in mapping and mapping[key] is not None), None)


def _json_mapping(mapping: Mapping[str, Any]) -> dict[str, Any]:
    return {str(key): _json_value(value) for key, value in mapping.items()}


def _json_value(value: Any) -> Any:
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, Mapping):
        return _json_mapping(value)
    if isinstance(value, (tuple, list)):
        return tuple(_json_value(item) for item in value)
    return value


def _iso(value: Any) -> str | None:
    return None if value is None else pd.Timestamp(value).isoformat()


HyperliquidSectorBreadthEvidenceModule = HyperliquidSectorBreadthModule

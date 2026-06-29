from __future__ import annotations

import math
from typing import Any, Mapping

import numpy as np
import pandas as pd

from ..contracts import CalibrationStatus, EVIDENCE_FINDING_SCHEMA_VERSION, EvidenceContext, EvidenceFinding, EvidenceVerdict, FindingStatus
from ..features.supply_pressure import SupplyPressureFeatures, build_supply_pressure_features, resolve_token_identity
from ..hashing import hash_input
from ..queries import CalibrationQuery


class TokenSupplyPressureModule:
    module_id = "token.supply_pressure.v1"
    module_name = "Token Supply Pressure"
    module_version = "1.0.0"
    feature_version = "supply-pressure-schedule-v1"
    correlation_group = "supply"

    def evaluate(self, context: EvidenceContext) -> EvidenceFinding:
        try:
            mappings, supply, events, emissions, flows, details = _inputs(context.metadata)
            identity = resolve_token_identity(mappings, instrument=context.symbol, dex=context.dex, evaluation_at=context.evaluation_at) if mappings is not None else None
            features = build_supply_pressure_features(identity, supply, events, emissions, flows, evaluation_at=context.evaluation_at)
            if features.feature_mask == "unavailable_v1":
                return self._unavailable(context, features.missing, _unavailable_summary(features), metrics=features.metrics)
            calibration = _resolve_calibration(context, self, features.feature_mask, features.failure_score)
            status = FindingStatus.PARTIAL if features.missing or features.feature_mask != "unlock_emission_flow_full_v1" else FindingStatus.AVAILABLE
            effective_llr = calibration["raw_llr"] * features.data_quality * features.freshness * calibration["reliability"]
            payload = {"module_id": self.module_id, "asset_id": features.asset_id, "metrics": _json_mapping(features.metrics), "events": _json_value(features.events), "evaluation_at": context.evaluation_at.isoformat()}
            return EvidenceFinding(
                schema_version=EVIDENCE_FINDING_SCHEMA_VERSION, module_id=self.module_id, module_name=self.module_name,
                correlation_group=self.correlation_group, status=status, evaluated_at=context.evaluation_at, subject=context.symbol,
                verdict=EvidenceVerdict.NEUTRAL, failure_score=features.failure_score, calibration_status=calibration["status"],
                reliability=calibration["reliability"], freshness=features.freshness,
                confidence=min(0.50, features.data_quality * features.freshness * 0.50) if calibration["status"] == CalibrationStatus.PROVISIONAL else features.data_quality * features.freshness * calibration["reliability"],
                raw_log_likelihood_ratio=calibration["raw_llr"], log_likelihood_ratio=effective_llr, odds_multiplier=1.0,
                sample_size=calibration["sample_size"], effective_sample_size=calibration["effective_sample_size"],
                source={"source_cohort": "context-metadata-v1", "network_io_during_evaluation": False, **details},
                window={"evaluation_at": _iso(context.evaluation_at), "next_unlock_window_start": features.metrics.get("next_unlock_window_start"), "next_unlock_window_end": features.metrics.get("next_unlock_window_end")},
                metrics=_json_mapping({**features.metrics, "events": features.events}),
                data_quality={"score": features.data_quality, "feature_coverage": features.feature_coverage, "freshness": features.freshness, "supply_age_seconds": features.metrics.get("supply_age_seconds"), "exchange_label_coverage": features.metrics.get("exchange_label_coverage"), "transfer_coverage": features.metrics.get("transfer_coverage")},
                summary=_summary(features), drivers=_drivers(features), contradictions=_contradictions(features),
                missing=tuple(dict.fromkeys((*features.missing, *calibration["missing"]))), module_version=self.module_version,
                feature_version=self.feature_version, feature_mask=features.feature_mask, calibration_version=calibration["version"],
                versions={"mapping_policy": "metadata-point-in-time-v1", "supply_policy": "circulating-asof-v1", "event_timing": "bounded-window-v1", "flow_policy": "exchange-boundary-v1"},
                snapshot_id=None, input_hash=hash_input(payload), error_code=None, trace_id=None,
            )
        except Exception as exc:
            return self._error(context, exc)

    def _unavailable(self, context: EvidenceContext, missing: tuple[str, ...], summary: str, *, metrics: Mapping[str, Any] | None = None) -> EvidenceFinding:
        return _empty(context, self, FindingStatus.UNAVAILABLE, missing, summary, metrics=metrics)

    def _error(self, context: EvidenceContext, exc: Exception) -> EvidenceFinding:
        return _empty(context, self, FindingStatus.ERROR, ("supply_pressure_evaluation_error",), "Supply-pressure evaluation failed safely and contributed neutral odds.", error_code=f"supply_pressure:{type(exc).__name__}")


def _inputs(metadata: Mapping[str, Any]) -> tuple[Any | None, Any, Any, Any, Any, dict[str, Any]]:
    root = _first(metadata, "token_supply_pressure", "supply_pressure")
    source: Mapping[str, Any] = root if isinstance(root, Mapping) else metadata
    mappings = _first(source, "token_mappings", "identity_mappings", "mapping")
    supply = _first(source, "supply_snapshots", "circulating_supply", "supply")
    events = _first(source, "supply_events", "events", "unlock_events")
    emissions = _first(source, "emissions", "emission_observations")
    flows = _first(source, "exchange_flows", "flow_buckets", "flows")
    if mappings is None:
        mappings = _first(metadata, "token_identity_mappings", "token_mappings")
    return (
        mappings,
        supply if supply is not None else (),
        events if events is not None else (),
        emissions if emissions is not None else (),
        flows if flows is not None else (),
        {"adapter": "context.metadata"},
    )


def _resolve_calibration(context: EvidenceContext, module: TokenSupplyPressureModule, mask: str, score: float) -> dict[str, Any]:
    repository = getattr(context, "calibrations", None)
    if repository is None or not hasattr(repository, "module_artifact"):
        return _provisional()
    try:
        artifact = repository.module_artifact(CalibrationQuery(
            module_id=module.module_id, module_version=module.module_version, feature_version=module.feature_version, feature_mask=mask,
            strategy_id=context.strategy_id, strategy_version=context.strategy_version, setup_side=context.setup_side,
            outcome_version=context.outcome_version, data_mode=context.data_mode, calibration_as_of=context.calibration_as_of,
            analysis_interval=context.analysis_interval, market_regime=context.market_regime,
            compatibility={"supply_policy": "circulating-asof-v1", "event_timing": "bounded-window-v1", "flow_policy": "exchange-boundary-v1"},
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
            value = float(method(score))
            return value if math.isfinite(value) else None
    value = getattr(artifact, "raw_log_likelihood_ratio", None)
    return float(value) if value is not None and math.isfinite(float(value)) else None


def _provisional() -> dict[str, Any]:
    return {"status": CalibrationStatus.PROVISIONAL, "reliability": 0.0, "raw_llr": 0.0, "sample_size": 0, "effective_sample_size": 0.0, "version": None, "missing": ("calibration_missing",)}


def _drivers(features: SupplyPressureFeatures) -> tuple[str, ...]:
    metrics = features.metrics
    choices = [
        (metrics.get("upcoming_unlock_ratio_7d"), "Upcoming seven-day unlock pressure is elevated"),
        (metrics.get("net_issuance_ratio_30d"), "Thirty-day net issuance is positive"),
        (metrics.get("exchange_netflow_ratio_1d"), "One-day exchange net flow is into exchange custody"),
    ]
    if features.failure_score >= 0:
        return tuple(text for value, text in choices if value is not None and float(value) > 0)[:3]
    return tuple(text for value, text in choices if value is not None and float(value) < 0)[:3]


def _contradictions(features: SupplyPressureFeatures) -> tuple[str, ...]:
    metrics = features.metrics
    result: list[str] = []
    if metrics.get("exchange_netflow_ratio_1d") is not None and float(metrics["exchange_netflow_ratio_1d"]) < 0:
        result.append("Recent exchange flow is net outflow, a supply-pressure contradiction")
    if metrics.get("net_issuance_ratio_30d") is not None and float(metrics["net_issuance_ratio_30d"]) < 0:
        result.append("Net issuance is negative after burns")
    return tuple(result[:2])


def _summary(features: SupplyPressureFeatures) -> str:
    state = str(features.metrics.get("pressure_state", "mixed_supply_evidence")).replace("_", " ")
    if features.failure_score >= 0.20:
        return f"{state.capitalize()} is provisionally failure-supportive, but odds remain neutral without compatible calibration."
    if features.failure_score <= -0.20:
        return f"{state.capitalize()} is provisionally supportive, but odds remain neutral without compatible calibration."
    return f"{state.capitalize()} is mixed or limited and contributes neutral odds without compatible calibration."


def _unavailable_summary(features: SupplyPressureFeatures) -> str:
    if "token_mapping_missing" in features.missing:
        return "No unambiguous point-in-time token mapping is available for this instrument."
    return "No usable point-in-time circulating-supply denominator is available."


def _empty(context: EvidenceContext, module: TokenSupplyPressureModule, status: FindingStatus, missing: tuple[str, ...], summary: str, *, metrics: Mapping[str, Any] | None = None, error_code: str | None = None) -> EvidenceFinding:
    return EvidenceFinding(
        schema_version=EVIDENCE_FINDING_SCHEMA_VERSION, module_id=module.module_id, module_name=module.module_name,
        correlation_group=module.correlation_group, status=status, evaluated_at=context.evaluation_at, subject=context.symbol,
        verdict=EvidenceVerdict.INSUFFICIENT_EVIDENCE, failure_score=0.0, calibration_status=CalibrationStatus.NOT_APPLICABLE,
        reliability=0.0, freshness=0.0, confidence=0.0, raw_log_likelihood_ratio=0.0, log_likelihood_ratio=0.0,
        odds_multiplier=1.0, sample_size=0, effective_sample_size=0.0, source={"network_io_during_evaluation": False},
        window={"evaluation_at": _iso(context.evaluation_at)}, metrics=_json_mapping(metrics or {}), data_quality={"score": 0.0},
        summary=summary, drivers=(), contradictions=(), missing=missing, module_version=module.module_version,
        feature_version=module.feature_version, feature_mask="error-v1" if status == FindingStatus.ERROR else "unavailable_v1",
        calibration_version=None, versions={"feature": module.feature_version}, snapshot_id=None, input_hash=None, error_code=error_code, trace_id=None,
    )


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


TokenSupplyPressureEvidenceModule = TokenSupplyPressureModule

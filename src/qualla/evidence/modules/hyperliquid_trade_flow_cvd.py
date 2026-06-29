from __future__ import annotations

import math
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
from ..features.trade_flow import TradeFlowFeatures, compute_trade_flow_features
from ..hashing import hash_input
from ..queries import CalibrationQuery


class HyperliquidTradeFlowCvdModule:
    module_id = "hyperliquid.trade_flow_cvd.v1"
    module_name = "Hyperliquid Trade Flow, CVD, and Absorption"
    module_version = "1.0.0"
    feature_version = "trade-flow-cvd-v1"
    correlation_group = "venue-flow"

    def evaluate(self, context: EvidenceContext) -> EvidenceFinding:
        try:
            records, details = _inputs(context.metadata)
            if records is None:
                return self._unavailable(context, ("hyperliquid_trades",), "No frozen Hyperliquid trade records were supplied.")
            features = compute_trade_flow_features(
                records,
                evaluation_at=context.evaluation_at,
                feature_freeze_at=context.feature_freeze_at,
                bounce_start_at=context.bounce_start_at,
            )
            freshness, stale_seconds = _freshness(context.evaluation_at, features.last_observed_at, 900.0)
            if features.feature_mask == "insufficient-v1":
                sparse = self._sparse_partial_finding(
                    context,
                    features=features,
                    details=details,
                    freshness=freshness,
                    stale_seconds=stale_seconds,
                )
                if sparse is not None:
                    return sparse
                return self._unavailable(
                    context,
                    tuple(features.missing or ("trade_flow_coverage_insufficient",)),
                    "Trade-flow coverage is insufficient for directional CVD or absorption evidence.",
                    metrics=features.metrics,
                )
            if stale_seconds > 7_200:
                return self._unavailable(
                    context,
                    tuple(dict.fromkeys((*features.missing, "stale_trade_flow"))),
                    "The latest frozen Hyperliquid trade flow is stale.",
                    metrics=features.metrics,
                )
            side = float(features.metrics.get("side_coverage_60m") or 0.0)
            connection = float(features.metrics.get("connection_coverage_60m") or 0.0)
            quality = float(np.clip(features.feature_coverage * side * connection, 0.0, 1.0))
            calibration = _resolve_calibration(context, self, features.feature_mask, features.failure_score)
            status = FindingStatus.PARTIAL if features.missing else FindingStatus.AVAILABLE
            effective_llr = calibration["raw_llr"] * quality * freshness * calibration["reliability"]
            drivers, contradictions = _explain(features)
            payload = {"module_id": self.module_id, "metrics": _json_mapping(features.metrics), "evaluation_at": context.evaluation_at.isoformat()}
            return EvidenceFinding(
                schema_version=EVIDENCE_FINDING_SCHEMA_VERSION,
                module_id=self.module_id,
                module_name=self.module_name,
                correlation_group=self.correlation_group,
                status=status,
                evaluated_at=context.evaluation_at,
                subject=context.symbol,
                verdict=EvidenceVerdict.NEUTRAL,
                failure_score=features.failure_score,
                calibration_status=calibration["status"],
                reliability=calibration["reliability"],
                freshness=freshness,
                confidence=min(0.50, quality * freshness * 0.50) if calibration["status"] == CalibrationStatus.PROVISIONAL else quality * freshness * calibration["reliability"],
                raw_log_likelihood_ratio=calibration["raw_llr"],
                log_likelihood_ratio=effective_llr,
                odds_multiplier=1.0,
                sample_size=calibration["sample_size"],
                effective_sample_size=calibration["effective_sample_size"],
                source={"provider": "hyperliquid", "dataset": "trades_or_1m_aggregates", "network_io_during_evaluation": False, **details},
                window={"bounce_start_at": _iso(context.bounce_start_at), "evaluation_at": _iso(context.evaluation_at), "last_observed_at": _iso(features.last_observed_at)},
                metrics=_json_mapping(features.metrics),
                data_quality={"score": quality, "feature_coverage": features.feature_coverage, "side_coverage": side, "connection_coverage": connection, "stale_seconds": stale_seconds},
                summary=_summary(features),
                drivers=drivers,
                contradictions=contradictions,
                missing=tuple(dict.fromkeys((*features.missing, *calibration["missing"]))),
                module_version=self.module_version,
                feature_version=self.feature_version,
                feature_mask=features.feature_mask,
                calibration_version=calibration["version"],
                versions={"source": "hyperliquid-trades-v1", "feature": self.feature_version, "absorption": "confirmation-safe-v1"},
                snapshot_id=None,
                input_hash=hash_input(payload),
                error_code=None,
                trace_id=None,
            )
        except Exception as exc:
            return self._error(context, exc)

    def _sparse_partial_finding(
        self,
        context: EvidenceContext,
        *,
        features: TradeFlowFeatures,
        details: Mapping[str, Any],
        freshness: float,
        stale_seconds: float,
    ) -> EvidenceFinding | None:
        if features.bucket_count <= 0 or features.last_observed_at is None:
            return None
        if stale_seconds > 7_200:
            return None
        side = float(features.metrics.get("side_coverage_60m") or 0.0)
        connection = float(features.metrics.get("connection_coverage_60m") or 0.0)
        bucket_quality = min(float(features.bucket_count) / 60.0, 1.0)
        quality = float(np.clip(features.feature_coverage * max(side, 0.0) * max(connection, 0.0) * bucket_quality, 0.0, 0.45))
        metrics = {
            **_json_mapping(features.metrics),
            "source_mode": "sparse_recent_trades",
            "stale_seconds": stale_seconds,
        }
        missing = tuple(
            dict.fromkeys(
                (
                    *features.missing,
                    "sparse_recent_trades",
                    "calibration_missing",
                )
            )
        )
        payload = {
            "module_id": self.module_id,
            "metrics": _json_mapping(metrics),
            "evaluation_at": context.evaluation_at.isoformat(),
        }
        return EvidenceFinding(
            schema_version=EVIDENCE_FINDING_SCHEMA_VERSION,
            module_id=self.module_id,
            module_name=self.module_name,
            correlation_group=self.correlation_group,
            status=FindingStatus.PARTIAL,
            evaluated_at=context.evaluation_at,
            subject=context.symbol,
            verdict=EvidenceVerdict.NEUTRAL,
            failure_score=0.0,
            calibration_status=CalibrationStatus.PROVISIONAL,
            reliability=0.0,
            freshness=freshness,
            confidence=min(quality * freshness, 0.25),
            raw_log_likelihood_ratio=0.0,
            log_likelihood_ratio=0.0,
            odds_multiplier=1.0,
            sample_size=0,
            effective_sample_size=0.0,
            source={
                "provider": "hyperliquid",
                "dataset": "sparse_recent_trades",
                "network_io_during_evaluation": False,
                **details,
            },
            window={
                "bounce_start_at": _iso(context.bounce_start_at),
                "evaluation_at": _iso(context.evaluation_at),
                "last_observed_at": _iso(features.last_observed_at),
            },
            metrics=_json_mapping(metrics),
            data_quality={
                "score": quality,
                "feature_coverage": features.feature_coverage,
                "side_coverage": side,
                "connection_coverage": connection,
                "bucket_quality": bucket_quality,
                "stale_seconds": stale_seconds,
            },
            summary=(
                "Sparse recent Hyperliquid trades are available. "
                "They are useful as a low-confidence flow pulse, but not enough for full CVD/absorption."
            ),
            drivers=(
                "Fresh recent-trade snapshots are being recorded",
            ),
            contradictions=(
                "Continuous trade tape coverage is still required for full CVD and absorption scoring",
            ),
            missing=missing,
            module_version=self.module_version,
            feature_version=self.feature_version,
            feature_mask="sparse-recent-trades-v1",
            calibration_version=None,
            versions={
                "source": "hyperliquid-recent-trades-v1",
                "feature": self.feature_version,
                "coverage": "sparse-snapshot-v1",
            },
            snapshot_id=None,
            input_hash=hash_input(payload),
            error_code=None,
            trace_id=None,
        )

    def _unavailable(self, context: EvidenceContext, missing: tuple[str, ...], summary: str, *, metrics: Mapping[str, Any] | None = None) -> EvidenceFinding:
        return EvidenceFinding(
            schema_version=EVIDENCE_FINDING_SCHEMA_VERSION, module_id=self.module_id, module_name=self.module_name,
            correlation_group=self.correlation_group, status=FindingStatus.UNAVAILABLE, evaluated_at=context.evaluation_at,
            subject=context.symbol, verdict=EvidenceVerdict.INSUFFICIENT_EVIDENCE, failure_score=0.0,
            calibration_status=CalibrationStatus.NOT_APPLICABLE, reliability=0.0, freshness=0.0, confidence=0.0,
            raw_log_likelihood_ratio=0.0, log_likelihood_ratio=0.0, odds_multiplier=1.0, sample_size=0,
            effective_sample_size=0.0, source={"provider": "hyperliquid", "network_io_during_evaluation": False},
            window={"evaluation_at": _iso(context.evaluation_at)}, metrics=_json_mapping(metrics or {}),
            data_quality={"score": 0.0}, summary=summary, drivers=(), contradictions=(), missing=tuple(dict.fromkeys(missing)),
            module_version=self.module_version, feature_version=self.feature_version, feature_mask="insufficient-v1",
            calibration_version=None, versions={"feature": self.feature_version}, snapshot_id=None, input_hash=None,
            error_code=None, trace_id=None,
        )

    def _error(self, context: EvidenceContext, exc: Exception) -> EvidenceFinding:
        return EvidenceFinding(
            schema_version=EVIDENCE_FINDING_SCHEMA_VERSION, module_id=self.module_id, module_name=self.module_name,
            correlation_group=self.correlation_group, status=FindingStatus.ERROR, evaluated_at=context.evaluation_at,
            subject=context.symbol, verdict=EvidenceVerdict.INSUFFICIENT_EVIDENCE, failure_score=0.0,
            calibration_status=CalibrationStatus.NOT_APPLICABLE, reliability=0.0, freshness=0.0, confidence=0.0,
            raw_log_likelihood_ratio=0.0, log_likelihood_ratio=0.0, odds_multiplier=1.0, sample_size=0,
            effective_sample_size=0.0, source={"provider": "hyperliquid", "network_io_during_evaluation": False},
            window={"evaluation_at": _iso(context.evaluation_at)}, metrics={}, data_quality={"score": 0.0},
            summary="Trade-flow evaluation failed safely and contributed neutral odds.", drivers=(), contradictions=(),
            missing=("trade_flow_evaluation_error",), module_version=self.module_version, feature_version=self.feature_version,
            feature_mask="error-v1", calibration_version=None, versions={"exception_type": type(exc).__name__},
            snapshot_id=None, input_hash=None, error_code=f"trade_flow:{type(exc).__name__}", trace_id=None,
        )


def _inputs(metadata: Mapping[str, Any]) -> tuple[Any | None, dict[str, Any]]:
    root = _first(metadata, "hyperliquid_trade_flow", "trade_flow", "trade_flow_cvd")
    if isinstance(root, Mapping):
        records = _first(root, "trade_buckets", "aggregates", "trades", "rows")
        return records, {"adapter": "context.metadata", "source_mode": "aggregate" if records is not None else "missing"}
    records = root if root is not None else _first(metadata, "hyperliquid_trade_aggregates_1m", "hyperliquid_trades", "trades")
    return records, {"adapter": "context.metadata", "source_mode": "aggregate_or_raw"}


def _resolve_calibration(context: EvidenceContext, module: HyperliquidTradeFlowCvdModule, feature_mask: str, score: float) -> dict[str, Any]:
    repository = getattr(context, "calibrations", None)
    if repository is None or not hasattr(repository, "module_artifact"):
        return _provisional()
    try:
        artifact = repository.module_artifact(CalibrationQuery(
            module_id=module.module_id, module_version=module.module_version, feature_version=module.feature_version,
            feature_mask=feature_mask, strategy_id=context.strategy_id, strategy_version=context.strategy_version,
            setup_side=context.setup_side, outcome_version=context.outcome_version, data_mode=context.data_mode,
            calibration_as_of=context.calibration_as_of, analysis_interval="1m", market_regime=context.market_regime,
            compatibility={"source_mode": "hyperliquid-trade-flow-v1", "absorption_version": "confirmation-safe-v1"},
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


def _explain(features: TradeFlowFeatures) -> tuple[tuple[str, ...], tuple[str, ...]]:
    metrics = features.metrics
    observations = [
        (metrics.get("absorption_balance_60m"), "Buy absorption exceeded sell absorption over the last hour"),
        (metrics.get("flow_price_gap_bounce"), "Bounce flow was stronger than achieved price progress"),
        (metrics.get("sell_minus_buy_control_15m"), "Recent sell aggression moved price more efficiently than buys"),
        (metrics.get("bounce_delta_share"), "The full bounce had net buy taker flow"),
    ]
    values = [(float(value), text) for value, text in observations if value is not None]
    if features.failure_score >= 0:
        return tuple(text for value, text in sorted(values, reverse=True) if value > 0)[:3], tuple(text for value, text in sorted(values) if value < 0)[:2]
    return tuple(text for value, text in sorted(values) if value < 0)[:3], tuple(text for value, text in sorted(values, reverse=True) if value > 0)[:2]


def _summary(features: TradeFlowFeatures) -> str:
    if features.failure_score >= 0.20:
        return "Observed trade flow shows provisional failure-supportive absorption, but contributes neutral odds without compatible calibration."
    if features.failure_score <= -0.20:
        return "Observed trade flow provisionally supports hold or pump conditions, but contributes neutral odds without compatible calibration."
    return "Observed trade flow is mixed and contributes neutral odds without compatible calibration."


def _freshness(evaluation_at: Any, observed_at: pd.Timestamp | None, half_life_seconds: float) -> tuple[float, float]:
    if observed_at is None:
        return 0.0, float("inf")
    stale = max(0.0, (pd.Timestamp(evaluation_at) - observed_at).total_seconds())
    return float(math.exp(-math.log(2) * stale / half_life_seconds)), stale


def _first(mapping: Mapping[str, Any], *keys: str) -> Any | None:
    return next((mapping[key] for key in keys if key in mapping and mapping[key] is not None), None)


def _json_mapping(value: Mapping[str, Any]) -> dict[str, Any]:
    return {str(key): _json_value(item) for key, item in value.items()}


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


HyperliquidTradeFlowCvdEvidenceModule = HyperliquidTradeFlowCvdModule

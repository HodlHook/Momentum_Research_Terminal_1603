from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from math import exp
from typing import Any, Mapping

import pandas as pd

from ..contracts import (
    EVIDENCE_FINDING_SCHEMA_VERSION,
    CalibrationStatus,
    EvidenceContext,
    EvidenceFinding,
    EvidenceVerdict,
    FindingStatus,
)
from ..features.orderbook import OrderBookFeatures, build_order_book_features
from ..hashing import hash_input


class HyperliquidOrderBookLiquidityModule:
    module_id = "hyperliquid.orderbook_liquidity.v1"
    module_name = "Hyperliquid Order-Book Liquidity and Imbalance"
    module_version = "1.0.0"
    feature_version = "ob-state-core-v1"
    correlation_group = "microstructure"

    def evaluate(self, context: EvidenceContext) -> EvidenceFinding:
        try:
            snapshot, order_notional = _orderbook_inputs(context.metadata)
            if snapshot is None:
                return self._unavailable(
                    context,
                    missing=("hyperliquid_l2_snapshot",),
                    summary="No point-in-time Hyperliquid L2 snapshot was supplied.",
                )
            features = build_order_book_features(
                snapshot,
                strategy_order_notional=order_notional,
            )
            if features.feature_mask == "unavailable_v1":
                return self._unavailable(
                    context,
                    missing=features.missing,
                    summary="The supplied Hyperliquid L2 snapshot is not a valid two-sided book.",
                    metrics=features.metrics,
                )

            stale_seconds = _stale_seconds(features.source_time, context.evaluation_at)
            if stale_seconds is not None and stale_seconds > 3_600:
                return self._unavailable(
                    context,
                    missing=("stale_l2_snapshot",),
                    summary="The latest Hyperliquid L2 snapshot is stale.",
                    metrics=features.metrics,
                    freshness=exp(-stale_seconds / 1_800.0),
                )
            freshness = 1.0 if stale_seconds is None else exp(-stale_seconds / 1_800.0)
            status = FindingStatus.PARTIAL
            missing = tuple(dict.fromkeys((*features.missing, "calibration:provisional")))
            drivers, contradictions = _book_explanations(features)
            summary = _book_summary(features)
            payload = {
                "module_id": self.module_id,
                "subject": context.symbol,
                "evaluation_at": context.evaluation_at.isoformat(),
                "feature_mask": features.feature_mask,
                "metrics": _json_mapping(features.metrics),
            }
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
                calibration_status=CalibrationStatus.PROVISIONAL,
                reliability=0.0,
                freshness=freshness,
                confidence=min(features.data_quality * freshness, 0.50),
                raw_log_likelihood_ratio=0.0,
                log_likelihood_ratio=0.0,
                odds_multiplier=1.0,
                sample_size=0,
                effective_sample_size=0.0,
                source={
                    "provider": "hyperliquid",
                    "dataset": "l2_book_snapshot",
                    "network_io_during_evaluation": False,
                },
                window={
                    "evaluation_at": context.evaluation_at.isoformat(),
                    "feature_freeze_at": context.feature_freeze_at.isoformat(),
                    "snapshot_time": (
                        features.source_time.isoformat()
                        if features.source_time is not None
                        else None
                    ),
                },
                metrics=_json_mapping(features.metrics),
                data_quality={
                    "score": features.data_quality,
                    "stale_seconds": stale_seconds,
                    "source_mode": "metadata_snapshot",
                },
                summary=summary,
                drivers=drivers,
                contradictions=contradictions,
                missing=missing,
                module_version=self.module_version,
                feature_version=self.feature_version,
                feature_mask=features.feature_mask,
                calibration_version=None,
                versions={
                    "module": self.module_version,
                    "feature": self.feature_version,
                    "depth_bands": "mid-bps-5-10-25-50-100-v1",
                    "slippage": "visible-vwap-censored-v1",
                },
                snapshot_id=None,
                input_hash=hash_input(payload),
                error_code=None,
                trace_id=None,
            )
        except Exception as exc:
            return self._error(context, exc)

    def _unavailable(
        self,
        context: EvidenceContext,
        *,
        missing: tuple[str, ...],
        summary: str,
        metrics: Mapping[str, Any] | None = None,
        freshness: float = 0.0,
    ) -> EvidenceFinding:
        return EvidenceFinding(
            schema_version=EVIDENCE_FINDING_SCHEMA_VERSION,
            module_id=self.module_id,
            module_name=self.module_name,
            correlation_group=self.correlation_group,
            status=FindingStatus.UNAVAILABLE,
            evaluated_at=context.evaluation_at,
            subject=context.symbol,
            verdict=EvidenceVerdict.INSUFFICIENT_EVIDENCE,
            failure_score=0.0,
            calibration_status=CalibrationStatus.PROVISIONAL,
            reliability=0.0,
            freshness=max(0.0, min(freshness, 1.0)),
            confidence=0.0,
            raw_log_likelihood_ratio=0.0,
            log_likelihood_ratio=0.0,
            odds_multiplier=1.0,
            sample_size=0,
            effective_sample_size=0.0,
            source={"provider": "hyperliquid", "network_io_during_evaluation": False},
            window={"evaluation_at": context.evaluation_at.isoformat()},
            metrics=_json_mapping(metrics or {}),
            data_quality={"score": 0.0},
            summary=summary,
            drivers=(),
            contradictions=(),
            missing=tuple(dict.fromkeys(missing)),
            module_version=self.module_version,
            feature_version=self.feature_version,
            feature_mask="unavailable_v1",
            calibration_version=None,
            versions={"module": self.module_version, "feature": self.feature_version},
            snapshot_id=None,
            input_hash=None,
            error_code=None,
            trace_id=None,
        )

    def _error(self, context: EvidenceContext, exc: Exception) -> EvidenceFinding:
        return EvidenceFinding(
            schema_version=EVIDENCE_FINDING_SCHEMA_VERSION,
            module_id=self.module_id,
            module_name=self.module_name,
            correlation_group=self.correlation_group,
            status=FindingStatus.ERROR,
            evaluated_at=context.evaluation_at,
            subject=context.symbol,
            verdict=EvidenceVerdict.INSUFFICIENT_EVIDENCE,
            failure_score=0.0,
            calibration_status=CalibrationStatus.PROVISIONAL,
            reliability=0.0,
            freshness=0.0,
            confidence=0.0,
            raw_log_likelihood_ratio=0.0,
            log_likelihood_ratio=0.0,
            odds_multiplier=1.0,
            sample_size=0,
            effective_sample_size=0.0,
            source={"provider": "hyperliquid", "network_io_during_evaluation": False},
            window={"evaluation_at": context.evaluation_at.isoformat()},
            metrics={},
            data_quality={"score": 0.0},
            summary="The order-book evaluator failed safely and contributed neutral odds.",
            drivers=(),
            contradictions=(),
            missing=("order_book_evaluation_error",),
            module_version=self.module_version,
            feature_version=self.feature_version,
            feature_mask="error_v1",
            calibration_version=None,
            versions={"module": self.module_version, "feature": self.feature_version},
            snapshot_id=None,
            input_hash=None,
            error_code=f"order_book:{type(exc).__name__}",
            trace_id=None,
        )


HyperliquidOrderBookModule = HyperliquidOrderBookLiquidityModule
HyperliquidOrderBookEvidenceModule = HyperliquidOrderBookLiquidityModule
HyperliquidOrderbookLiquidityModule = HyperliquidOrderBookLiquidityModule


def _orderbook_inputs(metadata: Mapping[str, Any]) -> tuple[Any | None, Any | None]:
    root = _first(
        metadata,
        "hyperliquid_orderbook",
        "hyperliquid_order_book",
        "orderbook",
        "order_book",
    )
    if isinstance(root, Mapping) and "levels" not in root:
        snapshot = _first(root, "snapshot", "l2_book", "l2_snapshot", "book")
        notional = _first(
            root,
            "strategy_order_notional",
            "planned_order_notional",
            "order_notional",
        )
        return snapshot, notional
    if root is not None:
        return root, _first(
            metadata,
            "strategy_order_notional",
            "planned_order_notional",
        )
    return (
        _first(
            metadata,
            "hyperliquid_l2_book",
            "l2_book",
            "l2_snapshot",
            "orderbook_snapshot",
            "order_book_snapshot",
        ),
        _first(
            metadata,
            "strategy_order_notional",
            "planned_order_notional",
        ),
    )


def _book_summary(features: OrderBookFeatures) -> str:
    state = features.metrics.get("book_state", "mixed_microstructure")
    if features.failure_score >= 0.20:
        return f"The current Hyperliquid book is provisionally failure-supportive ({state}), but state-only evidence is not calibrated."
    if features.failure_score <= -0.20:
        return f"The current Hyperliquid book provisionally supports the bounce ({state}), but state-only evidence is not calibrated."
    return f"The current Hyperliquid book is provisionally neutral ({state}) and contributes neutral odds."


def _book_explanations(
    features: OrderBookFeatures,
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    metrics = features.metrics
    drivers: list[str] = []
    contradictions: list[str] = []
    imbalance = _number(
        metrics.get("imbalance_10bps"),
        metrics.get("imbalance_5bps"),
        metrics.get("top_imbalance"),
    )
    if imbalance is not None:
        text = f"Visible near-book notional imbalance is {imbalance:+.1%}"
        (drivers if imbalance < 0 else contradictions).append(text)
    microprice = metrics.get("microprice_displacement_bps")
    if isinstance(microprice, (int, float)):
        text = f"Microprice displacement is {microprice:+.2f} bps"
        (contradictions if microprice > 0 else drivers).append(text)
    asymmetry = metrics.get("slippage_asymmetry")
    if isinstance(asymmetry, (int, float)):
        text = f"Visible sell-versus-buy slippage asymmetry is {asymmetry:+.2f}"
        (drivers if asymmetry > 0 else contradictions).append(text)
    return tuple(drivers[:3]), tuple(contradictions[:3])


def _stale_seconds(source_time: datetime | None, evaluation_at: datetime) -> float | None:
    if source_time is None:
        return None
    return max((evaluation_at - source_time).total_seconds(), 0.0)


def _first(mapping: Mapping[str, Any], *keys: str) -> Any | None:
    for key in keys:
        if key in mapping and mapping[key] is not None:
            return mapping[key]
    return None


def _number(*values: Any) -> float | None:
    for value in values:
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return float(value)
    return None


def _json_mapping(mapping: Mapping[str, Any]) -> dict[str, Any]:
    return {str(key): _json_value(value) for key, value in mapping.items()}


def _json_value(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, (str, bool, int, float)):
        return value
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, datetime):
        normalized = value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)
        return normalized.astimezone(timezone.utc).isoformat()
    if isinstance(value, pd.Timestamp):
        return value.tz_convert("UTC").isoformat() if value.tzinfo else value.tz_localize("UTC").isoformat()
    if hasattr(value, "item"):
        return _json_value(value.item())
    return str(value)


__all__ = [
    "HyperliquidOrderBookEvidenceModule",
    "HyperliquidOrderBookLiquidityModule",
    "HyperliquidOrderBookModule",
    "HyperliquidOrderbookLiquidityModule",
]

from __future__ import annotations

from datetime import datetime, timezone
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
from ..features.positioning import (
    PositioningFeatures,
    compute_positioning_features,
    normalize_positioning_contexts,
)
from ..hashing import hash_input


class HyperliquidPositioningModule:
    module_id = "hyperliquid.positioning.v1"
    module_name = "Hyperliquid OI / Funding / Premium Positioning"
    module_version = "1.0.0"
    feature_version = "1.0.0"
    correlation_group = "derivatives-positioning"

    def evaluate(self, context: EvidenceContext) -> EvidenceFinding:
        try:
            if context.decline_start_at is None or context.bounce_start_at is None:
                return self._unavailable(
                    context,
                    missing=("decline_start_at", "bounce_start_at"),
                    summary="Positioning is unavailable because the setup path boundaries are incomplete.",
                )
            contexts, funding = _positioning_inputs(context.metadata)
            if contexts is None:
                return self._unavailable(
                    context,
                    missing=("hyperliquid_asset_contexts",),
                    summary="No point-in-time Hyperliquid asset-context snapshot was supplied.",
                )

            features = compute_positioning_features(
                contexts,
                decline_start_at=context.decline_start_at,
                bounce_start_at=context.bounce_start_at,
                evaluation_at=context.evaluation_at,
                funding=funding,
                feature_freeze_at=context.feature_freeze_at,
                coin=context.symbol,
            )
            normalized = normalize_positioning_contexts(
                contexts,
                coin=context.symbol,
                evaluation_at=context.evaluation_at,
                feature_freeze_at=context.feature_freeze_at,
            )
            stale_seconds = _stale_seconds(normalized, context.evaluation_at)
            if features.feature_mask == "unavailable_v1":
                state_only = self._state_only_finding(
                    context,
                    features=features,
                    normalized=normalized,
                    stale_seconds=stale_seconds,
                )
                if state_only is not None:
                    return state_only
                return self._unavailable(
                    context,
                    missing=features.missing,
                    summary="Positioning inputs do not cover the required setup boundaries.",
                    metrics=features.metrics,
                )

            if stale_seconds is not None and stale_seconds > 3_600:
                return self._unavailable(
                    context,
                    missing=("stale_asset_contexts",),
                    summary="The latest Hyperliquid positioning snapshot is stale.",
                    metrics=features.metrics,
                    freshness=exp(-stale_seconds / 1_800.0),
                )

            freshness = 1.0 if stale_seconds is None else exp(-stale_seconds / 1_800.0)
            status = FindingStatus.PARTIAL if features.missing else FindingStatus.AVAILABLE
            missing = tuple(dict.fromkeys((*features.missing, "calibration:provisional")))
            drivers, contradictions = _positioning_explanations(features)
            summary = _positioning_summary(features)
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
                    "dataset": "asset_contexts_and_funding",
                    "network_io_during_evaluation": False,
                },
                window={
                    "decline_start_at": context.decline_start_at.isoformat(),
                    "bounce_start_at": context.bounce_start_at.isoformat(),
                    "evaluation_at": context.evaluation_at.isoformat(),
                    "feature_freeze_at": context.feature_freeze_at.isoformat(),
                },
                metrics=_json_mapping(features.metrics),
                data_quality={
                    "score": features.data_quality,
                    "feature_coverage": features.feature_coverage,
                    "stale_seconds": stale_seconds,
                    "calibration_mode": features.feature_mask,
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
                    "source": "hyperliquid-info-v1",
                },
                snapshot_id=None,
                input_hash=hash_input(payload),
                error_code=None,
                trace_id=None,
            )
        except Exception as exc:
            return self._error(context, exc)

    def _state_only_finding(
        self,
        context: EvidenceContext,
        *,
        features: PositioningFeatures,
        normalized: pd.DataFrame,
        stale_seconds: float | None,
    ) -> EvidenceFinding | None:
        if normalized.empty:
            return None
        latest = normalized.iloc[-1]
        mark_price = _number(latest.get("mark_price"))
        oracle_price = _number(latest.get("oracle_price"))
        open_interest = _number(latest.get("open_interest"))
        day_notional = _number(latest.get("day_notional_volume"))
        funding_rate = _number(latest.get("funding_rate"))
        premium = _number(latest.get("premium"))
        carry_parts: list[float] = []
        if funding_rate is not None:
            carry_parts.append(max(-3.0, min(3.0, funding_rate / 0.0001)))
        if premium is not None:
            carry_parts.append(max(-3.0, min(3.0, premium / 0.001)))
        carry_pressure = sum(carry_parts) / len(carry_parts) if carry_parts else None
        oi_mark_notional = (
            open_interest * mark_price
            if open_interest is not None and mark_price is not None
            else None
        )
        oi_to_day_volume = (
            oi_mark_notional / day_notional
            if oi_mark_notional is not None and day_notional is not None and day_notional > 0
            else None
        )
        failure_score = 0.0
        if carry_pressure is not None:
            failure_score += 0.18 * max(-1.0, min(1.0, carry_pressure / 2.0))
        if oi_to_day_volume is not None and oi_to_day_volume >= 1.5 and carry_pressure is not None:
            failure_score += 0.07 if carry_pressure > 0 else -0.04
        failure_score = max(-0.35, min(0.35, failure_score))
        freshness = 1.0 if stale_seconds is None else exp(-stale_seconds / 1_800.0)
        input_quality = 0.22
        if mark_price is not None and open_interest is not None:
            input_quality += 0.12
        if funding_rate is not None or premium is not None:
            input_quality += 0.10
        if day_notional is not None:
            input_quality += 0.06
        quality = max(0.0, min(input_quality, 0.50)) * freshness
        metrics = {
            **_json_mapping(features.metrics),
            "source_mode": "current_asset_context_only",
            "mark_price": mark_price,
            "oracle_price": oracle_price,
            "open_interest": open_interest,
            "day_notional_volume": day_notional,
            "funding_rate": funding_rate,
            "premium": premium,
            "carry_pressure": carry_pressure,
            "oi_mark_notional": oi_mark_notional,
            "oi_to_day_volume": oi_to_day_volume,
            "stale_seconds": stale_seconds,
        }
        missing = tuple(
            dict.fromkeys(
                (
                    *features.missing,
                    "positioning_path_history_missing",
                    "calibration:provisional",
                )
            )
        )
        drivers, contradictions = _state_only_explanations(
            carry_pressure=carry_pressure,
            oi_to_day_volume=oi_to_day_volume,
            failure_score=failure_score,
        )
        payload = {
            "module_id": self.module_id,
            "subject": context.symbol,
            "evaluation_at": context.evaluation_at.isoformat(),
            "feature_mask": "current_state_only_v1",
            "metrics": _json_mapping(metrics),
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
            failure_score=failure_score,
            calibration_status=CalibrationStatus.PROVISIONAL,
            reliability=0.0,
            freshness=freshness,
            confidence=min(quality, 0.35),
            raw_log_likelihood_ratio=0.0,
            log_likelihood_ratio=0.0,
            odds_multiplier=1.0,
            sample_size=0,
            effective_sample_size=0.0,
            source={
                "provider": "hyperliquid",
                "dataset": "asset_contexts_current_state",
                "network_io_during_evaluation": False,
            },
            window={
                "decline_start_at": context.decline_start_at.isoformat()
                if context.decline_start_at
                else None,
                "bounce_start_at": context.bounce_start_at.isoformat()
                if context.bounce_start_at
                else None,
                "evaluation_at": context.evaluation_at.isoformat(),
                "latest_context_at": latest.get("observed_at").isoformat()
                if hasattr(latest.get("observed_at"), "isoformat")
                else None,
            },
            metrics=_json_mapping(metrics),
            data_quality={
                "score": quality,
                "feature_coverage": 0.35,
                "source_mode": "current_state_only",
                "stale_seconds": stale_seconds,
            },
            summary=(
                "Only the latest Hyperliquid positioning snapshot is available, "
                "so this is a partial current-state read; decline/bounce OI path "
                "history is still needed for the full setup-path finding."
            ),
            drivers=drivers,
            contradictions=contradictions,
            missing=missing,
            module_version=self.module_version,
            feature_version=self.feature_version,
            feature_mask="current_state_only_v1",
            calibration_version=None,
            versions={
                "module": self.module_version,
                "feature": self.feature_version,
                "source": "hyperliquid-info-v1",
            },
            snapshot_id=None,
            input_hash=hash_input(payload),
            error_code=None,
            trace_id=None,
        )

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
            source={
                "provider": "hyperliquid",
                "network_io_during_evaluation": False,
            },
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
            summary="The positioning evaluator failed safely and contributed neutral odds.",
            drivers=(),
            contradictions=(),
            missing=("positioning_evaluation_error",),
            module_version=self.module_version,
            feature_version=self.feature_version,
            feature_mask="error_v1",
            calibration_version=None,
            versions={"module": self.module_version, "feature": self.feature_version},
            snapshot_id=None,
            input_hash=None,
            error_code=f"positioning:{type(exc).__name__}",
            trace_id=None,
        )


HyperliquidPositioningEvidenceModule = HyperliquidPositioningModule


def _positioning_inputs(metadata: Mapping[str, Any]) -> tuple[Any | None, Any | None]:
    root = _first(
        metadata,
        "hyperliquid_positioning",
        "positioning",
        "positioning_snapshot",
    )
    if isinstance(root, Mapping):
        if any(
            key in root
            for key in ("openInterest", "open_interest", "markPx", "mark_price")
        ):
            return root, None
        contexts = _first(
            root,
            "asset_contexts",
            "contexts",
            "context_snapshots",
            "meta_and_asset_contexts",
        )
        funding = _first(root, "funding", "funding_history")
        return contexts, funding
    if root is not None:
        return root, None
    contexts = _first(
        metadata,
        "hyperliquid_asset_contexts",
        "asset_contexts",
        "positioning_asset_contexts",
        "positioning_contexts",
        "meta_and_asset_contexts",
    )
    funding = _first(
        metadata,
        "hyperliquid_funding",
        "funding_history",
        "positioning_funding",
    )
    return contexts, funding


def _positioning_summary(features: PositioningFeatures) -> str:
    path = features.metrics.get("state_path", "unclassified")
    if features.failure_score >= 0.20:
        return f"Hyperliquid positioning is provisionally failure-supportive ({path}), but is not calibrated."
    if features.failure_score <= -0.20:
        return f"Hyperliquid positioning provisionally supports a hold or squeeze ({path}), but is not calibrated."
    return f"Hyperliquid positioning is provisionally neutral ({path}) and contributes neutral odds."


def _positioning_explanations(
    features: PositioningFeatures,
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    metrics = features.metrics
    drivers: list[str] = []
    contradictions: list[str] = []
    decline_oi = metrics.get("decline_oi_pct_change")
    bounce_oi = metrics.get("bounce_oi_pct_change")
    if isinstance(decline_oi, (int, float)) and isinstance(bounce_oi, (int, float)):
        text = f"OI changed {decline_oi:+.1%} during the decline and {bounce_oi:+.1%} during the bounce"
        (drivers if features.failure_score >= 0 else contradictions).append(text)
    carry = metrics.get("carry_pressure")
    if isinstance(carry, (int, float)):
        if carry >= 1.0:
            drivers.append("Funding and premium indicate provisional long-side crowding")
        elif carry <= -1.0:
            contradictions.append("Funding and premium indicate material short-side crowding")
    if metrics.get("cap_censored_decline") or metrics.get("cap_censored_bounce"):
        contradictions.append("Open-interest-cap exposure censors ordinary OI-path inference")
    return tuple(drivers[:3]), tuple(contradictions[:3])


def _state_only_explanations(
    *,
    carry_pressure: float | None,
    oi_to_day_volume: float | None,
    failure_score: float,
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    drivers: list[str] = []
    contradictions: list[str] = []
    if carry_pressure is not None:
        text = f"Current funding/premium carry pressure is {carry_pressure:+.2f}"
        if carry_pressure > 0.75:
            drivers.append(text)
        elif carry_pressure < -0.75:
            contradictions.append(text)
    if oi_to_day_volume is not None:
        text = f"Open-interest notional is {oi_to_day_volume:.1f}× recent daily notional volume"
        if oi_to_day_volume >= 1.5:
            (drivers if failure_score >= 0 else contradictions).append(text)
    if not drivers:
        drivers.append("A fresh Hyperliquid asset-context snapshot is available")
    contradictions.append("Full decline-to-bounce OI path coverage is not available yet")
    return tuple(drivers[:3]), tuple(contradictions[:3])


def _stale_seconds(frame: pd.DataFrame, evaluation_at: datetime) -> float | None:
    if frame.empty:
        return None
    return max(
        (pd.Timestamp(evaluation_at) - frame["observed_at"].iloc[-1]).total_seconds(),
        0.0,
    )


def _first(mapping: Mapping[str, Any], *keys: str) -> Any | None:
    for key in keys:
        if key in mapping and mapping[key] is not None:
            return mapping[key]
    return None


def _number(value: Any) -> float | None:
    if value is None:
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if pd.notna(result) else None


def _json_mapping(mapping: Mapping[str, Any]) -> dict[str, Any]:
    return {str(key): _json_value(value) for key, value in mapping.items()}


def _json_value(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, (str, bool, int, float)):
        return value
    if isinstance(value, datetime):
        normalized = value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)
        return normalized.astimezone(timezone.utc).isoformat()
    if isinstance(value, pd.Timestamp):
        return value.tz_convert("UTC").isoformat() if value.tzinfo else value.tz_localize("UTC").isoformat()
    if hasattr(value, "item"):
        return _json_value(value.item())
    return str(value)


__all__ = [
    "HyperliquidPositioningEvidenceModule",
    "HyperliquidPositioningModule",
]

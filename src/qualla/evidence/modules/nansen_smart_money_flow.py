from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any, Mapping

from ..contracts import (
    CalibrationStatus,
    EVIDENCE_FINDING_SCHEMA_VERSION,
    EvidenceContext,
    EvidenceFinding,
    EvidenceVerdict,
    FindingStatus,
)
from ..hashing import hash_input
from ..queries import CalibrationQuery


class NansenSmartMoneyFlowModule:
    module_id = "nansen.smart_money_perp_flow.v1"
    module_name = "Smart Money Perp Flow"
    module_version = "1.0.0"
    feature_version = "smart-money-perp-flow-v1"
    correlation_group = "smart-money"

    def evaluate(self, context: EvidenceContext) -> EvidenceFinding:
        snapshot = context.metadata.get("nansen_smart_money")
        if not isinstance(snapshot, Mapping):
            return self._unavailable(context, "No frozen Smart Money snapshot was supplied.")

        fetched_at = _timestamp(snapshot.get("fetched_at"))
        if fetched_at is None:
            return self._unavailable(context, "The Smart Money snapshot has no valid collection time.")
        age_seconds = max(0.0, (context.evaluation_at - fetched_at).total_seconds())
        if age_seconds > 36 * 3600:
            return self._unavailable(
                context,
                "The Smart Money snapshot is too stale to use.",
                missing=("smart_money_snapshot_stale",),
            )

        buy_value = _number(snapshot.get("buy_value_usd")) or 0.0
        sell_value = _number(snapshot.get("sell_value_usd")) or 0.0
        gross_value = _number(snapshot.get("gross_value_usd")) or buy_value + sell_value
        net_value = _number(snapshot.get("net_value_usd"))
        if net_value is None:
            net_value = buy_value - sell_value
        trade_count = max(0, int(_number(snapshot.get("trade_count")) or 0))
        trader_count = max(0, int(_number(snapshot.get("trader_count")) or 0))
        imbalance = net_value / gross_value if gross_value > 0 else 0.0
        imbalance = max(-1.0, min(1.0, imbalance))

        # The engine's positive direction is distribution / bounce failure.
        # Net buying therefore scores negative; net selling scores positive.
        failure_score = -imbalance
        freshness = max(0.0, min(1.0, 1.0 - age_seconds / (36 * 3600)))
        activity_quality = min(math.log10(1.0 + gross_value) / 6.0, 1.0)
        trader_quality = min(trader_count / 5.0, 1.0)
        trade_quality = min(trade_count / 12.0, 1.0)
        quality = max(
            0.15 if trade_count == 0 else 0.0,
            min(1.0, 0.45 * activity_quality + 0.30 * trader_quality + 0.25 * trade_quality),
        )
        status = (
            FindingStatus.PARTIAL
            if trade_count == 0 or str(snapshot.get("status") or "") == "stale"
            else FindingStatus.AVAILABLE
        )
        feature_mask = "perp-flow-v1" if trade_count else "no-activity-v1"
        calibration = _resolve_calibration(
            context,
            self,
            feature_mask=feature_mask,
            score=failure_score,
        )
        drivers, contradictions = _explain(
            buy_value=buy_value,
            sell_value=sell_value,
            net_value=net_value,
            trade_count=trade_count,
            trader_count=trader_count,
        )
        missing = list(calibration["missing"])
        if trade_count == 0:
            missing.append("no_labeled_smart_money_trades")
        if str(snapshot.get("status") or "") == "stale":
            missing.append("latest_refresh_failed")
        metrics = {
            "buy_value_usd": buy_value,
            "sell_value_usd": sell_value,
            "gross_value_usd": gross_value,
            "net_value_usd": net_value,
            "flow_imbalance": imbalance,
            "trade_count": trade_count,
            "trader_count": trader_count,
            "window_hours": int(_number(snapshot.get("window_hours")) or 24),
            "snapshot_age_seconds": age_seconds,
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
            failure_score=failure_score,
            calibration_status=calibration["status"],
            reliability=calibration["reliability"],
            freshness=freshness,
            confidence=(
                min(0.50, quality * freshness * 0.50)
                if calibration["status"] == CalibrationStatus.PROVISIONAL
                else quality * freshness * calibration["reliability"]
            ),
            raw_log_likelihood_ratio=calibration["raw_llr"],
            log_likelihood_ratio=0.0,
            odds_multiplier=1.0,
            sample_size=calibration["sample_size"],
            effective_sample_size=calibration["effective_sample_size"],
            source={
                "provider": "nansen",
                "dataset": "smart_money_perp_trades",
                "venue": "hyperliquid",
                "network_io_during_evaluation": False,
            },
            window={
                "fetched_at": fetched_at.isoformat(),
                "evaluation_at": context.evaluation_at.isoformat(),
                "window_hours": metrics["window_hours"],
            },
            metrics=metrics,
            data_quality={
                "score": quality,
                "freshness": freshness,
                "trade_count": trade_count,
                "trader_count": trader_count,
                "snapshot_age_seconds": age_seconds,
            },
            summary=_summary(net_value, trade_count),
            drivers=drivers,
            contradictions=contradictions,
            missing=tuple(missing),
            module_version=self.module_version,
            feature_version=self.feature_version,
            feature_mask=feature_mask,
            calibration_version=calibration["version"],
            versions={
                "source": "nansen-smart-money-perp-trades-v1",
                "feature": self.feature_version,
            },
            snapshot_id=None,
            input_hash=hash_input(
                {
                    "module_id": self.module_id,
                    "subject": context.symbol,
                    "fetched_at": fetched_at,
                    "metrics": metrics,
                }
            ),
            error_code=None,
            trace_id=None,
        )

    def _unavailable(
        self,
        context: EvidenceContext,
        summary: str,
        *,
        missing: tuple[str, ...] = ("nansen_smart_money",),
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
                "provider": "nansen",
                "dataset": "smart_money_perp_trades",
                "network_io_during_evaluation": False,
            },
            window={},
            metrics={},
            data_quality={"score": 0.0},
            summary=summary,
            drivers=(),
            contradictions=(),
            missing=missing,
            module_version=self.module_version,
            feature_version=self.feature_version,
            feature_mask="none",
            calibration_version=None,
            versions={"source": "nansen-smart-money-perp-trades-v1"},
            snapshot_id=None,
            input_hash=None,
            error_code=None,
            trace_id=None,
        )


def _summary(net_value: float, trade_count: int) -> str:
    if trade_count == 0:
        return "No labeled Smart Money perp trades were observed in the current 24-hour window."
    direction = "net buying" if net_value > 0 else "net selling" if net_value < 0 else "balanced flow"
    return f"Smart Money showed {direction} across {trade_count} exact Hyperliquid perp trade(s)."


def _resolve_calibration(
    context: EvidenceContext,
    module: NansenSmartMoneyFlowModule,
    *,
    feature_mask: str,
    score: float,
) -> dict[str, Any]:
    repository = getattr(context, "calibrations", None)
    try:
        method = getattr(repository, "module_artifact")
        if not callable(method):
            return _provisional()
        artifact = method(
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
                analysis_interval=context.analysis_interval or context.setup_interval,
                market_regime=context.market_regime,
                compatibility={
                    "source_mode": "nansen-smart-money-perp-trades-v1",
                    "window_hours": 24,
                },
            )
        )
    except Exception:
        return _provisional()
    if artifact is None:
        return _provisional()
    raw_status = getattr(
        artifact,
        "calibration_status",
        getattr(artifact, "status", ""),
    )
    status = getattr(raw_status, "value", raw_status)
    llr = _artifact_llr(artifact, score)
    if status != CalibrationStatus.WALK_FORWARD_CALIBRATED.value or llr is None:
        return _provisional()
    reliability = max(0.0, min(1.0, float(getattr(artifact, "reliability", 0.0))))
    return {
        "status": CalibrationStatus.WALK_FORWARD_CALIBRATED,
        "reliability": reliability,
        "raw_llr": llr,
        "sample_size": int(getattr(artifact, "sample_size", 0)),
        "effective_sample_size": float(getattr(artifact, "effective_sample_size", 0.0)),
        "version": str(
            getattr(artifact, "calibration_version", getattr(artifact, "version", ""))
        )
        or None,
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
    normalized = float(value)
    return normalized if math.isfinite(normalized) else None


def _provisional() -> dict[str, Any]:
    return {
        "status": CalibrationStatus.PROVISIONAL,
        "reliability": 0.0,
        "raw_llr": 0.0,
        "sample_size": 0,
        "effective_sample_size": 0.0,
        "version": None,
        "missing": ("walk_forward_calibration",),
    }


def _explain(
    *,
    buy_value: float,
    sell_value: float,
    net_value: float,
    trade_count: int,
    trader_count: int,
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    if trade_count == 0:
        return (), ("No labeled Smart Money perp activity was observed.",)
    wallets = f"{trader_count} labeled wallet(s)" if trader_count else "labeled wallets"
    if net_value > 0:
        return (
            (
                f"{wallets} bought ${buy_value:,.0f} versus ${sell_value:,.0f} sold.",
                f"Net Smart Money buying was ${net_value:,.0f}.",
            ),
            (f"Opposing Smart Money sales totaled ${sell_value:,.0f}.",) if sell_value else (),
        )
    if net_value < 0:
        return (
            (
                f"{wallets} sold ${sell_value:,.0f} versus ${buy_value:,.0f} bought.",
                f"Net Smart Money selling was ${abs(net_value):,.0f}.",
            ),
            (f"Opposing Smart Money buys totaled ${buy_value:,.0f}.",) if buy_value else (),
        )
    return (
        ("Smart Money buy and sell notional were balanced.",),
        ("Two-way flow provides no clear directional confirmation.",),
    )


def _timestamp(value: Any) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)


def _number(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


__all__ = ["NansenSmartMoneyFlowModule"]

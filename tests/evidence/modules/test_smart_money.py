from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from qualla.evidence.contracts import (
    EVIDENCE_CONTEXT_SCHEMA_VERSION,
    CalibrationStatus,
    DataMode,
    EvidenceContext,
    FindingStatus,
    OutcomeDefinition,
)
from qualla.evidence.modules.nansen_smart_money_flow import NansenSmartMoneyFlowModule


UTC = timezone.utc
EVALUATION = datetime(2026, 7, 1, 12, 0, tzinfo=UTC)


class NoNetworkRepository:
    def __getattr__(self, name):
        raise AssertionError(f"repository access is forbidden: {name}")


def _context(snapshot):
    repository = NoNetworkRepository()
    return EvidenceContext(
        schema_version=EVIDENCE_CONTEXT_SCHEMA_VERSION,
        setup_id="smart-money-test",
        strategy_id="live_scan",
        strategy_version="test",
        setup_side="short",
        setup_score=75.0,
        symbol="SOL",
        underlying_id="sol",
        venue="hyperliquid",
        dex="hyperliquid",
        setup_interval="1d",
        analysis_interval="1d",
        market_regime="bear",
        evaluation_at=EVALUATION,
        feature_freeze_at=EVALUATION,
        calibration_as_of=EVALUATION,
        data_mode=DataMode.LIVE_AS_KNOWN,
        decline_start_at=None,
        bounce_start_at=None,
        bounce_anchor_price=Decimal("100"),
        bounce_anchor_kind="test",
        break_level=None,
        break_level_known_at=None,
        structure_anchors=(),
        outcome_version="test-outcome",
        outcome_definition=OutcomeDefinition(outcome_version="test-outcome"),
        capabilities=frozenset({"nansen_smart_money_perp_trades"}),
        market_data=repository,
        instruments=repository,
        taxonomy=None,
        calibrations=repository,
        collector_health=None,
        metadata={"nansen_smart_money": snapshot},
    )


def test_smart_money_net_selling_supports_bounce_failure_but_stays_provisional() -> None:
    finding = NansenSmartMoneyFlowModule().evaluate(
        _context(
            {
                "status": "available",
                "fetched_at": "2026-07-01T11:55:00Z",
                "window_hours": 24,
                "buy_value_usd": 10_000,
                "sell_value_usd": 90_000,
                "gross_value_usd": 100_000,
                "net_value_usd": -80_000,
                "trade_count": 8,
                "trader_count": 4,
            }
        )
    )

    assert finding.status == FindingStatus.AVAILABLE
    assert finding.failure_score > 0.75
    assert finding.calibration_status == CalibrationStatus.PROVISIONAL
    assert finding.log_likelihood_ratio == 0.0
    assert "net selling" in finding.summary


def test_smart_money_net_buying_is_a_hold_or_pump_contradiction() -> None:
    finding = NansenSmartMoneyFlowModule().evaluate(
        _context(
            {
                "status": "available",
                "fetched_at": "2026-07-01T11:55:00Z",
                "window_hours": 24,
                "buy_value_usd": 75_000,
                "sell_value_usd": 25_000,
                "gross_value_usd": 100_000,
                "net_value_usd": 50_000,
                "trade_count": 5,
                "trader_count": 3,
            }
        )
    )

    assert finding.failure_score == -0.5
    assert finding.drivers

from datetime import datetime, timezone
from decimal import Decimal

import pandas as pd
import pytest

from qualla.evidence.contracts import (
    EVIDENCE_CONTEXT_SCHEMA_VERSION,
    DataMode,
    EvidenceContext,
    FindingStatus,
    OutcomeDefinition,
)
from qualla.evidence.features.orderbook import (
    build_order_book_features,
    compute_depth_bands,
    normalize_l2_snapshot,
    simulate_visible_execution,
)
from qualla.evidence.features.positioning import compute_positioning_features
from qualla.evidence.modules.hyperliquid_orderbook_liquidity import (
    HyperliquidOrderbookLiquidityModule,
)
from qualla.evidence.modules.hyperliquid_positioning import HyperliquidPositioningModule
from qualla.evidence.registry import default_registry


UTC = timezone.utc
EVALUATION = datetime(2026, 6, 24, 12, 0, tzinfo=UTC)


class NoNetworkRepository:
    def __getattr__(self, name):
        def fail(*args, **kwargs):
            raise AssertionError(f"repository method {name} must not be called")

        return fail


def _context(metadata, *, capabilities=()):
    repository = NoNetworkRepository()
    return EvidenceContext(
        schema_version=EVIDENCE_CONTEXT_SCHEMA_VERSION,
        setup_id="setup-1",
        strategy_id="late-bear",
        strategy_version="1",
        setup_side="short",
        setup_score=70.0,
        symbol="SOL",
        underlying_id=None,
        venue="hyperliquid",
        dex="",
        setup_interval="1h",
        analysis_interval="1h",
        market_regime="test",
        evaluation_at=EVALUATION,
        feature_freeze_at=EVALUATION,
        calibration_as_of=EVALUATION,
        data_mode=DataMode.EVENT_TIME_COMPLETE,
        decline_start_at=datetime(2026, 6, 24, 10, 0, tzinfo=UTC),
        bounce_start_at=datetime(2026, 6, 24, 11, 0, tzinfo=UTC),
        bounce_anchor_price=Decimal("80"),
        bounce_anchor_kind="setup_low",
        break_level=None,
        break_level_known_at=None,
        structure_anchors=(),
        outcome_version="outcome-v1",
        outcome_definition=OutcomeDefinition(outcome_version="outcome-v1"),
        capabilities=frozenset(capabilities),
        market_data=repository,
        instruments=repository,
        taxonomy=None,
        calibrations=repository,
        collector_health=None,
        metadata=metadata,
    )


def _positioning_rows():
    return (
        {
            "coin": "SOL",
            "observed_at": "2026-06-24T10:00:00Z",
            "markPx": "100",
            "oraclePx": "100",
            "openInterest": "100",
            "funding": "-0.0001",
            "premium": "-0.001",
            "is_at_oi_cap": False,
        },
        {
            "coin": "SOL",
            "observed_at": "2026-06-24T11:00:00Z",
            "markPx": "80",
            "oraclePx": "80",
            "openInterest": "120",
            "funding": "0",
            "premium": "0",
            "is_at_oi_cap": False,
        },
        {
            "coin": "SOL",
            "observed_at": "2026-06-24T12:00:00Z",
            "markPx": "90",
            "oraclePx": "90",
            "openInterest": "105",
            "funding": "0",
            "premium": "0",
            "is_at_oi_cap": False,
        },
    )


def _funding_rows():
    return tuple(
        {
            "coin": "SOL",
            "time": f"2026-06-24T{hour:02d}:00:00Z",
            "fundingRate": "0",
            "premium": "0",
        }
        for hour in range(0, 13)
    )


def _book_payload():
    return {
        "coin": "SOL",
        "time": int(EVALUATION.timestamp() * 1000),
        "levels": [
            [
                {"px": "99", "sz": "1", "n": 1},
                {"px": "98", "sz": "1", "n": 1},
            ],
            [
                {"px": "101", "sz": "5", "n": 3},
                {"px": "102", "sz": "5", "n": 2},
            ],
        ],
    }


def test_positioning_classifies_short_build_to_covering():
    features = compute_positioning_features(
        _positioning_rows(),
        decline_start_at=datetime(2026, 6, 24, 10, 0, tzinfo=UTC),
        bounce_start_at=datetime(2026, 6, 24, 11, 0, tzinfo=UTC),
        evaluation_at=EVALUATION,
        funding=_funding_rows(),
        coin="SOL",
    )

    assert features.metrics["decline_state"] == "short_build"
    assert features.metrics["bounce_state"] == "short_covering"
    assert features.metrics["covering_fraction"] == pytest.approx(
        abs(features.metrics["bounce_oi_change"]) / features.metrics["decline_oi_change"]
    )
    assert features.failure_score > 0


def test_positioning_cap_censors_path():
    rows = list(_positioning_rows())
    rows[1] = {**rows[1], "is_at_oi_cap": True}
    features = compute_positioning_features(
        rows,
        decline_start_at=datetime(2026, 6, 24, 10, 0, tzinfo=UTC),
        bounce_start_at=datetime(2026, 6, 24, 11, 0, tzinfo=UTC),
        evaluation_at=EVALUATION,
        funding=_funding_rows(),
        coin="SOL",
    )
    assert features.metrics["decline_state"] == "decline_oi_censored"
    assert features.metrics["bounce_state"] == "bounce_oi_censored"
    assert features.feature_mask == "full_cap_censored_vanilla"


def test_orderbook_depth_imbalance_and_execution():
    snapshot = normalize_l2_snapshot(_book_payload())
    depth = compute_depth_bands(snapshot, bands_bps=(100, 250))
    features = build_order_book_features(snapshot, strategy_order_notional=Decimal("200"))
    execution = simulate_visible_execution(snapshot, "buy", Decimal("200"))

    assert depth.bid_status[250] == "complete"
    assert features.metrics["top_imbalance"] < 0
    assert features.failure_score > 0
    assert execution.complete
    assert execution.vwap == Decimal("101")
    assert execution.slippage_bps > 0


def test_evaluators_are_neutral_when_snapshots_are_absent():
    context = _context({})
    positioning = HyperliquidPositioningModule().evaluate(context)
    orderbook = HyperliquidOrderbookLiquidityModule().evaluate(context)

    assert positioning.status == FindingStatus.UNAVAILABLE
    assert orderbook.status == FindingStatus.UNAVAILABLE
    assert positioning.log_likelihood_ratio == 0
    assert orderbook.odds_multiplier == 1


def test_evaluators_emit_provisional_directional_findings_without_network():
    context = _context(
        {
            "hyperliquid_positioning": {
                "asset_contexts": _positioning_rows(),
                "funding_history": _funding_rows(),
            },
            "hyperliquid_orderbook": {
                "snapshot": _book_payload(),
                "strategy_order_notional": "200",
            },
        }
    )

    positioning = HyperliquidPositioningModule().evaluate(context)
    orderbook = HyperliquidOrderbookLiquidityModule().evaluate(context)

    assert positioning.status in {FindingStatus.AVAILABLE, FindingStatus.PARTIAL}
    assert positioning.failure_score > 0
    assert positioning.log_likelihood_ratio == 0
    assert orderbook.module_id == "hyperliquid.orderbook_liquidity.v1"
    assert orderbook.status == FindingStatus.PARTIAL
    assert orderbook.failure_score > 0
    assert orderbook.odds_multiplier == 1


def test_frozen_registry_can_import_owned_modules():
    context = _context(
        {
            "hyperliquid_positioning": {
                "asset_contexts": _positioning_rows(),
                "funding_history": _funding_rows(),
            },
            "hyperliquid_orderbook": {
                "snapshot": _book_payload(),
                "strategy_order_notional": "200",
            },
        },
        capabilities={
            "hyperliquid_asset_contexts",
            "hyperliquid_funding",
            "hyperliquid_oi_caps",
            "hyperliquid_l2_snapshots",
            "hyperliquid_book_coverage",
            "point_in_time_instrument_metadata",
        },
    )
    module_ids = (
        "hyperliquid.positioning.v1",
        "hyperliquid.orderbook_liquidity.v1",
    )
    execution = default_registry().execute(context, enabled=module_ids)

    assert tuple(finding.module_id for finding in execution) == module_ids
    assert all(finding.status != FindingStatus.ERROR for finding in execution)
    assert all(finding.log_likelihood_ratio == 0 for finding in execution)

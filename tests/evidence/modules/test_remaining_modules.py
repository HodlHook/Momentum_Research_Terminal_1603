from datetime import datetime, timedelta, timezone
from decimal import Decimal

import numpy as np
import pandas as pd
import pytest

from qualla.evidence.contracts import (
    EVIDENCE_CONTEXT_SCHEMA_VERSION,
    DataMode,
    EvidenceContext,
    FindingStatus,
    OutcomeDefinition,
)
from qualla.evidence.features.sector_breadth import compute_sector_breadth_features
from qualla.evidence.features.spot_perp import compute_spot_perp_features
from qualla.evidence.features.supply_pressure import (
    allocate_event_to_horizon,
    build_supply_pressure_features,
)
from qualla.evidence.features.trade_flow import compute_trade_flow_features
from qualla.evidence.modules.hyperliquid_sector_breadth import HyperliquidSectorBreadthModule
from qualla.evidence.modules.hyperliquid_spot_perp_leadership import SpotPerpLeadershipModule
from qualla.evidence.modules.hyperliquid_trade_flow_cvd import HyperliquidTradeFlowCvdModule
from qualla.evidence.modules.token_supply_pressure import TokenSupplyPressureModule
from qualla.evidence.registry import default_registry


UTC = timezone.utc
EVALUATION = datetime(2026, 6, 24, 12, 0, tzinfo=UTC)


def _json_ready(value):
    if isinstance(value, datetime):
        return value.isoformat().replace("+00:00", "Z")
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, dict):
        return {str(key): _json_ready(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return tuple(_json_ready(item) for item in value)
    return value


class NoNetworkRepository:
    def __getattr__(self, name):
        def fail(*args, **kwargs):
            raise AssertionError(f"repository method {name} must not be called")

        return fail


def _context(metadata, *, capabilities=(), analysis_interval="4h"):
    repository = NoNetworkRepository()
    return EvidenceContext(
        schema_version=EVIDENCE_CONTEXT_SCHEMA_VERSION,
        setup_id="remaining-modules-1",
        strategy_id="late-bear",
        strategy_version="1",
        setup_side="short",
        setup_score=75.0,
        symbol="SOL",
        underlying_id="sol",
        venue="hyperliquid",
        dex="",
        setup_interval=analysis_interval,
        analysis_interval=analysis_interval,
        market_regime="test",
        evaluation_at=EVALUATION,
        feature_freeze_at=EVALUATION,
        calibration_as_of=EVALUATION,
        data_mode=DataMode.EVENT_TIME_COMPLETE,
        decline_start_at=EVALUATION - timedelta(days=4),
        bounce_start_at=EVALUATION - timedelta(hours=1),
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
        metadata=_json_ready(metadata),
    )


def _trade_buckets():
    start = EVALUATION - timedelta(minutes=90)
    rows = []
    for index in range(90):
        timestamp = start + timedelta(minutes=index)
        if index < 30:
            buy, sell, close = 50.0, 50.0, 100.0
        elif index % 6 == 0:
            buy, sell, close = 40.0, 1_000.0, 99.5
        else:
            buy, sell, close = 1_000.0, 40.0, 100.0
        rows.append(
            {
                "bucket_start": timestamp,
                "open": 100.0,
                "high": max(100.0, close),
                "low": min(100.0, close),
                "close": close,
                "buy_notional": buy,
                "sell_notional": sell,
                "unknown_notional": 0.0,
                "trade_count": 10,
                "connection_coverage": 1.0,
                "observed_at": timestamp + timedelta(seconds=30),
                "is_final": True,
            }
        )
    return tuple(rows)


def _price_rows(multiplier):
    start = EVALUATION - timedelta(minutes=1_500)
    rows = []
    for index in range(1_501):
        time = start + timedelta(minutes=index)
        price = 100.0 * np.exp(multiplier * index)
        rows.append({"close_time": time, "price": price, "is_final": True})
    return tuple(rows)


def _candle_rows(returns, *, start=EVALUATION - timedelta(hours=4 * 129)):
    price = 100.0
    rows = []
    for index, value in enumerate(returns):
        open_time = start + timedelta(hours=4 * index)
        close_time = open_time + timedelta(hours=4)
        previous = price
        price *= float(np.exp(value))
        rows.append(
            {
                "open_time": open_time,
                "close_time": close_time,
                "open": previous,
                "high": max(previous, price),
                "low": min(previous, price),
                "close": price,
                "is_final": True,
            }
        )
    return tuple(rows)


def _sector_inputs():
    count = 130
    market = np.array([0.002 * np.sin(index / 5) + 0.0003 for index in range(count)])
    candles = {
        "BTC": _candle_rows(market),
        "ETH": _candle_rows(market * 1.05),
        "SOL": _candle_rows(market * 0.8 - 0.0012),
    }
    universe = [{"coin": "SOL", "sector_id": "l1", "is_eligible": True, "lagged_notional": 20_000_000}]
    for index in range(4):
        symbol = f"PEER{index + 1}"
        candles[symbol] = _candle_rows(market * (1.05 + index * 0.02) + 0.0010)
        universe.append({"coin": symbol, "sector_id": "l1", "is_eligible": True, "lagged_notional": 3_000_000 + index * 1_000_000})
    return {key: tuple(value) for key, value in candles.items()}, tuple(universe)


def _supply_inputs():
    return {
        "token_mappings": (
            {
                "instrument": "SOL",
                "asset_id": "sol-mainnet",
                "mapping_confidence": 0.99,
                "known_at": EVALUATION - timedelta(days=1),
            },
        ),
        "supply_snapshots": (
            {
                "asset_id": "sol-mainnet",
                "supply_time": EVALUATION - timedelta(hours=1),
                "known_at": EVALUATION - timedelta(hours=1),
                "circulating_supply": 1_000_000.0,
                "supply_method": "reported",
                "is_final": True,
            },
        ),
        "supply_events": (
            {
                "canonical_event_id": "unlock-1",
                "asset_id": "sol-mainnet",
                "amount_tokens": 50_000.0,
                "event_time_start": EVALUATION + timedelta(days=1),
                "event_time_end": EVALUATION + timedelta(days=1, seconds=1),
                "event_status": "confirmed",
                "circulation_effect": "adds_circulating",
                "known_at": EVALUATION - timedelta(days=1),
                "schedule_confidence": 0.95,
            },
        ),
        "emissions": (
            {
                "asset_id": "sol-mainnet",
                "interval_start": EVALUATION - timedelta(days=30),
                "interval_end": EVALUATION,
                "known_at": EVALUATION - timedelta(hours=1),
                "net_issued_tokens": 20_000.0,
                "coverage_seconds": 30 * 86400,
                "expected_seconds": 30 * 86400,
                "is_final": True,
            },
        ),
        "exchange_flows": (
            {
                "asset_id": "sol-mainnet",
                "bucket_start": EVALUATION - timedelta(days=1),
                "bucket_end": EVALUATION,
                "known_at": EVALUATION - timedelta(hours=1),
                "inflow_tokens": 10_000.0,
                "outflow_tokens": 2_000.0,
                "label_coverage": 0.90,
                "transfer_coverage": 0.95,
                "flow_method": "transfer_derived",
                "is_final": True,
            },
        ),
    }


def test_trade_flow_extracts_cvd_and_confirmation_safe_absorption():
    features = compute_trade_flow_features(
        _trade_buckets(),
        evaluation_at=EVALUATION,
        bounce_start_at=EVALUATION - timedelta(hours=1),
    )

    assert features.metrics["delta_ratio_60m"] > 0
    assert features.metrics["buy_absorption_60m"] > features.metrics["sell_absorption_60m"]
    assert features.metrics["confirmed_absorption_bucket_count_60m"] > 0
    assert features.metrics["provisional_absorption_bucket_count_60m"] > 0
    assert features.failure_score > 0


def test_spot_perp_price_leadership_and_basis_signs():
    features = compute_spot_perp_features(
        _price_rows(0.00010),
        _price_rows(0.00025),
        evaluation_at=EVALUATION,
        bounce_start_at=EVALUATION - timedelta(hours=1),
    )

    assert features.source_mode == "price_only"
    assert features.metrics["return_gap_bounce"] < 0
    assert features.metrics["basis_change_bounce"] > 0
    assert features.failure_score > 0


def test_sector_breadth_uses_leave_one_out_residuals_and_breadth():
    candles, universe = _sector_inputs()
    features = compute_sector_breadth_features(
        candles,
        universe,
        target_symbol="SOL",
        evaluation_at=EVALUATION,
        bounce_start_at=EVALUATION - timedelta(hours=24),
    )

    assert features.metrics["peer_count"] == 4
    assert features.metrics["peer_effective_count"] >= 3
    assert features.metrics["sector_residual_3d"] < 0
    assert features.metrics["residual_breadth_3d"] > 0.5
    assert features.failure_score > 0


def test_supply_schedule_allocation_uses_window_overlap_and_decision_supply():
    event = {
        "amount_tokens": 100.0,
        "event_time_start": EVALUATION + timedelta(days=1),
        "event_time_end": EVALUATION + timedelta(days=3),
        "event_status": "scheduled",
        "circulation_effect": "adds_circulating",
        "time_semantics": "linear",
    }
    assert allocate_event_to_horizon(event, evaluation_at=EVALUATION, horizon=timedelta(days=2)) == pytest.approx(50.0)

    inputs = _supply_inputs()
    identity = inputs["token_mappings"][0]
    features = build_supply_pressure_features(
        identity,
        inputs["supply_snapshots"],
        inputs["supply_events"],
        inputs["emissions"],
        inputs["exchange_flows"],
        evaluation_at=EVALUATION,
    )
    assert features.feature_mask == "unlock_emission_flow_full_v1"
    assert features.metrics["upcoming_unlock_ratio_7d"] == pytest.approx(0.05)
    assert features.metrics["exchange_netflow_ratio_1d"] == pytest.approx(0.008)
    assert features.failure_score > 0


def test_remaining_evaluators_are_metadata_only_and_provisional():
    candles, universe = _sector_inputs()
    metadata = {
        "hyperliquid_trade_flow": {"trade_buckets": _trade_buckets()},
        "hyperliquid_spot_perp": {"spot_prices": _price_rows(0.00010), "perp_prices": _price_rows(0.00025)},
        "hyperliquid_sector_breadth": {"candles_by_symbol": candles, "universe": universe},
        "token_supply_pressure": _supply_inputs(),
    }
    context = _context(metadata)
    findings = (
        HyperliquidTradeFlowCvdModule().evaluate(context),
        SpotPerpLeadershipModule().evaluate(context),
        HyperliquidSectorBreadthModule().evaluate(context),
        TokenSupplyPressureModule().evaluate(context),
    )

    assert all(finding.status in {FindingStatus.AVAILABLE, FindingStatus.PARTIAL} for finding in findings)
    assert all(finding.log_likelihood_ratio == 0 for finding in findings)
    assert all(finding.odds_multiplier == 1 for finding in findings)


def test_remaining_evaluators_degrade_to_neutral_when_metadata_absent():
    context = _context({})
    findings = (
        HyperliquidTradeFlowCvdModule().evaluate(context),
        SpotPerpLeadershipModule().evaluate(context),
        HyperliquidSectorBreadthModule().evaluate(context),
        TokenSupplyPressureModule().evaluate(context),
    )

    assert all(finding.status == FindingStatus.UNAVAILABLE for finding in findings)
    assert all(finding.log_likelihood_ratio == 0 for finding in findings)
    assert all(finding.odds_multiplier == 1 for finding in findings)


def test_registry_imports_all_remaining_modules_without_errors():
    candles, universe = _sector_inputs()
    metadata = {
        "hyperliquid_trade_flow": {"trade_buckets": _trade_buckets()},
        "hyperliquid_spot_perp": {"spot_prices": _price_rows(0.00010), "perp_prices": _price_rows(0.00025)},
        "hyperliquid_sector_breadth": {"candles_by_symbol": candles, "universe": universe},
        "token_supply_pressure": _supply_inputs(),
    }
    context = _context(
        metadata,
        capabilities={
            "hyperliquid_trades",
            "hyperliquid_perp_prices",
            "hyperliquid_finalized_candles",
            "hyperliquid_instrument_snapshots",
            "point_in_time_sector_taxonomy",
            "setup_evaluation_context",
        },
    )
    module_ids = (
        "hyperliquid.trade_flow_cvd.v1",
        "hyperliquid.spot_perp_leadership.v1",
        "hyperliquid.sector_breadth.v1",
        "token.supply_pressure.v1",
    )
    findings = default_registry().execute(context, enabled=module_ids)

    assert tuple(finding.module_id for finding in findings) == module_ids
    assert all(finding.status != FindingStatus.ERROR for finding in findings)
    assert all(finding.log_likelihood_ratio == 0 for finding in findings)

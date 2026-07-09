from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from qualla.positioning.carry import detect_carry
from qualla.positioning.config import PositioningConfig
from qualla.positioning.map import (
    build_positioning_map,
    build_stop_tp_walls,
    map_is_stale,
    summarize_positions,
    weak_hands_metric,
)
from qualla.positioning.metrics import compute_metrics
from qualla.positioning.ranker import rank_candidates
from qualla.positioning.regime_layer import apply_regime_caps, compute_market_regime
from qualla.positioning.snapshots import SharedSnapshot


CONFIG = PositioningConfig(carry_min_short_usd=1000.0)
MARK = 100.0


def _position(side, value, entry, *, size_segment=16, pnl_segment=11, address="0x" + "a" * 40, size=None):
    return {
        "address": address,
        "side": side,
        "value": value,
        "entryPrice": entry,
        "size": size if size is not None else value / entry,
        "profile_sizeSegmentId": size_segment,
        "profile_perpPnlSegmentId": pnl_segment,
    }


def _order(order_type, trigger_px, size, *, side="A", reduce_only=True, untriggered=True):
    return {
        "orderType": order_type,
        "isTrigger": True,
        "untriggered": untriggered,
        "triggerPx": trigger_px,
        "sz": size,
        "side": side,
        "reduceOnly": reduce_only,
    }


class TestSummarizePositions:
    def test_cohort_books_and_underwater(self):
        rows = [
            _position("long", 1000.0, 110.0),  # retail long, underwater
            _position("long", 1000.0, 90.0),  # retail long, in profit
            _position("short", 2000.0, 95.0, size_segment=7, pnl_segment=8),  # smart short underwater
        ]
        summary = summarize_positions(rows, mark_px=MARK, config=CONFIG)
        retail_long = summary["books"]["retail_long"]
        assert retail_long["notional_usd"] == 2000.0
        assert retail_long["entry_vwap"] == pytest.approx(100.0)
        assert retail_long["underwater_share"] == pytest.approx(0.5)
        smart_short = summary["books"]["smart_short"]
        assert smart_short["underwater_share"] == pytest.approx(1.0)
        assert summary["largest_shorts"][0]["value_usd"] == 2000.0

    def test_exclusions_remove_smart_positions(self):
        carry_address = "0x" + "b" * 40
        rows = [
            _position("short", 5000.0, 95.0, size_segment=7, pnl_segment=8, address=carry_address),
            _position("short", 1000.0, 105.0, size_segment=7, pnl_segment=9),
        ]
        summary = summarize_positions(
            rows, mark_px=MARK, config=CONFIG, exclude_addresses={carry_address}
        )
        # Carry short excluded from smart book, still in retail? (not retail size seg)
        assert summary["books"]["smart_short"]["notional_usd"] == 1000.0

    def test_weak_hands_metric(self):
        rows = [
            _position("long", 1000.0, 110.0),  # 100% of retail longs underwater
            _position("short", 1000.0, 105.0),  # retail short in profit
        ]
        summary = summarize_positions(rows, mark_px=MARK, config=CONFIG)
        # shorts 0% underwater - longs 100% underwater = -1 (trapped longs)
        assert weak_hands_metric(summary) == pytest.approx(-1.0)
        assert weak_hands_metric(None) is None


class TestStopTpWalls:
    def test_buckets_and_intent(self):
        orders = [
            _order("Stop Market", 97.0, 10.0),  # sell stop below: 970 usd
            _order("Take Profit Limit", 103.0, 5.0),  # tp above: 515 usd
            _order("Stop Market", 97.2, 0.0),  # unsized position TP/SL
            _order("Limit", 96.0, 10.0),  # not a trigger type
            _order("Stop Market", 40.0, 10.0),  # outside band
        ]
        walls = build_stop_tp_walls(orders, mark_px=MARK, config=CONFIG)
        assert walls["unsized_position_tpsl_counts"]["stop"] == 1
        total_stop = sum(b["stop_sell_usd"] for b in walls["bins"])
        total_tp = sum(b["tp_sell_usd"] for b in walls["bins"])
        assert total_stop == pytest.approx(970.0)
        assert total_tp == pytest.approx(515.0)
        assert all(b["price_low"] > 40.0 * 1.5 for b in walls["bins"])


class TestMapAssembly:
    def _map(self):
        heatmap = {
            "heatmap": [
                {"priceBinStart": 96.0, "priceBinEnd": 98.0, "liquidationValue": 5000.0},
                {"priceBinStart": 102.0, "priceBinEnd": 104.0, "liquidationValue": 1000.0},
            ]
        }
        orders = [_order("Stop Market", 98.5, 10.0)]
        positions = [
            _position("long", 1000.0, 105.0),
            _position("short", 800.0, 99.0, size_segment=7, pnl_segment=8),
        ]
        summary = summarize_positions(positions, mark_px=MARK, config=CONFIG)
        return build_positioning_map(
            "AAA",
            mark_px=MARK,
            liquidation_heatmap=heatmap,
            orders=orders,
            positions_summary=summary,
            config=CONFIG,
        )

    def test_layers_and_readouts(self):
        payload = self._map()
        assert payload["layers"]["liquidation_fuel"][0]["side"] == "below"
        assert payload["layers"]["pain_lines"][0]["cohort"] == "retail"
        assert payload["layers"]["defense_lines"][0]["cohort"] == "smart"
        sweep = payload["readouts"]["sweep_asymmetry"]
        # below: 5000 liq + 985 stops; above: 1000 liq
        assert sweep["harvestable_below_usd"] == pytest.approx(5985.0)
        assert sweep["harvestable_above_usd"] == pytest.approx(1000.0)
        assert sweep["verdict"] == "path of least resistance: down"
        nearest = payload["readouts"]["nearest_defended_level"]
        assert nearest["below"]["level"] == pytest.approx(99.0)
        assert payload["readouts"]["underwater_share"]["retail_long"] == pytest.approx(1.0)

    def test_staleness(self):
        payload = self._map()
        assert map_is_stale(payload) is False
        later = datetime.now(timezone.utc) + timedelta(minutes=CONFIG.stale_map_minutes + 5)
        assert map_is_stale(payload, later) is True


class _FakeHL:
    def __init__(self, balances):
        self.balances = balances

    def post_info(self, payload):
        assert payload["type"] == "spotClearinghouseState"
        address = payload["user"]
        return {"balances": [{"coin": "AAA", "total": self.balances.get(address, 0.0)}]}


class TestCarry:
    def test_carry_identified_and_trigger(self):
        farmer = "0x" + "c" * 40
        directional = "0x" + "d" * 40
        positions = [
            _position("short", 50_000.0, 99.0, size_segment=7, pnl_segment=8, address=farmer, size=500.0),
            _position("short", 30_000.0, 99.0, size_segment=7, pnl_segment=8, address=directional, size=300.0),
        ]
        summary = summarize_positions(positions, mark_px=MARK, config=CONFIG)
        hl = _FakeHL({farmer: 510.0, directional: 0.0})
        history = [0.0001] * 24 * 7
        carry = detect_carry(
            "AAA",
            positions_summary=summary,
            funding_history=history,
            funding_now=-0.0002,
            mark_px=MARK,
            hl=hl,
            config=CONFIG,
        )
        assert carry["unwind_trigger"] is True
        assert carry["carry_addresses"] == [farmer]
        assert carry["carry_notional_usd"] == pytest.approx(50_000.0)
        assert carry["expected_flow"]["perp_buy_back_usd"] == pytest.approx(50_000.0)

    def test_no_trigger_when_funding_positive(self):
        carry = detect_carry(
            "AAA",
            positions_summary={"largest_shorts": []},
            funding_history=[0.0001] * 200,
            funding_now=0.0001,
            mark_px=MARK,
            hl=_FakeHL({}),
            config=CONFIG,
        )
        assert carry["unwind_trigger"] is False
        assert carry["expected_flow"] is None


class TestRegime:
    def _metrics(self, coin, **overrides):
        snapshot = {
            "coin": coin,
            "segment_metrics": None,
            "liquidation_heatmap": None,
            "position_breakdown": None,
            "position_metrics": None,
            "nansen_screener_sm": None,
            "nansen_netflow": None,
            "positions_summary": None,
            "funding_history": None,
            "errors": {},
        }
        shared = SharedSnapshot(
            fetched_at="2026-07-06T00:00:00Z",
            asset_contexts={coin: {"mark_px": 100.0, "open_interest_notional": 1000.0}},
        )
        return compute_metrics(snapshot, shared, CONFIG)

    def _map_with_ratio(self, below, above):
        return {
            "readouts": {
                "sweep_asymmetry": {
                    "harvestable_below_usd": below,
                    "harvestable_above_usd": above,
                }
            }
        }

    def test_downside_cap(self):
        regime = compute_market_regime(
            {"BTC": self._metrics("BTC"), "ETH": self._metrics("ETH")},
            {"BTC": self._map_with_ratio(9000.0, 1000.0), "ETH": None},
            CONFIG,
        )
        assert regime["btc_downside_fuel_ratio"] == pytest.approx(9.0)
        assert regime["cap_alt_longs"] is True
        assert regime["cap_alt_shorts"] is False

    def test_upside_cap_and_application(self):
        regime = compute_market_regime(
            {"BTC": self._metrics("BTC")},
            {"BTC": self._map_with_ratio(1000.0, 9000.0)},
            CONFIG,
        )
        assert regime["cap_alt_shorts"] is True
        from tests.test_positioning import _metrics_row

        rows = [
            _metrics_row("AAA", smart_bias=-0.9, retail_bias=0.9),
            _metrics_row("BBB", smart_bias=0.9, retail_bias=-0.9),
        ]
        ranked = rank_candidates(rows, CONFIG)
        capped = {row.coin: row for row in apply_regime_caps(ranked, regime, CONFIG)}
        raw = {row.coin: row for row in ranked}
        assert capped["AAA"].direction == "short"
        assert capped["AAA"].conviction == pytest.approx(
            raw["AAA"].conviction * CONFIG.regime_conviction_factor
        )
        # Longs untouched when only shorts are capped
        assert capped["BBB"].conviction == pytest.approx(raw["BBB"].conviction)

    def test_regime_coin_not_capped(self):
        regime = {"cap_alt_longs": True, "cap_alt_shorts": False}
        from tests.test_positioning import _metrics_row

        rows = [_metrics_row("BTC", smart_bias=0.9, retail_bias=-0.9)]
        ranked = rank_candidates(rows, CONFIG)
        capped = apply_regime_caps(ranked, regime, CONFIG)
        assert capped[0].conviction == pytest.approx(ranked[0].conviction)


class TestSpotPerpDiv:
    def _snapshot(self, netflow, segment_metrics_bias):
        # retail long book (bias +) via one retail segment entry
        total, long_value = 1000.0, 900.0
        if segment_metrics_bias < 0:
            long_value = 100.0
        return {
            "coin": "AAA",
            "segment_metrics": {
                "data": [
                    {
                        "segment": {"id": 16},
                        "metrics": {
                            "columns": [
                                "totalPositionValue",
                                "totalPositionValueLong",
                                "timestamp",
                            ],
                            "data": [[total, long_value, "2026-07-06T00:00:00Z"]],
                        },
                    }
                ]
            },
            "liquidation_heatmap": None,
            "position_breakdown": None,
            "position_metrics": None,
            "nansen_screener_sm": None,
            "nansen_netflow": netflow,
            "positions_summary": None,
            "funding_history": None,
            "errors": {},
        }

    def _shared(self):
        return SharedSnapshot(
            fetched_at="2026-07-06T00:00:00Z",
            asset_contexts={"AAA": {"mark_px": 100.0, "open_interest_notional": 1000.0}},
        )

    def test_divergence_long_signal(self):
        # SM buying spot while retail is net short perp
        snapshot = self._snapshot(
            [{"net_flow_24h_usd": 500_000.0}], segment_metrics_bias=-1
        )
        metrics = compute_metrics(snapshot, self._shared(), CONFIG)
        assert metrics.spot_perp_div == 1.0

    def test_agreement_is_zero(self):
        snapshot = self._snapshot(
            [{"net_flow_24h_usd": 500_000.0}], segment_metrics_bias=+1
        )
        metrics = compute_metrics(snapshot, self._shared(), CONFIG)
        assert metrics.spot_perp_div == 0.0

    def test_dust_flow_is_zero_and_missing_is_null(self):
        snapshot = self._snapshot([{"net_flow_24h_usd": 10.0}], segment_metrics_bias=+1)
        metrics = compute_metrics(snapshot, self._shared(), CONFIG)
        assert metrics.spot_perp_div == 0.0
        snapshot = self._snapshot(None, segment_metrics_bias=+1)
        metrics = compute_metrics(snapshot, self._shared(), CONFIG)
        assert metrics.spot_perp_div is None

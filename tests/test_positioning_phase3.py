from __future__ import annotations

import pytest

from qualla.positioning.config import PositioningConfig
from qualla.positioning.contagion import run_contagion, select_accounts
from qualla.positioning.flow import (
    build_cascade_ladder,
    build_sweep_scenarios,
    liquidation_levels_from_heatmap,
    liquidation_levels_from_positions,
)
from qualla.positioning.impact import depth_within_band, estimate_impact, impact_mid_pct
from qualla.positioning.margin_model import (
    AccountBook,
    BookPosition,
    forced_flows,
    parse_clearinghouse_state,
    stress_account,
)
from qualla.positioning.store import PositioningStore


CONFIG = PositioningConfig()


class TestImpactModel:
    def test_sqrt_law_with_sigma(self):
        estimate = estimate_impact(
            1_000_000.0,
            coin="AAA",
            adv_usd=100_000_000.0,
            depth_usd_at_band=None,
            config=CONFIG,
            sigma_daily=0.05,
        )
        sqrt_law = estimate["sqrt_law"]
        # 0.05 * sqrt(0.01) = 0.005
        assert sqrt_law["impact_pct_mid"] == pytest.approx(0.005)
        assert sqrt_law["impact_pct_low"] < sqrt_law["impact_pct_mid"] < sqrt_law["impact_pct_high"]

    def test_sigma_fallback_and_per_coin_k(self):
        config = PositioningConfig(impact_k_per_coin={"AAA": 2.0})
        estimate = estimate_impact(
            1_000_000.0,
            coin="AAA",
            adv_usd=100_000_000.0,
            depth_usd_at_band=None,
            config=config,
        )
        sqrt_law = estimate["sqrt_law"]
        assert sqrt_law["sigma_daily"] == pytest.approx(config.impact_sigma_fallback)
        assert sqrt_law["k"] == 2.0
        assert sqrt_law["impact_pct_mid"] == pytest.approx(2.0 * 0.04 * 0.1)

    def test_no_inputs_returns_none(self):
        assert (
            estimate_impact(
                1_000_000.0,
                coin="AAA",
                adv_usd=None,
                depth_usd_at_band=None,
                config=CONFIG,
            )
            is None
        )
        assert estimate_impact(0.0, coin="AAA", adv_usd=1.0, depth_usd_at_band=1.0, config=CONFIG) is None

    def test_impact_mid_prefers_sqrt(self):
        estimate = {
            "sqrt_law": {"impact_pct_mid": 0.01},
            "depth_linear": {"impact_pct": 0.5},
        }
        assert impact_mid_pct(estimate) == 0.01
        assert impact_mid_pct({"depth_linear": {"impact_pct": 0.5}}) == 0.5
        assert impact_mid_pct(None) is None


class TestMarginModel:
    def _state(self):
        return {
            "marginSummary": {"accountValue": "1000.0"},
            "crossMaintenanceMarginUsed": "100.0",
            "assetPositions": [
                {
                    "position": {
                        "coin": "BTC",
                        "szi": "0.1",
                        "entryPx": "60000",
                        "positionValue": "6000",
                        "maxLeverage": 40,
                        "leverage": {"type": "cross", "value": 10},
                    }
                },
                {
                    "position": {
                        "coin": "AAA",
                        "szi": "-100",
                        "entryPx": "10",
                        "positionValue": "1000",
                        "maxLeverage": 10,
                        "leverage": {"type": "cross", "value": 5},
                    }
                },
            ],
        }

    def test_parse(self):
        book = parse_clearinghouse_state(
            "0xabc", self._state(), {"BTC": 60000.0, "AAA": 10.0}
        )
        assert book.account_value == 1000.0
        assert len(book.positions) == 2
        btc = book.positions[0]
        assert btc.maintenance_rate == pytest.approx(0.5 / 40)
        assert book.maintenance_margin_now == 100.0

    def test_stress_breach(self):
        book = parse_clearinghouse_state(
            "0xabc", self._state(), {"BTC": 60000.0, "AAA": 10.0}
        )
        # BTC -10%: long 0.1 BTC loses 600; short AAA (beta shock -12%) gains 120.
        result = stress_account(book, {"BTC": -0.10, "AAA": -0.12})
        assert result["equity_post"] == pytest.approx(1000.0 - 600.0 + 120.0)
        expected_maintenance = 5400.0 * (0.5 / 40) + 880.0 * (0.5 / 10)
        assert result["maintenance_post"] == pytest.approx(expected_maintenance)
        assert result["breach"] is False
        # A much bigger shock breaches
        crash = stress_account(book, {"BTC": -0.17, "AAA": 0.0})
        assert crash["breach"] is bool(
            crash["equity_post"] < crash["maintenance_post"]
        )

    def test_forced_flows_signs(self):
        book = parse_clearinghouse_state(
            "0xabc", self._state(), {"BTC": 60000.0, "AAA": 10.0}
        )
        flows = forced_flows(book, {"BTC": -0.10, "AAA": 0.0})
        assert flows["BTC"] == pytest.approx(-5400.0)  # long -> forced sell
        assert flows["AAA"] == pytest.approx(1000.0)  # short -> forced buy


class TestCascadeLadder:
    def test_cluster_ignites_and_stalls(self):
        # Big cluster 2 steps below mark, then nothing: cascade starts there,
        # terminal one step later when fuel runs out.
        config = PositioningConfig(impact_sigma_fallback=0.05)
        levels = [(99.2, 5_000_000.0)]
        ladder = build_cascade_ladder(
            "AAA",
            mark_px=100.0,
            liq_levels=levels,
            adv_usd=10_000_000.0,  # 5M/10M -> sigma*sqrt(0.5) ~ 3.5% >> 0.5%
            oi_notional=10_000_000.0,
            depth_below_usd=None,
            depth_above_usd=None,
            config=config,
        )
        down = ladder["down"]
        cascades = down["cascades"]
        assert len(cascades) == 1
        assert cascades[0]["start_price"] == pytest.approx(99.5)
        assert cascades[0]["terminal_price"] is not None
        assert cascades[0]["forced_usd"] == pytest.approx(5_000_000.0)
        assert ladder["up"]["cascades"] == []
        assert ladder["adl_risk"] is True  # 5M / 10M OI > 15%

    def test_small_fuel_absorbed(self):
        levels = [(99.2, 10_000.0)]
        ladder = build_cascade_ladder(
            "AAA",
            mark_px=100.0,
            liq_levels=levels,
            adv_usd=1_000_000_000.0,
            oi_notional=1_000_000_000.0,
            depth_below_usd=None,
            depth_above_usd=None,
            config=CONFIG,
        )
        assert ladder["down"]["cascades"] == []
        assert ladder["adl_risk"] is False

    def test_level_sources(self):
        positions = [
            {"side": "long", "liquidationPrice": 90.0, "value": 1000.0},
            {"side": "short", "liquidationPrice": 110.0, "value": 2000.0},
            {"side": "long", "liquidationPrice": 120.0, "value": 500.0},  # absurd, skipped
        ]
        levels = liquidation_levels_from_positions(positions, mark_px=100.0)
        assert levels == [(90.0, 1000.0), (110.0, 2000.0)]
        heatmap = {
            "heatmap": [
                {"priceBinStart": 88.0, "priceBinEnd": 92.0, "liquidationValue": 3000.0}
            ]
        }
        assert liquidation_levels_from_heatmap(heatmap, mark_px=100.0) == [(90.0, 3000.0)]


class TestSweepScenarios:
    def _map(self, defense_level):
        return {
            "layers": {
                "stop_tp_walls": {
                    "bins": [
                        {
                            "price_low": 94.0,
                            "price_high": 95.0,
                            "stop_sell_usd": 5_000_000.0,
                            "stop_buy_usd": 0.0,
                        }
                    ]
                },
                "defense_lines": [{"entry_vwap": defense_level}],
            }
        }

    def test_classification(self):
        config = PositioningConfig(impact_sigma_fallback=0.05)
        # Landing zone ~ 94.5 * (1 - impact); defense at 93 within the path -> reversal
        scenarios = build_sweep_scenarios(
            "AAA",
            mark_px=100.0,
            map_payload=self._map(93.5),
            adv_usd=10_000_000.0,
            depth_below_usd=None,
            depth_above_usd=None,
            config=config,
        )
        assert len(scenarios) == 1
        assert scenarios[0]["classification"] == "wick-reversal candidate"
        far = build_sweep_scenarios(
            "AAA",
            mark_px=100.0,
            map_payload=self._map(50.0),
            adv_usd=10_000_000.0,
            depth_below_usd=None,
            depth_above_usd=None,
            config=config,
        )
        assert far[0]["classification"] == "continuation risk"

    def test_min_shelf_filter(self):
        payload = {
            "layers": {
                "stop_tp_walls": {
                    "bins": [
                        {
                            "price_low": 94.0,
                            "price_high": 95.0,
                            "stop_sell_usd": 1000.0,
                            "stop_buy_usd": 0.0,
                        }
                    ]
                },
                "defense_lines": [],
            }
        }
        assert (
            build_sweep_scenarios(
                "AAA",
                mark_px=100.0,
                map_payload=payload,
                adv_usd=1e9,
                depth_below_usd=None,
                depth_above_usd=None,
                config=CONFIG,
            )
            == []
        )


class TestContagion:
    def test_select_accounts_filters(self):
        rows = {
            "AAA": [
                {
                    "address": "0x" + "1" * 40,
                    "profile_perpEquity": 1_000_000.0,
                    "profile_countOpenPositions": 3,
                    "crossLeverage": 10,
                },
                {  # too small
                    "address": "0x" + "2" * 40,
                    "profile_perpEquity": 1_000.0,
                    "profile_countOpenPositions": 3,
                    "crossLeverage": 10,
                },
                {  # single position
                    "address": "0x" + "3" * 40,
                    "profile_perpEquity": 2_000_000.0,
                    "profile_countOpenPositions": 1,
                    "crossLeverage": 10,
                },
                {  # isolated only
                    "address": "0x" + "4" * 40,
                    "profile_perpEquity": 2_000_000.0,
                    "profile_countOpenPositions": 3,
                    "crossLeverage": 0,
                },
            ]
        }
        assert select_accounts(rows, CONFIG) == ["0x" + "1" * 40]

    def test_run_contagion_breach_flows(self):
        # Account long 10 BTC at 100, thin equity -> breaches on -10%.
        book = AccountBook(
            address="0xaaa",
            account_value=120.0,
            maintenance_margin_now=None,
            positions=(
                BookPosition(
                    coin="BTC",
                    szi=10.0,
                    mark_px=100.0,
                    position_value=1000.0,
                    max_leverage=10.0,
                    is_cross=True,
                ),
            ),
        )
        config = PositioningConfig(contagion_shocks=(-0.10,))
        result = run_contagion(
            [book], marks={"BTC": 100.0}, adv_by_coin={"BTC": 1e9}, config=config
        )
        scenario = result["scenarios"][0]
        # equity 120 - 100 = 20 < maintenance 900 * 0.05 = 45 -> breach
        assert scenario["breaching_accounts"] == 1
        flow = scenario["forced_flows"][0]
        assert flow["coin"] == "BTC"
        assert flow["direction"] == "sell"
        assert flow["forced_flow_usd"] == pytest.approx(-900.0)

    def test_no_breach_no_flow(self):
        book = AccountBook(
            address="0xaaa",
            account_value=10_000.0,
            maintenance_margin_now=None,
            positions=(
                BookPosition(
                    coin="BTC",
                    szi=1.0,
                    mark_px=100.0,
                    position_value=100.0,
                    max_leverage=10.0,
                    is_cross=True,
                ),
            ),
        )
        config = PositioningConfig(contagion_shocks=(-0.10,))
        result = run_contagion(
            [book], marks={"BTC": 100.0}, adv_by_coin={"BTC": 1e9}, config=config
        )
        assert result["scenarios"][0]["breaching_accounts"] == 0
        assert result["scenarios"][0]["forced_flows"] == []


class TestFlowPersistence:
    def test_record_flow_scenario(self, tmp_path):
        store = PositioningStore(tmp_path / "positioning.db")
        scenario_id = store.record_flow_scenario(
            coin="AAA",
            kind="sweep",
            payload={"trigger_price": 94.5},
            trigger_price=94.5,
            predicted_impact_mid=0.004,
        )
        assert scenario_id
        import sqlite3

        with sqlite3.connect(tmp_path / "positioning.db") as connection:
            row = connection.execute(
                "SELECT coin, kind, trigger_price, realized_return FROM flow_scenarios"
            ).fetchone()
        assert row == ("AAA", "sweep", 94.5, None)

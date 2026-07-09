from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pytest

from qualla.positioning.budget import BudgetExhausted, CallBudgeter
from qualla.positioning.config import PositioningConfig, load_config
from qualla.positioning.metrics import CoinMetrics, compute_metrics
from qualla.positioning.pipeline import load_candidates
from qualla.positioning.ranker import rank_candidates
from qualla.positioning.snapshots import SharedSnapshot
from qualla.positioning.store import PositioningStore


CONFIG = PositioningConfig()


def _segment_entry(segment_id: int, total: float, long_value: float) -> dict:
    return {
        "segment": {"id": segment_id, "name": f"seg{segment_id}", "category": "size"},
        "metrics": {
            "columns": [
                "positionCount",
                "positionCountLong",
                "totalPositionValue",
                "totalPositionValueLong",
                "bias",
                "timestamp",
            ],
            "data": [
                [10, 6, total * 0.9, long_value * 0.9, 0.5, "2026-07-04T00:00:00.000Z"],
                [10, 6, total, long_value, 0.5, "2026-07-05T12:00:00.000Z"],
            ],
        },
    }


def _coin_snapshot(coin: str = "AAA") -> dict:
    return {
        "coin": coin,
        "segment_metrics": {
            "coin": coin,
            "data": [
                _segment_entry(16, 1000.0, 800.0),  # retail: net +600 / gross 1000
                _segment_entry(1, 500.0, 400.0),  # retail: net +300 / gross 500
                _segment_entry(8, 2000.0, 500.0),  # smart: net -1000 / gross 2000
            ],
        },
        "liquidation_heatmap": {
            "coin": coin,
            "heatmap": [
                {"priceBinStart": 90.0, "priceBinEnd": 92.0, "liquidationValue": 3000.0},
                {"priceBinStart": 107.0, "priceBinEnd": 109.0, "liquidationValue": 1000.0},
                {"priceBinStart": 1.0, "priceBinEnd": 2.0, "liquidationValue": 999999.0},
            ],
        },
        "position_breakdown": None,
        "position_metrics": {
            "metrics": [
                {"createdAt": "2026-07-04T00:00:00Z", "totalPositionValue": 100000.0},
                {"createdAt": "2026-07-05T12:00:00Z", "totalPositionValue": 110000.0},
            ]
        },
        "nansen_screener_sm": {
            "token_symbol": coin,
            "net_position_change": -50000.0,
            "current_smart_money_position_longs_usd": 100000.0,
            "current_smart_money_position_shorts_usd": -400000.0,
        },
        "funding_history": [0.0001] * 15 + [0.0005],
        "errors": {},
    }


def _shared(coin: str = "AAA") -> SharedSnapshot:
    return SharedSnapshot(
        fetched_at="2026-07-05T12:00:00Z",
        asset_contexts={
            coin: {
                "mark_px": 100.0,
                "funding": 0.0005,
                "open_interest_notional": 10000.0,
                "prev_day_px": 100.0,
            }
        },
        hlp_positions={coin: -2000.0},
    )


class TestCallBudgeter:
    def test_hard_stop(self, tmp_path):
        budgeter = CallBudgeter(tmp_path / "budget.json", {"hypertracker": 3})
        for _ in range(3):
            budgeter.acquire("hypertracker")
        with pytest.raises(BudgetExhausted):
            budgeter.acquire("hypertracker")
        assert budgeter.used("hypertracker") == 3
        assert budgeter.remaining("hypertracker") == 0

    def test_daily_reset(self, tmp_path):
        path = tmp_path / "budget.json"
        budgeter = CallBudgeter(path, {"hypertracker": 3})
        budgeter.acquire("hypertracker", 3)
        state = json.loads(path.read_text())
        state["date"] = "2000-01-01"
        path.write_text(json.dumps(state))
        assert budgeter.used("hypertracker") == 0
        budgeter.acquire("hypertracker")

    def test_unlimited_provider(self, tmp_path):
        budgeter = CallBudgeter(tmp_path / "budget.json", {})
        budgeter.acquire("nansen", 500)
        assert budgeter.remaining("nansen") is None


class TestMetrics:
    def test_full_snapshot(self):
        metrics = compute_metrics(_coin_snapshot(), _shared(), CONFIG)
        # retail: net 900 / gross 1500
        assert metrics.retail_bias == pytest.approx(0.6)
        # smart: net -1000 / gross 2000
        assert metrics.smart_bias == pytest.approx(-0.5)
        assert metrics.sm_flow_24h == pytest.approx(-50000.0)
        assert metrics.sm_stance_usd == pytest.approx(-300000.0)
        assert metrics.hlp_bias == pytest.approx(-0.2)
        # fuel: 3000 below vs 1000 above within +/-15%; far bin excluded
        assert metrics.fuel_below_usd == pytest.approx(3000.0)
        assert metrics.fuel_above_usd == pytest.approx(1000.0)
        assert metrics.fuel_asym == pytest.approx(0.2)
        # funding 0.0005 above 15 of 16 samples -> high percentile, retail long
        assert metrics.funding_percentile == pytest.approx((15 + 0.5) / 16)
        assert metrics.crowding == pytest.approx(2 * (15.5 / 16) - 1)
        # OI +10% while price flat -> divergence
        assert metrics.oi_divergence is True

    def test_missing_sources_stay_null(self):
        snapshot = {
            "coin": "AAA",
            "segment_metrics": None,
            "liquidation_heatmap": None,
            "position_breakdown": None,
            "position_metrics": None,
            "nansen_screener_sm": None,
            "funding_history": None,
            "errors": {},
        }
        metrics = compute_metrics(snapshot, _shared(), CONFIG)
        assert metrics.retail_bias is None
        assert metrics.smart_bias is None
        assert metrics.sm_flow_24h is None
        assert metrics.fuel_asym is None
        assert metrics.crowding is None
        assert metrics.oi_divergence is None
        # HLP comes from the shared snapshot, so it survives
        assert metrics.hlp_bias == pytest.approx(-0.2)

    def test_short_funding_history_is_null(self):
        snapshot = _coin_snapshot()
        snapshot["funding_history"] = [0.0001] * 3
        metrics = compute_metrics(snapshot, _shared(), CONFIG)
        assert metrics.funding_percentile is None
        assert metrics.crowding is None


def _metrics_row(coin: str, **overrides) -> CoinMetrics:
    base = dict(
        coin=coin,
        mark_px=100.0,
        open_interest_notional=1000.0,
        retail_bias=None,
        retail_gross_usd=None,
        smart_bias=None,
        smart_gross_usd=None,
        sm_flow_24h=None,
        sm_stance_usd=None,
        hlp_bias=None,
        hlp_notional_usd=None,
        fuel_asym=None,
        fuel_below_usd=None,
        fuel_above_usd=None,
        crowding=None,
        funding_percentile=None,
        oi_divergence=None,
    )
    base.update(overrides)
    return CoinMetrics(**base)


class TestRanker:
    def test_cross_sectional_direction(self):
        rows = [
            _metrics_row("AAA", smart_bias=0.8, retail_bias=-0.7, sm_flow_24h=1000.0),
            _metrics_row("BBB", smart_bias=0.0, retail_bias=0.0, sm_flow_24h=0.0),
            _metrics_row("CCC", smart_bias=-0.8, retail_bias=0.7, sm_flow_24h=-1000.0),
        ]
        ranked = {row.coin: row for row in rank_candidates(rows, CONFIG)}
        assert ranked["AAA"].direction == "long"
        assert ranked["CCC"].direction == "short"
        assert ranked["BBB"].direction == "neutral"
        assert ranked["AAA"].conviction > ranked["BBB"].conviction
        assert ranked["AAA"].top_factors

    def test_all_null_is_neutral(self):
        ranked = rank_candidates([_metrics_row("AAA"), _metrics_row("BBB")], CONFIG)
        for row in ranked:
            assert row.direction == "neutral"
            assert row.conviction == 0.0
            assert row.coverage == 0.0

    def test_null_weights_renormalized(self):
        # AAA has only one metric; it should still reach a full-strength score.
        rows = [
            _metrics_row("AAA", smart_bias=0.9),
            _metrics_row("BBB", smart_bias=-0.9),
        ]
        ranked = {row.coin: row for row in rank_candidates(rows, CONFIG)}
        assert ranked["AAA"].long_score == pytest.approx(1.0)
        assert ranked["BBB"].long_score == pytest.approx(-1.0)

    def test_fade_orientation(self):
        # Higher retail bias must rank as more short-friendly.
        rows = [
            _metrics_row("AAA", retail_bias=0.9),
            _metrics_row("BBB", retail_bias=-0.9),
        ]
        ranked = {row.coin: row for row in rank_candidates(rows, CONFIG)}
        assert ranked["AAA"].long_score < 0 < ranked["BBB"].long_score


class TestStore:
    def test_record_and_backfill(self, tmp_path):
        store = PositioningStore(tmp_path / "positioning.db")
        rows = [_metrics_row("AAA", smart_bias=0.5), _metrics_row("BBB", smart_bias=-0.5)]
        ranked = rank_candidates(rows, CONFIG)
        run_time = datetime.now(timezone.utc) - timedelta(days=2)
        run_id = store.record_run(
            ranked=ranked,
            config_dump={"weights": {}},
            created_at=run_time,
        )
        now = datetime.now(timezone.utc)
        pending_1d = store.pending_backfills(1, now)
        assert {row["coin"] for row in pending_1d} == {"AAA", "BBB"}
        assert pending_1d[0]["run_id"] == run_id
        # 7d horizon has not elapsed yet
        assert store.pending_backfills(7, now) == []
        store.fill_return(run_id, "AAA", 1, 0.05)
        remaining = {row["coin"] for row in store.pending_backfills(1, now)}
        assert remaining == {"BBB"}

    def test_alert_log(self, tmp_path):
        store = PositioningStore(tmp_path / "positioning.db")
        store.record_alert(
            run_id="abc",
            coin="AAA",
            direction="long",
            conviction=80.0,
            channel="webhook",
            status="sent",
        )


class TestCandidates:
    def test_json_objects_and_strings(self, tmp_path):
        path = tmp_path / "candidates.json"
        path.write_text(
            json.dumps(
                [
                    {"coin": "eth", "side": "short", "score": 48.2},
                    "SOL",
                    {"symbol": "BTC", "direction": "long", "setup_score": 60},
                    {"coin": "ETH"},  # duplicate, dropped
                ]
            )
        )
        candidates = load_candidates(path)
        assert [c.coin for c in candidates] == ["ETH", "SOL", "BTC"]
        assert candidates[0].side_hint == "short"
        assert candidates[2].screener_score == 60.0

    def test_scan_csv_fallback(self, tmp_path):
        reports = tmp_path / "reports"
        reports.mkdir()
        (reports / "current_candidates.csv").write_text(
            "coin,side,setup_score,invalidation_reason\n"
            "ETH,short,48.24,\n"
            "SOL,short,54.04,\n"
            "XXX,long,99.0,missing local candles\n"
        )
        candidates = load_candidates(None, reports_dir=reports, max_candidates=10)
        assert [c.coin for c in candidates] == ["SOL", "ETH"]

    def test_max_candidates_cap(self, tmp_path):
        path = tmp_path / "candidates.json"
        path.write_text(json.dumps([f"C{i}" for i in range(20)]))
        assert len(load_candidates(path, max_candidates=10)) == 10


class TestConfig:
    def test_overrides(self, tmp_path):
        path = tmp_path / "config.json"
        path.write_text(
            json.dumps(
                {
                    "retail_segment_ids": [16],
                    "conviction_alert_threshold": 55,
                    "weights": {"smart_bias": 2.0},
                }
            )
        )
        config = load_config(path)
        assert config.retail_segment_ids == (16,)
        assert config.conviction_alert_threshold == 55.0
        assert config.weights.smart_bias == 2.0
        assert config.weights.retail_bias == 1.0

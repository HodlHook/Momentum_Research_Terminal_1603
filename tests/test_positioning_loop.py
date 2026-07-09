from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import pytest

from qualla.positioning.backfill import backfill_flow_realizations
from qualla.positioning.calibrate import run_calibration_report
from qualla.positioning.config import PositioningConfig
from qualla.positioning.identity import (
    load_identity_store,
    refresh_leaderboards,
    resolve_identities,
    save_identity_store,
    smart_override_addresses,
)
from qualla.positioning.map import summarize_positions
from qualla.positioning.store import PositioningStore
from qualla.positioning.watch import watch_btc_and_rerun


CONFIG = PositioningConfig()
NOW = datetime(2026, 7, 6, 12, 0, tzinfo=timezone.utc)


def _write_candles(data_dir: Path, coin: str, rows: list[dict]) -> None:
    frame = pd.DataFrame(rows)
    target = data_dir / "candles" / "1d" / f"{coin}.csv"
    target.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(target, index=False)


def _day(offset: int) -> str:
    return (NOW + timedelta(days=offset)).strftime("%Y-%m-%dT00:00:00+00:00")


class _NoNetworkHL:
    def candle_snapshot(self, *args, **kwargs):
        raise RuntimeError("network disabled in tests")


class TestFlowRealization:
    def _store(self, tmp_path) -> PositioningStore:
        return PositioningStore(tmp_path / "positioning.db")

    def test_downside_trigger_graded(self, tmp_path):
        store = self._store(tmp_path)
        store.record_flow_scenario(
            coin="AAA",
            kind="cascade_down",
            payload={"start_price": 95.0},
            trigger_price=95.0,
            predicted_impact_mid=0.01,
            created_at=NOW - timedelta(days=3),
        )
        _write_candles(
            tmp_path,
            "AAA",
            [
                {"time": _day(-3), "low": 97.0, "high": 101.0, "close": 100.0},
                {"time": _day(-2), "low": 93.0, "high": 99.0, "close": 94.0},
            ],
        )
        counts = backfill_flow_realizations(
            store, config=CONFIG, data_dir=tmp_path, hl=_NoNetworkHL(), now=NOW
        )
        assert counts["triggered"] == 1
        realized = store.realized_flow_scenarios()
        # low 93 vs trigger 95 -> continuation -2.1%
        assert realized[0]["realized_return"] == pytest.approx(93.0 / 95.0 - 1.0, abs=1e-4)

    def test_untriggered_expires_after_horizon(self, tmp_path):
        store = self._store(tmp_path)
        store.record_flow_scenario(
            coin="AAA",
            kind="cascade_down",
            payload={},
            trigger_price=50.0,
            created_at=NOW - timedelta(days=10),
        )
        _write_candles(
            tmp_path,
            "AAA",
            [{"time": _day(-9), "low": 90.0, "high": 101.0, "close": 100.0}],
        )
        counts = backfill_flow_realizations(
            store, config=CONFIG, data_dir=tmp_path, hl=_NoNetworkHL(), now=NOW
        )
        assert counts["expired"] == 1
        assert store.pending_flow_scenarios(min_age_days=0, now=NOW) == []

    def test_young_scenario_stays_pending(self, tmp_path):
        store = self._store(tmp_path)
        store.record_flow_scenario(
            coin="AAA",
            kind="sweep",
            payload={"side": "below"},
            trigger_price=95.0,
            created_at=NOW - timedelta(days=2),
        )
        _write_candles(
            tmp_path,
            "AAA",
            [{"time": _day(-1), "low": 99.0, "high": 101.0, "close": 100.0}],
        )
        counts = backfill_flow_realizations(
            store, config=CONFIG, data_dir=tmp_path, hl=_NoNetworkHL(), now=NOW
        )
        assert counts == {"triggered": 0, "expired": 0, "pending": 1}

    def test_contagion_graded_against_btc(self, tmp_path):
        store = self._store(tmp_path)
        store.record_flow_scenario(
            coin="MARKET",
            kind="contagion",
            payload={"shock": -0.05},
            created_at=NOW - timedelta(days=3),
        )
        _write_candles(
            tmp_path,
            "BTC",
            [
                {"time": _day(-3), "low": 99.0, "high": 101.0, "close": 100.0},
                {"time": _day(-2), "low": 93.0, "high": 100.0, "close": 95.0},
            ],
        )
        counts = backfill_flow_realizations(
            store, config=CONFIG, data_dir=tmp_path, hl=_NoNetworkHL(), now=NOW
        )
        assert counts["triggered"] == 1
        realized = store.realized_flow_scenarios()
        assert realized[0]["realized_return"] == pytest.approx(-0.07)


class TestCalibrate:
    def test_insufficient_data_report(self, tmp_path):
        (tmp_path / "positioning").mkdir(parents=True)
        PositioningStore(tmp_path / "positioning" / "positioning.db")
        report = run_calibration_report(config=CONFIG, data_dir=tmp_path)
        assert report["suggested_weights"] is None
        assert "insufficient history" in report["note"]
        assert (tmp_path / "positioning" / "calibration_report.json").exists()

    def test_direction_and_ic_stats(self, tmp_path):
        from tests.test_positioning import _metrics_row
        from qualla.positioning.ranker import rank_candidates

        (tmp_path / "positioning").mkdir(parents=True)
        store = PositioningStore(tmp_path / "positioning" / "positioning.db")
        rows = [
            _metrics_row("AAA", smart_bias=0.9),
            _metrics_row("BBB", smart_bias=0.1),
            _metrics_row("CCC", smart_bias=-0.9),
        ]
        run_id = store.record_run(
            ranked=rank_candidates(rows, CONFIG), config_dump={}
        )
        # smart_bias ordering AAA > BBB > CCC matches forward returns
        store.fill_return(run_id, "AAA", 3, 0.06)
        store.fill_return(run_id, "BBB", 3, 0.01)
        store.fill_return(run_id, "CCC", 3, -0.05)
        report = run_calibration_report(config=CONFIG, data_dir=tmp_path)
        ic = report["metric_information"]["smart_bias"]["3d"]
        assert ic["runs"] == 1
        assert ic["mean_rank_ic"] == pytest.approx(1.0)
        directions = report["direction_performance"]
        assert directions["long"]["3d"]["mean_return"] == pytest.approx(0.06)
        assert directions["short"]["3d"]["mean_return"] == pytest.approx(0.05)


class TestWatch:
    def test_rerun_on_move(self, tmp_path, monkeypatch):
        prices = iter([100.0, 100.5, 103.0])
        monkeypatch.setattr(
            "qualla.positioning.watch._btc_mid", lambda hl: next(prices)
        )
        monkeypatch.setattr("time.sleep", lambda seconds: None)
        runs: list[int] = []
        reruns = watch_btc_and_rerun(
            config=CONFIG,
            data_dir=tmp_path,
            max_iterations=3,
            runner=lambda: runs.append(1),
            on_event=lambda message: None,
        )
        # first run anchors, 100->100.5 is <2%, 100.5->103 vs anchor 100 is >2%
        assert reruns == 2
        assert len(runs) == 2
        state = json.loads((tmp_path / "positioning" / "watch_state.json").read_text())
        assert state["last_flow_btc_px"] == 103.0


class _FakeNansen:
    configured = True

    def __init__(self, labels_by_address=None, related_by_address=None, leaderboard=None):
        self.labels_by_address = labels_by_address or {}
        self.related_by_address = related_by_address or {}
        self.leaderboard = leaderboard or []
        self.label_calls = 0

    def address_labels(self, address, *, chain="all"):
        self.label_calls += 1
        return self.labels_by_address.get(address.lower(), [])

    def address_related_wallets(self, address, *, chain="ethereum", per_page=50):
        return self.related_by_address.get(address.lower(), [])

    def perp_pnl_leaderboard(self, symbol, *, window_days=30, per_page=25, end_at=None):
        return self.leaderboard


class TestIdentity:
    def test_label_resolution_classifies_smart(self, tmp_path):
        fund = "0x" + "a" * 40
        nobody = "0x" + "b" * 40
        nansen = _FakeNansen(
            labels_by_address={
                fund: [{"label": "Alameda-like Fund", "category": "fund"}],
                nobody: [],
            }
        )
        store = load_identity_store(tmp_path / "identity.json")
        candidates = [
            {"address": fund, "value_usd": 1_000_000.0},
            {"address": nobody, "value_usd": 900_000.0},
        ]
        result = resolve_identities(
            candidates, nansen=nansen, config=CONFIG, store=store
        )
        assert fund in result["resolved"]
        assert store["addresses"][fund]["classification"] == "smart"
        assert store["addresses"][nobody]["classification"] == "unknown"
        assert fund in smart_override_addresses(store)

    def test_fresh_wallet_related_to_fund_reclassified(self, tmp_path):
        fresh = "0x" + "c" * 40
        nansen = _FakeNansen(
            labels_by_address={fresh: []},
            related_by_address={
                fresh: [{"address": "0xdead", "address_label": "Big Fund", "relation": "funded_by"}]
            },
        )
        store = load_identity_store(tmp_path / "identity.json")
        resolve_identities(
            [{"address": fresh, "value_usd": 2_000_000.0}],
            nansen=nansen,
            config=CONFIG,
            store=store,
        )
        assert store["addresses"][fresh]["classification"] == "smart"

    def test_cache_prevents_repeat_lookups(self, tmp_path):
        address = "0x" + "d" * 40
        nansen = _FakeNansen(labels_by_address={address: []})
        store = load_identity_store(tmp_path / "identity.json")
        candidates = [{"address": address, "value_usd": 1_000_000.0}]
        resolve_identities(candidates, nansen=nansen, config=CONFIG, store=store)
        first_calls = nansen.label_calls
        resolve_identities(candidates, nansen=nansen, config=CONFIG, store=store)
        assert nansen.label_calls == first_calls

    def test_leaderboard_refresh_and_ttl(self, tmp_path):
        winner = "0x" + "e" * 40
        nansen = _FakeNansen(
            leaderboard=[
                {"trader_address": winner, "pnl_usd_realised": 500000.0},
                {"trader_address": "0x" + "f" * 40, "pnl_usd_realised": -100.0},
            ]
        )
        store = load_identity_store(tmp_path / "identity.json")
        refreshed = refresh_leaderboards(
            ["AAA"], nansen=nansen, config=CONFIG, store=store, now=NOW
        )
        assert refreshed == {"AAA": 1}
        assert winner in smart_override_addresses(store)
        # within TTL: no refetch
        again = refresh_leaderboards(
            ["AAA"], nansen=nansen, config=CONFIG, store=store, now=NOW + timedelta(days=1)
        )
        assert again == {}
        save_identity_store(store, tmp_path / "identity.json")
        reloaded = load_identity_store(tmp_path / "identity.json")
        assert winner in smart_override_addresses(reloaded)

    def test_overrides_join_smart_cohort(self):
        override = "0x" + "9" * 40
        rows = [
            {
                "address": override,
                "side": "long",
                "value": 1_000_000.0,
                "entryPrice": 90.0,
                "profile_sizeSegmentId": 7,
                "profile_perpPnlSegmentId": 11,  # not a smart PnL segment
            }
        ]
        base = summarize_positions(rows, mark_px=100.0, config=CONFIG)
        assert "smart_long" not in base["books"]
        promoted = summarize_positions(
            rows, mark_px=100.0, config=CONFIG, smart_overrides={override}
        )
        assert promoted["books"]["smart_long"]["notional_usd"] == 1_000_000.0

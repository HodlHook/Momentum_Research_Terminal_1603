from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

from qualla.ui_server import (
    STRATEGIES,
    api_chart,
    api_coins,
    api_evidence,
    api_evidence_leaderboard,
    api_onchain,
    api_screener,
    api_state,
    api_today_full,
    load_strategy_trades,
)
from qualla import ui_server


def test_ui_state_lists_available_survivor_strategies() -> None:
    state = api_state()
    strategies = {item["id"]: item for item in state["strategies"]}

    assert state["default_strategy"] == "live_scan"
    assert strategies["live_scan"]["group"] == "Live"
    assert strategies["home_run_retest_05"]["group"] == "Survivors"
    assert strategies["home_run_adr10_ret30"]["group"] == "Survivors"
    assert strategies["strict_10ma_pilot"]["group"] == "Research"


def test_ui_strategy_filters_retest_variant() -> None:
    trades = load_strategy_trades(STRATEGIES["home_run_retest_05"])

    assert not trades.empty
    assert set(trades["baseline_id"]) == {"home_run_short_weak_bear"}
    assert set(trades["rule_id"]) == {"retest_entry_0.5r_within_3b"}


def test_ui_chart_returns_candles_and_trade_overlays() -> None:
    coins = api_coins("home_run_adr10_ret30")
    coin = str(coins["default_coin"])
    chart = api_chart("home_run_adr10_ret30", coin=coin, bars=120)

    assert chart["coin"] == coin
    assert chart["candles"]
    assert chart["trades"]
    assert chart["selected_trade"]["coin"] == coin
    assert chart["summary"]["trades"] == len(chart["trades"])
    assert any(candle["ma50"] is not None for candle in chart["candles"])
    assert any(candle["btc_close"] is not None for candle in chart["candles"])
    assert any(candle["btc_ma50"] is not None for candle in chart["candles"])


def test_ui_screener_reads_latest_hl_strength_output() -> None:
    payload = api_screener(venue="hyperliquid", lookback=30, top=10)

    assert payload["venue"] == "hyperliquid"
    assert payload["source"] in {"hl-screener", "local-candles"}
    assert isinstance(payload["bid_in_bear"], list)
    assert isinstance(payload["broken"], list)
    assert isinstance(payload["leaders"], list)
    if payload["source"] == "hl-screener":
        assert payload["source_path"].endswith(".csv")
        assert payload["bid_in_bear"]
        assert "BidInBear" in payload["bid_in_bear"][0]


def test_ui_screener_refresh_reads_new_hl_strength_csv(monkeypatch, tmp_path) -> None:
    out_dir = tmp_path / "hl_out"
    out_dir.mkdir()
    new_csv = out_dir / "hl_strength_1d_20990101_000000.csv"

    def fake_refresh(days: int, console_rows: int):
        assert days == 120
        assert console_rows == 25
        new_csv.write_text(
            "\n".join(
                [
                    "rank,coin,StrengthScore,BidInBear,BrokenScore,resilience,rs_slope,dn_cap,cur_dd,up_cap,capture_spread,recov_part,vol_trend,funding_mean,oi_to_vol,day_vol_usd",
                    "1,SOL,2.0,1.5,0.1,0.02,0.01,0.4,-0.08,1.4,0.05,1.2,0.3,0.0002,0.8,100000000",
                    "2,DOGE,0.2,0.1,1.8,-0.03,-0.02,1.5,-0.31,0.3,-0.08,-0.2,-0.1,-0.0001,0.4,50000000",
                ]
            ),
            encoding="utf-8",
        )
        return new_csv

    monkeypatch.setattr(ui_server, "HL_SCREENER_OUT_DIR", out_dir)
    monkeypatch.setattr(ui_server, "_run_hl_strength_refresh", fake_refresh)
    monkeypatch.setattr(ui_server, "_collect_hl_screener_candles", lambda days: None)

    payload = ui_server.api_screener_refresh(venue="hyperliquid", lookback=30, top=10)

    assert payload["refreshed"] is True
    assert payload["collection_days"] == 120
    assert payload["source"] == "hl-screener"
    assert payload["source_path"] == str(new_csv)
    assert payload["leaders"][0]["coin"] == "SOL"
    assert payload["broken"][0]["coin"] == "DOGE"


def test_ui_evidence_gracefully_handles_unpublished_selection() -> None:
    payload = api_evidence(strategy_id="home_run_retest_05", coin="NOT_A_REAL_COIN")

    assert payload["schema_version"] == "evidence-selection/v1"
    assert payload["rating"]["status"] in {"unavailable", "error"}


def test_ui_evidence_leaderboard_has_stable_empty_shape() -> None:
    payload = api_evidence_leaderboard(strategy_id="home_run_retest_05", limit=5)

    assert payload["schema_version"] == "evidence-leaderboard/v1"
    assert "fail" in payload
    assert "run" in payload


def test_ui_evidence_refresh_coalesces_when_worker_is_running() -> None:
    with ui_server._evidence_refresh_lock:
        saved = dict(ui_server._evidence_refresh_state)
        ui_server._evidence_refresh_state.update(
            {
                "refreshing": True,
                "started_at": "2026-07-02T12:00:00+00:00",
                "computed_at": None,
                "error": None,
                "result": None,
                "_last_attempt": ui_server._time.time(),
            }
        )
    try:
        payload = ui_server.trigger_evidence_refresh(force=True)

        assert payload["refreshing"] is True
        with ui_server._evidence_refresh_lock:
            assert ui_server._evidence_refresh_state["refreshing"] is True
            assert "_pending_force" not in ui_server._evidence_refresh_state
    finally:
        with ui_server._evidence_refresh_lock:
            ui_server._evidence_refresh_state.clear()
            ui_server._evidence_refresh_state.update(saved)


def test_live_evidence_allows_short_report_rewrite_race(monkeypatch, tmp_path) -> None:
    candidates = tmp_path / "current_candidates.csv"
    candidates.write_text("coin\nBIO\n", encoding="utf-8")
    scan_updated = datetime.now(timezone.utc).replace(microsecond=0)
    os.utime(candidates, (scan_updated.timestamp(), scan_updated.timestamp()))
    monkeypatch.setattr(ui_server, "LIVE_REPORTS_DIR", tmp_path)

    fresh_payload = {
        "evaluated_at": (scan_updated - timedelta(minutes=2)).isoformat(),
    }
    stale_payload = {
        "evaluated_at": (scan_updated - timedelta(minutes=11)).isoformat(),
    }

    assert ui_server._live_evidence_is_current(fresh_payload) is True
    assert ui_server._live_evidence_is_current(stale_payload) is False


def test_ui_fail_closes_legacy_research_bootstrap_rating() -> None:
    rating = ui_server._fail_closed_research_rating(
        {
            "status": "available",
            "probability_mode": "evidence_adjusted",
            "verdict": "bounce_failure",
            "failure_probability": 0.71,
            "base_log_odds": 0.0,
            "evidence_log_likelihood_ratio": 0.9,
            "final_log_odds": 0.9,
            "confidence": 62,
            "checks_calibrated": 1,
            "checks_contributing": 1,
            "base_calibration_version": "ui-research-base-rate/v1:0",
            "missing": ["research_bootstrap"],
            "group_adjustments": {"market-relative": 0.9},
            "findings": [
                {
                    "status": "available",
                    "calibration_status": "walk_forward_calibrated",
                    "log_likelihood_ratio": 0.9,
                    "odds_multiplier": 2.46,
                }
            ],
        }
    )

    assert rating["status"] == "unavailable"
    assert rating["probability_mode"] == "provisional"
    assert rating["failure_probability"] is None
    assert rating["checks_contributing"] == 0
    assert rating["findings"][0]["calibration_status"] == "provisional"
    assert rating["findings"][0]["log_likelihood_ratio"] == 0.0


def test_ui_today_full_joins_hl_and_evidence_without_dropping_setups(monkeypatch) -> None:
    monkeypatch.setattr(ui_server, "trigger_live_refresh", lambda force=False: None)
    monkeypatch.setattr(
        ui_server,
        "_live_snapshot",
        lambda: {
            "candidates": [
                {
                    "coin": "SOL",
                    "side": "long",
                    "hl": {"label": "Leader"},
                    "smart_money": {
                        "status": "available",
                        "dominant": "buying",
                        "net_value_usd": 125_000,
                    },
                },
                {"coin": "DOGE", "side": "short", "hl": None},
            ],
            "count": 2,
            "computed_at": "2026-06-29T12:00:00+00:00",
            "data_through": "2026-06-29T00:00:00+00:00",
            "refreshing": False,
            "pulled": True,
            "error": None,
        },
    )
    monkeypatch.setattr(
        ui_server,
        "_live_evidence_by_subject",
        lambda: {
            "SOL": {
                "reading": "hold_or_pump",
                "certainty": 0.81,
                "summary": "Leadership is intact.",
            }
        },
    )

    payload = api_today_full()

    assert payload["count"] == 2
    assert payload["evidence_available"] is True
    assert payload["candidates"][0]["hl"]["label"] == "Leader"
    assert payload["candidates"][0]["smart_money"]["dominant"] == "buying"
    assert payload["candidates"][0]["evidence"]["reading"] == "hold_or_pump"
    assert payload["candidates"][1]["evidence"] is None


def test_ui_smart_money_payload_only_exposes_exact_markers_on_chart() -> None:
    snapshot = {
        "status": "available",
        "symbol": "SOL",
        "dominant": "buying",
        "net_value_usd": 25_000,
        "markers": [
            {
                "time": "2026-07-01T10:00:00Z",
                "price_usd": 150.0,
                "direction": "buy",
            }
        ],
        "trades": [{"trader_address": "private-detail"}],
    }

    card = ui_server._smart_money_payload(snapshot)
    chart = ui_server._smart_money_payload(snapshot, include_markers=True)

    assert card["markers"] == []
    assert chart["markers"][0]["price_usd"] == 150.0
    assert "trades" not in chart


def test_ui_onchain_returns_smart_money_perp_cards_for_native_setups(monkeypatch) -> None:
    monkeypatch.setattr(ui_server, "_approved_onchain_tokens", lambda: {})
    monkeypatch.setattr(ui_server, "_live_candidate_subjects", lambda: {"SOL", "BCH"})
    monkeypatch.setattr(
        "qualla.nansen.load_token_store",
        lambda: {"snapshots": {}},
    )
    monkeypatch.setattr(
        "qualla.nansen.load_smart_money_store",
        lambda: {
            "schema_version": "qualla-smart-money.store/v1",
            "updated_at": "2026-07-10T00:05:00Z",
            "snapshots": {
                "SOL": {
                    "symbol": "SOL",
                    "status": "available",
                    "fetched_at": "2026-07-10T00:05:00Z",
                    "window_hours": 23.5,
                    "dominant": "buying",
                    "buy_value_usd": 500_000,
                    "sell_value_usd": 125_000,
                    "gross_value_usd": 625_000,
                    "net_value_usd": 375_000,
                    "flow_imbalance": 0.6,
                    "buy_count": 8,
                    "sell_count": 3,
                    "trade_count": 11,
                    "trader_count": 5,
                    "latest_trade_at": "2026-07-10T00:00:00Z",
                },
                "BCH": {
                    "symbol": "BCH",
                    "status": "available",
                    "fetched_at": "2026-07-10T00:05:00Z",
                    "dominant": "selling",
                    "buy_value_usd": 50_000,
                    "sell_value_usd": 250_000,
                    "gross_value_usd": 300_000,
                    "net_value_usd": -200_000,
                    "flow_imbalance": -0.666667,
                    "buy_count": 2,
                    "sell_count": 7,
                    "trade_count": 9,
                    "trader_count": 4,
                    "latest_trade_at": "2026-07-10T00:01:00Z",
                },
                "OLD": {
                    "symbol": "OLD",
                    "status": "available",
                    "fetched_at": "2026-07-01T00:05:00Z",
                    "dominant": "buying",
                    "gross_value_usd": 10_000,
                    "net_value_usd": 10_000,
                },
            },
        },
    )

    payload = api_onchain("")

    assert payload["cards"] == []
    assert {card["symbol"] for card in payload["perp_cards"]} == {"SOL", "BCH"}
    sol = next(card for card in payload["perp_cards"] if card["symbol"] == "SOL")
    assert sol["source"] == "nansen_smart_money_perp_flow"
    assert sol["smart_money"]["dominant"] == "buying"
    assert sol["smart_money"]["net_value_usd"] == 375_000
    assert "trades" not in sol["smart_money"]


def test_ui_onchain_returns_cached_token_cards(monkeypatch) -> None:
    token_snapshot = {
        "schema_version": "qualla-onchain-token.snapshot/v1",
        "symbol": "WORLD",
        "chain": "ethereum",
        "token_address": "0xtoken",
        "status": "available",
        "fetched_at": "2026-07-02T08:00:00Z",
        "token_information": {
            "name": "World",
            "symbol": "WORLD",
            "contract_address": "0xtoken",
            "logo": "https://example.com/world.png",
            "token_details": {
                "total_supply": 1_000,
                "market_cap_usd": 5_600_000,
            },
            "spot_metrics": {"total_holders": 6_264},
        },
        "flows": {
            "top_100_holders": [
                {
                    "date": "2026-07-01T00:00:00Z",
                    "token_amount": 382.5,
                    "price_usd": 0.01,
                }
            ]
        },
    }
    monkeypatch.setattr(
        "qualla.nansen.load_token_store",
        lambda: {"snapshots": {"WORLD": token_snapshot}},
    )
    monkeypatch.setattr(ui_server, "_approved_onchain_tokens", lambda: {})
    monkeypatch.setattr(ui_server, "_live_candidate_subjects", lambda: set())

    payload = api_onchain("")

    assert payload["symbol"] == "WORLD"
    assert payload["request"]["source_request_count"] == 0
    assert payload["cards"][0]["token"]["identity"]["name"] == "World"
    assert payload["cards"][0]["token"]["market"]["holders"] == 6_264
    assert payload["cards"][0]["token"]["distribution"]["score"] == 62
    assert payload["token_identity"]["required"] is False


def test_ui_onchain_uses_server_approved_token_registry(monkeypatch) -> None:
    monkeypatch.setenv(
        "QUALLA_ONCHAIN_TOKENS",
        "WORLD:ethereum:0xapproved,BAD,,ignored",
    )
    monkeypatch.setattr(
        "qualla.nansen.load_token_store",
        lambda: {"snapshots": {}},
    )

    payload = api_onchain("")

    assert payload["available_symbols"] == ["WORLD"]
    assert payload["cards"][0]["symbol"] == "WORLD"
    assert payload["cards"][0]["token_identity"] == {
        "chain": "ethereum",
        "token_address": "0xapproved",
        "required": False,
    }


def test_ui_onchain_refresh_uses_only_saved_token_identities(monkeypatch) -> None:
    captured: dict[str, object] = {"collect_calls": 0}
    saved_snapshot = {
        "schema_version": "qualla-onchain-token.snapshot/v1",
        "symbol": "WORLD",
        "chain": "ethereum",
        "token_address": "0xsaved",
        "status": "available",
        "fetched_at": "2026-07-02T08:00:00Z",
        "token_information": {
            "name": "World",
            "symbol": "WORLD",
            "contract_address": "0xsaved",
            "token_details": {"total_supply": 1_000},
            "spot_metrics": {"total_holders": 10},
        },
        "flows": {},
    }
    refreshed_snapshot = {**saved_snapshot, "request_count": 10}

    class Client:
        configured = True

        def __init__(self, *, retries):
            captured["retries"] = retries

    def collect_token(symbol, *, chain, token_address, **kwargs):
        captured["collect_calls"] = int(captured["collect_calls"]) + 1
        captured.update(symbol=symbol, chain=chain, token_address=token_address)
        return refreshed_snapshot

    monkeypatch.setattr("qualla.nansen.NansenClient", Client)
    monkeypatch.setattr("qualla.nansen.collect_token_dossier", collect_token)
    monkeypatch.setattr(
        "qualla.nansen.load_token_store",
        lambda: {"snapshots": {"WORLD": saved_snapshot}},
    )

    payload = api_onchain(
        "WORLD",
        refresh=True,
        chain="ethereum",
        token_address="0xattacker",
    )

    assert captured == {
        "collect_calls": 1,
        "retries": 1,
        "symbol": "WORLD",
        "chain": "ethereum",
        "token_address": "0xsaved",
    }
    assert payload["request"]["source_request_count"] == 10
    assert payload["request"]["credit_estimate"]["per_token_pro"] == 24
    assert payload["token"]["identity"]["name"] == "World"


def test_ui_onchain_refresh_collects_token_dossier_for_exact_identity(monkeypatch) -> None:
    captured: dict[str, object] = {}
    token_snapshot = {
        "schema_version": "qualla-onchain-token.snapshot/v1",
        "symbol": "WORLD",
        "chain": "ethereum",
        "token_address": "0xtoken",
        "status": "available",
        "fetched_at": "2026-07-02T08:00:00Z",
        "request_count": 10,
        "token_information": {
            "name": "World",
            "symbol": "WORLD",
            "contract_address": "0xtoken",
            "token_details": {"total_supply": 1_000},
            "spot_metrics": {"total_holders": 10},
        },
        "flows": {},
    }

    class Client:
        configured = True

        def __init__(self, *, retries):
            captured["retries"] = retries

    monkeypatch.setattr("qualla.nansen.NansenClient", Client)

    def collect_token(symbol, *, chain, token_address, **kwargs):
        captured.update(symbol=symbol, chain=chain, token_address=token_address)
        return token_snapshot

    monkeypatch.setattr("qualla.nansen.collect_token_dossier", collect_token)
    monkeypatch.setattr(
        "qualla.nansen.load_token_store",
        lambda: {"snapshots": {"WORLD": token_snapshot}},
    )

    payload = api_onchain(
        "WORLD",
        refresh=True,
        chain="ethereum",
        token_address="0xtoken",
    )

    assert captured == {
        "retries": 1,
        "symbol": "WORLD",
        "chain": "ethereum",
        "token_address": "0xtoken",
    }
    assert payload["request"]["source_request_count"] == 10
    assert payload["token"]["identity"]["name"] == "World"
    assert payload["token_identity"]["required"] is False


def test_ui_auth_session_is_signed_and_expires(monkeypatch) -> None:
    monkeypatch.setattr(ui_server, "_SESSION_SECRET", b"test-session-secret")

    token = ui_server._issue_session_token(now=1_000, ttl_seconds=60)
    payload = token.rsplit(".", 1)[0]

    assert ui_server._valid_session_token(token, now=1_059)
    assert not ui_server._valid_session_token(token, now=1_060)
    assert not ui_server._valid_session_token(f"{payload}.{'0' * 64}", now=1_010)


def test_ui_auth_password_check_uses_configured_secret(monkeypatch) -> None:
    monkeypatch.setattr(ui_server, "_AUTH_PASSWORD", "desk-secret")

    assert ui_server.auth_enabled()
    assert ui_server._password_matches("desk-secret")
    assert not ui_server._password_matches("wrong-secret")


def test_ui_auth_requires_secrets_only_for_public_bind() -> None:
    assert not ui_server._public_bind("127.0.0.1")
    assert not ui_server._public_bind("::1")
    assert ui_server._public_bind("0.0.0.0")


def test_ui_positioning_endpoints_fail_soft_without_artifacts(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(ui_server, "LIVE_DATA_DIR", tmp_path)

    rankings = ui_server.api_positioning_rankings()
    assert rankings["available"] is False
    assert "rank" in rankings["message"]

    map_payload = ui_server.api_positioning_map("BTC")
    assert map_payload["available"] is False
    assert map_payload["coins"] == []

    flow = ui_server.api_positioning_flow()
    assert flow["available"] is False
    assert flow["coins"] == []

    calibration = ui_server.api_positioning_calibration()
    assert calibration["available"] is False


def test_ui_positioning_rankings_trims_rows_and_keeps_regime(monkeypatch, tmp_path) -> None:
    import json as _json

    monkeypatch.setattr(ui_server, "LIVE_DATA_DIR", tmp_path)
    base = tmp_path / "positioning"
    base.mkdir(parents=True)
    (base / "ranker_output.json").write_text(
        _json.dumps(
            {
                "generated_at": "2026-07-07T10:00:00+00:00",
                "rankings": [
                    {
                        "coin": "ZEC",
                        "direction": "long",
                        "conviction": 61.5,
                        "coverage": 0.9,
                        "top_factors": ["squeeze fuel [weak_hands=0.4]"],
                        "metrics": {"internal": "should not leak"},
                        "contributions": {"internal": "should not leak"},
                    }
                ],
                "regime": {"cap_alt_longs": True, "caveat": "thin sample"},
                "carry": {"ZEC": {"unwind_trigger": True}},
                "call_budget": {"hypertracker": {"used": 3, "limit": 50}},
            }
        ),
        encoding="utf-8",
    )

    payload = ui_server.api_positioning_rankings()

    assert payload["available"] is True
    row = payload["rankings"][0]
    assert row["coin"] == "ZEC"
    assert row["direction"] == "long"
    assert "metrics" not in row and "contributions" not in row
    assert payload["regime"]["cap_alt_longs"] is True
    assert payload["carry"]["ZEC"]["unwind_trigger"] is True


def test_ui_positioning_map_flags_stale_snapshots(monkeypatch, tmp_path) -> None:
    import json as _json

    monkeypatch.setattr(ui_server, "LIVE_DATA_DIR", tmp_path)
    maps_dir = tmp_path / "positioning" / "maps"
    maps_dir.mkdir(parents=True)
    old_stamp = (datetime.now(timezone.utc) - timedelta(hours=6)).isoformat()
    (maps_dir / "BTC.json").write_text(
        _json.dumps(
            {
                "coin": "BTC",
                "snapshot_at": old_stamp,
                "stale_after_minutes": 45,
                "mark_px": 64000.0,
                "layers": {},
                "readouts": {},
            }
        ),
        encoding="utf-8",
    )

    payload = ui_server.api_positioning_map("")

    assert payload["available"] is True
    assert payload["coin"] == "BTC"
    assert payload["coins"] == ["BTC"]
    assert payload["stale"] is True
    assert payload["map"]["mark_px"] == 64000.0
    assert payload["candles"] == []  # no candle CSVs in the temp data dir

    missing = ui_server.api_positioning_map("ETH")
    assert missing["available"] is False
    assert missing["coins"] == ["BTC"]


def test_ui_positioning_flow_defaults_to_first_mapped_coin(monkeypatch, tmp_path) -> None:
    import json as _json

    monkeypatch.setattr(ui_server, "LIVE_DATA_DIR", tmp_path)
    base = tmp_path / "positioning"
    base.mkdir(parents=True)
    (base / "flow_output.json").write_text(
        _json.dumps(
            {
                "generated_at": "2026-07-07T10:05:00+00:00",
                "cascade_ladders": {
                    "ETH": {"coin": "ETH", "mark_px": 3000.0, "down": {}, "up": {}},
                    "BTC": {"coin": "BTC", "mark_px": 64000.0, "down": {}, "up": {}},
                },
                "sweep_scenarios": {"BTC": [{"trigger_price": 63000.0, "side": "below"}]},
                "contagion": {"scenarios": [{"shock": -0.03, "breaching_accounts": 0}]},
            }
        ),
        encoding="utf-8",
    )

    payload = ui_server.api_positioning_flow()

    assert payload["available"] is True
    assert payload["coins"] == ["BTC", "ETH"]
    assert payload["coin"] == "BTC"
    assert payload["sweep_scenarios"][0]["trigger_price"] == 63000.0
    assert payload["contagion"]["scenarios"][0]["shock"] == -0.03

    eth = ui_server.api_positioning_flow("eth")
    assert eth["coin"] == "ETH"
    assert eth["sweep_scenarios"] == []


def test_ui_positioning_refresh_validates_kind_and_coalesces(monkeypatch) -> None:
    import pytest

    with pytest.raises(ValueError):
        ui_server.api_positioning_refresh("nonsense")

    # A run already in flight must not spawn a second worker thread.
    def _forbid_thread(*args, **kwargs):
        raise AssertionError("refresh should coalesce while running")

    with ui_server._positioning_refresh_lock:
        ui_server._positioning_refresh_state["running"] = True
        ui_server._positioning_refresh_state["kind"] = "rank"
    try:
        monkeypatch.setattr(ui_server.threading, "Thread", _forbid_thread)
        status = ui_server.api_positioning_refresh("flow")
        assert status["running"] is True
        assert status["kind"] == "rank"
    finally:
        with ui_server._positioning_refresh_lock:
            ui_server._positioning_refresh_state["running"] = False
            ui_server._positioning_refresh_state["kind"] = None


def test_ui_positioning_rank_prefers_live_scan_candidates(monkeypatch, tmp_path) -> None:
    live = tmp_path / "ui_live"
    live.mkdir(parents=True)
    monkeypatch.setattr(ui_server, "LIVE_REPORTS_DIR", live)

    # Without a live scan on disk, fall back to the repo reports dir.
    assert ui_server._positioning_reports_dir() == ui_server.PROJECT_ROOT / "reports"

    (live / "current_candidates.csv").write_text("coin,side\nZEC,long\n", encoding="utf-8")
    assert ui_server._positioning_reports_dir() == live


def test_ui_full_refresh_next_run_uses_zagreb_midnight(monkeypatch) -> None:
    monkeypatch.setattr(ui_server, "_FULL_REFRESH_TIME_LOCAL", "00:05")
    monkeypatch.setattr(ui_server, "_FULL_REFRESH_TIMEZONE", "Europe/Zagreb")

    before_midnight = datetime(2026, 7, 8, 21, 55, tzinfo=timezone.utc)
    assert ui_server._next_full_refresh_at(before_midnight) == datetime(
        2026, 7, 8, 22, 5, tzinfo=timezone.utc
    )

    after_midnight = datetime(2026, 7, 8, 22, 10, tzinfo=timezone.utc)
    assert ui_server._next_full_refresh_at(after_midnight) == datetime(
        2026, 7, 9, 22, 5, tzinfo=timezone.utc
    )


def test_ui_full_refresh_trigger_coalesces(monkeypatch) -> None:
    def _forbid_thread(*args, **kwargs):
        raise AssertionError("full refresh should coalesce while running")

    saved = ui_server._full_refresh_snapshot()
    with ui_server._full_refresh_lock:
        ui_server._full_refresh_state["running"] = True
        ui_server._full_refresh_state["reason"] = "scheduled"
        ui_server._full_refresh_state["step"] = "live scan"
    try:
        monkeypatch.setattr(ui_server.threading, "Thread", _forbid_thread)
        status = ui_server.trigger_full_refresh("manual")
        assert status["running"] is True
        assert status["reason"] == "scheduled"
        assert status["step"] == "live scan"
    finally:
        with ui_server._full_refresh_lock:
            ui_server._full_refresh_state.clear()
            ui_server._full_refresh_state.update(saved)

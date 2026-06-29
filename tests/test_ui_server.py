from __future__ import annotations

from qualla.ui_server import (
    STRATEGIES,
    api_chart,
    api_coins,
    api_evidence,
    api_evidence_leaderboard,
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


def test_ui_today_full_joins_hl_and_evidence_without_dropping_setups(monkeypatch) -> None:
    monkeypatch.setattr(ui_server, "trigger_live_refresh", lambda force=False: None)
    monkeypatch.setattr(
        ui_server,
        "_live_snapshot",
        lambda: {
            "candidates": [
                {"coin": "SOL", "side": "long", "hl": {"label": "Leader"}},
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
    assert payload["candidates"][0]["evidence"]["reading"] == "hold_or_pump"
    assert payload["candidates"][1]["evidence"] is None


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

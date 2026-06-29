from __future__ import annotations

import pandas as pd

from qualla.loss_control import (
    LossControlCostConfig,
    LossControlRule,
    simulate_trade_with_rule,
    summarize_loss_control,
)


def test_no_followthrough_rule_cuts_short_before_full_loss() -> None:
    candles = pd.DataFrame(
        [
            {"time": "2025-01-01", "open": 100.0, "high": 103.0, "low": 98.0, "close": 102.0, "volume": 1.0},
            {"time": "2025-01-02", "open": 102.0, "high": 111.0, "low": 101.0, "close": 110.0, "volume": 1.0},
        ]
    )
    trade = _trade_row(net_r=-1.0, exit_time="2025-01-02", exit=110.0)
    rule = LossControlRule(
        "no_0.5r_by_1b",
        "Exit if trade has not reached +0.5R by 1 bar",
        no_mfe_r=0.5,
        no_mfe_bars=1,
    )

    result = simulate_trade_with_rule(trade, candles, rule, LossControlCostConfig(fee_rate_bps=0.0, slippage_bps=0.0))

    assert result["rule_triggered"] is True
    assert result["exit_reason"] == "no_0.5r_by_1b"
    assert result["holding_bars"] == 1
    assert -0.25 < result["net_r"] < 0.0


def test_breakeven_rule_exits_after_short_reaches_one_r() -> None:
    candles = pd.DataFrame(
        [
            {"time": "2025-01-01", "open": 100.0, "high": 101.0, "low": 89.0, "close": 91.0, "volume": 1.0},
            {"time": "2025-01-02", "open": 91.0, "high": 100.5, "low": 90.0, "close": 99.0, "volume": 1.0},
            {"time": "2025-01-03", "open": 99.0, "high": 111.0, "low": 98.0, "close": 110.0, "volume": 1.0},
        ]
    )
    trade = _trade_row(net_r=-1.0, exit_time="2025-01-03", exit=110.0)
    rule = LossControlRule(
        "breakeven_after_1r",
        "After +1R, move stop to breakeven",
        activate_stop_after_r=1.0,
        activated_stop_r=0.0,
    )

    result = simulate_trade_with_rule(trade, candles, rule, LossControlCostConfig(fee_rate_bps=0.0, slippage_bps=0.0))

    assert result["rule_triggered"] is True
    assert result["exit_reason"] == "activated_stop_0r"
    assert result["exit"] == 100.0
    assert result["net_r"] == 0.0


def test_summary_includes_median_win_and_loss() -> None:
    frame = pd.DataFrame(
        [
            {"baseline_id": "x", "baseline_description": "x", "rule_id": "baseline", "rule_description": "b", "rule_triggered": False, "net_r": 2.0, "mfe_r": 2.5, "holding_bars": 3},
            {"baseline_id": "x", "baseline_description": "x", "rule_id": "baseline", "rule_description": "b", "rule_triggered": False, "net_r": 4.0, "mfe_r": 4.5, "holding_bars": 4},
            {"baseline_id": "x", "baseline_description": "x", "rule_id": "baseline", "rule_description": "b", "rule_triggered": False, "net_r": -1.0, "mfe_r": 0.2, "holding_bars": 1},
        ]
    )

    summary = summarize_loss_control(frame)

    row = summary.iloc[0]
    assert row["avg_win_r"] == 3.0
    assert row["median_win_r"] == 3.0
    assert row["avg_loss_r"] == -1.0
    assert row["median_loss_r"] == -1.0


def test_pilot_sizing_halves_unconfirmed_trade_result() -> None:
    candles = pd.DataFrame(
        [
            {"time": "2025-01-01", "open": 100.0, "high": 101.0, "low": 99.0, "close": 100.5, "volume": 1.0},
            {"time": "2025-01-02", "open": 100.5, "high": 110.0, "low": 100.0, "close": 110.0, "volume": 1.0},
        ]
    )
    trade = _trade_row(net_r=-1.0, exit_time="2025-01-02", exit=110.0)
    rule = LossControlRule(
        "pilot_half_confirm_0.5r_by_1b",
        "Half-size unless trade confirms with +0.5R by 1 bar",
        pilot_fraction=0.5,
        pilot_confirm_r=0.5,
        pilot_confirm_bars=1,
    )

    result = simulate_trade_with_rule(trade, candles, rule, LossControlCostConfig(fee_rate_bps=0.0, slippage_bps=0.0))

    assert result["rule_triggered"] is True
    assert result["net_r"] == -0.5
    assert str(result["exit_reason"]).startswith("pilot_unconfirmed_")


def test_retest_entry_requires_pullback_toward_short_stop() -> None:
    candles = pd.DataFrame(
        [
            {"time": "2025-01-01", "open": 100.0, "high": 101.0, "low": 95.0, "close": 96.0, "volume": 1.0},
            {"time": "2025-01-02", "open": 96.0, "high": 105.0, "low": 94.0, "close": 95.0, "volume": 1.0},
            {"time": "2025-01-03", "open": 95.0, "high": 96.0, "low": 80.0, "close": 82.0, "volume": 1.0},
        ]
    )
    trade = _trade_row(net_r=1.8, exit_time="2025-01-03", exit=82.0)
    rule = LossControlRule(
        "retest_entry_0.5r_within_2b",
        "Enter only on a 0.5R retest toward invalidation within 2 bars",
        retest_entry_r=0.5,
        retest_entry_bars=2,
    )

    result = simulate_trade_with_rule(trade, candles, rule, LossControlCostConfig(fee_rate_bps=0.0, slippage_bps=0.0))

    assert result["rule_triggered"] is True
    assert result["count_trade"] is True
    assert result["entry"] == 105.0
    assert result["net_r"] > trade["net_r"]


def _trade_row(net_r: float, exit_time: str, exit: float) -> pd.Series:
    return pd.Series(
        {
            "baseline_id": "test",
            "baseline_description": "test baseline",
            "coin": "TEST",
            "side": "short",
            "signal_time": "2024-12-31",
            "entry_time": "2025-01-01",
            "exit_time": exit_time,
            "entry": 100.0,
            "stop": 110.0,
            "exit": exit,
            "exit_reason": "stop",
            "gross_pct": net_r * 0.10,
            "net_pct": net_r * 0.10,
            "risk_pct": 0.10,
            "gross_r": net_r,
            "net_r": net_r,
            "funding_pct": 0.0,
            "cost_pct": 0.0,
            "holding_bars": 2,
            "mfe_r": 0.2,
            "mae_r": 1.0,
        }
    )

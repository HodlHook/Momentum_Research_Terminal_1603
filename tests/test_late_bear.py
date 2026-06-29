from __future__ import annotations

import numpy as np
import pandas as pd

from qualla.late_bear import (
    LateBearBacktestConfig,
    LateBearConfig,
    SizingConfig,
    detect_late_bear_ma_failure,
    detect_late_bear_short,
    run_late_bear_backtest,
)


def test_detects_permanent_bear_relief_rally_failure_watchlist() -> None:
    df = _permanent_bear_frame()
    context = pd.Series(
        {
            "dayNtlVlm": 100_000.0,
            "open_interest_notional": 200_000.0,
            "liquidity_score": 12.0,
        }
    )
    candidate = detect_late_bear_short(df, "BEAR", context=context)
    assert candidate is not None
    assert candidate.status == "watchlist"
    assert candidate.close < candidate.ma10 < candidate.ma20 < candidate.ma50 < candidate.ma100 < candidate.ma200
    assert candidate.bounce_pct >= 0.10
    assert candidate.ret_180d < -0.20
    assert "thin" in candidate.liquidity_warning


def test_late_bear_sizing_uses_smallest_cap() -> None:
    df = _permanent_bear_frame()
    context = pd.Series(
        {
            "dayNtlVlm": 100_000.0,
            "open_interest_notional": 200_000.0,
            "liquidity_score": 12.0,
        }
    )
    candidate = detect_late_bear_short(
        df,
        "BEAR",
        context=context,
        config=LateBearConfig(),
        sizing=SizingConfig(account_equity=100_000.0, risk_pct=0.005, max_day_volume_pct=0.01, max_open_interest_pct=0.02),
    )
    assert candidate is not None
    assert candidate.volume_cap_notional == 1_000.0
    assert candidate.oi_cap_notional == 4_000.0
    assert candidate.suggested_max_notional <= 1_000.0


def test_late_bear_backtest_enters_after_signal_without_lookahead() -> None:
    setup = _permanent_bear_frame()
    future = pd.DataFrame(
        [
            _bar("2025-08-14", 0.081, 0.082, 0.0785, 0.079),
            _bar("2025-08-15", 0.079, 0.080, 0.0520, 0.054),
        ]
    )
    candles = pd.concat([setup, future], ignore_index=True)
    trades = run_late_bear_backtest(
        candles,
        "BEAR",
        context=pd.Series({"dayNtlVlm": 1_000_000.0, "open_interest_notional": 1_000_000.0, "liquidity_score": 50.0}),
        backtest=LateBearBacktestConfig(target_r=2.0, max_hold_bars=5),
    )
    assert len(trades) >= 1
    trade = trades[-1]
    assert trade.entry_time > trade.signal_time
    assert trade.exit_reason == "target"
    assert trade.net_r > 1.5


def test_detects_10ma_failure_entry_setup() -> None:
    candidate = detect_late_bear_ma_failure(_ma10_failure_frame(), "BEAR")
    assert candidate is not None
    assert candidate.status == "ma10_fail"
    assert candidate.close < candidate.ma10 < candidate.ma20
    assert candidate.stop == candidate.ma20


def test_10ma_failure_backtest_can_invalidate_on_20ma_reclaim() -> None:
    setup = _ma10_failure_frame()
    future = pd.DataFrame(
        [
            _bar("2025-08-14", 0.083, 0.085, 0.081, 0.082),
            _bar("2025-08-15", 0.082, 0.096, 0.081, 0.095),
        ]
    )
    candles = pd.concat([setup, future], ignore_index=True)
    trades = run_late_bear_backtest(
        candles,
        "BEAR",
        backtest=LateBearBacktestConfig(
            enter_on="ma10_fail",
            stop_model="ma20_reclaim",
            target_r=2.0,
            max_hold_bars=5,
        ),
    )
    assert len(trades) >= 1
    trade = trades[-1]
    assert trade.entry_time > trade.signal_time
    assert trade.exit_reason == "ma20_reclaim"
    assert trade.net_r < 0


def test_late_bear_runner_takes_partial_and_trails_with_ma() -> None:
    setup = _permanent_bear_frame()
    future = pd.DataFrame(
        [
            _bar("2025-08-14", 0.081, 0.082, 0.0785, 0.079),
            _bar("2025-08-15", 0.079, 0.080, 0.0480, 0.051),
            _bar("2025-08-16", 0.051, 0.052, 0.0440, 0.045),
            _bar("2025-08-17", 0.045, 0.046, 0.0390, 0.040),
            _bar("2025-08-18", 0.040, 0.047, 0.0395, 0.046),
        ]
    )
    candles = pd.concat([setup, future], ignore_index=True)
    trades = run_late_bear_backtest(
        candles,
        "BEAR",
        context=pd.Series({"dayNtlVlm": 1_000_000.0, "open_interest_notional": 1_000_000.0, "liquidity_score": 50.0}),
        backtest=LateBearBacktestConfig(
            exit_model="runner",
            partial_r=2.0,
            partial_fraction=0.5,
            trail_ma=3,
            max_hold_bars=10,
        ),
    )
    assert len(trades) >= 1
    trade = trades[-1]
    assert trade.exit_model == "runner"
    assert trade.partial_exit_time is not None
    assert trade.partial_fraction == 0.5
    assert trade.exit_reason == "trail_3ma"
    assert trade.mfe_r > 3
    assert trade.net_r > 1.5


def _permanent_bear_frame() -> pd.DataFrame:
    trend = np.linspace(1.0, 0.10, 210).tolist()
    tail = [
        0.098,
        0.094,
        0.089,
        0.084,
        0.080,
        0.083,
        0.088,
        0.092,
        0.090,
        0.087,
        0.085,
        0.083,
        0.082,
        0.083,
        0.0812,
    ]
    closes = trend + tail
    rows = []
    times = pd.date_range("2025-01-01", periods=len(closes), freq="D", tz="UTC")
    for i, close in enumerate(closes):
        high = close * 1.035
        low = close * 0.965
        if i == len(trend) + 4:
            low = 0.079
        if i == len(trend) + 7:
            high = 0.095
        if i == len(closes) - 1:
            low = 0.0802
        rows.append(
            {
                "coin": "BEAR",
                "time": times[i],
                "open": close,
                "high": high,
                "low": low,
                "close": close,
                "volume": 1_000_000,
            }
        )
    return pd.DataFrame(rows)


def _ma10_failure_frame() -> pd.DataFrame:
    trend = np.linspace(1.0, 0.10, 210).tolist()
    tail = [
        0.098,
        0.094,
        0.089,
        0.084,
        0.080,
        0.083,
        0.088,
        0.092,
        0.091,
        0.090,
        0.089,
        0.089,
        0.089,
        0.089,
        0.083,
    ]
    closes = trend + tail
    rows = []
    times = pd.date_range("2025-01-01", periods=len(closes), freq="D", tz="UTC")
    for i, close in enumerate(closes):
        high = close * 1.035
        low = close * 0.965
        if i == len(trend) + 4:
            low = 0.079
        if i == len(trend) + 7:
            high = 0.095
        if i == len(closes) - 1:
            low = 0.082
        rows.append(
            {
                "coin": "BEAR",
                "time": times[i],
                "open": close,
                "high": high,
                "low": low,
                "close": close,
                "volume": 1_000_000,
            }
        )
    return pd.DataFrame(rows)


def _bar(date: str, open_: float, high: float, low: float, close: float) -> dict[str, object]:
    return {
        "coin": "BEAR",
        "time": pd.Timestamp(date, tz="UTC"),
        "open": open_,
        "high": high,
        "low": low,
        "close": close,
        "volume": 1_000_000,
    }

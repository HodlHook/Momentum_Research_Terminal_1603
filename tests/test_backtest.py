from __future__ import annotations

import pandas as pd

from qualla.backtest import run_backtest_for_coin
from qualla.config import BacktestConfig, SignalConfig
from tests.test_signals import _long_setup_frame


def test_backtest_enters_after_signal_and_includes_costs_and_funding() -> None:
    setup = _long_setup_frame()
    extra = pd.DataFrame(
        [
            _bar("2024-02-03", 131, 134, 130, 133),
            _bar("2024-02-04", 133, 140, 132, 139),
            _bar("2024-02-05", 139, 172, 138, 170),
        ]
    )
    candles = pd.concat([setup, extra], ignore_index=True)
    funding = pd.DataFrame(
        {
            "coin": ["TEST", "TEST", "TEST"],
            "time": pd.to_datetime(["2024-02-03", "2024-02-04", "2024-02-05"], utc=True),
            "funding_rate": [0.0001, 0.0001, 0.0001],
            "premium": [0.0, 0.0, 0.0],
        }
    )
    trades = run_backtest_for_coin(
        "TEST",
        candles,
        side="long",
        signal_config=SignalConfig(long_allowed_regimes=("unknown",), min_adr_pct=0.0),
        backtest_config=BacktestConfig(require_regime=False, fee_rate_bps=5, slippage_bps=5),
        latest_funding_rate=0.0,
        funding_history=funding,
    )
    assert len(trades) == 1
    trade = trades[0]
    assert trade.entry_time > trade.signal_time
    assert trade.exit_reason == "target"
    assert trade.cost_pct > 0
    assert trade.funding_pct < 0
    assert trade.net_r < trade.gross_r
    assert trade.funding_source == "history"


def test_home_run_exit_allows_partial_and_trailing_winner() -> None:
    setup = _long_setup_frame()
    trend = pd.DataFrame(
        [
            _bar("2024-02-03", 131, 134, 130, 133),
            _bar("2024-02-04", 133, 148, 132, 146),
            _bar("2024-02-05", 146, 156, 144, 154),
            _bar("2024-02-06", 154, 166, 153, 164),
            _bar("2024-02-07", 164, 176, 162, 174),
            _bar("2024-02-08", 174, 185, 172, 182),
            _bar("2024-02-09", 182, 188, 168, 169),
            _bar("2024-02-10", 169, 170, 150, 152),
        ]
    )
    candles = pd.concat([setup, trend], ignore_index=True)
    trades = run_backtest_for_coin(
        "TEST",
        candles,
        side="long",
        signal_config=SignalConfig(long_allowed_regimes=("unknown",), min_adr_pct=0.0),
        backtest_config=BacktestConfig(
            require_regime=False,
            exit_model="home_run",
            partial_r=2.0,
            partial_fraction=0.5,
            trail_ma=3,
            max_hold_bars=20,
        ),
    )
    assert len(trades) == 1
    trade = trades[0]
    assert trade.partial_exit_time is not None
    assert trade.partial_fraction == 0.5
    assert trade.mfe_r > 2
    assert trade.net_r > 1


def _bar(date: str, open_: float, high: float, low: float, close: float) -> dict[str, object]:
    return {
        "coin": "TEST",
        "time": pd.Timestamp(date, tz="UTC"),
        "open": open_,
        "high": high,
        "low": low,
        "close": close,
        "volume": 1_000_000,
    }

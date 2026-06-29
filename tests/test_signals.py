from __future__ import annotations

import math

import pandas as pd

from qualla.config import SignalConfig
from qualla.signals import detect_latest_setup


def test_detects_long_breakout_setup() -> None:
    df = _long_setup_frame()
    candidate = detect_latest_setup(df, "TEST", "long", config=SignalConfig(min_adr_pct=0.0))
    assert candidate is not None
    assert candidate.side == "long"
    assert candidate.trigger > candidate.stop
    assert candidate.target > candidate.trigger
    assert candidate.risk_reward > 1
    assert candidate.level_touches >= 2


def test_detects_short_breakdown_setup() -> None:
    df = _short_setup_frame()
    candidate = detect_latest_setup(df, "TEST", "short", config=SignalConfig(min_adr_pct=0.0))
    assert candidate is not None
    assert candidate.side == "short"
    assert candidate.trigger < candidate.stop
    assert candidate.target < candidate.trigger
    assert candidate.risk_reward > 1
    assert candidate.level_touches >= 2


def test_long_short_logic_is_mirrored() -> None:
    config = SignalConfig(min_adr_pct=0.0)
    long_candidate = detect_latest_setup(_long_setup_frame(), "LONG", "long", config=config)
    short_candidate = detect_latest_setup(_short_setup_frame(), "SHORT", "short", config=config)
    assert long_candidate is not None
    assert short_candidate is not None
    assert long_candidate.consolidation_bars == short_candidate.consolidation_bars
    assert long_candidate.level_touches == short_candidate.level_touches
    long_log_move = abs(math.log1p(long_candidate.first_leg_return))
    short_log_move = abs(math.log1p(short_candidate.first_leg_return))
    assert abs(long_log_move - short_log_move) < 0.03


def _long_setup_frame() -> pd.DataFrame:
    closes = [
        80,
        81,
        82,
        83,
        84,
        85,
        86,
        87,
        88,
        89,
        90,
        91,
        92,
        93,
        94,
        95,
        96,
        97,
        98,
        100,
        106,
        112,
        118,
        124,
        130,
        126,
        128,
        129,
        128,
        130,
        129,
        130,
        129,
    ]
    return _frame_from_closes(closes, resistance=132)


def _short_setup_frame() -> pd.DataFrame:
    closes = [
        150,
        149,
        148,
        147,
        146,
        145,
        144,
        143,
        142,
        141,
        140,
        139,
        138,
        137,
        136,
        135,
        134,
        133,
        132,
        130,
        124,
        118,
        112,
        106,
        100,
        104,
        102,
        101,
        102,
        100,
        101,
        100,
        101,
    ]
    return _frame_from_closes(closes, support=98)


def _frame_from_closes(
    closes: list[float],
    resistance: float | None = None,
    support: float | None = None,
) -> pd.DataFrame:
    rows = []
    times = pd.date_range("2024-01-01", periods=len(closes), freq="D", tz="UTC")
    for index, close in enumerate(closes):
        high = close * 1.01
        low = close * 0.99
        if resistance is not None and index >= len(closes) - 8:
            high = resistance if index in {len(closes) - 8, len(closes) - 4, len(closes) - 2} else min(resistance, close * 1.01)
            low = max(122, close * 0.99)
        if support is not None and index >= len(closes) - 8:
            low = support if index in {len(closes) - 8, len(closes) - 4, len(closes) - 2} else max(support, close * 0.99)
            high = min(108, close * 1.01)
        rows.append(
            {
                "coin": "TEST",
                "time": times[index],
                "open": close,
                "high": high,
                "low": low,
                "close": close,
                "volume": 1_000_000,
            }
        )
    return pd.DataFrame(rows)

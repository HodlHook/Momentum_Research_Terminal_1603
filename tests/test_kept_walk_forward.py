from __future__ import annotations

import pandas as pd

from qualla.kept_walk_forward import KeptWalkForwardConfig, summarize_frame, walk_forward_variant


def test_summarize_frame_includes_win_loss_medians() -> None:
    frame = pd.DataFrame({"net_r": [2.0, 4.0, -1.0, -0.5]})

    summary = summarize_frame(frame)

    assert summary["trades"] == 4
    assert summary["win_rate"] == 0.5
    assert summary["avg_win_r"] == 3.0
    assert summary["median_win_r"] == 3.0
    assert summary["avg_loss_r"] == -0.75
    assert summary["median_loss_r"] == -0.75


def test_walk_forward_variant_selects_only_after_passing_train_window() -> None:
    frame = pd.DataFrame(
        {
            "entry_time": pd.date_range("2025-01-01", periods=8, freq="30D", tz="UTC"),
            "net_r": [1.0, 1.2, 1.1, 1.3, -1.0, 2.0, 1.5, -0.5],
            "variant_id": ["v"] * 8,
            "family": ["f"] * 8,
            "variant_description": ["desc"] * 8,
        }
    )

    windows, trades = walk_forward_variant(
        frame,
        KeptWalkForwardConfig(train_days=90, test_days=60, min_train_trades=3, min_profit_factor=1.1),
    )

    assert not windows.empty
    assert windows["selected"].any()
    assert not trades.empty
    assert set(trades["variant_id"]) == {"v"}

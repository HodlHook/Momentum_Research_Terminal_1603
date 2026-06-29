from __future__ import annotations

from datetime import timedelta

import numpy as np
import pandas as pd

from qualla.evidence.candle_backtest import evaluate_candle_evidence_cohort


def test_candle_evidence_backtest_generates_chronological_oos_predictions() -> None:
    frame = _synthetic_cohort(180)

    predictions, summary, folds = evaluate_candle_evidence_cohort(
        frame,
        cohort_name="synthetic",
        folds=4,
        inner_folds=3,
        bucket_count=3,
        minimum_calibration_rows=10,
        selection_fraction=0.20,
        embargo=timedelta(days=1),
    )

    assert 0 < len(predictions) < len(frame)
    assert predictions[["coin", "signal_time"]].duplicated().sum() == 0
    assert set(summary["model"]) >= {
        "base_rate",
        "setup_score",
        "overhead_supply",
        "combined_candle",
    }
    assert (folds["train_end_at"] < folds["test_start_at"]).all()
    assert folds["purged_count"].gt(0).all()
    assert folds.loc[folds["model"].eq("combined_candle"), "mapping_rows"].gt(0).all()

    indexed = summary.set_index("model")
    assert (
        indexed.loc["overhead_supply", "brier_score"]
        < indexed.loc["base_rate", "brier_score"]
    )
    assert indexed.loc["overhead_supply", "selected_expectancy_r"] > 0.0


def _synthetic_cohort(count: int) -> pd.DataFrame:
    evaluation_at = pd.date_range("2020-01-01", periods=count, freq="7D", tz="UTC")
    signal = np.sin(np.arange(count) * 0.73)
    outcome = (signal > 0.0).astype(int)
    status = np.where(np.arange(count) % 17 == 0, "unavailable", "available")
    available_score = np.where(status == "available", signal, np.nan)
    return pd.DataFrame(
        {
            "coin": [f"C{index:03d}" for index in range(count)],
            "signal_time": evaluation_at - pd.Timedelta(days=1),
            "evaluation_at": evaluation_at,
            "entry_time": evaluation_at + pd.Timedelta(days=1),
            "exit_time": evaluation_at + pd.Timedelta(days=8),
            "outcome_at": evaluation_at + pd.Timedelta(days=8),
            "setup_score": np.cos(np.arange(count) * 0.11),
            "net_r": np.where(outcome == 1, 1.5, -1.0),
            "outcome": outcome,
            "relative_strength_score": available_score,
            "relative_strength_status": status,
            "relative_strength_mask": "core-v1",
            "relative_strength_quality": np.where(status == "available", 1.0, 0.0),
            "bounce_quality_score": available_score,
            "bounce_quality_status": status,
            "bounce_quality_mask": "full-v1",
            "bounce_quality_quality": np.where(status == "available", 1.0, 0.0),
            "overhead_supply_score": available_score,
            "overhead_supply_status": status,
            "overhead_supply_mask": "full-v1",
            "overhead_supply_quality": np.where(status == "available", 1.0, 0.0),
        }
    )

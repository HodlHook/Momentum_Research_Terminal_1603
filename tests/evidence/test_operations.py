from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from qualla.evidence.operations import (
    build_candidate_calibration,
    build_target_before_stop_dataset,
    calibration_status,
)


def test_outcome_builder_enforces_horizon_geometry_and_label_cutoffs(
    tmp_path: Path,
) -> None:
    trades = tmp_path / "trades.csv"
    output = tmp_path / "outcomes.csv"
    pd.DataFrame(
        [
            _trade("SOL", "target", "2025-01-01", "2025-01-05", 4),
            _trade("ETH", "stop", "2025-01-02", "2025-01-07", 5),
            _trade("BTC", "time", "2025-01-03", "2025-01-23", 20),
            _trade("DOGE", "target", "2025-01-04", "2025-01-25", 21),
        ]
    ).to_csv(trades, index=False)

    result = build_target_before_stop_dataset(
        trades,
        output,
        setup_side="short",
        market_regime="bear",
        outcome_version="target-before-stop-20d/v1",
        maximum_horizon_bars=20,
    )
    frame = pd.read_csv(output)

    assert result["rows"] == 3
    assert frame.set_index("coin")["outcome"].to_dict() == {
        "BTC": 0,
        "ETH": 0,
        "SOL": 1,
    }
    assert frame["evaluation_at"].str.endswith("23:59:59.999000+00:00").all()
    assert frame["outcome_at"].str.endswith("23:59:59.999000+00:00").all()
    assert set(frame["positive_outcome"]) == {"setup_target_reached_before_stop"}


def test_candidate_result_reports_quality_gates_not_only_sample_gates(
    tmp_path: Path,
) -> None:
    dataset = tmp_path / "observations.csv"
    database = tmp_path / "evidence.sqlite3"
    evaluation_at = pd.date_range("2025-01-01", periods=300, freq="D", tz="UTC")
    score = pd.Series(range(300), dtype=float) / 150.0 - 1.0
    pd.DataFrame(
        {
            "evaluation_at": evaluation_at,
            "outcome_at": evaluation_at + pd.Timedelta(days=2),
            "outcome": (score > -0.05).astype(int),
        }
    ).to_csv(dataset, index=False)

    result = build_candidate_calibration(
        database,
        dataset=dataset,
        module_id="base",
        calibration_as_of=datetime(2026, 1, 1, tzinfo=UTC),
        calibration_version="unstable-base/v1",
        strategy_id="live_scan",
        strategy_version="live_scan",
        setup_side="short",
        outcome_version="target-before-stop-20d/v1",
        data_mode="reconciled_research",
        folds=3,
    )

    assert result["sample_gates_passed"] is True
    assert result["release_eligible"] is False
    assert result["production_gate_failures"]
    status = calibration_status(database)
    assert status["status"] == "not_released"
    assert status["active_releases"] == 0
    assert status["artifacts"][0]["production_gate_failures"]


def _trade(
    coin: str,
    exit_reason: str,
    signal_time: str,
    exit_time: str,
    holding_bars: int,
) -> dict[str, object]:
    return {
        "coin": coin,
        "side": "short",
        "signal_time": signal_time,
        "exit_time": exit_time,
        "exit_reason": exit_reason,
        "entry": 100.0,
        "stop": 110.0,
        "target": 80.0,
        "holding_bars": holding_bars,
        "regime": "bear",
    }

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
import pytest

from qualla.evidence.calibration import (
    calibration_report,
    fit_base_rate_artifact,
    fit_module_calibration,
    prepare_observations,
    shrunk_bucket_probability,
    walk_forward_folds,
)
from qualla.evidence.queries import BaseRateQuery, CalibrationQuery
from qualla.evidence.repositories import SQLiteCalibrationRepository
from qualla.evidence.storage import EvidenceStore, ImmutableEnvelopeConflict


UTC = timezone.utc
PUBLISHED_AT = datetime(2026, 1, 1, tzinfo=UTC)
COMPATIBILITY = {
    "strategy_id": "late_bear",
    "strategy_version": "late-bear/v1",
    "setup_side": "short",
    "outcome_version": "late-bear-outcome/v1",
    "data_mode": "reconciled_research",
}
MODULE_COMPATIBILITY = {
    **COMPATIBILITY,
    "module_id": "hyperliquid.bounce_quality.v1",
    "module_version": "1.0.0",
    "feature_version": "bq-v1",
    "feature_mask": "full-v1",
    "analysis_interval": "4h",
}


def test_walk_forward_is_chronological_and_purges_overlapping_outcomes() -> None:
    prepared = prepare_observations(_observations(20))
    folds = walk_forward_folds(prepared, folds=3, embargo=timedelta(days=1))

    assert len(folds) == 3
    for fold in folds:
        train = prepared.iloc[list(fold.train_indices)]
        test = prepared.iloc[list(fold.test_indices)]
        assert (train["evaluation_at"] < test["evaluation_at"].min()).all()
        assert (train["outcome_at"] < test["evaluation_at"].min() - timedelta(days=1)).all()
        assert fold.purged_count > 0


def test_module_calibration_uses_shrunk_buckets_and_persists_immutable_artifact(
    tmp_path: pytest.TempPathFactory,
) -> None:
    artifact = fit_module_calibration(
        _observations(36),
        calibration_version="bounce-quality-cal/v1",
        compatibility=MODULE_COMPATIBILITY,
        folds=4,
        bucket_count=4,
        embargo=timedelta(days=1),
        publication_status="production",
        published_at=PUBLISHED_AT,
    )

    assert artifact.calibration_status.value == "walk_forward_calibrated"
    assert artifact.report["out_of_sample_size"] > 0
    assert artifact.log_likelihood_ratio(0.9) > artifact.log_likelihood_ratio(-0.9)
    assert artifact.failure_probability_for_score(0.9) > artifact.base_failure_probability
    assert artifact.buckets[-1].failure_probability < 1.0
    with pytest.raises(TypeError):
        artifact.report["brier_score"] = 0.0  # type: ignore[index]

    store = EvidenceStore(tmp_path / "evidence.sqlite3")
    first_hash = artifact.persist(store)
    assert artifact.persist(store) == first_hash
    payload = artifact.to_payload()
    payload["reliability"] = 0.01
    with pytest.raises(ImmutableEnvelopeConflict):
        store.put_calibration_artifact(payload)

    selected = SQLiteCalibrationRepository(store).module_artifact(
        CalibrationQuery(
            module_id="hyperliquid.bounce_quality.v1",
            module_version="1.0.0",
            feature_version="bq-v1",
            feature_mask="full-v1",
            strategy_id="late_bear",
            strategy_version="late-bear/v1",
            setup_side="short",
            outcome_version="late-bear-outcome/v1",
            data_mode="reconciled_research",
            calibration_as_of=PUBLISHED_AT + timedelta(seconds=1),
            analysis_interval="4h",
        )
    )
    assert selected is not None
    assert selected["calibration_version"] == "bounce-quality-cal/v1"


def test_base_rate_is_walk_forward_and_resolves_through_public_storage_api(
    tmp_path: pytest.TempPathFactory,
) -> None:
    artifact = fit_base_rate_artifact(
        _observations(30),
        calibration_version="late-bear-base/v1",
        compatibility=COMPATIBILITY,
        folds=3,
        embargo=timedelta(days=1),
        publication_status="production",
        published_at=PUBLISHED_AT,
    )

    assert 0.0 < artifact.failure_probability < 1.0
    assert artifact.report["out_of_sample_size"] > 0
    assert artifact.artifact_hash

    store = EvidenceStore(tmp_path / "evidence.sqlite3")
    artifact.persist(store)
    selected = SQLiteCalibrationRepository(store).base_rate(
        BaseRateQuery(
            strategy_id="late_bear",
            strategy_version="late-bear/v1",
            setup_side="short",
            outcome_version="late-bear-outcome/v1",
            data_mode="reconciled_research",
            calibration_as_of=PUBLISHED_AT + timedelta(seconds=1),
        )
    )
    assert selected is not None
    assert selected["failure_probability"] == pytest.approx(artifact.failure_probability)


def test_shrinkage_and_reporting_metrics_are_explicit() -> None:
    assert shrunk_bucket_probability(1, 1, base_probability=0.5, prior_strength=20.0) == pytest.approx(
        11 / 21
    )
    report = calibration_report([0, 1, 1, 0], [0.1, 0.9, 0.8, 0.2], bins=2, top_fraction=0.5)

    assert report.brier_score == pytest.approx(0.025)
    assert report.expected_calibration_error == pytest.approx(0.15)
    assert report.log_loss > 0.0
    assert report.lift == pytest.approx(2.0)
    assert report.to_payload()["ece"] == pytest.approx(0.15)


def _observations(count: int) -> pd.DataFrame:
    evaluation_at = pd.date_range("2025-01-01", periods=count, freq="D", tz="UTC")
    score = np.linspace(-1.0, 1.0, count)
    return pd.DataFrame(
        {
            "evaluation_at": evaluation_at,
            "outcome_at": evaluation_at + pd.Timedelta(days=2),
            "failure_score": score,
            "outcome": (score > -0.05).astype(int),
        }
    )

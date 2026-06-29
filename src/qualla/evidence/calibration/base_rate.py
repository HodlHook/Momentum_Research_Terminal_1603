"""Chronological base-rate and module bucket calibration builders."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Iterable, Mapping

import numpy as np
import pandas as pd

from .common import (
    DEFAULT_BUCKET_PRIOR_STRENGTH,
    DEFAULT_PRIOR_ALPHA,
    DEFAULT_PRIOR_BETA,
    BaseRateArtifact,
    CalibrationArtifact,
    artifact_compatibility,
    beta_binomial_mean,
    calibration_reliability,
    fit_score_buckets,
    observation_input_hash,
    prediction_from_buckets,
    prepare_observations,
    release_eligible,
    require_compatibility,
    walk_forward_folds,
)
from .reporting import calibration_report


BASE_COMPATIBILITY_KEYS = (
    "strategy_id",
    "strategy_version",
    "setup_side",
    "outcome_version",
    "data_mode",
)
MODULE_COMPATIBILITY_KEYS = (
    "module_id",
    "module_version",
    "feature_version",
    "feature_mask",
) + BASE_COMPATIBILITY_KEYS


def fit_base_rate_artifact(
    observations: pd.DataFrame | Iterable[Mapping[str, Any]],
    *,
    calibration_version: str,
    compatibility: Mapping[str, Any],
    outcome_column: str = "outcome",
    evaluation_at_column: str = "evaluation_at",
    outcome_at_column: str = "outcome_at",
    folds: int = 5,
    embargo: timedelta | pd.Timedelta | str | int | float | None = None,
    min_train_size: int | None = None,
    prior_alpha: float = DEFAULT_PRIOR_ALPHA,
    prior_beta: float = DEFAULT_PRIOR_BETA,
    report_bins: int = 10,
    top_fraction: float = 0.2,
    publication_status: str = "candidate",
    published_at: datetime | None = None,
    minimum_samples: int = 1,
    minimum_effective_samples: float = 1.0,
    minimum_folds: int = 1,
) -> BaseRateArtifact:
    """Fit a Beta-binomial strategy base rate with purged OOS validation."""

    dimensions = require_compatibility(
        artifact_compatibility(compatibility), BASE_COMPATIBILITY_KEYS
    )
    prepared = prepare_observations(
        observations,
        outcome_column=outcome_column,
        evaluation_at_column=evaluation_at_column,
        outcome_at_column=outcome_at_column,
    )
    walk_forward = walk_forward_folds(
        prepared,
        folds=folds,
        embargo=embargo,
        min_train_size=min_train_size,
    )
    oos_outcomes, oos_predictions = _base_rate_oos(prepared, walk_forward, prior_alpha, prior_beta)
    report = calibration_report(
        oos_outcomes,
        oos_predictions,
        bins=report_bins,
        top_fraction=top_fraction,
    )
    total = len(prepared)
    successes = int(prepared["outcome"].sum())
    probability = beta_binomial_mean(
        successes,
        total,
        alpha=prior_alpha,
        beta=prior_beta,
    )
    effective = float(total)
    eligible = release_eligible(
        sample_size=total,
        effective_sample_size=effective,
        fold_count=sum(fold.train_size > 0 for fold in walk_forward),
        minimum_samples=minimum_samples,
        minimum_effective_samples=minimum_effective_samples,
        minimum_folds=minimum_folds,
    )
    _require_production_gate(publication_status, eligible)
    return BaseRateArtifact(
        artifact_id=calibration_version,
        calibration_version=calibration_version,
        failure_probability=probability,
        reliability=calibration_reliability(
            report.to_payload(), effective_sample_size=len(oos_outcomes)
        ),
        sample_size=total,
        effective_sample_size=effective,
        prior_alpha=prior_alpha,
        prior_beta=prior_beta,
        folds=walk_forward,
        report={
            **report.to_payload(),
            "out_of_sample_size": len(oos_outcomes),
            "release_eligible": eligible,
        },
        compatibility=dimensions,
        input_hash=observation_input_hash(prepared, include_score=False),
        publication_status=publication_status,
        published_at=published_at,
    )


def fit_module_calibration(
    observations: pd.DataFrame | Iterable[Mapping[str, Any]],
    *,
    calibration_version: str,
    compatibility: Mapping[str, Any],
    module_id: str | None = None,
    module_version: str | None = None,
    feature_version: str | None = None,
    feature_mask: str | None = None,
    score_column: str = "failure_score",
    outcome_column: str = "outcome",
    evaluation_at_column: str = "evaluation_at",
    outcome_at_column: str = "outcome_at",
    folds: int = 5,
    embargo: timedelta | pd.Timedelta | str | int | float | None = None,
    min_train_size: int | None = None,
    bucket_count: int = 5,
    prior_alpha: float = DEFAULT_PRIOR_ALPHA,
    prior_beta: float = DEFAULT_PRIOR_BETA,
    bucket_prior_strength: float = DEFAULT_BUCKET_PRIOR_STRENGTH,
    report_bins: int = 10,
    top_fraction: float = 0.2,
    publication_status: str = "candidate",
    published_at: datetime | None = None,
    minimum_samples: int = 1,
    minimum_effective_samples: float = 1.0,
    minimum_folds: int = 1,
) -> CalibrationArtifact:
    """Fit training-only score buckets and aggregate purged OOS predictions."""

    dimensions = artifact_compatibility(
        compatibility,
        module_id=module_id,
        module_version=module_version,
        feature_version=feature_version,
        feature_mask=feature_mask,
    )
    dimensions = require_compatibility(dimensions, MODULE_COMPATIBILITY_KEYS)
    prepared = prepare_observations(
        observations,
        outcome_column=outcome_column,
        evaluation_at_column=evaluation_at_column,
        outcome_at_column=outcome_at_column,
        score_column=score_column,
    )
    walk_forward = walk_forward_folds(
        prepared,
        folds=folds,
        embargo=embargo,
        min_train_size=min_train_size,
    )
    oos_outcomes, oos_predictions = _module_oos(
        prepared,
        walk_forward,
        bucket_count=bucket_count,
        prior_alpha=prior_alpha,
        prior_beta=prior_beta,
        bucket_prior_strength=bucket_prior_strength,
    )
    report = calibration_report(
        oos_outcomes,
        oos_predictions,
        bins=report_bins,
        top_fraction=top_fraction,
    )
    total = len(prepared)
    successes = int(prepared["outcome"].sum())
    base_probability = beta_binomial_mean(
        successes,
        total,
        alpha=prior_alpha,
        beta=prior_beta,
    )
    _, buckets = fit_score_buckets(
        prepared["score"].to_numpy(dtype=float),
        prepared["outcome"].to_numpy(dtype=int),
        bucket_count=bucket_count,
        base_probability=base_probability,
        prior_strength=bucket_prior_strength,
    )
    effective = float(total)
    eligible = release_eligible(
        sample_size=total,
        effective_sample_size=effective,
        fold_count=sum(fold.train_size > 0 for fold in walk_forward),
        minimum_samples=minimum_samples,
        minimum_effective_samples=minimum_effective_samples,
        minimum_folds=minimum_folds,
    )
    _require_production_gate(publication_status, eligible)
    return CalibrationArtifact(
        artifact_id=calibration_version,
        calibration_version=calibration_version,
        module_id=str(dimensions["module_id"]),
        module_version=str(dimensions["module_version"]),
        feature_version=str(dimensions["feature_version"]),
        feature_mask=str(dimensions["feature_mask"]),
        base_failure_probability=base_probability,
        reliability=calibration_reliability(
            report.to_payload(), effective_sample_size=len(oos_outcomes)
        ),
        sample_size=total,
        effective_sample_size=effective,
        bucket_prior_strength=bucket_prior_strength,
        buckets=buckets,
        folds=walk_forward,
        report={
            **report.to_payload(),
            "out_of_sample_size": len(oos_outcomes),
            "release_eligible": eligible,
            "base_prior": {"alpha": prior_alpha, "beta": prior_beta},
        },
        compatibility=dimensions,
        input_hash=observation_input_hash(prepared, include_score=True),
        publication_status=publication_status,
        published_at=published_at,
    )


def _base_rate_oos(
    observations: pd.DataFrame,
    folds: tuple[Any, ...],
    prior_alpha: float,
    prior_beta: float,
) -> tuple[np.ndarray, np.ndarray]:
    outcomes: list[float] = []
    predictions: list[float] = []
    for fold in folds:
        if not fold.train_indices:
            continue
        train = observations.iloc[list(fold.train_indices)]
        probability = beta_binomial_mean(
            int(train["outcome"].sum()),
            len(train),
            alpha=prior_alpha,
            beta=prior_beta,
        )
        test = observations.iloc[list(fold.test_indices)]
        outcomes.extend(test["outcome"].astype(float).tolist())
        predictions.extend([probability] * len(test))
    if not outcomes:
        raise ValueError("purged walk-forward folds produced no out-of-sample predictions")
    return np.asarray(outcomes, dtype=float), np.asarray(predictions, dtype=float)


def _module_oos(
    observations: pd.DataFrame,
    folds: tuple[Any, ...],
    *,
    bucket_count: int,
    prior_alpha: float,
    prior_beta: float,
    bucket_prior_strength: float,
) -> tuple[np.ndarray, np.ndarray]:
    outcomes: list[float] = []
    predictions: list[float] = []
    for fold in folds:
        if not fold.train_indices:
            continue
        train = observations.iloc[list(fold.train_indices)]
        base_probability = beta_binomial_mean(
            int(train["outcome"].sum()),
            len(train),
            alpha=prior_alpha,
            beta=prior_beta,
        )
        edges, buckets = fit_score_buckets(
            train["score"].to_numpy(dtype=float),
            train["outcome"].to_numpy(dtype=int),
            bucket_count=bucket_count,
            base_probability=base_probability,
            prior_strength=bucket_prior_strength,
        )
        test = observations.iloc[list(fold.test_indices)]
        outcomes.extend(test["outcome"].astype(float).tolist())
        predictions.extend(
            prediction_from_buckets(test["score"].to_numpy(dtype=float), edges, buckets).tolist()
        )
    if not outcomes:
        raise ValueError("purged walk-forward folds produced no out-of-sample predictions")
    return np.asarray(outcomes, dtype=float), np.asarray(predictions, dtype=float)


def _require_production_gate(publication_status: str, eligible: bool) -> None:
    if publication_status not in {"candidate", "production"}:
        raise ValueError("publication_status must be 'candidate' or 'production'")
    if publication_status == "production" and not eligible:
        raise ValueError("artifact fails the declared production release gates")


build_base_rate_artifact = fit_base_rate_artifact
build_module_artifact = fit_module_calibration
calibrate_base_rate = fit_base_rate_artifact
calibrate_module = fit_module_calibration


__all__ = [
    "BASE_COMPATIBILITY_KEYS",
    "MODULE_COMPATIBILITY_KEYS",
    "build_base_rate_artifact",
    "build_module_artifact",
    "calibrate_base_rate",
    "calibrate_module",
    "fit_base_rate_artifact",
    "fit_module_calibration",
]

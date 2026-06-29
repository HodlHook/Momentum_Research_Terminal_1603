"""Shared primitives for point-in-time evidence calibration.

The calibration package deliberately operates on already materialized research
frames.  It never reads repositories directly, which keeps training separate
from production evaluation and makes the resulting artifacts reproducible.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from types import MappingProxyType
from typing import Any, Iterable, Mapping, Sequence

import numpy as np
import pandas as pd

from ..contracts import CalibrationStatus
from ..hashing import hash_artifact


UTC = timezone.utc
CALIBRATION_SCHEMA_VERSION = "evidence-calibration/v1"
DEFAULT_PRIOR_ALPHA = 1.0
DEFAULT_PRIOR_BETA = 1.0
DEFAULT_BUCKET_PRIOR_STRENGTH = 20.0
DEFAULT_PROBABILITY_EPSILON = 0.000001


def _freeze(value: Any) -> Any:
    if isinstance(value, Mapping):
        return MappingProxyType({str(key): _freeze(item) for key, item in value.items()})
    if isinstance(value, (tuple, list)):
        return tuple(_freeze(item) for item in value)
    if isinstance(value, (set, frozenset)):
        return tuple(sorted((_freeze(item) for item in value), key=repr))
    return value


def _freeze_mapping(value: Mapping[str, Any] | None) -> Mapping[str, Any]:
    return _freeze(dict(value or {}))


def _utc(value: datetime, field_name: str) -> datetime:
    if not isinstance(value, datetime):
        raise TypeError(f"{field_name} must be a datetime")
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must be timezone-aware")
    if value.utcoffset() != timedelta(0):
        raise ValueError(f"{field_name} must be UTC")
    return value.astimezone(UTC)


def _finite(value: float | int, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float, np.number)):
        raise TypeError(f"{field_name} must be numeric")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{field_name} must be finite")
    return result


def _probability(value: float | int, field_name: str) -> float:
    result = _finite(value, field_name)
    if not 0.0 <= result <= 1.0:
        raise ValueError(f"{field_name} must be in [0, 1]")
    return result


def _plain_value(value: Any) -> Any:
    return getattr(value, "value", value)


def _timedelta(value: timedelta | pd.Timedelta | str | int | float | None) -> pd.Timedelta:
    if value is None:
        return pd.Timedelta(0)
    result = pd.Timedelta(value)
    if pd.isna(result) or result < pd.Timedelta(0):
        raise ValueError("embargo must be a non-negative duration")
    return result


def probability_clip(value: float, *, epsilon: float = DEFAULT_PROBABILITY_EPSILON) -> float:
    probability = _probability(value, "probability")
    if not 0.0 < epsilon < 0.5:
        raise ValueError("epsilon must be in (0, 0.5)")
    return min(max(probability, epsilon), 1.0 - epsilon)


def logit(value: float, *, epsilon: float = DEFAULT_PROBABILITY_EPSILON) -> float:
    probability = probability_clip(value, epsilon=epsilon)
    return math.log(probability / (1.0 - probability))


def beta_binomial_mean(
    successes: int | float,
    total: int | float,
    *,
    alpha: float = DEFAULT_PRIOR_ALPHA,
    beta: float = DEFAULT_PRIOR_BETA,
) -> float:
    """Return the posterior mean of a Bernoulli rate under a Beta prior."""

    successes_value = _finite(successes, "successes")
    total_value = _finite(total, "total")
    alpha_value = _finite(alpha, "alpha")
    beta_value = _finite(beta, "beta")
    if successes_value < 0.0 or total_value < 0.0 or successes_value > total_value:
        raise ValueError("successes must satisfy 0 <= successes <= total")
    if alpha_value <= 0.0 or beta_value <= 0.0:
        raise ValueError("alpha and beta must be positive")
    return (successes_value + alpha_value) / (total_value + alpha_value + beta_value)


def shrunk_bucket_probability(
    successes: int | float,
    total: int | float,
    *,
    base_probability: float,
    prior_strength: float = DEFAULT_BUCKET_PRIOR_STRENGTH,
) -> float:
    """Shrink a bucket rate toward the training-only base rate.

    ``prior_strength`` is the number of pseudo-observations assigned to the
    base rate.  This protects sparse score buckets without inventing outcomes.
    """

    base = _probability(base_probability, "base_probability")
    strength = _finite(prior_strength, "prior_strength")
    if strength <= 0.0:
        raise ValueError("prior_strength must be positive")
    return beta_binomial_mean(
        successes,
        total,
        alpha=base * strength,
        beta=(1.0 - base) * strength,
    )


@dataclass(frozen=True)
class WalkForwardFold:
    """One chronological hold-out fold, with overlapping labels removed."""

    number: int
    train_indices: tuple[int, ...]
    test_indices: tuple[int, ...]
    train_size: int
    test_size: int
    purged_count: int
    embargo_seconds: float
    train_end_at: datetime | None
    test_start_at: datetime
    test_end_at: datetime

    def __post_init__(self) -> None:
        if self.number < 1:
            raise ValueError("fold number must be positive")
        if self.train_size != len(self.train_indices):
            raise ValueError("train_size must equal the number of train_indices")
        if self.test_size != len(self.test_indices):
            raise ValueError("test_size must equal the number of test_indices")
        if self.test_size <= 0 or self.purged_count < 0:
            raise ValueError("fold sizes must be valid")
        if self.embargo_seconds < 0.0:
            raise ValueError("embargo_seconds must be non-negative")
        if self.train_end_at is not None:
            object.__setattr__(self, "train_end_at", _utc(self.train_end_at, "train_end_at"))
        object.__setattr__(self, "test_start_at", _utc(self.test_start_at, "test_start_at"))
        object.__setattr__(self, "test_end_at", _utc(self.test_end_at, "test_end_at"))
        if self.test_end_at < self.test_start_at:
            raise ValueError("test_end_at cannot precede test_start_at")

    def to_payload(self) -> dict[str, Any]:
        return {
            "number": self.number,
            "train_size": self.train_size,
            "test_size": self.test_size,
            "purged_count": self.purged_count,
            "embargo_seconds": self.embargo_seconds,
            "train_end_at": self.train_end_at,
            "test_start_at": self.test_start_at,
            "test_end_at": self.test_end_at,
        }


@dataclass(frozen=True)
class ScoreBucket:
    """A final, shrinkage-calibrated score interval in a module artifact."""

    index: int
    lower_bound: float | None
    upper_bound: float | None
    sample_size: int
    successes: int
    empirical_probability: float
    failure_probability: float
    effective_sample_size: float
    log_likelihood_ratio: float

    def __post_init__(self) -> None:
        if self.index < 0 or self.sample_size <= 0 or self.successes < 0:
            raise ValueError("bucket counts must be valid")
        if self.successes > self.sample_size:
            raise ValueError("bucket successes cannot exceed sample_size")
        lower = None if self.lower_bound is None else _finite(self.lower_bound, "lower_bound")
        upper = None if self.upper_bound is None else _finite(self.upper_bound, "upper_bound")
        if lower is not None and upper is not None and lower > upper:
            raise ValueError("lower_bound cannot exceed upper_bound")
        object.__setattr__(self, "lower_bound", lower)
        object.__setattr__(self, "upper_bound", upper)
        object.__setattr__(self, "empirical_probability", _probability(self.empirical_probability, "empirical_probability"))
        object.__setattr__(self, "failure_probability", _probability(self.failure_probability, "failure_probability"))
        effective = _finite(self.effective_sample_size, "effective_sample_size")
        if effective < 0.0:
            raise ValueError("effective_sample_size must be non-negative")
        object.__setattr__(self, "effective_sample_size", effective)
        object.__setattr__(self, "log_likelihood_ratio", _finite(self.log_likelihood_ratio, "log_likelihood_ratio"))

    def to_payload(self) -> dict[str, Any]:
        return {
            "index": self.index,
            "lower_bound": self.lower_bound,
            "upper_bound": self.upper_bound,
            "sample_size": self.sample_size,
            "successes": self.successes,
            "empirical_probability": self.empirical_probability,
            "failure_probability": self.failure_probability,
            "effective_sample_size": self.effective_sample_size,
            "log_likelihood_ratio": self.log_likelihood_ratio,
        }


@dataclass(frozen=True)
class BaseRateArtifact:
    """An immutable walk-forward base-rate calibration payload."""

    artifact_id: str
    calibration_version: str
    failure_probability: float
    reliability: float
    sample_size: int
    effective_sample_size: float
    prior_alpha: float
    prior_beta: float
    folds: tuple[WalkForwardFold, ...]
    report: Mapping[str, Any]
    compatibility: Mapping[str, Any]
    input_hash: str
    published_at: datetime | None = None
    publication_status: str = "candidate"
    status: CalibrationStatus | str = CalibrationStatus.WALK_FORWARD_CALIBRATED
    schema_version: str = CALIBRATION_SCHEMA_VERSION
    artifact_type: str = "base_rate"

    def __post_init__(self) -> None:
        _validate_artifact_identity(self.artifact_id, self.calibration_version, self.schema_version)
        if self.artifact_type != "base_rate":
            raise ValueError("base-rate artifacts must use artifact_type 'base_rate'")
        object.__setattr__(self, "failure_probability", _probability(self.failure_probability, "failure_probability"))
        object.__setattr__(self, "reliability", _probability(self.reliability, "reliability"))
        _validate_sample_sizes(self.sample_size, self.effective_sample_size)
        object.__setattr__(self, "prior_alpha", _positive(self.prior_alpha, "prior_alpha"))
        object.__setattr__(self, "prior_beta", _positive(self.prior_beta, "prior_beta"))
        object.__setattr__(self, "folds", tuple(self.folds))
        object.__setattr__(self, "report", _freeze_mapping(self.report))
        object.__setattr__(self, "compatibility", _freeze_mapping(self.compatibility))
        object.__setattr__(self, "input_hash", _nonempty(self.input_hash, "input_hash"))
        _validate_publication(self)

    @property
    def base_failure_probability(self) -> float:
        return self.failure_probability

    @property
    def calibration_status(self) -> CalibrationStatus:
        return CalibrationStatus(_plain_value(self.status))

    @property
    def artifact_hash(self) -> str:
        return hash_artifact(self.to_payload())

    def to_payload(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "artifact_id": self.artifact_id,
            "artifact_type": self.artifact_type,
            "calibration_version": self.calibration_version,
            "status": _plain_value(self.status),
            "publication_status": self.publication_status,
            "published_at": self.published_at,
            "failure_probability": self.failure_probability,
            "base_failure_probability": self.failure_probability,
            "reliability": self.reliability,
            "sample_size": self.sample_size,
            "effective_sample_size": self.effective_sample_size,
            "prior": {"alpha": self.prior_alpha, "beta": self.prior_beta},
            "folds": tuple(fold.to_payload() for fold in self.folds),
            "report": dict(self.report),
            "compatibility": dict(self.compatibility),
            "input_hash": self.input_hash,
        }

    as_dict = to_payload

    def persist(self, store: Any) -> str:
        """Persist through the public immutable evidence-storage API."""

        return store.put_calibration_artifact(self.to_payload(), artifact_type=self.artifact_type)


@dataclass(frozen=True)
class CalibrationArtifact:
    """An immutable module score-to-odds calibration artifact."""

    artifact_id: str
    calibration_version: str
    module_id: str
    module_version: str
    feature_version: str
    feature_mask: str
    base_failure_probability: float
    reliability: float
    sample_size: int
    effective_sample_size: float
    bucket_prior_strength: float
    buckets: tuple[ScoreBucket, ...]
    folds: tuple[WalkForwardFold, ...]
    report: Mapping[str, Any]
    compatibility: Mapping[str, Any]
    input_hash: str
    published_at: datetime | None = None
    publication_status: str = "candidate"
    status: CalibrationStatus | str = CalibrationStatus.WALK_FORWARD_CALIBRATED
    schema_version: str = CALIBRATION_SCHEMA_VERSION
    artifact_type: str = "module"

    def __post_init__(self) -> None:
        _validate_artifact_identity(self.artifact_id, self.calibration_version, self.schema_version)
        if self.artifact_type != "module":
            raise ValueError("module artifacts must use artifact_type 'module'")
        for field_name in ("module_id", "module_version", "feature_version", "feature_mask"):
            object.__setattr__(self, field_name, _nonempty(getattr(self, field_name), field_name))
        object.__setattr__(self, "base_failure_probability", _probability(self.base_failure_probability, "base_failure_probability"))
        object.__setattr__(self, "reliability", _probability(self.reliability, "reliability"))
        _validate_sample_sizes(self.sample_size, self.effective_sample_size)
        object.__setattr__(self, "bucket_prior_strength", _positive(self.bucket_prior_strength, "bucket_prior_strength"))
        buckets = tuple(self.buckets)
        if not buckets:
            raise ValueError("module calibration requires at least one score bucket")
        if tuple(bucket.index for bucket in buckets) != tuple(range(len(buckets))):
            raise ValueError("bucket indexes must be contiguous and start at zero")
        object.__setattr__(self, "buckets", buckets)
        object.__setattr__(self, "folds", tuple(self.folds))
        object.__setattr__(self, "report", _freeze_mapping(self.report))
        compatibility = dict(self.compatibility)
        for key in ("module_id", "module_version", "feature_version", "feature_mask"):
            if key in compatibility and _plain_value(compatibility[key]) != getattr(self, key):
                raise ValueError(f"compatibility {key} does not match artifact identity")
            compatibility.setdefault(key, getattr(self, key))
        object.__setattr__(self, "compatibility", _freeze_mapping(compatibility))
        object.__setattr__(self, "input_hash", _nonempty(self.input_hash, "input_hash"))
        _validate_publication(self)

    @property
    def calibration_status(self) -> CalibrationStatus:
        return CalibrationStatus(_plain_value(self.status))

    @property
    def artifact_hash(self) -> str:
        return hash_artifact(self.to_payload())

    def bucket_for_score(self, score: float | int) -> ScoreBucket:
        value = _finite(score, "score")
        for bucket in self.buckets:
            if bucket.upper_bound is None or value <= bucket.upper_bound:
                return bucket
        return self.buckets[-1]

    def failure_probability_for_score(self, score: float | int) -> float:
        return self.bucket_for_score(score).failure_probability

    def log_likelihood_ratio(self, score: float | int) -> float:
        return self.bucket_for_score(score).log_likelihood_ratio

    score_to_llr = log_likelihood_ratio
    predict_llr = log_likelihood_ratio

    def to_payload(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "artifact_id": self.artifact_id,
            "artifact_type": self.artifact_type,
            "module_id": self.module_id,
            "module_version": self.module_version,
            "feature_version": self.feature_version,
            "feature_mask": self.feature_mask,
            "calibration_version": self.calibration_version,
            "status": _plain_value(self.status),
            "publication_status": self.publication_status,
            "published_at": self.published_at,
            "base_failure_probability": self.base_failure_probability,
            "reliability": self.reliability,
            "sample_size": self.sample_size,
            "effective_sample_size": self.effective_sample_size,
            "bucket_prior_strength": self.bucket_prior_strength,
            "buckets": tuple(bucket.to_payload() for bucket in self.buckets),
            "folds": tuple(fold.to_payload() for fold in self.folds),
            "report": dict(self.report),
            "compatibility": dict(self.compatibility),
            "input_hash": self.input_hash,
        }

    as_dict = to_payload

    def persist(self, store: Any) -> str:
        """Persist through the public immutable evidence-storage API."""

        return store.put_calibration_artifact(self.to_payload(), artifact_type=self.artifact_type)


def prepare_observations(
    observations: pd.DataFrame | Iterable[Mapping[str, Any]],
    *,
    outcome_column: str = "outcome",
    evaluation_at_column: str = "evaluation_at",
    outcome_at_column: str = "outcome_at",
    score_column: str | None = None,
) -> pd.DataFrame:
    """Validate and stably order labelled observations for calibration.

    ``outcome_at`` is mandatory.  Treating a label as known at its setup time
    would make it impossible to purge overlapping outcome windows safely.
    """

    frame = observations.copy(deep=True) if isinstance(observations, pd.DataFrame) else pd.DataFrame(list(observations))
    required = [outcome_column, evaluation_at_column, outcome_at_column]
    if score_column is not None:
        required.append(score_column)
    missing = [name for name in required if name not in frame.columns]
    if missing:
        raise ValueError(f"calibration observations are missing columns: {', '.join(missing)}")
    if frame.empty:
        raise ValueError("calibration observations cannot be empty")

    result = pd.DataFrame(
        {
            "outcome": pd.to_numeric(frame[outcome_column], errors="coerce"),
            "evaluation_at": pd.to_datetime(frame[evaluation_at_column], utc=True, errors="coerce"),
            "outcome_at": pd.to_datetime(frame[outcome_at_column], utc=True, errors="coerce"),
            "_input_index": np.arange(len(frame), dtype=int),
        }
    )
    if score_column is not None:
        result["score"] = pd.to_numeric(frame[score_column], errors="coerce")
    if result[["outcome", "evaluation_at", "outcome_at"]].isna().any().any():
        raise ValueError("outcome, evaluation_at, and outcome_at must be present and parseable")
    if not result["outcome"].isin((0, 1)).all():
        raise ValueError("outcome values must be binary 0 or 1")
    if (result["outcome_at"] < result["evaluation_at"]).any():
        raise ValueError("outcome_at cannot precede evaluation_at")
    if score_column is not None:
        score_values = result["score"].to_numpy(dtype=float)
        if not np.isfinite(score_values).all():
            raise ValueError("score values must be finite")
    return result.sort_values(
        ["evaluation_at", "outcome_at", "_input_index"], kind="mergesort"
    ).reset_index(drop=True)


def walk_forward_folds(
    observations: pd.DataFrame,
    *,
    folds: int = 5,
    embargo: timedelta | pd.Timedelta | str | int | float | None = None,
    min_train_size: int | None = None,
) -> tuple[WalkForwardFold, ...]:
    """Create chronological folds and purge labels overlapping each test block.

    The input must come from :func:`prepare_observations`.  Every training row
    has an ``outcome_at`` strictly earlier than ``test_start - embargo``.
    """

    expected = {"outcome", "evaluation_at", "outcome_at", "_input_index"}
    if not expected.issubset(observations.columns):
        raise ValueError("observations must be prepared with prepare_observations")
    if folds < 1:
        raise ValueError("folds must be positive")
    if min_train_size is not None and min_train_size < 1:
        raise ValueError("min_train_size must be positive")
    embargo_delta = _timedelta(embargo)
    frame = observations.sort_values(
        ["evaluation_at", "outcome_at", "_input_index"], kind="mergesort"
    ).reset_index(drop=True)
    group_positions = tuple(
        tuple(int(index) for index in indexes)
        for _, indexes in frame.groupby("evaluation_at", sort=True).groups.items()
    )
    if len(group_positions) < 2:
        raise ValueError("walk-forward calibration requires at least two evaluation times")
    if folds >= len(group_positions):
        raise ValueError("folds must be smaller than the number of evaluation times")

    if min_train_size is None:
        initial_groups = max(1, len(group_positions) // (folds + 1))
    else:
        initial_groups = 0
        accumulated = 0
        for positions in group_positions:
            accumulated += len(positions)
            initial_groups += 1
            if accumulated >= min_train_size:
                break
    remaining_groups = len(group_positions) - initial_groups
    if remaining_groups < folds:
        raise ValueError("not enough chronology remains after the initial training window")

    grouped_tests = np.array_split(np.arange(initial_groups, len(group_positions)), folds)
    result: list[WalkForwardFold] = []
    evaluation = frame["evaluation_at"]
    outcome_at = frame["outcome_at"]
    for number, test_groups in enumerate(grouped_tests, start=1):
        test_indices = tuple(
            index
            for group_index in test_groups.tolist()
            for index in group_positions[int(group_index)]
        )
        test_start = evaluation.iloc[test_indices[0]]
        test_end = evaluation.iloc[test_indices[-1]]
        candidates = np.arange(test_indices[0], dtype=int)
        cutoff = test_start - embargo_delta
        retained = tuple(int(index) for index in candidates if outcome_at.iloc[index] < cutoff)
        train_end = evaluation.iloc[retained[-1]].to_pydatetime() if retained else None
        result.append(
            WalkForwardFold(
                number=number,
                train_indices=retained,
                test_indices=test_indices,
                train_size=len(retained),
                test_size=len(test_indices),
                purged_count=int(len(candidates) - len(retained)),
                embargo_seconds=float(embargo_delta.total_seconds()),
                train_end_at=train_end,
                test_start_at=test_start.to_pydatetime(),
                test_end_at=test_end.to_pydatetime(),
            )
        )
    return tuple(result)


chronological_walk_forward = walk_forward_folds


def score_bucket_edges(scores: Sequence[float] | np.ndarray, *, bucket_count: int) -> tuple[float, ...]:
    if bucket_count < 1:
        raise ValueError("bucket_count must be positive")
    values = np.asarray(scores, dtype=float)
    if values.size == 0 or not np.isfinite(values).all():
        raise ValueError("scores must contain at least one finite value")
    if bucket_count == 1:
        return ()
    quantiles = np.linspace(0.0, 1.0, bucket_count + 1)[1:-1]
    edges = np.quantile(values, quantiles, method="linear")
    return tuple(float(value) for value in np.unique(edges))


def score_bucket_indices(scores: Sequence[float] | np.ndarray, edges: Sequence[float]) -> np.ndarray:
    values = np.asarray(scores, dtype=float)
    if values.ndim != 1 or values.size == 0 or not np.isfinite(values).all():
        raise ValueError("scores must be a one-dimensional finite sequence")
    edge_values = np.asarray(edges, dtype=float)
    if edge_values.ndim != 1 or not np.isfinite(edge_values).all():
        raise ValueError("edges must be a finite sequence")
    if edge_values.size and not np.all(np.diff(edge_values) > 0.0):
        raise ValueError("score bucket edges must be strictly increasing")
    return np.searchsorted(edge_values, values, side="right")


def fit_score_buckets(
    scores: Sequence[float] | np.ndarray,
    outcomes: Sequence[int | float] | np.ndarray,
    *,
    bucket_count: int,
    base_probability: float,
    prior_strength: float = DEFAULT_BUCKET_PRIOR_STRENGTH,
) -> tuple[tuple[float, ...], tuple[ScoreBucket, ...]]:
    """Fit deterministic quantile buckets using only the supplied training set."""

    score_values = np.asarray(scores, dtype=float)
    outcome_values = np.asarray(outcomes, dtype=float)
    if score_values.ndim != 1 or outcome_values.ndim != 1 or len(score_values) != len(outcome_values):
        raise ValueError("scores and outcomes must be equally sized one-dimensional sequences")
    if len(score_values) == 0 or not np.isfinite(score_values).all() or not np.isfinite(outcome_values).all():
        raise ValueError("scores and outcomes must be finite and non-empty")
    if not np.isin(outcome_values, (0.0, 1.0)).all():
        raise ValueError("outcomes must be binary 0 or 1")
    base = _probability(base_probability, "base_probability")
    edges = score_bucket_edges(score_values, bucket_count=bucket_count)
    indexes = score_bucket_indices(score_values, edges)
    buckets: list[ScoreBucket] = []
    for index in range(len(edges) + 1):
        mask = indexes == index
        count = int(mask.sum())
        if count == 0:
            continue
        successes = int(outcome_values[mask].sum())
        probability = shrunk_bucket_probability(
            successes,
            count,
            base_probability=base,
            prior_strength=prior_strength,
        )
        buckets.append(
            ScoreBucket(
                index=len(buckets),
                lower_bound=None if index == 0 else float(edges[index - 1]),
                upper_bound=None if index == len(edges) else float(edges[index]),
                sample_size=count,
                successes=successes,
                empirical_probability=successes / count,
                failure_probability=probability,
                effective_sample_size=float(count),
                log_likelihood_ratio=logit(probability) - logit(base),
            )
        )
    # Empty buckets can only result from tied score boundaries.  Rebuild edges
    # from the surviving interval boundaries so prediction indexes remain exact.
    if len(buckets) != len(edges) + 1:
        rebuilt_edges = tuple(
            float(bucket.upper_bound)
            for bucket in buckets[:-1]
            if bucket.upper_bound is not None
        )
        return fit_score_buckets(
            score_values,
            outcome_values,
            bucket_count=len(rebuilt_edges) + 1,
            base_probability=base,
            prior_strength=prior_strength,
        )
    return edges, tuple(buckets)


def prediction_from_buckets(
    scores: Sequence[float] | np.ndarray,
    edges: Sequence[float],
    buckets: Sequence[ScoreBucket],
) -> np.ndarray:
    indexes = score_bucket_indices(scores, edges)
    if len(buckets) != len(edges) + 1:
        raise ValueError("buckets must match score edges")
    probabilities = np.asarray([bucket.failure_probability for bucket in buckets], dtype=float)
    return probabilities[indexes]


def observation_input_hash(observations: pd.DataFrame, *, include_score: bool) -> str:
    columns = ["evaluation_at", "outcome_at", "outcome"]
    if include_score:
        columns.append("score")
    records = []
    for row in observations.loc[:, columns].itertuples(index=False, name=None):
        record = {
            "evaluation_at": row[0].to_pydatetime(),
            "outcome_at": row[1].to_pydatetime(),
            "outcome": int(row[2]),
        }
        if include_score:
            record["score"] = float(row[3])
        records.append(record)
    return hash_artifact(tuple(records))


def artifact_compatibility(
    compatibility: Mapping[str, Any] | None = None,
    **dimensions: Any,
) -> Mapping[str, Any]:
    """Merge explicit compatibility dimensions without silently overwriting one."""

    merged = dict(compatibility or {})
    for key, value in dimensions.items():
        if value is None:
            continue
        if key in merged and _plain_value(merged[key]) != _plain_value(value):
            raise ValueError(f"conflicting compatibility value for {key}")
        merged[key] = value
    return _freeze_mapping(merged)


def require_compatibility(
    compatibility: Mapping[str, Any],
    required: Iterable[str],
) -> Mapping[str, Any]:
    missing = [key for key in required if compatibility.get(key) in {None, ""}]
    if missing:
        raise ValueError(f"artifact compatibility is missing: {', '.join(missing)}")
    return compatibility


def release_eligible(
    *,
    sample_size: int,
    effective_sample_size: float,
    fold_count: int,
    minimum_samples: int = 1,
    minimum_effective_samples: float = 1.0,
    minimum_folds: int = 1,
) -> bool:
    if minimum_samples < 1 or minimum_effective_samples <= 0.0 or minimum_folds < 1:
        raise ValueError("release minimums must be positive")
    return (
        sample_size >= minimum_samples
        and effective_sample_size >= minimum_effective_samples
        and fold_count >= minimum_folds
    )


def calibration_reliability(
    report: Mapping[str, Any],
    *,
    effective_sample_size: float,
    sample_scale: float = 100.0,
) -> float:
    """Conservative reliability from OOS calibration error and sample support."""

    size = _finite(effective_sample_size, "effective_sample_size")
    scale = _positive(sample_scale, "sample_scale")
    ece = _probability(float(report.get("expected_calibration_error", 1.0)), "expected_calibration_error")
    sample_credit = size / (size + scale)
    return min(max(math.sqrt(sample_credit) * (1.0 - ece), 0.0), 1.0)


def _validate_artifact_identity(artifact_id: str, calibration_version: str, schema_version: str) -> None:
    _nonempty(artifact_id, "artifact_id")
    _nonempty(calibration_version, "calibration_version")
    if schema_version != CALIBRATION_SCHEMA_VERSION:
        raise ValueError(f"schema_version must be {CALIBRATION_SCHEMA_VERSION!r}")


def _validate_sample_sizes(sample_size: int, effective_sample_size: float) -> None:
    if sample_size < 1:
        raise ValueError("sample_size must be positive")
    effective = _finite(effective_sample_size, "effective_sample_size")
    if effective <= 0.0 or effective > sample_size + 1e-9:
        raise ValueError("effective_sample_size must be in (0, sample_size]")


def _validate_publication(artifact: BaseRateArtifact | CalibrationArtifact) -> None:
    status = _plain_value(artifact.status)
    if status != CalibrationStatus.WALK_FORWARD_CALIBRATED.value:
        raise ValueError("calibration artifacts must be walk_forward_calibrated")
    if artifact.publication_status not in {"candidate", "production"}:
        raise ValueError("publication_status must be 'candidate' or 'production'")
    published_at = artifact.published_at
    if published_at is not None:
        object.__setattr__(artifact, "published_at", _utc(published_at, "published_at"))
    if artifact.publication_status == "production" and published_at is None:
        raise ValueError("production artifacts require published_at")


def _positive(value: float | int, field_name: str) -> float:
    result = _finite(value, field_name)
    if result <= 0.0:
        raise ValueError(f"{field_name} must be positive")
    return result


def _nonempty(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} is required")
    return value


__all__ = [
    "CALIBRATION_SCHEMA_VERSION",
    "DEFAULT_BUCKET_PRIOR_STRENGTH",
    "DEFAULT_PRIOR_ALPHA",
    "DEFAULT_PRIOR_BETA",
    "BaseRateArtifact",
    "CalibrationArtifact",
    "ScoreBucket",
    "WalkForwardFold",
    "artifact_compatibility",
    "beta_binomial_mean",
    "calibration_reliability",
    "chronological_walk_forward",
    "fit_score_buckets",
    "logit",
    "observation_input_hash",
    "prediction_from_buckets",
    "prepare_observations",
    "probability_clip",
    "release_eligible",
    "require_compatibility",
    "score_bucket_edges",
    "score_bucket_indices",
    "shrunk_bucket_probability",
    "walk_forward_folds",
]

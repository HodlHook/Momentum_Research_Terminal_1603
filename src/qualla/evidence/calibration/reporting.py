"""Out-of-sample calibration metrics and compact, serializable reports."""

from __future__ import annotations

import math
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Iterable, Sequence

import numpy as np

from .common import DEFAULT_PROBABILITY_EPSILON, probability_clip


def _arrays(
    outcomes: Sequence[int | float] | np.ndarray,
    probabilities: Sequence[float] | np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    observed = np.asarray(outcomes, dtype=float)
    predicted = np.asarray(probabilities, dtype=float)
    if observed.ndim != 1 or predicted.ndim != 1 or len(observed) != len(predicted):
        raise ValueError("outcomes and probabilities must be equally sized one-dimensional sequences")
    if len(observed) == 0 or not np.isfinite(observed).all() or not np.isfinite(predicted).all():
        raise ValueError("outcomes and probabilities must be finite and non-empty")
    if not np.isin(observed, (0.0, 1.0)).all():
        raise ValueError("outcomes must be binary 0 or 1")
    if ((predicted < 0.0) | (predicted > 1.0)).any():
        raise ValueError("probabilities must be in [0, 1]")
    return observed, predicted


def brier_score(
    outcomes: Sequence[int | float] | np.ndarray,
    probabilities: Sequence[float] | np.ndarray,
) -> float:
    observed, predicted = _arrays(outcomes, probabilities)
    return float(np.mean(np.square(predicted - observed)))


def log_loss(
    outcomes: Sequence[int | float] | np.ndarray,
    probabilities: Sequence[float] | np.ndarray,
    *,
    epsilon: float = DEFAULT_PROBABILITY_EPSILON,
) -> float:
    observed, predicted = _arrays(outcomes, probabilities)
    clipped = np.clip(predicted, epsilon, 1.0 - epsilon)
    return float(-np.mean(observed * np.log(clipped) + (1.0 - observed) * np.log(1.0 - clipped)))


@dataclass(frozen=True)
class CalibrationBin:
    lower_probability: float
    upper_probability: float
    sample_size: int
    mean_prediction: float | None
    observed_rate: float | None
    calibration_gap: float | None
    lift: float | None

    def to_payload(self) -> dict[str, Any]:
        return {
            "lower_probability": self.lower_probability,
            "upper_probability": self.upper_probability,
            "sample_size": self.sample_size,
            "mean_prediction": self.mean_prediction,
            "observed_rate": self.observed_rate,
            "calibration_gap": self.calibration_gap,
            "lift": self.lift,
        }


@dataclass(frozen=True)
class CalibrationReport:
    sample_size: int
    brier_score: float
    log_loss: float
    expected_calibration_error: float
    mean_prediction: float
    observed_rate: float
    lift: float | None
    top_fraction: float
    top_sample_size: int
    top_observed_rate: float
    bins: tuple[CalibrationBin, ...]

    @property
    def ece(self) -> float:
        return self.expected_calibration_error

    @property
    def top_lift(self) -> float | None:
        return self.lift

    def to_payload(self) -> dict[str, Any]:
        return {
            "sample_size": self.sample_size,
            "brier_score": self.brier_score,
            "log_loss": self.log_loss,
            "expected_calibration_error": self.expected_calibration_error,
            "ece": self.expected_calibration_error,
            "mean_prediction": self.mean_prediction,
            "observed_rate": self.observed_rate,
            "lift": self.lift,
            "top_fraction": self.top_fraction,
            "top_sample_size": self.top_sample_size,
            "top_observed_rate": self.top_observed_rate,
            "bins": tuple(item.to_payload() for item in self.bins),
        }

    as_dict = to_payload


def expected_calibration_error(
    outcomes: Sequence[int | float] | np.ndarray,
    probabilities: Sequence[float] | np.ndarray,
    *,
    bins: int = 10,
) -> float:
    return calibration_report(outcomes, probabilities, bins=bins).expected_calibration_error


def lift_at_fraction(
    outcomes: Sequence[int | float] | np.ndarray,
    scores: Sequence[float] | np.ndarray,
    *,
    fraction: float = 0.2,
) -> float | None:
    observed, ranked = _arrays(outcomes, scores)
    if not 0.0 < fraction <= 1.0:
        raise ValueError("fraction must be in (0, 1]")
    base_rate = float(observed.mean())
    if base_rate == 0.0:
        return None
    selected = max(1, int(math.ceil(len(observed) * fraction)))
    indexes = np.argsort(-ranked, kind="stable")[:selected]
    return float(observed[indexes].mean() / base_rate)


def calibration_report(
    outcomes: Sequence[int | float] | np.ndarray,
    probabilities: Sequence[float] | np.ndarray,
    *,
    bins: int = 10,
    top_fraction: float = 0.2,
) -> CalibrationReport:
    """Report proper scoring rules, ECE, and observed top-risk lift.

    The lift is the observed event rate among the highest predicted-risk
    ``top_fraction`` divided by the overall observed event rate.  It is left
    null when the cohort has no observed events, rather than fabricating zero.
    """

    observed, predicted = _arrays(outcomes, probabilities)
    if bins < 1:
        raise ValueError("bins must be positive")
    if not 0.0 < top_fraction <= 1.0:
        raise ValueError("top_fraction must be in (0, 1]")

    indexes = np.minimum((predicted * bins).astype(int), bins - 1)
    base_rate = float(observed.mean())
    details: list[CalibrationBin] = []
    ece = 0.0
    for index in range(bins):
        mask = indexes == index
        count = int(mask.sum())
        lower = index / bins
        upper = (index + 1) / bins
        if count == 0:
            details.append(CalibrationBin(lower, upper, 0, None, None, None, None))
            continue
        mean_prediction = float(predicted[mask].mean())
        observed_rate = float(observed[mask].mean())
        gap = abs(mean_prediction - observed_rate)
        ece += (count / len(observed)) * gap
        details.append(
            CalibrationBin(
                lower,
                upper,
                count,
                mean_prediction,
                observed_rate,
                gap,
                None if base_rate == 0.0 else observed_rate / base_rate,
            )
        )

    selected = max(1, int(math.ceil(len(observed) * top_fraction)))
    top_indexes = np.argsort(-predicted, kind="stable")[:selected]
    top_rate = float(observed[top_indexes].mean())
    return CalibrationReport(
        sample_size=len(observed),
        brier_score=brier_score(observed, predicted),
        log_loss=log_loss(observed, predicted),
        expected_calibration_error=float(ece),
        mean_prediction=float(predicted.mean()),
        observed_rate=base_rate,
        lift=None if base_rate == 0.0 else top_rate / base_rate,
        top_fraction=float(top_fraction),
        top_sample_size=selected,
        top_observed_rate=top_rate,
        bins=tuple(details),
    )


def report_payload(report: CalibrationReport | MappingProxyType | dict[str, Any]) -> dict[str, Any]:
    if isinstance(report, CalibrationReport):
        return report.to_payload()
    return dict(report)


__all__ = [
    "CalibrationBin",
    "CalibrationReport",
    "brier_score",
    "calibration_report",
    "expected_calibration_error",
    "lift_at_fraction",
    "log_loss",
    "report_payload",
]

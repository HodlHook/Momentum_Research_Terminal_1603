from __future__ import annotations

import math

import pandas as pd

from qualla.ev import (
    DEFAULT_MIN_EV_R,
    EV_FIELDS,
    confidence_factor,
    empty_ev_breakdown,
    ev_breakdown,
    ev_verdict,
    expected_value_r,
)


def test_expected_value_matches_document_example():
    # Win rate 45%, avg win 3.2R, avg loss 1R -> +0.89R (doc section 1).
    assert round(expected_value_r(0.45, 3.2, 1.0), 2) == 0.89


def test_expected_value_treats_loss_as_magnitude():
    # avg_loss_r stored negative elsewhere; magnitude is what matters.
    assert expected_value_r(0.5, 2.0, -1.0) == expected_value_r(0.5, 2.0, 1.0)


def test_ev_r_equals_mean_of_realized_r():
    # The decomposed formula must equal the plain mean (existing expectancy_r).
    series = pd.Series([3.2] * 9 + [-1.0] * 11)
    breakdown = ev_breakdown(series)
    assert math.isclose(breakdown["ev_r"], float(series.mean()), abs_tol=1e-9)


def test_confidence_increases_with_sample_size():
    small = confidence_factor(20)
    large = confidence_factor(5000)
    assert 0.0 < small < large < 1.0
    assert confidence_factor(0) == 0.0


def test_adjusted_ev_discounts_small_samples():
    # Same edge, fewer trades -> smaller adjusted EV.
    big = ev_breakdown(pd.Series([2.0, -1.0] * 500))
    small = ev_breakdown(pd.Series([2.0, -1.0] * 10))
    assert big["ev_r"] == small["ev_r"]
    assert small["adjusted_ev_r"] < big["adjusted_ev_r"]


def test_verdict_thresholds():
    assert ev_verdict(-0.1) == "negative"
    assert ev_verdict(0.0) == "negative"
    assert ev_verdict(DEFAULT_MIN_EV_R / 2) == "marginal"
    assert ev_verdict(DEFAULT_MIN_EV_R + 0.1) == "positive"


def test_empty_breakdown_is_stable_and_negative():
    empty = empty_ev_breakdown()
    assert empty == ev_breakdown(pd.Series(dtype=float))
    assert empty["ev_verdict"] == "negative"
    assert set(EV_FIELDS).issubset(empty.keys())


def test_breakdown_reports_confidence_interval_and_std():
    series = pd.Series([2.0, -1.0, 3.0, -1.0, -1.0, 2.0])
    breakdown = ev_breakdown(series)
    assert breakdown["ev_ci_low"] <= breakdown["ev_r"] <= breakdown["ev_ci_high"]
    assert breakdown["ev_std"] > 0.0
    assert breakdown["ev_sample_size"] == len(series)

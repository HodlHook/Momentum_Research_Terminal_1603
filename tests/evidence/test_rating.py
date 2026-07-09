from __future__ import annotations

import math
from datetime import datetime, timezone

import pytest

from qualla.evidence.contracts import (
    CalibrationStatus,
    DataMode,
    EVIDENCE_CONTEXT_SCHEMA_VERSION,
    EVIDENCE_FINDING_SCHEMA_VERSION,
    EvidenceContext,
    EvidenceFinding,
    EvidenceVerdict,
    FindingStatus,
    OutcomeDefinition,
    ProbabilityMode,
    RatingStatus,
)
from qualla.evidence.policies import (
    calculate_rating_confidence,
    combine_group_adjustments,
    finalize_finding,
)
from qualla.evidence.rating import BaseRateInput, rate_evidence


UTC_AT = datetime(2026, 6, 24, 12, 0, tzinfo=timezone.utc)


def test_finalization_applies_quality_freshness_reliability_once_and_module_cap() -> None:
    finding = finalize_finding(
        _finding(
            raw_log_likelihood_ratio=4.0,
            reliability=0.8,
            freshness=0.5,
            data_quality={"score": 0.5},
        ),
        module_cap=0.7,
        artifact_released=True,
    )
    rating = rate_evidence(
        _context(),
        (finding,),
        base_rate=BaseRateInput(
            0.4,
            "base-v1",
            0.8,
            production=True,
            released=True,
        ),
    )

    assert finding.log_likelihood_ratio == pytest.approx(0.7)
    assert finding.confidence == pytest.approx(0.2)
    assert rating.evidence_log_likelihood_ratio == pytest.approx(0.7)


def test_group_caps_follow_cancellation_and_global_cap() -> None:
    findings = (
        _finalized("a", "market-relative", 0.7),
        _finalized("b", "market-relative", 0.7),
        _finalized("c", "venue-flow", 0.7),
        _finalized("d", "derivatives-positioning", 0.7),
    )
    groups, total = combine_group_adjustments(findings)

    assert groups["market-relative"] == pytest.approx(0.8)
    assert groups["venue-flow"] == pytest.approx(0.7)
    assert groups["derivatives-positioning"] == pytest.approx(0.7)
    assert total == pytest.approx(1.5)

    opposing_groups, opposing_total = combine_group_adjustments(
        (
            _finalized("e", "market-relative", 0.7),
            _finalized("f", "market-relative", -0.6),
        )
    )
    assert opposing_groups["market-relative"] == pytest.approx(0.1)
    assert opposing_total == pytest.approx(0.1)


def test_zero_modules_returns_calibrated_base_rate() -> None:
    rating = rate_evidence(
        _context(),
        (),
        base_rate=BaseRateInput(
            0.4,
            "base-v1",
            0.83,
            production=True,
            released=True,
        ),
    )

    assert rating.status == RatingStatus.AVAILABLE
    assert rating.probability_mode == ProbabilityMode.BASE_ONLY
    assert rating.failure_probability == pytest.approx(0.4)
    assert rating.evidence_log_likelihood_ratio == 0.0
    assert rating.confidence == 83
    assert rating.checks_eligible == 0


def test_evidence_adjusts_log_odds_and_uses_evidence_verdict() -> None:
    finding = _finalized("a", "market-relative", 0.4)
    rating = rate_evidence(
        _context(),
        (finding,),
        base_rate=BaseRateInput(
            0.4,
            "base-v1",
            0.8,
            production=True,
            released=True,
        ),
    )
    expected = 1.0 / (1.0 + math.exp(-(math.log(0.4 / 0.6) + 0.4)))

    assert rating.probability_mode == ProbabilityMode.EVIDENCE_ADJUSTED
    assert rating.failure_probability == pytest.approx(expected)
    assert rating.verdict == EvidenceVerdict.BOUNCE_FAILURE
    assert rating.checks_contributing == 1


def test_provisional_findings_leave_probability_unchanged_but_change_confidence() -> None:
    base = BaseRateInput(
        0.4,
        "base-v1",
        0.8,
        production=True,
        released=True,
    )
    without_findings = rate_evidence(_context(), (), base_rate=base)
    provisional = finalize_finding(
        _finding(
            module_id="provisional",
            calibration_status=CalibrationStatus.PROVISIONAL,
            raw_log_likelihood_ratio=1.0,
            freshness=0.5,
            data_quality={"score": 0.5},
        ),
        module_cap=0.7,
        artifact_released=True,
    )
    with_provisional = rate_evidence(_context(), (provisional,), base_rate=base)

    assert with_provisional.failure_probability == without_findings.failure_probability
    assert with_provisional.probability_mode == ProbabilityMode.BASE_ONLY
    assert with_provisional.checks_contributing == 0
    assert with_provisional.confidence != without_findings.confidence


def test_missing_or_provisional_base_has_no_production_probability() -> None:
    missing = rate_evidence(_context(), ())
    provisional = rate_evidence(
        _context(),
        (),
        base_rate=BaseRateInput(0.4, "research-v1", 0.7, production=False),
    )

    assert missing.status == RatingStatus.UNAVAILABLE
    assert missing.probability_mode == ProbabilityMode.NOT_AVAILABLE
    assert missing.failure_probability is None
    assert missing.confidence == 0
    assert provisional.probability_mode == ProbabilityMode.PROVISIONAL
    assert provisional.failure_probability is None
    assert provisional.verdict == EvidenceVerdict.INSUFFICIENT_EVIDENCE


def test_unreleased_defaults_fail_closed() -> None:
    finding = finalize_finding(
        _finding(raw_log_likelihood_ratio=0.6),
        module_cap=0.7,
    )
    rating = rate_evidence(
        _context(),
        (finding,),
        base_rate=BaseRateInput(0.4, "candidate-base-v1", 0.8),
    )

    assert finding.log_likelihood_ratio == 0.0
    assert rating.status == RatingStatus.UNAVAILABLE
    assert rating.probability_mode == ProbabilityMode.PROVISIONAL
    assert rating.failure_probability is None
    assert rating.checks_contributing == 0


def test_confidence_discounts_correlated_available_checks() -> None:
    correlated = (
        _finalized("a", "market-relative", 0.1),
        _finalized("b", "market-relative", 0.1),
    )
    independent = (
        _finalized("a", "market-relative", 0.1),
        _finalized("b", "venue-flow", 0.1),
    )

    assert calculate_rating_confidence(independent, 0.8) > calculate_rating_confidence(
        correlated,
        0.8,
    )


def _finalized(module_id: str, group: str, raw_llr: float) -> EvidenceFinding:
    return finalize_finding(
        _finding(
            module_id=module_id,
            module_name=module_id,
            correlation_group=group,
            raw_log_likelihood_ratio=raw_llr,
            reliability=1.0,
            freshness=1.0,
            data_quality={"score": 1.0},
        ),
        module_cap=0.7,
        artifact_released=True,
    )


def _context() -> EvidenceContext:
    return EvidenceContext(
        schema_version=EVIDENCE_CONTEXT_SCHEMA_VERSION,
        setup_id="setup-1",
        strategy_id="late-bear",
        strategy_version="1.0.0",
        setup_side="short",
        setup_score=0.5,
        symbol="SOL",
        underlying_id="sol",
        venue="hyperliquid",
        dex="main",
        setup_interval="1d",
        analysis_interval="4h",
        market_regime="bear",
        evaluation_at=UTC_AT,
        feature_freeze_at=UTC_AT,
        calibration_as_of=UTC_AT,
        data_mode=DataMode.LIVE_AS_KNOWN,
        decline_start_at=None,
        bounce_start_at=None,
        bounce_anchor_price=None,
        bounce_anchor_kind=None,
        break_level=None,
        break_level_known_at=None,
        structure_anchors=(),
        outcome_version="outcome-v1",
        outcome_definition=OutcomeDefinition("outcome-v1"),
        capabilities=frozenset(),
        market_data=object(),
        instruments=object(),
        taxonomy=None,
        calibrations=object(),
        collector_health=None,
        metadata={},
    )


def _finding(**overrides: object) -> EvidenceFinding:
    values: dict[str, object] = {
        "schema_version": EVIDENCE_FINDING_SCHEMA_VERSION,
        "module_id": "module.one.v1",
        "module_name": "Module One",
        "correlation_group": "market-relative",
        "status": FindingStatus.AVAILABLE,
        "evaluated_at": UTC_AT,
        "subject": "SOL",
        "verdict": EvidenceVerdict.NEUTRAL,
        "failure_score": 0.3,
        "calibration_status": CalibrationStatus.WALK_FORWARD_CALIBRATED,
        "reliability": 1.0,
        "freshness": 1.0,
        "confidence": 0.0,
        "raw_log_likelihood_ratio": 0.0,
        "log_likelihood_ratio": 0.0,
        "odds_multiplier": 1.0,
        "sample_size": 100,
        "effective_sample_size": 80.0,
        "source": {},
        "window": {},
        "metrics": {},
        "data_quality": {"score": 1.0},
        "summary": "Synthetic finding.",
        "drivers": (),
        "contradictions": (),
        "missing": (),
        "module_version": "1.0.0",
        "feature_version": "1.0.0",
        "feature_mask": "core-v1",
        "calibration_version": "cal-v1",
        "versions": {},
        "snapshot_id": None,
        "input_hash": None,
        "error_code": None,
        "trace_id": None,
    }
    values.update(overrides)
    return EvidenceFinding(**values)  # type: ignore[arg-type]

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime
from typing import Iterable, Mapping

from .contracts import (
    CalibrationStatus,
    EVIDENCE_RATING_SCHEMA_VERSION,
    EvidenceContext,
    EvidenceFinding,
    EvidenceRating,
    EvidenceVerdict,
    FindingStatus,
    ProbabilityMode,
    RatingStatus,
    clamp,
    require_utc,
)
from .hashing import decision_hash
from .policies import (
    GLOBAL_EVIDENCE_CAP,
    GROUP_CAPS,
    RATING_POLICY_VERSION,
    calculate_rating_confidence,
    combine_group_adjustments,
)


DEFAULT_REGISTRY_VERSION = "registry-v1"
PROBABILITY_EPSILON = 0.000001


@dataclass(frozen=True)
class BaseRateInput:
    failure_probability: float
    calibration_version: str | None
    reliability: float
    production: bool = False
    released: bool = False

    def __post_init__(self) -> None:
        probability = _finite(self.failure_probability, "failure_probability")
        if not 0.0 <= probability <= 1.0:
            raise ValueError("failure_probability must be in [0, 1]")
        reliability = clamp(_finite(self.reliability, "reliability"), 0.0, 1.0)
        object.__setattr__(self, "failure_probability", probability)
        object.__setattr__(self, "reliability", reliability)


def rate_evidence(
    context: EvidenceContext,
    findings: Iterable[EvidenceFinding],
    *,
    base_rate: BaseRateInput | None = None,
    base_failure_probability: float | None = None,
    base_calibration_version: str | None = None,
    base_calibration_reliability: float = 0.0,
    base_is_production: bool = False,
    base_is_released: bool = False,
    registry_version: str = DEFAULT_REGISTRY_VERSION,
    rating_policy_version: str = RATING_POLICY_VERSION,
    group_caps: Mapping[str, float] = GROUP_CAPS,
    global_cap: float = GLOBAL_EVIDENCE_CAP,
    module_caps: Mapping[str, float] | None = None,
    expected_r: float | None = None,
    probability_3r: float | None = None,
    stop_first_probability: float | None = None,
    outcome_model_compatible: bool = True,
    summary: str | None = None,
    missing: Iterable[str] = (),
    created_at: datetime | None = None,
) -> EvidenceRating:
    normalized_findings = tuple(findings)
    if base_rate is not None and base_failure_probability is not None:
        raise ValueError("provide base_rate or base_failure_probability, not both")
    if base_rate is None and base_failure_probability is not None:
        base_rate = BaseRateInput(
            failure_probability=base_failure_probability,
            calibration_version=base_calibration_version,
            reliability=base_calibration_reliability,
            production=base_is_production,
            released=base_is_released,
        )

    group_adjustments, evidence_llr = combine_group_adjustments(
        normalized_findings,
        group_caps=group_caps,
        global_cap=global_cap,
        module_caps=module_caps,
    )

    checks_eligible = len(normalized_findings)
    checks_available = sum(
        finding.status in {FindingStatus.AVAILABLE, FindingStatus.PARTIAL}
        for finding in normalized_findings
    )
    checks_calibrated = sum(
        finding.status in {FindingStatus.AVAILABLE, FindingStatus.PARTIAL}
        and finding.calibration_status == CalibrationStatus.WALK_FORWARD_CALIBRATED
        for finding in normalized_findings
    )
    checks_contributing = sum(
        finding.status in {FindingStatus.AVAILABLE, FindingStatus.PARTIAL}
        and finding.calibration_status == CalibrationStatus.WALK_FORWARD_CALIBRATED
        and finding.log_likelihood_ratio != 0.0
        for finding in normalized_findings
    )

    production_base = (
        base_rate is not None
        and base_rate.production
        and base_rate.released
        and base_rate.calibration_version is not None
    )
    missing_codes = list(str(item) for item in missing)

    if production_base:
        assert base_rate is not None
        p0 = clamp(
            base_rate.failure_probability,
            PROBABILITY_EPSILON,
            1.0 - PROBABILITY_EPSILON,
        )
        base_log_odds = math.log(p0 / (1.0 - p0))
        final_log_odds = base_log_odds + evidence_llr
        failure_probability = _logistic(final_log_odds)
        probability_mode = (
            ProbabilityMode.EVIDENCE_ADJUSTED
            if checks_contributing > 0
            else ProbabilityMode.BASE_ONLY
        )
        status = RatingStatus.AVAILABLE
        verdict = _rating_verdict(evidence_llr)
        confidence = calculate_rating_confidence(
            normalized_findings,
            base_rate.reliability,
            checks_eligible=checks_eligible,
        )
        base_probability = p0
        base_version = base_rate.calibration_version
        base_reliability = base_rate.reliability
    elif base_rate is not None:
        base_probability = base_rate.failure_probability
        base_log_odds = None
        final_log_odds = None
        failure_probability = None
        probability_mode = ProbabilityMode.PROVISIONAL
        status = RatingStatus.UNAVAILABLE
        verdict = EvidenceVerdict.INSUFFICIENT_EVIDENCE
        confidence = 0
        base_version = base_rate.calibration_version
        base_reliability = base_rate.reliability
        missing_codes.append("production_base_calibration")
    else:
        base_probability = None
        base_log_odds = None
        final_log_odds = None
        failure_probability = None
        probability_mode = ProbabilityMode.NOT_AVAILABLE
        status = RatingStatus.UNAVAILABLE
        verdict = EvidenceVerdict.INSUFFICIENT_EVIDENCE
        confidence = 0
        base_version = None
        base_reliability = 0.0
        missing_codes.append("base_calibration")

    if not outcome_model_compatible:
        expected_r = None
        probability_3r = None
        stop_first_probability = None

    normalized_created_at = require_utc(
        created_at if created_at is not None else context.evaluation_at,
        "created_at",
    )
    normalized_missing = tuple(dict.fromkeys(missing_codes))
    normalized_summary = summary or _default_summary(
        probability_mode,
        failure_probability,
        checks_contributing,
    )

    rating_identity = {
        "schema_version": EVIDENCE_RATING_SCHEMA_VERSION,
        "setup_id": context.setup_id,
        "strategy_id": context.strategy_id,
        "strategy_version": context.strategy_version,
        "subject": context.symbol,
        "evaluated_at": context.evaluation_at,
        "base_calibration_version": base_version,
        "rating_policy_version": rating_policy_version,
        "registry_version": registry_version,
        "outcome_version": context.outcome_version,
        "findings": normalized_findings,
        "group_adjustments": group_adjustments,
    }
    rating_id = decision_hash(rating_identity)

    return EvidenceRating(
        schema_version=EVIDENCE_RATING_SCHEMA_VERSION,
        rating_id=rating_id,
        setup_id=context.setup_id,
        strategy_id=context.strategy_id,
        strategy_version=context.strategy_version,
        subject=context.symbol,
        evaluated_at=context.evaluation_at,
        status=status,
        probability_mode=probability_mode,
        verdict=verdict,
        base_failure_probability=base_probability,
        failure_probability=failure_probability,
        base_log_odds=base_log_odds,
        evidence_log_likelihood_ratio=evidence_llr,
        final_log_odds=final_log_odds,
        confidence=confidence,
        checks_eligible=checks_eligible,
        checks_available=checks_available,
        checks_calibrated=checks_calibrated,
        checks_contributing=checks_contributing,
        group_adjustments=group_adjustments,
        findings=normalized_findings,
        expected_r=expected_r,
        probability_3r=probability_3r,
        stop_first_probability=stop_first_probability,
        base_calibration_version=base_version,
        base_calibration_reliability=base_reliability,
        rating_policy_version=rating_policy_version,
        registry_version=registry_version,
        outcome_version=context.outcome_version,
        summary=normalized_summary,
        missing=normalized_missing,
        created_at=normalized_created_at,
    )


def _rating_verdict(evidence_llr: float) -> EvidenceVerdict:
    if evidence_llr >= 0.20:
        return EvidenceVerdict.BOUNCE_FAILURE
    if evidence_llr <= -0.20:
        return EvidenceVerdict.HOLD_OR_PUMP
    return EvidenceVerdict.NEUTRAL


def _logistic(log_odds: float) -> float:
    if log_odds >= 0:
        exponent = math.exp(-log_odds)
        return 1.0 / (1.0 + exponent)
    exponent = math.exp(log_odds)
    return exponent / (1.0 + exponent)


def _default_summary(
    probability_mode: ProbabilityMode,
    failure_probability: float | None,
    checks_contributing: int,
) -> str:
    if probability_mode == ProbabilityMode.EVIDENCE_ADJUSTED:
        return (
            f"Production failure probability is {failure_probability:.1%} "
            f"with {checks_contributing} contributing evidence check(s)."
        )
    if probability_mode == ProbabilityMode.BASE_ONLY:
        return f"Production failure probability is {failure_probability:.1%} from the base rate only."
    if probability_mode == ProbabilityMode.PROVISIONAL:
        return "A production failure probability is unavailable because the base calibration is provisional."
    return "A production failure probability is unavailable because no compatible base calibration exists."


def _finite(value: float, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{field_name} must be numeric")
    normalized = float(value)
    if not math.isfinite(normalized):
        raise ValueError(f"{field_name} must be finite")
    return normalized


build_rating = rate_evidence
calculate_rating = rate_evidence
rate = rate_evidence


__all__ = [
    "BaseRateInput",
    "DEFAULT_REGISTRY_VERSION",
    "PROBABILITY_EPSILON",
    "build_rating",
    "calculate_rating",
    "rate",
    "rate_evidence",
]

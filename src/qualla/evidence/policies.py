from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import replace
from types import MappingProxyType
from typing import Iterable, Mapping

from .contracts import (
    CalibrationStatus,
    EvidenceFinding,
    FindingStatus,
    clamp,
    verdict_for_failure_score,
)


RATING_POLICY_VERSION = "rating-policy-v1"
GLOBAL_EVIDENCE_CAP = 1.50

GROUP_CAPS: Mapping[str, float] = MappingProxyType(
    {
        "market-relative": 0.80,
        "venue-flow": 0.75,
        "derivatives-positioning": 0.70,
        "price-structure": 0.80,
        "participation": 0.60,
        "supply": 0.50,
        "microstructure": 0.50,
        "smart-money": 0.55,
    }
)


def finalize_finding(
    finding: EvidenceFinding,
    module_cap: float,
    *,
    artifact_compatible: bool = True,
    artifact_released: bool = False,
) -> EvidenceFinding:
    cap = _non_negative_finite(module_cap, "module_cap")
    status = finding.status
    calibration_status = finding.calibration_status
    failure_score = clamp(finding.failure_score, -1.0, 1.0)
    reliability = clamp(finding.reliability, 0.0, 1.0)
    freshness = clamp(finding.freshness, 0.0, 1.0)
    quality = clamp(float(finding.data_quality["score"]), 0.0, 1.0)

    contribution_allowed = (
        status in {FindingStatus.AVAILABLE, FindingStatus.PARTIAL}
        and calibration_status == CalibrationStatus.WALK_FORWARD_CALIBRATED
        and artifact_compatible
        and artifact_released
    )
    if contribution_allowed:
        effective_llr = clamp(
            finding.raw_log_likelihood_ratio * quality * freshness * reliability,
            -cap,
            cap,
        )
    else:
        effective_llr = 0.0

    if status in {FindingStatus.UNAVAILABLE, FindingStatus.ERROR}:
        failure_score = 0.0
        confidence = 0.0
        raw_llr = 0.0
    elif calibration_status == CalibrationStatus.WALK_FORWARD_CALIBRATED:
        confidence = clamp(quality * freshness * reliability, 0.0, 1.0)
        raw_llr = finding.raw_log_likelihood_ratio
    elif calibration_status == CalibrationStatus.PROVISIONAL:
        confidence = clamp(quality * freshness * 0.50, 0.0, 0.50)
        raw_llr = finding.raw_log_likelihood_ratio
    else:
        confidence = 0.0
        raw_llr = finding.raw_log_likelihood_ratio

    return replace(
        finding,
        verdict=verdict_for_failure_score(status, failure_score),
        failure_score=failure_score,
        reliability=reliability,
        freshness=freshness,
        confidence=confidence,
        raw_log_likelihood_ratio=raw_llr,
        log_likelihood_ratio=effective_llr,
        odds_multiplier=math.exp(effective_llr),
    )


def combine_group_adjustments(
    findings: Iterable[EvidenceFinding],
    *,
    group_caps: Mapping[str, float] = GROUP_CAPS,
    global_cap: float = GLOBAL_EVIDENCE_CAP,
    module_caps: Mapping[str, float] | None = None,
) -> tuple[Mapping[str, float], float]:
    normalized_global_cap = _non_negative_finite(global_cap, "global_cap")
    grouped: dict[str, list[float]] = defaultdict(list)
    for finding in findings:
        adjustment = finding.log_likelihood_ratio
        if module_caps is not None and finding.module_id in module_caps:
            module_cap = _non_negative_finite(
                module_caps[finding.module_id],
                f"module_caps.{finding.module_id}",
            )
            adjustment = clamp(adjustment, -module_cap, module_cap)
        grouped[finding.correlation_group].append(adjustment)

    adjustments: dict[str, float] = {}
    for group in sorted(grouped):
        cap = _non_negative_finite(
            group_caps.get(group, normalized_global_cap),
            f"group_caps.{group}",
        )
        adjustments[group] = clamp(sum(grouped[group]), -cap, cap)

    total = clamp(sum(adjustments.values()), -normalized_global_cap, normalized_global_cap)
    return MappingProxyType(adjustments), total


def calculate_rating_confidence(
    findings: Iterable[EvidenceFinding],
    base_calibration_reliability: float,
    *,
    checks_eligible: int | None = None,
) -> int:
    normalized_findings = tuple(findings)
    base_reliability = clamp(
        _non_negative_finite(
            base_calibration_reliability,
            "base_calibration_reliability",
        ),
        0.0,
        1.0,
    )
    eligible = len(normalized_findings) if checks_eligible is None else checks_eligible
    if not isinstance(eligible, int) or isinstance(eligible, bool) or eligible < 0:
        raise ValueError("checks_eligible must be a non-negative integer")
    if eligible < len(normalized_findings):
        raise ValueError("checks_eligible cannot be less than the number of findings")
    if eligible == 0:
        return round(100 * base_reliability)

    availability_credits: list[float] = []
    data_credits: list[float] = []
    calibration_credits: list[float] = []
    groups: dict[str, list[float]] = defaultdict(list)

    for finding in normalized_findings:
        if finding.status == FindingStatus.AVAILABLE:
            availability_credit = 1.0
        elif finding.status == FindingStatus.PARTIAL:
            availability_credit = 0.75
        else:
            availability_credit = 0.0
        availability_credits.append(availability_credit)
        groups[finding.correlation_group].append(availability_credit)

        if availability_credit > 0:
            quality = clamp(float(finding.data_quality["score"]), 0.0, 1.0)
            data_credits.append(quality * finding.freshness)
            if finding.calibration_status == CalibrationStatus.WALK_FORWARD_CALIBRATED:
                calibration_credits.append(finding.reliability)
            else:
                calibration_credits.append(0.0)
        else:
            data_credits.append(0.0)
            calibration_credits.append(0.0)

    coverage_score = sum(availability_credits) / eligible
    data_score = sum(data_credits) / eligible
    calibration_score = (
        base_reliability + sum(calibration_credits)
    ) / (1 + eligible)

    available_credit = sum(availability_credits)
    if available_credit > 0:
        independent_credit = sum(min(1.0, sum(credits)) for credits in groups.values())
        independence_score = independent_credit / available_credit
    else:
        independence_score = 0.0

    confidence = clamp(
        0.25 * base_reliability
        + 0.20 * coverage_score
        + 0.20 * data_score
        + 0.25 * calibration_score
        + 0.10 * independence_score,
        0.0,
        1.0,
    )
    return round(100 * confidence)


def _non_negative_finite(value: float, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{field_name} must be numeric")
    normalized = float(value)
    if not math.isfinite(normalized) or normalized < 0:
        raise ValueError(f"{field_name} must be finite and non-negative")
    return normalized


finalize_evidence_finding = finalize_finding
compute_rating_confidence = calculate_rating_confidence


__all__ = [
    "GLOBAL_EVIDENCE_CAP",
    "GROUP_CAPS",
    "RATING_POLICY_VERSION",
    "calculate_rating_confidence",
    "combine_group_adjustments",
    "compute_rating_confidence",
    "finalize_evidence_finding",
    "finalize_finding",
]

from __future__ import annotations

import math
from dataclasses import FrozenInstanceError
from datetime import datetime, timezone
from decimal import Decimal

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
)
from qualla.evidence.hashing import canonical_hash, decision_hash
from qualla.evidence.serialization import canonical_dumps


UTC_AT = datetime(2026, 6, 24, 12, 0, tzinfo=timezone.utc)


def test_context_rejects_naive_or_invalid_time_boundaries() -> None:
    with pytest.raises(ValueError, match="timezone-aware UTC"):
        _context(evaluation_at=datetime(2026, 6, 24, 12, 0))

    with pytest.raises(ValueError, match="feature_freeze_at"):
        _context(
            evaluation_at=UTC_AT,
            feature_freeze_at=datetime(2026, 6, 24, 11, 59, tzinfo=timezone.utc),
        )


def test_context_and_finding_are_deeply_immutable() -> None:
    context = _context(metadata={"nested": {"value": 1}, "items": [1, 2]})
    finding = _finding(metrics={"nested": {"value": 1}})

    with pytest.raises(FrozenInstanceError):
        context.symbol = "BTC"  # type: ignore[misc]
    with pytest.raises(TypeError):
        context.metadata["new"] = 2  # type: ignore[index]
    with pytest.raises(TypeError):
        context.metadata["nested"]["value"] = 2  # type: ignore[index,union-attr]
    with pytest.raises(TypeError):
        finding.metrics["nested"]["value"] = 2  # type: ignore[index,union-attr]

    assert context.metadata["items"] == (1, 2)


def test_finding_clamps_shared_fields_and_recomputes_verdict_and_odds() -> None:
    finding = _finding(
        status=FindingStatus.AVAILABLE,
        failure_score=2.0,
        reliability=1.5,
        freshness=-0.5,
        confidence=2.0,
        log_likelihood_ratio=0.3,
        odds_multiplier=999.0,
    )

    assert finding.failure_score == 1.0
    assert finding.reliability == 1.0
    assert finding.freshness == 0.0
    assert finding.confidence == 1.0
    assert finding.verdict == EvidenceVerdict.BOUNCE_FAILURE
    assert finding.odds_multiplier == pytest.approx(math.exp(0.3))
    assert finding.data_quality["score"] == 1.0


def test_unavailable_and_provisional_findings_are_neutral() -> None:
    unavailable = _finding(
        status=FindingStatus.UNAVAILABLE,
        failure_score=0.9,
        log_likelihood_ratio=0.8,
        calibration_status=CalibrationStatus.WALK_FORWARD_CALIBRATED,
    )
    provisional = _finding(
        calibration_status=CalibrationStatus.PROVISIONAL,
        log_likelihood_ratio=0.8,
        confidence=0.9,
    )

    assert unavailable.failure_score == 0.0
    assert unavailable.verdict == EvidenceVerdict.INSUFFICIENT_EVIDENCE
    assert unavailable.log_likelihood_ratio == 0.0
    assert unavailable.odds_multiplier == 1.0
    assert provisional.log_likelihood_ratio == 0.0
    assert provisional.confidence == 0.5


def test_canonical_serialization_and_hashing_are_stable() -> None:
    left = {
        "z": Decimal("12.3400"),
        "at": UTC_AT,
        "nested": {"b": 2, "a": 1},
    }
    right = {
        "nested": {"a": 1, "b": 2},
        "at": UTC_AT,
        "z": Decimal("12.34"),
    }

    assert canonical_dumps(left) == (
        '{"at":"2026-06-24T12:00:00.000Z","nested":{"a":1,"b":2},"z":"12.34"}'
    )
    assert canonical_hash(left) == canonical_hash(right)
    assert decision_hash({"value": 1, "created_at": UTC_AT}) == decision_hash(
        {"value": 1, "created_at": datetime(2026, 6, 25, tzinfo=timezone.utc)}
    )

    with pytest.raises(ValueError, match="NaN"):
        canonical_dumps({"bad": float("nan")})


def _context(**overrides: object) -> EvidenceContext:
    values: dict[str, object] = {
        "schema_version": EVIDENCE_CONTEXT_SCHEMA_VERSION,
        "setup_id": "setup-1",
        "strategy_id": "late-bear",
        "strategy_version": "1.0.0",
        "setup_side": "short",
        "setup_score": 0.5,
        "symbol": "SOL",
        "underlying_id": "sol",
        "venue": "hyperliquid",
        "dex": "main",
        "setup_interval": "1d",
        "analysis_interval": "4h",
        "market_regime": "bear",
        "evaluation_at": UTC_AT,
        "feature_freeze_at": UTC_AT,
        "calibration_as_of": UTC_AT,
        "data_mode": DataMode.LIVE_AS_KNOWN,
        "decline_start_at": None,
        "bounce_start_at": None,
        "bounce_anchor_price": None,
        "bounce_anchor_kind": None,
        "break_level": None,
        "break_level_known_at": None,
        "structure_anchors": (),
        "outcome_version": "outcome-v1",
        "outcome_definition": OutcomeDefinition("outcome-v1"),
        "capabilities": frozenset(),
        "market_data": object(),
        "instruments": object(),
        "taxonomy": None,
        "calibrations": object(),
        "collector_health": None,
        "metadata": {},
    }
    values.update(overrides)
    return EvidenceContext(**values)  # type: ignore[arg-type]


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
        "failure_score": 0.1,
        "calibration_status": CalibrationStatus.WALK_FORWARD_CALIBRATED,
        "reliability": 0.8,
        "freshness": 1.0,
        "confidence": 0.8,
        "raw_log_likelihood_ratio": 0.3,
        "log_likelihood_ratio": 0.0,
        "odds_multiplier": 1.0,
        "sample_size": 100,
        "effective_sample_size": 80.0,
        "source": {},
        "window": {},
        "metrics": {},
        "data_quality": {"score": 2.0},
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

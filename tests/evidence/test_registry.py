from __future__ import annotations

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
)
from qualla.evidence.registry import (
    EvidenceRegistry,
    ModuleDescriptor,
    RegistryConfigurationError,
)


UTC_AT = datetime(2026, 6, 24, 12, 0, tzinfo=timezone.utc)


def test_registry_order_is_priority_then_module_id() -> None:
    descriptors = (
        _descriptor("z", priority=20),
        _descriptor("b", priority=10),
        _descriptor("a", priority=10),
    )
    registry = EvidenceRegistry(
        descriptors,
        factories={
            descriptor.module_id: _Module(descriptor.module_id)
            for descriptor in descriptors
        },
    )

    result = registry.execute(_context())

    assert [finding.module_id for finding in result] == ["a", "b", "z"]
    assert [descriptor.module_id for descriptor in result.eligible_descriptors] == [
        "a",
        "b",
        "z",
    ]


def test_missing_required_capability_returns_visible_neutral_finding() -> None:
    constructed = False

    def factory() -> _Module:
        nonlocal constructed
        constructed = True
        return _Module("needs-data")

    descriptor = _descriptor(
        "needs-data",
        required_capabilities=frozenset({"trades", "candles"}),
    )
    registry = EvidenceRegistry((descriptor,), factories={"needs-data": factory})

    result = registry.execute(_context(capabilities=frozenset({"candles"})))
    finding = result[0]

    assert constructed is False
    assert finding.status == FindingStatus.UNAVAILABLE
    assert finding.verdict == EvidenceVerdict.INSUFFICIENT_EVIDENCE
    assert finding.log_likelihood_ratio == 0.0
    assert finding.odds_multiplier == 1.0
    assert finding.missing == ("capability:trades",)


def test_import_construction_and_evaluation_failures_are_isolated() -> None:
    import_failure = _descriptor(
        "import-failure",
        import_path="qualla.evidence.does_not_exist",
    )
    construction_failure = _descriptor("construction-failure")
    evaluation_failure = _descriptor("evaluation-failure")
    good = _descriptor("good", priority=40)

    def broken_factory() -> _Module:
        raise RuntimeError("secret construction detail")

    registry = EvidenceRegistry(
        (import_failure, construction_failure, evaluation_failure, good),
        factories={
            "construction-failure": broken_factory,
            "evaluation-failure": _BrokenModule(),
            "good": _Module("good"),
        },
    )

    result = registry.execute(_context())
    by_id = {finding.module_id: finding for finding in result}

    assert len(result) == 4
    assert by_id["import-failure"].error_code == "module_import_error"
    assert by_id["construction-failure"].error_code == "module_construction_error"
    assert by_id["evaluation-failure"].error_code == "module_evaluation_error"
    assert "secret construction detail" not in by_id["construction-failure"].summary
    assert by_id["good"].status == FindingStatus.AVAILABLE
    assert by_id["good"].log_likelihood_ratio == pytest.approx(0.4)


def test_disabled_and_inapplicable_modules_are_not_eligible() -> None:
    disabled = _descriptor("disabled", default_enabled=False)
    inapplicable = _descriptor(
        "long-only",
        applicable_sides=frozenset({"long"}),
    )
    registry = EvidenceRegistry(
        (disabled, inapplicable),
        factories={"disabled": _Module("disabled"), "long-only": _Module("long-only")},
    )

    result = registry.execute(_context())

    assert len(result) == 0
    assert len(result.eligible_descriptors) == 0
    assert {(item.module_id, item.code) for item in result.diagnostics} == {
        ("disabled", "disabled"),
        ("long-only", "inapplicable"),
    }


def test_duplicate_and_unknown_module_configuration_are_errors() -> None:
    descriptor = _descriptor("one")
    with pytest.raises(RegistryConfigurationError, match="duplicate"):
        EvidenceRegistry((descriptor, descriptor))

    registry = EvidenceRegistry((descriptor,), factories={"one": _Module("one")})
    with pytest.raises(RegistryConfigurationError, match="unknown"):
        registry.execute(_context(), enabled={"missing"})


def test_registry_overrides_descriptor_identity_and_applies_module_cap() -> None:
    descriptor = _descriptor(
        "capped",
        module_name="Authoritative Name",
        correlation_group="venue-flow",
        module_cap=0.2,
    )
    registry = EvidenceRegistry((descriptor,), factories={"capped": _Module("capped")})

    finding = registry.execute(_context())[0]

    assert finding.module_name == "Authoritative Name"
    assert finding.correlation_group == "venue-flow"
    assert finding.log_likelihood_ratio == pytest.approx(0.2)


class _Module:
    module_version = "1.0.0"

    def __init__(self, module_id: str) -> None:
        self.module_id = module_id

    def evaluate(self, context: EvidenceContext) -> EvidenceFinding:
        return _finding(self.module_id, context)


class _BrokenModule:
    module_id = "evaluation-failure"
    module_version = "1.0.0"

    def evaluate(self, context: EvidenceContext) -> EvidenceFinding:
        raise RuntimeError("secret evaluation detail")


def _descriptor(
    module_id: str,
    *,
    module_name: str | None = None,
    import_path: str = "unused.fake",
    correlation_group: str = "market-relative",
    required_capabilities: frozenset[str] = frozenset(),
    default_enabled: bool = True,
    module_cap: float = 0.7,
    priority: int = 10,
    applicable_sides: frozenset[str] = frozenset({"short"}),
) -> ModuleDescriptor:
    return ModuleDescriptor(
        module_id=module_id,
        module_name=module_name or module_id,
        import_path=import_path,
        factory_name="Factory",
        correlation_group=correlation_group,
        required_capabilities=required_capabilities,
        optional_capabilities=frozenset(),
        default_enabled=default_enabled,
        module_cap=module_cap,
        priority=priority,
        applicable_sides=applicable_sides,
        applicable_venues=frozenset({"hyperliquid"}),
    )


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


def _finding(module_id: str, context: EvidenceContext) -> EvidenceFinding:
    return EvidenceFinding(
        schema_version=EVIDENCE_FINDING_SCHEMA_VERSION,
        module_id=module_id,
        module_name="Untrusted Name",
        correlation_group="untrusted-group",
        status=FindingStatus.AVAILABLE,
        evaluated_at=context.evaluation_at,
        subject=context.symbol,
        verdict=EvidenceVerdict.BOUNCE_FAILURE,
        failure_score=0.4,
        calibration_status=CalibrationStatus.WALK_FORWARD_CALIBRATED,
        reliability=1.0,
        freshness=1.0,
        confidence=0.0,
        raw_log_likelihood_ratio=0.4,
        log_likelihood_ratio=0.0,
        odds_multiplier=1.0,
        sample_size=100,
        effective_sample_size=80.0,
        source={},
        window={},
        metrics={},
        data_quality={"score": 1.0},
        summary="Synthetic finding.",
        drivers=(),
        contradictions=(),
        missing=(),
        module_version="1.0.0",
        feature_version="1.0.0",
        feature_mask="core-v1",
        calibration_version="cal-v1",
        versions={},
        snapshot_id=None,
        input_hash=None,
        error_code=None,
        trace_id=None,
    )

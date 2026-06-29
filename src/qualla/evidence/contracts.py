from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from enum import Enum
from types import MappingProxyType
from typing import Any, ClassVar, Literal, Mapping, Protocol, TypeAlias, TypeVar, runtime_checkable


JSONPrimitive: TypeAlias = None | bool | int | float | str | Decimal
JSONValue: TypeAlias = JSONPrimitive | tuple["JSONValue", ...] | Mapping[str, "JSONValue"]

EVIDENCE_CONTEXT_SCHEMA_VERSION = "evidence-context/v1"
EVIDENCE_FINDING_SCHEMA_VERSION = "evidence-finding/v1"
EVIDENCE_RATING_SCHEMA_VERSION = "evidence-rating/v1"


class FindingStatus(str, Enum):
    AVAILABLE = "available"
    PARTIAL = "partial"
    UNAVAILABLE = "unavailable"
    ERROR = "error"


class EvidenceVerdict(str, Enum):
    BOUNCE_FAILURE = "bounce_failure"
    HOLD_OR_PUMP = "hold_or_pump"
    NEUTRAL = "neutral"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"


class CalibrationStatus(str, Enum):
    WALK_FORWARD_CALIBRATED = "walk_forward_calibrated"
    PROVISIONAL = "provisional"
    STALE_CALIBRATION = "stale_calibration"
    UNSUPPORTED_FEATURE_MASK = "unsupported_feature_mask"
    NOT_APPLICABLE = "not_applicable"


class DataMode(str, Enum):
    LIVE_AS_KNOWN = "live_as_known"
    EVENT_TIME_COMPLETE = "event_time_complete"
    RECONCILED_RESEARCH = "reconciled_research"


class RatingStatus(str, Enum):
    AVAILABLE = "available"
    UNAVAILABLE = "unavailable"
    ERROR = "error"


class ProbabilityMode(str, Enum):
    EVIDENCE_ADJUSTED = "evidence_adjusted"
    BASE_ONLY = "base_only"
    PROVISIONAL = "provisional"
    NOT_AVAILABLE = "not_available"


EnumT = TypeVar("EnumT", bound=Enum)


def clamp(value: float, lower: float, upper: float) -> float:
    if not math.isfinite(value):
        raise ValueError("numeric values must be finite")
    return min(max(value, lower), upper)


def require_utc(value: datetime, field_name: str) -> datetime:
    if not isinstance(value, datetime):
        raise TypeError(f"{field_name} must be a datetime")
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must be timezone-aware UTC")
    if value.utcoffset() != timedelta(0):
        raise ValueError(f"{field_name} must be UTC")
    return value.astimezone(timezone.utc)


def verdict_for_failure_score(
    status: FindingStatus | str,
    failure_score: float,
) -> EvidenceVerdict:
    normalized_status = _coerce_enum(FindingStatus, status, "status")
    if normalized_status in {FindingStatus.UNAVAILABLE, FindingStatus.ERROR}:
        return EvidenceVerdict.INSUFFICIENT_EVIDENCE
    if failure_score >= 0.20:
        return EvidenceVerdict.BOUNCE_FAILURE
    if failure_score <= -0.20:
        return EvidenceVerdict.HOLD_OR_PUMP
    return EvidenceVerdict.NEUTRAL


def _coerce_enum(enum_type: type[EnumT], value: EnumT | str, field_name: str) -> EnumT:
    if isinstance(value, enum_type):
        return value
    try:
        return enum_type(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"invalid {field_name}: {value!r}") from exc


def _finite_float(value: float | int, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{field_name} must be numeric")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{field_name} must be finite")
    return result


def _freeze_json(value: Any, field_name: str) -> JSONValue:
    if isinstance(value, Mapping):
        frozen: dict[str, JSONValue] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise TypeError(f"{field_name} keys must be strings")
            frozen[key] = _freeze_json(item, f"{field_name}.{key}")
        return MappingProxyType(frozen)
    if isinstance(value, (list, tuple)):
        return tuple(_freeze_json(item, field_name) for item in value)
    if isinstance(value, (set, frozenset)):
        items = (_freeze_json(item, field_name) for item in value)
        return tuple(sorted(items, key=repr))
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"{field_name} cannot contain NaN or Infinity")
        return value
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise ValueError(f"{field_name} cannot contain a non-finite Decimal")
        return value
    raise TypeError(f"{field_name} contains a non-JSON value: {type(value).__name__}")


def _freeze_mapping(value: Mapping[str, Any], field_name: str) -> Mapping[str, JSONValue]:
    frozen = _freeze_json(value, field_name)
    if not isinstance(frozen, Mapping):
        raise TypeError(f"{field_name} must be a mapping")
    return frozen


def _freeze_string_mapping(value: Mapping[str, str], field_name: str) -> Mapping[str, str]:
    result: dict[str, str] = {}
    for key, item in value.items():
        if not isinstance(key, str) or not isinstance(item, str):
            raise TypeError(f"{field_name} must map strings to strings")
        result[key] = item
    return MappingProxyType(result)


@dataclass(frozen=True)
class StructureAnchorRef:
    anchor_id: str
    anchor_type: str
    anchor_at: datetime
    known_at: datetime
    anchor_price: Decimal | None = None
    detector_version: str = ""
    input_hash: str | None = None
    metadata: Mapping[str, JSONValue] = MappingProxyType({})

    def __post_init__(self) -> None:
        object.__setattr__(self, "anchor_at", require_utc(self.anchor_at, "anchor_at"))
        object.__setattr__(self, "known_at", require_utc(self.known_at, "known_at"))
        if self.known_at < self.anchor_at:
            raise ValueError("known_at cannot precede anchor_at")
        object.__setattr__(self, "metadata", _freeze_mapping(self.metadata, "metadata"))


@dataclass(frozen=True)
class OutcomeDefinition:
    outcome_version: str
    target_r: Decimal | None = None
    stop_r: Decimal | None = None
    maximum_holding_bars: int | None = None
    collision_policy: str | None = None
    metadata: Mapping[str, JSONValue] = MappingProxyType({})

    def __post_init__(self) -> None:
        if not self.outcome_version:
            raise ValueError("outcome_version is required")
        if self.maximum_holding_bars is not None and self.maximum_holding_bars <= 0:
            raise ValueError("maximum_holding_bars must be positive")
        object.__setattr__(self, "metadata", _freeze_mapping(self.metadata, "metadata"))


class MarketDataRepository(Protocol):
    def candles(self, query: Any) -> Any: ...
    def trades(self, query: Any) -> Any: ...
    def price_buckets(self, query: Any) -> Any: ...
    def asset_contexts(self, query: Any) -> Any: ...
    def funding(self, query: Any) -> Any: ...
    def oi_caps(self, query: Any) -> Any: ...


class InstrumentRepository(Protocol):
    def resolve(self, query: Any) -> Any: ...
    def snapshot(self, query: Any) -> Any: ...


class TaxonomyRepository(Protocol):
    def membership(self, query: Any) -> Any: ...
    def peers(self, query: Any) -> Any: ...


class CalibrationRepository(Protocol):
    def base_rate(self, query: Any) -> Any: ...
    def module_artifact(self, query: Any) -> Any: ...


class CollectorHealthRepository(Protocol):
    def capabilities(self, at: datetime) -> frozenset[str]: ...
    def health(self, source_id: str, at: datetime) -> Any: ...


@dataclass(frozen=True)
class EvidenceContext:
    schema_version: str

    setup_id: str
    strategy_id: str
    strategy_version: str
    setup_side: Literal["long", "short"]
    setup_score: float | None

    symbol: str
    underlying_id: str | None
    venue: str
    dex: str

    setup_interval: str
    analysis_interval: str | None
    market_regime: str

    evaluation_at: datetime
    feature_freeze_at: datetime
    calibration_as_of: datetime
    data_mode: DataMode

    decline_start_at: datetime | None
    bounce_start_at: datetime | None
    bounce_anchor_price: Decimal | None
    bounce_anchor_kind: str | None

    break_level: Decimal | None
    break_level_known_at: datetime | None
    structure_anchors: tuple[StructureAnchorRef, ...]

    outcome_version: str
    outcome_definition: OutcomeDefinition

    capabilities: frozenset[str]
    market_data: MarketDataRepository
    instruments: InstrumentRepository
    taxonomy: TaxonomyRepository | None
    calibrations: CalibrationRepository
    collector_health: CollectorHealthRepository | None

    metadata: Mapping[str, JSONValue]

    def __post_init__(self) -> None:
        if self.schema_version != EVIDENCE_CONTEXT_SCHEMA_VERSION:
            raise ValueError(f"schema_version must be {EVIDENCE_CONTEXT_SCHEMA_VERSION!r}")
        if self.setup_side not in {"long", "short"}:
            raise ValueError("setup_side must be 'long' or 'short'")
        if self.setup_score is not None:
            object.__setattr__(self, "setup_score", _finite_float(self.setup_score, "setup_score"))

        evaluation_at = require_utc(self.evaluation_at, "evaluation_at")
        feature_freeze_at = require_utc(self.feature_freeze_at, "feature_freeze_at")
        calibration_as_of = require_utc(self.calibration_as_of, "calibration_as_of")
        if feature_freeze_at < evaluation_at:
            raise ValueError("feature_freeze_at cannot precede evaluation_at")
        if calibration_as_of > feature_freeze_at:
            raise ValueError("calibration_as_of cannot follow feature_freeze_at")
        object.__setattr__(self, "evaluation_at", evaluation_at)
        object.__setattr__(self, "feature_freeze_at", feature_freeze_at)
        object.__setattr__(self, "calibration_as_of", calibration_as_of)
        object.__setattr__(self, "data_mode", _coerce_enum(DataMode, self.data_mode, "data_mode"))

        decline_start_at = (
            require_utc(self.decline_start_at, "decline_start_at")
            if self.decline_start_at is not None
            else None
        )
        bounce_start_at = (
            require_utc(self.bounce_start_at, "bounce_start_at")
            if self.bounce_start_at is not None
            else None
        )
        break_level_known_at = (
            require_utc(self.break_level_known_at, "break_level_known_at")
            if self.break_level_known_at is not None
            else None
        )
        if bounce_start_at is not None and bounce_start_at > evaluation_at:
            raise ValueError("bounce_start_at cannot follow evaluation_at")
        if decline_start_at is not None and bounce_start_at is not None:
            if decline_start_at >= bounce_start_at:
                raise ValueError("decline_start_at must precede bounce_start_at")
        object.__setattr__(self, "decline_start_at", decline_start_at)
        object.__setattr__(self, "bounce_start_at", bounce_start_at)
        object.__setattr__(self, "break_level_known_at", break_level_known_at)

        object.__setattr__(self, "structure_anchors", tuple(self.structure_anchors))
        object.__setattr__(
            self,
            "capabilities",
            frozenset(str(capability) for capability in self.capabilities),
        )
        object.__setattr__(self, "metadata", _freeze_mapping(self.metadata, "metadata"))


@dataclass(frozen=True)
class EvidenceFinding:
    schema_version: str

    module_id: str
    module_name: str
    correlation_group: str
    status: FindingStatus

    evaluated_at: datetime
    subject: str
    verdict: EvidenceVerdict
    failure_score: float

    calibration_status: CalibrationStatus
    reliability: float
    freshness: float
    confidence: float

    raw_log_likelihood_ratio: float
    log_likelihood_ratio: float
    odds_multiplier: float

    sample_size: int
    effective_sample_size: float

    source: Mapping[str, JSONValue]
    window: Mapping[str, JSONValue]
    metrics: Mapping[str, JSONValue]
    data_quality: Mapping[str, JSONValue]

    summary: str
    drivers: tuple[str, ...]
    contradictions: tuple[str, ...]
    missing: tuple[str, ...]

    module_version: str
    feature_version: str
    feature_mask: str
    calibration_version: str | None
    versions: Mapping[str, str]

    snapshot_id: str | None
    input_hash: str | None
    error_code: str | None
    trace_id: str | None

    def __post_init__(self) -> None:
        if self.schema_version != EVIDENCE_FINDING_SCHEMA_VERSION:
            raise ValueError(f"schema_version must be {EVIDENCE_FINDING_SCHEMA_VERSION!r}")
        status = _coerce_enum(FindingStatus, self.status, "status")
        calibration_status = _coerce_enum(
            CalibrationStatus,
            self.calibration_status,
            "calibration_status",
        )
        object.__setattr__(self, "status", status)
        object.__setattr__(self, "calibration_status", calibration_status)
        object.__setattr__(self, "evaluated_at", require_utc(self.evaluated_at, "evaluated_at"))

        failure_score = clamp(_finite_float(self.failure_score, "failure_score"), -1.0, 1.0)
        reliability = clamp(_finite_float(self.reliability, "reliability"), 0.0, 1.0)
        freshness = clamp(_finite_float(self.freshness, "freshness"), 0.0, 1.0)
        confidence = clamp(_finite_float(self.confidence, "confidence"), 0.0, 1.0)
        raw_llr = _finite_float(
            self.raw_log_likelihood_ratio,
            "raw_log_likelihood_ratio",
        )
        effective_llr = _finite_float(self.log_likelihood_ratio, "log_likelihood_ratio")

        if status in {FindingStatus.UNAVAILABLE, FindingStatus.ERROR}:
            failure_score = 0.0
            confidence = 0.0
            effective_llr = 0.0
        elif calibration_status != CalibrationStatus.WALK_FORWARD_CALIBRATED:
            effective_llr = 0.0
            if calibration_status == CalibrationStatus.PROVISIONAL:
                confidence = min(confidence, 0.50)
            else:
                confidence = 0.0

        object.__setattr__(self, "failure_score", failure_score)
        object.__setattr__(self, "reliability", reliability)
        object.__setattr__(self, "freshness", freshness)
        object.__setattr__(self, "confidence", confidence)
        object.__setattr__(self, "raw_log_likelihood_ratio", raw_llr)
        object.__setattr__(self, "log_likelihood_ratio", effective_llr)
        object.__setattr__(self, "odds_multiplier", math.exp(effective_llr))
        object.__setattr__(
            self,
            "verdict",
            verdict_for_failure_score(status, failure_score),
        )

        if (
            not isinstance(self.sample_size, int)
            or isinstance(self.sample_size, bool)
            or self.sample_size < 0
        ):
            raise ValueError("sample_size must be a non-negative integer")
        effective_sample_size = _finite_float(
            self.effective_sample_size,
            "effective_sample_size",
        )
        if effective_sample_size < 0:
            raise ValueError("effective_sample_size must be non-negative")
        if self.calibration_version is None or status in {
            FindingStatus.UNAVAILABLE,
            FindingStatus.ERROR,
        }:
            object.__setattr__(self, "sample_size", 0)
            effective_sample_size = 0.0
        object.__setattr__(self, "effective_sample_size", effective_sample_size)

        object.__setattr__(self, "source", _freeze_mapping(self.source, "source"))
        object.__setattr__(self, "window", _freeze_mapping(self.window, "window"))
        object.__setattr__(self, "metrics", _freeze_mapping(self.metrics, "metrics"))
        data_quality = _freeze_mapping(self.data_quality, "data_quality")
        if "score" not in data_quality:
            raise ValueError("data_quality must contain a top-level score")
        score = data_quality["score"]
        if isinstance(score, bool) or not isinstance(score, (int, float, Decimal)):
            raise TypeError("data_quality.score must be numeric")
        score_float = clamp(float(score), 0.0, 1.0)
        data_quality_copy = dict(data_quality)
        data_quality_copy["score"] = score_float
        object.__setattr__(
            self,
            "data_quality",
            _freeze_mapping(data_quality_copy, "data_quality"),
        )

        object.__setattr__(self, "drivers", tuple(str(item) for item in self.drivers))
        object.__setattr__(
            self,
            "contradictions",
            tuple(str(item) for item in self.contradictions),
        )
        object.__setattr__(self, "missing", tuple(str(item) for item in self.missing))
        object.__setattr__(self, "versions", _freeze_string_mapping(self.versions, "versions"))
        if status == FindingStatus.ERROR and not self.error_code:
            raise ValueError("error findings require error_code")


@dataclass(frozen=True)
class EvidenceRating:
    schema_version: str
    rating_id: str

    setup_id: str
    strategy_id: str
    strategy_version: str
    subject: str
    evaluated_at: datetime

    status: RatingStatus
    probability_mode: ProbabilityMode
    verdict: EvidenceVerdict

    base_failure_probability: float | None
    failure_probability: float | None
    base_log_odds: float | None
    evidence_log_likelihood_ratio: float
    final_log_odds: float | None

    confidence: int

    checks_eligible: int
    checks_available: int
    checks_calibrated: int
    checks_contributing: int

    group_adjustments: Mapping[str, float]
    findings: tuple[EvidenceFinding, ...]

    expected_r: float | None
    probability_3r: float | None
    stop_first_probability: float | None

    base_calibration_version: str | None
    base_calibration_reliability: float
    rating_policy_version: str
    registry_version: str
    outcome_version: str

    summary: str
    missing: tuple[str, ...]
    created_at: datetime

    def __post_init__(self) -> None:
        if self.schema_version != EVIDENCE_RATING_SCHEMA_VERSION:
            raise ValueError(f"schema_version must be {EVIDENCE_RATING_SCHEMA_VERSION!r}")
        object.__setattr__(self, "status", _coerce_enum(RatingStatus, self.status, "status"))
        object.__setattr__(
            self,
            "probability_mode",
            _coerce_enum(ProbabilityMode, self.probability_mode, "probability_mode"),
        )
        object.__setattr__(
            self,
            "verdict",
            _coerce_enum(EvidenceVerdict, self.verdict, "verdict"),
        )
        object.__setattr__(self, "evaluated_at", require_utc(self.evaluated_at, "evaluated_at"))
        object.__setattr__(self, "created_at", require_utc(self.created_at, "created_at"))

        for field_name in ("base_failure_probability", "failure_probability"):
            value = getattr(self, field_name)
            if value is not None:
                normalized = _finite_float(value, field_name)
                if not 0.0 <= normalized <= 1.0:
                    raise ValueError(f"{field_name} must be in [0, 1]")
                object.__setattr__(self, field_name, normalized)
        for field_name in ("base_log_odds", "final_log_odds", "expected_r"):
            value = getattr(self, field_name)
            if value is not None:
                object.__setattr__(self, field_name, _finite_float(value, field_name))
        for field_name in ("probability_3r", "stop_first_probability"):
            value = getattr(self, field_name)
            if value is not None:
                normalized = _finite_float(value, field_name)
                if not 0.0 <= normalized <= 1.0:
                    raise ValueError(f"{field_name} must be in [0, 1]")
                object.__setattr__(self, field_name, normalized)

        object.__setattr__(
            self,
            "evidence_log_likelihood_ratio",
            _finite_float(
                self.evidence_log_likelihood_ratio,
                "evidence_log_likelihood_ratio",
            ),
        )
        object.__setattr__(
            self,
            "base_calibration_reliability",
            clamp(
                _finite_float(
                    self.base_calibration_reliability,
                    "base_calibration_reliability",
                ),
                0.0,
                1.0,
            ),
        )
        if not isinstance(self.confidence, int) or isinstance(self.confidence, bool):
            raise TypeError("confidence must be an integer")
        object.__setattr__(self, "confidence", min(max(self.confidence, 0), 100))

        counts = (
            self.checks_eligible,
            self.checks_available,
            self.checks_calibrated,
            self.checks_contributing,
        )
        if any(not isinstance(item, int) or isinstance(item, bool) or item < 0 for item in counts):
            raise ValueError("check counts must be non-negative integers")
        if self.checks_available > self.checks_eligible:
            raise ValueError("checks_available cannot exceed checks_eligible")
        if self.checks_calibrated > self.checks_available:
            raise ValueError("checks_calibrated cannot exceed checks_available")
        if self.checks_contributing > self.checks_calibrated:
            raise ValueError("checks_contributing cannot exceed checks_calibrated")

        adjustments: dict[str, float] = {}
        for group, value in self.group_adjustments.items():
            if not isinstance(group, str):
                raise TypeError("group_adjustments keys must be strings")
            adjustments[group] = _finite_float(value, f"group_adjustments.{group}")
        object.__setattr__(self, "group_adjustments", MappingProxyType(adjustments))
        object.__setattr__(self, "findings", tuple(self.findings))
        object.__setattr__(self, "missing", tuple(str(item) for item in self.missing))


@runtime_checkable
class EvidenceModule(Protocol):
    module_id: ClassVar[str]
    module_version: ClassVar[str]

    def evaluate(self, context: EvidenceContext) -> EvidenceFinding: ...


__all__ = [
    "CalibrationRepository",
    "CalibrationStatus",
    "CollectorHealthRepository",
    "DataMode",
    "EVIDENCE_CONTEXT_SCHEMA_VERSION",
    "EVIDENCE_FINDING_SCHEMA_VERSION",
    "EVIDENCE_RATING_SCHEMA_VERSION",
    "EvidenceContext",
    "EvidenceFinding",
    "EvidenceModule",
    "EvidenceRating",
    "EvidenceVerdict",
    "FindingStatus",
    "InstrumentRepository",
    "JSONPrimitive",
    "JSONValue",
    "MarketDataRepository",
    "OutcomeDefinition",
    "ProbabilityMode",
    "RatingStatus",
    "StructureAnchorRef",
    "TaxonomyRepository",
    "clamp",
    "require_utc",
    "verdict_for_failure_score",
]

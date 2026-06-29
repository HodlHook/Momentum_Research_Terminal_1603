from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from types import MappingProxyType
from typing import Any, Mapping

from .contracts import DataMode


UTC = timezone.utc


def _utc(value: datetime, field_name: str) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must be timezone-aware")
    if value.utcoffset() != UTC.utcoffset(value):
        raise ValueError(f"{field_name} must be UTC")
    return value.astimezone(UTC)


def _freeze_mapping(value: Mapping[str, Any] | None) -> Mapping[str, Any]:
    return MappingProxyType(dict(value or {}))


def _mode_value(value: object) -> str:
    return str(getattr(value, "value", value))


@dataclass(frozen=True)
class TimeBoundQuery:
    evaluation_at: datetime
    feature_freeze_at: datetime
    data_mode: object = "live_as_known"
    start_at: datetime | None = None
    end_at: datetime | None = None
    limit: int | None = None

    def __post_init__(self) -> None:
        evaluation_at = _utc(self.evaluation_at, "evaluation_at")
        feature_freeze_at = _utc(self.feature_freeze_at, "feature_freeze_at")
        start_at = _utc(self.start_at, "start_at") if self.start_at is not None else None
        end_at = _utc(self.end_at, "end_at") if self.end_at is not None else None
        if feature_freeze_at < evaluation_at:
            raise ValueError("feature_freeze_at must be at or after evaluation_at")
        if start_at is not None and start_at > evaluation_at:
            raise ValueError("start_at must be at or before evaluation_at")
        if end_at is not None and end_at > evaluation_at:
            raise ValueError("end_at must be at or before evaluation_at")
        if start_at is not None and end_at is not None and start_at > end_at:
            raise ValueError("start_at must be at or before end_at")
        if self.limit is not None and self.limit <= 0:
            raise ValueError("limit must be positive")
        object.__setattr__(self, "evaluation_at", evaluation_at)
        object.__setattr__(self, "feature_freeze_at", feature_freeze_at)
        object.__setattr__(self, "start_at", start_at)
        object.__setattr__(self, "end_at", end_at)
        object.__setattr__(
            self,
            "data_mode",
            self.data_mode
            if isinstance(self.data_mode, DataMode)
            else DataMode(str(self.data_mode)),
        )

    @property
    def event_time_cutoff(self) -> datetime:
        return self.evaluation_at

    @property
    def availability_time_cutoff(self) -> datetime:
        return self.feature_freeze_at

    @property
    def data_mode_value(self) -> str:
        return _mode_value(self.data_mode)


@dataclass(frozen=True)
class CandleQuery(TimeBoundQuery):
    symbol: str = ""
    interval: str = ""
    venue: str = "hyperliquid"
    dex: str = "hyperliquid"
    require_final: bool = True

    def __post_init__(self) -> None:
        super().__post_init__()
        if not self.symbol.strip():
            raise ValueError("symbol is required")
        if not self.interval.strip():
            raise ValueError("interval is required")


@dataclass(frozen=True)
class TradeQuery(TimeBoundQuery):
    symbol: str = ""
    venue: str = "hyperliquid"
    dex: str = "hyperliquid"

    def __post_init__(self) -> None:
        super().__post_init__()
        if not self.symbol.strip():
            raise ValueError("symbol is required")


@dataclass(frozen=True)
class PriceBucketQuery(TimeBoundQuery):
    symbol: str = ""
    interval: str = "1m"
    venue: str = "hyperliquid"
    dex: str = "hyperliquid"

    def __post_init__(self) -> None:
        super().__post_init__()
        if not self.symbol.strip():
            raise ValueError("symbol is required")
        if not self.interval.strip():
            raise ValueError("interval is required")


@dataclass(frozen=True)
class AssetContextQuery(TimeBoundQuery):
    symbol: str = ""
    venue: str = "hyperliquid"
    dex: str = "hyperliquid"

    def __post_init__(self) -> None:
        super().__post_init__()
        if not self.symbol.strip():
            raise ValueError("symbol is required")


@dataclass(frozen=True)
class FundingQuery(TimeBoundQuery):
    symbol: str = ""
    venue: str = "hyperliquid"
    dex: str = "hyperliquid"

    def __post_init__(self) -> None:
        super().__post_init__()
        if not self.symbol.strip():
            raise ValueError("symbol is required")


@dataclass(frozen=True)
class OiCapQuery(TimeBoundQuery):
    symbol: str = ""
    venue: str = "hyperliquid"
    dex: str = "hyperliquid"

    def __post_init__(self) -> None:
        super().__post_init__()
        if not self.symbol.strip():
            raise ValueError("symbol is required")


@dataclass(frozen=True)
class InstrumentQuery:
    symbol: str
    at: datetime
    feature_freeze_at: datetime | None = None
    venue: str = "hyperliquid"
    dex: str = "hyperliquid"

    def __post_init__(self) -> None:
        if not self.symbol.strip():
            raise ValueError("symbol is required")
        at = _utc(self.at, "at")
        freeze = _utc(self.feature_freeze_at, "feature_freeze_at") if self.feature_freeze_at else at
        if freeze < at:
            raise ValueError("feature_freeze_at must be at or after at")
        object.__setattr__(self, "at", at)
        object.__setattr__(self, "feature_freeze_at", freeze)


@dataclass(frozen=True)
class InstrumentSnapshotQuery(TimeBoundQuery):
    symbols: tuple[str, ...] = ()
    venue: str = "hyperliquid"
    dex: str = "hyperliquid"

    def __post_init__(self) -> None:
        super().__post_init__()
        object.__setattr__(self, "symbols", tuple(self.symbols))


@dataclass(frozen=True)
class TaxonomyQuery:
    underlying_id: str
    valid_at: datetime
    known_at: datetime
    taxonomy_version: str | None = None

    def __post_init__(self) -> None:
        if not self.underlying_id.strip():
            raise ValueError("underlying_id is required")
        valid_at = _utc(self.valid_at, "valid_at")
        known_at = _utc(self.known_at, "known_at")
        object.__setattr__(self, "valid_at", valid_at)
        object.__setattr__(self, "known_at", known_at)


@dataclass(frozen=True)
class SectorPeerQuery:
    sector_id: str
    window_start: datetime
    evaluation_at: datetime
    knowledge_cutoff: datetime
    taxonomy_version: str | None = None
    exclude_underlying_ids: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        if not self.sector_id.strip():
            raise ValueError("sector_id is required")
        window_start = _utc(self.window_start, "window_start")
        evaluation_at = _utc(self.evaluation_at, "evaluation_at")
        knowledge_cutoff = _utc(self.knowledge_cutoff, "knowledge_cutoff")
        if window_start > evaluation_at:
            raise ValueError("window_start must be at or before evaluation_at")
        object.__setattr__(self, "window_start", window_start)
        object.__setattr__(self, "evaluation_at", evaluation_at)
        object.__setattr__(self, "knowledge_cutoff", knowledge_cutoff)
        object.__setattr__(self, "exclude_underlying_ids", frozenset(self.exclude_underlying_ids))


@dataclass(frozen=True)
class BaseRateQuery:
    strategy_id: str
    strategy_version: str
    setup_side: str
    outcome_version: str
    data_mode: object
    calibration_as_of: datetime
    market_regime: str | None = None
    analysis_interval: str | None = None
    compatibility: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "calibration_as_of",
            _utc(self.calibration_as_of, "calibration_as_of"),
        )
        object.__setattr__(
            self,
            "data_mode",
            self.data_mode
            if isinstance(self.data_mode, DataMode)
            else DataMode(str(self.data_mode)),
        )
        object.__setattr__(self, "compatibility", _freeze_mapping(self.compatibility))


@dataclass(frozen=True)
class CalibrationQuery:
    module_id: str
    module_version: str
    feature_version: str
    feature_mask: str
    strategy_id: str
    strategy_version: str
    setup_side: str
    outcome_version: str
    data_mode: object
    calibration_as_of: datetime
    analysis_interval: str | None = None
    market_regime: str | None = None
    compatibility: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "calibration_as_of",
            _utc(self.calibration_as_of, "calibration_as_of"),
        )
        object.__setattr__(
            self,
            "data_mode",
            self.data_mode
            if isinstance(self.data_mode, DataMode)
            else DataMode(str(self.data_mode)),
        )
        object.__setattr__(self, "compatibility", _freeze_mapping(self.compatibility))


@dataclass(frozen=True)
class RepositorySlice:
    rows: tuple[Mapping[str, Any], ...] = ()
    source: Mapping[str, Any] = field(default_factory=dict)
    coverage: Mapping[str, Any] = field(default_factory=dict)
    gaps: tuple[Mapping[str, Any], ...] = ()
    parser_version: str | None = None
    source_version: str | None = None
    event_time_cutoff: datetime | None = None
    availability_time_cutoff: datetime | None = None

    def __post_init__(self) -> None:
        rows = tuple(_freeze_mapping(row) for row in self.rows)
        gaps = tuple(_freeze_mapping(gap) for gap in self.gaps)
        object.__setattr__(self, "rows", rows)
        object.__setattr__(self, "source", _freeze_mapping(self.source))
        object.__setattr__(self, "coverage", _freeze_mapping(self.coverage))
        object.__setattr__(self, "gaps", gaps)
        if self.event_time_cutoff is not None:
            object.__setattr__(
                self,
                "event_time_cutoff",
                _utc(self.event_time_cutoff, "event_time_cutoff"),
            )
        if self.availability_time_cutoff is not None:
            object.__setattr__(
                self,
                "availability_time_cutoff",
                _utc(self.availability_time_cutoff, "availability_time_cutoff"),
            )

    def to_frame(self) -> Any:
        import pandas as pd

        return pd.DataFrame([dict(row) for row in self.rows])

    @property
    def frame(self) -> Any:
        return self.to_frame()


class CandleSlice(RepositorySlice):
    pass


class TradeSlice(RepositorySlice):
    pass


class PriceBucketSlice(RepositorySlice):
    pass


class AssetContextSlice(RepositorySlice):
    pass


class FundingSlice(RepositorySlice):
    pass


class OiCapSlice(RepositorySlice):
    pass


class InstrumentSnapshotSlice(RepositorySlice):
    pass


@dataclass(frozen=True)
class InstrumentIdentity:
    symbol: str
    underlying_id: str | None
    venue: str
    dex: str
    valid_at: datetime
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "valid_at", _utc(self.valid_at, "valid_at"))
        object.__setattr__(self, "metadata", _freeze_mapping(self.metadata))


@dataclass(frozen=True)
class SectorMembership:
    underlying_id: str
    sector_id: str
    taxonomy_version: str
    valid_from: datetime
    valid_to: datetime | None = None
    known_at: datetime | None = None
    confidence: float = 1.0
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "valid_from", _utc(self.valid_from, "valid_from"))
        if self.valid_to is not None:
            object.__setattr__(self, "valid_to", _utc(self.valid_to, "valid_to"))
        if self.known_at is not None:
            object.__setattr__(self, "known_at", _utc(self.known_at, "known_at"))
        object.__setattr__(self, "metadata", _freeze_mapping(self.metadata))


@dataclass(frozen=True)
class PeerCohort:
    sector_id: str
    members: tuple[InstrumentIdentity, ...] = ()
    taxonomy_version: str | None = None
    excluded: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "members", tuple(self.members))
        object.__setattr__(self, "excluded", _freeze_mapping(self.excluded))


@dataclass(frozen=True)
class SourceHealth:
    source_id: str
    observed_at: datetime
    status: str
    capabilities: frozenset[str] = frozenset()
    metrics: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "observed_at", _utc(self.observed_at, "observed_at"))
        object.__setattr__(self, "capabilities", frozenset(self.capabilities))
        object.__setattr__(self, "metrics", _freeze_mapping(self.metrics))

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from types import MappingProxyType
from typing import Any, Iterable, Mapping

import pandas as pd

from .queries import InstrumentQuery
from .repositories import (
    CalibrationRepository,
    CollectorHealthRepository,
    InstrumentRepository,
    MarketDataRepository,
    TaxonomyRepository,
)


UTC = timezone.utc
LATE_BEAR_ADAPTER_VERSION = "late-bear-evidence-adapter/v1"


def _utc(value: Any, field_name: str) -> datetime:
    timestamp = pd.Timestamp(value)
    if timestamp.tzinfo is None:
        raise ValueError(f"{field_name} must be timezone-aware")
    return timestamp.tz_convert("UTC").to_pydatetime()


def _decimal(value: Any | None) -> Decimal | None:
    if value is None:
        return None
    return Decimal(str(value))


def _mode(value: Any) -> Any:
    from .contracts import DataMode

    if isinstance(value, DataMode):
        return value
    return DataMode(str(value))


def late_bear_setup_id(
    candidate: Any,
    *,
    strategy_id: str = "late_bear",
    strategy_version: str = "late-bear/v1",
) -> str:
    evaluation_at = _utc(candidate.signal_time, "candidate.signal_time")
    identity = (
        f"{strategy_id}\0{strategy_version}\0{candidate.coin}\0"
        f"{evaluation_at.isoformat()}\0short"
    )
    digest = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
    return f"late-bear:{candidate.coin}:{digest}"


@dataclass(frozen=True)
class LateBearContextAdapter:
    market_data: MarketDataRepository
    instruments: InstrumentRepository
    calibrations: CalibrationRepository
    taxonomy: TaxonomyRepository | None = None
    collector_health: CollectorHealthRepository | None = None
    strategy_id: str = "late_bear"
    strategy_version: str = "late-bear/v1"
    setup_interval: str = "1d"
    analysis_interval: str | None = None
    venue: str = "hyperliquid"
    dex: str = "hyperliquid"
    adapter_version: str = LATE_BEAR_ADAPTER_VERSION

    def adapt(
        self,
        candidate: Any,
        *,
        outcome_definition: Any,
        outcome_version: str | None = None,
        setup_id: str | None = None,
        feature_freeze_at: datetime | None = None,
        calibration_as_of: datetime | None = None,
        data_mode: Any = "live_as_known",
        market_regime: str = "unknown",
        underlying_id: str | None = None,
        decline_start_at: datetime | None = None,
        structure_anchors: Iterable[Any] = (),
        break_level_semantically_applicable: bool = True,
        capabilities: Iterable[str] | None = None,
        metadata: Mapping[str, Any] | None = None,
    ) -> Any:
        from .contracts import EvidenceContext

        evaluation_at = _utc(candidate.signal_time, "candidate.signal_time")
        freeze_at = (
            _utc(feature_freeze_at, "feature_freeze_at")
            if feature_freeze_at is not None
            else evaluation_at
        )
        calibration_cutoff = (
            _utc(calibration_as_of, "calibration_as_of")
            if calibration_as_of is not None
            else evaluation_at
        )
        bounce_start_at = _utc(candidate.local_low_time, "candidate.local_low_time")
        decline_at = (
            _utc(decline_start_at, "decline_start_at")
            if decline_start_at is not None
            else None
        )
        if freeze_at < evaluation_at:
            raise ValueError("feature_freeze_at must be at or after evaluation_at")
        if calibration_cutoff > freeze_at:
            raise ValueError("calibration_as_of must be at or before feature_freeze_at")
        if bounce_start_at > evaluation_at:
            raise ValueError("candidate.local_low_time must be at or before signal_time")
        if decline_at is not None and decline_at >= bounce_start_at:
            raise ValueError("decline_start_at must be before candidate.local_low_time")

        resolved_underlying = underlying_id
        if resolved_underlying is None:
            identity = self.instruments.resolve(
                InstrumentQuery(
                    symbol=str(candidate.coin),
                    at=evaluation_at,
                    feature_freeze_at=freeze_at,
                    venue=self.venue,
                    dex=self.dex,
                )
            )
            if identity is not None:
                resolved_underlying = identity.underlying_id

        resolved_capabilities = (
            frozenset(str(value) for value in capabilities)
            if capabilities is not None
            else (
                self.collector_health.capabilities(freeze_at)
                if self.collector_health is not None
                else frozenset()
            )
        )
        resolved_outcome_version = outcome_version or getattr(
            outcome_definition, "version", None
        ) or getattr(outcome_definition, "outcome_version", None)
        if not resolved_outcome_version:
            raise ValueError("outcome_version is required")

        diagnostics = {
            "adapter_version": self.adapter_version,
            "candidate_status": str(candidate.status),
            "pullback_high": str(Decimal(str(candidate.pullback_high))),
            "pullback_high_time": _utc(
                candidate.pullback_high_time,
                "candidate.pullback_high_time",
            ).isoformat().replace("+00:00", "Z"),
            "aggressive_trigger": str(Decimal(str(candidate.aggressive_trigger))),
            "planned_entry": str(Decimal(str(candidate.planned_entry))),
            "stop": str(Decimal(str(candidate.stop))),
        }
        diagnostics.update(dict(metadata or {}))

        return EvidenceContext(
            schema_version="evidence-context/v1",
            setup_id=setup_id
            or late_bear_setup_id(
                candidate,
                strategy_id=self.strategy_id,
                strategy_version=self.strategy_version,
            ),
            strategy_id=self.strategy_id,
            strategy_version=self.strategy_version,
            setup_side="short",
            setup_score=float(candidate.setup_score),
            symbol=str(candidate.coin),
            underlying_id=resolved_underlying,
            venue=self.venue,
            dex=self.dex,
            setup_interval=self.setup_interval,
            analysis_interval=self.analysis_interval or self.setup_interval,
            market_regime=market_regime,
            evaluation_at=evaluation_at,
            feature_freeze_at=freeze_at,
            calibration_as_of=calibration_cutoff,
            data_mode=_mode(data_mode),
            decline_start_at=decline_at,
            bounce_start_at=bounce_start_at,
            bounce_anchor_price=_decimal(candidate.local_low),
            bounce_anchor_kind="setup_low",
            break_level=(
                _decimal(candidate.clean_trigger)
                if break_level_semantically_applicable
                else None
            ),
            break_level_known_at=(
                evaluation_at if break_level_semantically_applicable else None
            ),
            structure_anchors=tuple(structure_anchors),
            outcome_version=str(resolved_outcome_version),
            outcome_definition=outcome_definition,
            capabilities=resolved_capabilities,
            market_data=self.market_data,
            instruments=self.instruments,
            taxonomy=self.taxonomy,
            calibrations=self.calibrations,
            collector_health=self.collector_health,
            metadata=MappingProxyType(diagnostics),
        )

    __call__ = adapt


def context_from_late_bear(
    candidate: Any,
    *,
    market_data: MarketDataRepository,
    instruments: InstrumentRepository,
    calibrations: CalibrationRepository,
    outcome_definition: Any,
    taxonomy: TaxonomyRepository | None = None,
    collector_health: CollectorHealthRepository | None = None,
    **kwargs: Any,
) -> Any:
    adapter_keys = {
        "strategy_id",
        "strategy_version",
        "setup_interval",
        "analysis_interval",
        "venue",
        "dex",
        "adapter_version",
    }
    adapter_kwargs = {
        key: kwargs.pop(key)
        for key in tuple(kwargs)
        if key in adapter_keys
    }
    adapter = LateBearContextAdapter(
        market_data=market_data,
        instruments=instruments,
        calibrations=calibrations,
        taxonomy=taxonomy,
        collector_health=collector_health,
        **adapter_kwargs,
    )
    return adapter.adapt(
        candidate,
        outcome_definition=outcome_definition,
        **kwargs,
    )


adapt_late_bear_candidate = context_from_late_bear
build_late_bear_context = context_from_late_bear

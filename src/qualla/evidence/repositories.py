from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping, Protocol, Sequence, runtime_checkable

import pandas as pd

from .queries import (
    AssetContextQuery,
    AssetContextSlice,
    BaseRateQuery,
    CalibrationQuery,
    CandleQuery,
    CandleSlice,
    FundingQuery,
    FundingSlice,
    InstrumentIdentity,
    InstrumentQuery,
    InstrumentSnapshotQuery,
    InstrumentSnapshotSlice,
    OiCapQuery,
    OiCapSlice,
    PeerCohort,
    PriceBucketQuery,
    PriceBucketSlice,
    RepositorySlice,
    SectorMembership,
    SectorPeerQuery,
    SourceHealth,
    TaxonomyQuery,
    TradeQuery,
    TradeSlice,
)
from .storage import EvidenceStore, datetime_from_epoch_ms, utc_epoch_ms
from .storage import canonical_hash
from .releases import calibration_release_scope
from .contracts import CalibrationStatus


UTC = timezone.utc


@runtime_checkable
class MarketDataRepository(Protocol):
    def candles(self, query: CandleQuery) -> CandleSlice: ...

    def trades(self, query: TradeQuery) -> TradeSlice: ...

    def price_buckets(self, query: PriceBucketQuery) -> PriceBucketSlice: ...

    def asset_contexts(self, query: AssetContextQuery) -> AssetContextSlice: ...

    def funding(self, query: FundingQuery) -> FundingSlice: ...

    def oi_caps(self, query: OiCapQuery) -> OiCapSlice: ...


@runtime_checkable
class InstrumentRepository(Protocol):
    def resolve(self, query: InstrumentQuery) -> InstrumentIdentity | None: ...

    def snapshot(self, query: InstrumentSnapshotQuery) -> InstrumentSnapshotSlice: ...


@runtime_checkable
class TaxonomyRepository(Protocol):
    def membership(self, query: TaxonomyQuery) -> SectorMembership | None: ...

    def peers(self, query: SectorPeerQuery) -> PeerCohort: ...


@runtime_checkable
class CalibrationRepository(Protocol):
    def base_rate(self, query: BaseRateQuery) -> Any | None: ...

    def module_artifact(self, query: CalibrationQuery) -> Any | None: ...


@runtime_checkable
class CollectorHealthRepository(Protocol):
    def capabilities(self, at: datetime) -> frozenset[str]: ...

    def health(self, source_id: str, at: datetime) -> SourceHealth | None: ...


class EmptyMarketDataRepository:
    def candles(self, query: CandleQuery) -> CandleSlice:
        return _empty_slice(CandleSlice, query, "candles")

    def trades(self, query: TradeQuery) -> TradeSlice:
        return _empty_slice(TradeSlice, query, "trades")

    def price_buckets(self, query: PriceBucketQuery) -> PriceBucketSlice:
        return _empty_slice(PriceBucketSlice, query, "price_buckets")

    def asset_contexts(self, query: AssetContextQuery) -> AssetContextSlice:
        return _empty_slice(AssetContextSlice, query, "asset_contexts")

    def funding(self, query: FundingQuery) -> FundingSlice:
        return _empty_slice(FundingSlice, query, "funding")

    def oi_caps(self, query: OiCapQuery) -> OiCapSlice:
        return _empty_slice(OiCapSlice, query, "oi_caps")


class InMemoryMarketDataRepository(EmptyMarketDataRepository):
    """Deterministic repository for module tests and already-loaded frames."""

    def __init__(
        self,
        *,
        candles: Mapping[Any, Any] | Any | None = None,
        trades: Mapping[Any, Any] | Any | None = None,
        price_buckets: Mapping[Any, Any] | Any | None = None,
        asset_contexts: Mapping[Any, Any] | Any | None = None,
        funding: Mapping[Any, Any] | Any | None = None,
        oi_caps: Mapping[Any, Any] | Any | None = None,
        source_id: str = "in-memory",
        source_version: str = "in-memory/v1",
        parser_version: str = "in-memory/v1",
    ) -> None:
        self._datasets = {
            "candles": candles,
            "trades": trades,
            "price_buckets": price_buckets,
            "asset_contexts": asset_contexts,
            "funding": funding,
            "oi_caps": oi_caps,
        }
        self.source_id = source_id
        self.source_version = source_version
        self.parser_version = parser_version

    def candles(self, query: CandleQuery) -> CandleSlice:
        return self._read("candles", query, CandleSlice)

    def trades(self, query: TradeQuery) -> TradeSlice:
        return self._read("trades", query, TradeSlice)

    def price_buckets(self, query: PriceBucketQuery) -> PriceBucketSlice:
        return self._read("price_buckets", query, PriceBucketSlice)

    def asset_contexts(self, query: AssetContextQuery) -> AssetContextSlice:
        return self._read("asset_contexts", query, AssetContextSlice)

    def funding(self, query: FundingQuery) -> FundingSlice:
        return self._read("funding", query, FundingSlice)

    def oi_caps(self, query: OiCapQuery) -> OiCapSlice:
        return self._read("oi_caps", query, OiCapSlice)

    def _read(
        self,
        dataset: str,
        query: Any,
        slice_type: type[RepositorySlice],
    ) -> Any:
        source = self._datasets[dataset]
        selected = _select_dataset(source, query, dataset)
        frame = _to_frame(selected)
        filtered, availability_assumption = _filter_frame(frame, query, dataset)
        rows = tuple(filtered.to_dict(orient="records"))
        return slice_type(
            rows=rows,
            source={
                "source_id": self.source_id,
                "dataset": dataset,
                "availability_assumption": availability_assumption,
            },
            coverage={
                "state": "available" if rows else "empty",
                "row_count": len(rows),
            },
            gaps=(),
            parser_version=self.parser_version,
            source_version=self.source_version,
            event_time_cutoff=query.evaluation_at,
            availability_time_cutoff=query.feature_freeze_at,
        )


class LegacyCandleRepository(EmptyMarketDataRepository):
    """Read-only adapter over the existing data/candles/<interval> CSV layout."""

    def __init__(
        self,
        data_dir: str | Path = Path("data"),
        *,
        source_id: str = "legacy-csv-candles",
        source_version: str = "legacy-csv/v1",
        parser_version: str = "qualla-storage/v1",
    ) -> None:
        self.data_dir = Path(data_dir)
        self.source_id = source_id
        self.source_version = source_version
        self.parser_version = parser_version
        self._candle_cache: dict[tuple[str, str], pd.DataFrame] = {}

    def candles(self, query: CandleQuery) -> CandleSlice:
        from qualla.storage import load_candles

        cache_key = (str(query.symbol), str(query.interval))
        if cache_key not in self._candle_cache:
            self._candle_cache[cache_key] = load_candles(query.symbol, query.interval, self.data_dir)
        frame = self._candle_cache[cache_key]
        filtered, availability_assumption = _filter_frame(frame, query, "candles")
        rows = tuple(filtered.to_dict(orient="records"))
        return CandleSlice(
            rows=rows,
            source={
                "source_id": self.source_id,
                "dataset": "candles",
                "path": str(
                    self.data_dir
                    / "candles"
                    / query.interval
                    / f"{_safe_symbol(query.symbol)}.csv"
                ),
                "availability_assumption": availability_assumption,
            },
            coverage={
                "state": "available" if rows else "empty",
                "row_count": len(rows),
                "gap_state": "unknown",
            },
            gaps=(),
            parser_version=self.parser_version,
            source_version=self.source_version,
            event_time_cutoff=query.evaluation_at,
            availability_time_cutoff=query.feature_freeze_at,
        )


LegacyCSVMarketDataRepository = LegacyCandleRepository
InMemoryCandleRepository = InMemoryMarketDataRepository
InMemoryRepository = InMemoryMarketDataRepository


class SQLiteMarketDataRepository(EmptyMarketDataRepository):
    def __init__(self, store: EvidenceStore | str | Path) -> None:
        self.store = store if isinstance(store, EvidenceStore) else EvidenceStore(store, migrate=False)

    def candles(self, query: CandleQuery) -> CandleSlice:
        return self._read("candles", query, CandleSlice)

    def trades(self, query: TradeQuery) -> TradeSlice:
        return self._read("trades", query, TradeSlice)

    def price_buckets(self, query: PriceBucketQuery) -> PriceBucketSlice:
        return self._read("price_buckets", query, PriceBucketSlice)

    def asset_contexts(self, query: AssetContextQuery) -> AssetContextSlice:
        return self._read("asset_contexts", query, AssetContextSlice)

    def funding(self, query: FundingQuery) -> FundingSlice:
        return self._read("funding", query, FundingSlice)

    def oi_caps(self, query: OiCapQuery) -> OiCapSlice:
        return self._read("oi_caps", query, OiCapSlice)

    def _read(
        self,
        dataset: str,
        query: Any,
        slice_type: type[RepositorySlice],
    ) -> Any:
        clauses = [
            "dataset = ?",
            "venue = ?",
            "dex = ?",
            "symbol = ?",
            "event_at_ms <= ?",
        ]
        values: list[Any] = [
            dataset,
            query.venue,
            query.dex,
            query.symbol,
            utc_epoch_ms(query.evaluation_at),
        ]
        interval = getattr(query, "interval", "")
        if interval:
            clauses.append("interval = ?")
            values.append(interval)
        if query.start_at is not None:
            clauses.append("event_at_ms >= ?")
            values.append(utc_epoch_ms(query.start_at))
        if query.end_at is not None:
            clauses.append("event_at_ms <= ?")
            values.append(utc_epoch_ms(query.end_at))
        if query.data_mode_value == "live_as_known":
            clauses.append("available_at_ms <= ?")
            values.append(utc_epoch_ms(query.feature_freeze_at))
        sql = (
            """
            SELECT payload_json, source_id, parser_version, source_version,
                   event_at_ms, available_at_ms
            FROM evidence_market_rows
            WHERE """
            + " AND ".join(clauses)
            + " ORDER BY event_at_ms, available_at_ms, row_key"
        )
        with self.store.connection(read_only=True) as connection:
            result = connection.execute(sql, tuple(values)).fetchall()
        if query.limit is not None:
            result = result[-query.limit :]
        rows = tuple(json.loads(row["payload_json"]) for row in result)
        source_ids = sorted({str(row["source_id"]) for row in result})
        parser_versions = sorted(
            {str(row["parser_version"]) for row in result if row["parser_version"]}
        )
        source_versions = sorted(
            {str(row["source_version"]) for row in result if row["source_version"]}
        )
        return slice_type(
            rows=rows,
            source={
                "source_id": source_ids[0] if len(source_ids) == 1 else "multiple",
                "source_ids": source_ids,
                "dataset": dataset,
            },
            coverage={
                "state": "available" if rows else "empty",
                "row_count": len(rows),
            },
            gaps=(),
            parser_version=",".join(parser_versions) or None,
            source_version=",".join(source_versions) or None,
            event_time_cutoff=query.evaluation_at,
            availability_time_cutoff=query.feature_freeze_at,
        )


SQLiteRepository = SQLiteMarketDataRepository


class CompositeMarketDataRepository(EmptyMarketDataRepository):
    """Use repositories in order, returning the first non-empty slice."""

    def __init__(self, *repositories: MarketDataRepository) -> None:
        self.repositories = tuple(repositories)

    def _first(self, method: str, query: Any, slice_type: type[RepositorySlice]) -> Any:
        last = _empty_slice(slice_type, query, method)
        for repository in self.repositories:
            current = getattr(repository, method)(query)
            last = current
            if current.rows:
                return current
        return last

    def candles(self, query: CandleQuery) -> CandleSlice:
        return self._first("candles", query, CandleSlice)

    def trades(self, query: TradeQuery) -> TradeSlice:
        return self._first("trades", query, TradeSlice)

    def price_buckets(self, query: PriceBucketQuery) -> PriceBucketSlice:
        return self._first("price_buckets", query, PriceBucketSlice)

    def asset_contexts(self, query: AssetContextQuery) -> AssetContextSlice:
        return self._first("asset_contexts", query, AssetContextSlice)

    def funding(self, query: FundingQuery) -> FundingSlice:
        return self._first("funding", query, FundingSlice)

    def oi_caps(self, query: OiCapQuery) -> OiCapSlice:
        return self._first("oi_caps", query, OiCapSlice)


class InMemoryInstrumentRepository:
    def __init__(
        self,
        instruments: Mapping[str, InstrumentIdentity | Mapping[str, Any]] | None = None,
        snapshots: Any | None = None,
    ) -> None:
        self._instruments = dict(instruments or {})
        self._snapshots = snapshots

    def resolve(self, query: InstrumentQuery) -> InstrumentIdentity | None:
        value = self._instruments.get(query.symbol)
        if value is None:
            return None
        if isinstance(value, InstrumentIdentity):
            return value
        return InstrumentIdentity(
            symbol=str(value.get("symbol", query.symbol)),
            underlying_id=value.get("underlying_id"),
            venue=str(value.get("venue", query.venue)),
            dex=str(value.get("dex", query.dex)),
            valid_at=query.at,
            metadata=dict(value.get("metadata", {})),
        )

    def snapshot(self, query: InstrumentSnapshotQuery) -> InstrumentSnapshotSlice:
        frame = _to_frame(self._snapshots)
        filtered, assumption = _filter_frame(frame, query, "instrument_snapshots")
        if query.symbols and "symbol" in filtered:
            filtered = filtered.loc[filtered["symbol"].astype(str).isin(query.symbols)]
        return InstrumentSnapshotSlice(
            rows=tuple(filtered.to_dict(orient="records")),
            source={
                "source_id": "in-memory-instruments",
                "availability_assumption": assumption,
            },
            coverage={"row_count": len(filtered)},
            event_time_cutoff=query.evaluation_at,
            availability_time_cutoff=query.feature_freeze_at,
        )


class SQLiteInstrumentRepository:
    def __init__(self, store: EvidenceStore | str | Path) -> None:
        self.store = store if isinstance(store, EvidenceStore) else EvidenceStore(store, migrate=False)

    def resolve(self, query: InstrumentQuery) -> InstrumentIdentity | None:
        with self.store.connection(read_only=True) as connection:
            row = connection.execute(
                """
                SELECT underlying_id, payload_json, observed_at_ms
                FROM evidence_instrument_snapshots
                WHERE symbol = ? AND venue = ? AND dex = ?
                  AND observed_at_ms <= ? AND available_at_ms <= ?
                ORDER BY observed_at_ms DESC, available_at_ms DESC
                LIMIT 1
                """,
                (
                    query.symbol,
                    query.venue,
                    query.dex,
                    utc_epoch_ms(query.at),
                    utc_epoch_ms(query.feature_freeze_at or query.at),
                ),
            ).fetchone()
        if row is None:
            return None
        payload = json.loads(row["payload_json"])
        return InstrumentIdentity(
            symbol=query.symbol,
            underlying_id=row["underlying_id"],
            venue=query.venue,
            dex=query.dex,
            valid_at=datetime_from_epoch_ms(int(row["observed_at_ms"])),
            metadata=payload,
        )

    def snapshot(self, query: InstrumentSnapshotQuery) -> InstrumentSnapshotSlice:
        clauses = [
            "venue = ?",
            "dex = ?",
            "observed_at_ms <= ?",
        ]
        values: list[Any] = [
            query.venue,
            query.dex,
            utc_epoch_ms(query.evaluation_at),
        ]
        if query.data_mode_value == "live_as_known":
            clauses.append("available_at_ms <= ?")
            values.append(utc_epoch_ms(query.feature_freeze_at))
        if query.symbols:
            clauses.append("symbol IN (" + ",".join("?" for _ in query.symbols) + ")")
            values.extend(query.symbols)
        with self.store.connection(read_only=True) as connection:
            rows = connection.execute(
                """
                SELECT payload_json
                FROM evidence_instrument_snapshots
                WHERE """
                + " AND ".join(clauses)
                + " ORDER BY observed_at_ms, symbol",
                tuple(values),
            ).fetchall()
        payloads = tuple(json.loads(row["payload_json"]) for row in rows)
        return InstrumentSnapshotSlice(
            rows=payloads,
            source={"source_id": "sqlite-instrument-snapshots"},
            coverage={"row_count": len(payloads)},
            event_time_cutoff=query.evaluation_at,
            availability_time_cutoff=query.feature_freeze_at,
        )


class InMemoryTaxonomyRepository:
    def __init__(
        self,
        memberships: Iterable[SectorMembership] = (),
        instruments: Mapping[str, InstrumentIdentity] | None = None,
    ) -> None:
        self._memberships = tuple(memberships)
        self._instruments = dict(instruments or {})

    def membership(self, query: TaxonomyQuery) -> SectorMembership | None:
        candidates = []
        for membership in self._memberships:
            if membership.underlying_id != query.underlying_id:
                continue
            if query.taxonomy_version and membership.taxonomy_version != query.taxonomy_version:
                continue
            if membership.valid_from > query.valid_at:
                continue
            if membership.valid_to is not None and membership.valid_to <= query.valid_at:
                continue
            if membership.known_at is not None and membership.known_at > query.known_at:
                continue
            candidates.append(membership)
        if not candidates:
            return None
        return max(candidates, key=lambda item: (item.valid_from, item.known_at or item.valid_from))

    def peers(self, query: SectorPeerQuery) -> PeerCohort:
        members: list[InstrumentIdentity] = []
        excluded: dict[str, str] = {}
        for membership in self._memberships:
            if membership.sector_id != query.sector_id:
                continue
            if query.taxonomy_version and membership.taxonomy_version != query.taxonomy_version:
                continue
            if membership.underlying_id in query.exclude_underlying_ids:
                excluded[membership.underlying_id] = "explicitly_excluded"
                continue
            if membership.valid_from > query.window_start:
                excluded[membership.underlying_id] = "not_valid_at_window_start"
                continue
            if membership.valid_to is not None and membership.valid_to <= query.evaluation_at:
                excluded[membership.underlying_id] = "not_valid_through_evaluation"
                continue
            if membership.known_at is not None and membership.known_at > query.knowledge_cutoff:
                excluded[membership.underlying_id] = "not_known_at_cutoff"
                continue
            instrument = self._instruments.get(membership.underlying_id)
            if instrument is None:
                excluded[membership.underlying_id] = "instrument_missing"
                continue
            members.append(instrument)
        return PeerCohort(
            sector_id=query.sector_id,
            members=tuple(sorted(members, key=lambda item: item.symbol)),
            taxonomy_version=query.taxonomy_version,
            excluded=excluded,
        )


class InMemoryCalibrationRepository:
    def __init__(
        self,
        *,
        base_rates: Iterable[Any] = (),
        module_artifacts: Iterable[Any] = (),
    ) -> None:
        self._base_rates = tuple(base_rates)
        self._module_artifacts = tuple(module_artifacts)

    def base_rate(self, query: BaseRateQuery) -> Any | None:
        return _newest_compatible(self._base_rates, query, base=True)

    def module_artifact(self, query: CalibrationQuery) -> Any | None:
        return _newest_compatible(self._module_artifacts, query, base=False)


class SQLiteCalibrationRepository:
    def __init__(self, store: EvidenceStore | str | Path) -> None:
        self.store = store if isinstance(store, EvidenceStore) else EvidenceStore(store, migrate=False)

    def base_rate(self, query: BaseRateQuery) -> Any | None:
        return self._find("base_rate", None, query)

    def module_artifact(self, query: CalibrationQuery) -> Any | None:
        return self._find("module", query.module_id, query)

    def _find(self, artifact_type: str, module_id: str | None, query: Any) -> Any | None:
        clauses = ["artifact_type = ?", "revoked_at_ms IS NULL"]
        values: list[Any] = [artifact_type]
        if module_id is not None:
            clauses.append("module_id = ?")
            values.append(module_id)
        with self.store.connection(read_only=True) as connection:
            rows = connection.execute(
                """
                SELECT artifact_id, payload_json
                FROM calibration_artifacts
                WHERE """
                + " AND ".join(clauses)
                + " ORDER BY artifact_id",
                tuple(values),
            ).fetchall()
        compatible: list[tuple[datetime, dict[str, Any]]] = []
        for row in rows:
            payload = json.loads(row["payload_json"])
            if not _artifact_matches(
                payload,
                query,
                base=artifact_type == "base_rate",
            ):
                continue
            release = self.store.latest_calibration_release(
                calibration_release_scope(payload),
                as_of=query.calibration_as_of,
            )
            effective_at: datetime | None = None
            if (
                release is not None
                and release["artifact_id"] == row["artifact_id"]
                and release["artifact_hash"] == canonical_hash(payload)
            ):
                effective_at = release["released_at"]
                payload = {
                    **payload,
                    "publication_status": "production",
                    "published_at": effective_at,
                    "release_action": release["action"],
                    "release_approver": release["approver"],
                }
            if effective_at is None or effective_at > query.calibration_as_of:
                continue
            compatible.append((effective_at, payload))
        if not compatible:
            return None
        compatible.sort(key=lambda item: (item[0], str(item[1].get("artifact_id"))), reverse=True)
        if len(compatible) > 1 and compatible[0][0] == compatible[1][0]:
            raise ValueError(
                "multiple calibration artifacts share the same compatibility and release time"
            )
        return _CalibrationArtifactView(compatible[0][1])


class _CalibrationArtifactView(Mapping[str, Any]):
    """Mapping-compatible runtime view with score-to-LLR behavior."""

    def __init__(self, payload: Mapping[str, Any]) -> None:
        self._payload = dict(payload)

    def __getitem__(self, key: str) -> Any:
        return self._payload[key]

    def __iter__(self) -> Iterator[str]:
        return iter(self._payload)

    def __len__(self) -> int:
        return len(self._payload)

    def __getattr__(self, name: str) -> Any:
        try:
            return self._payload[name]
        except KeyError as exc:
            raise AttributeError(name) from exc

    @property
    def calibration_status(self) -> CalibrationStatus:
        return CalibrationStatus(str(self._payload.get("status")))

    def log_likelihood_ratio(self, score: float | int) -> float:
        value = float(score)
        buckets = self._payload.get("buckets")
        if not isinstance(buckets, Sequence) or isinstance(buckets, (str, bytes)):
            raise ValueError("base-rate artifacts do not map scores to likelihood ratios")
        for bucket in buckets:
            if not isinstance(bucket, Mapping):
                continue
            upper = bucket.get("upper_bound")
            if upper is None or value <= float(upper):
                return float(bucket["log_likelihood_ratio"])
        raise ValueError("calibration artifact has no usable score bucket")

    score_to_llr = log_likelihood_ratio
    predict_llr = log_likelihood_ratio


class SQLiteCollectorHealthRepository:
    def __init__(self, store: EvidenceStore | str | Path) -> None:
        self.store = store if isinstance(store, EvidenceStore) else EvidenceStore(store, migrate=False)

    def capabilities(self, at: datetime) -> frozenset[str]:
        capabilities: set[str] = set()
        for payload in self.store.list_source_health(at=at):
            if payload.get("status") in {"healthy", "available", "degraded", "partial"}:
                capabilities.update(str(value) for value in payload.get("capabilities", ()))
        return frozenset(capabilities)

    def health(self, source_id: str, at: datetime) -> SourceHealth | None:
        payload = self.store.get_source_health(source_id, at=at)
        if payload is None:
            return None
        observed = pd.Timestamp(payload["observed_at"])
        observed_at = observed.to_pydatetime()
        return SourceHealth(
            source_id=str(payload["source_id"]),
            observed_at=observed_at,
            status=str(payload["status"]),
            capabilities=frozenset(payload.get("capabilities", ())),
            metrics=dict(payload.get("metrics", {})),
        )


class EmptyInstrumentRepository:
    def resolve(self, query: InstrumentQuery) -> InstrumentIdentity | None:
        return None

    def snapshot(self, query: InstrumentSnapshotQuery) -> InstrumentSnapshotSlice:
        return _empty_slice(InstrumentSnapshotSlice, query, "instrument_snapshots")


class EmptyCalibrationRepository:
    def base_rate(self, query: BaseRateQuery) -> Any | None:
        return None

    def module_artifact(self, query: CalibrationQuery) -> Any | None:
        return None


def _empty_slice(
    slice_type: type[RepositorySlice],
    query: Any,
    dataset: str,
) -> Any:
    return slice_type(
        rows=(),
        source={"source_id": "unavailable", "dataset": dataset},
        coverage={"state": "unavailable", "row_count": 0},
        gaps=(),
        event_time_cutoff=query.evaluation_at,
        availability_time_cutoff=query.feature_freeze_at,
    )


def _select_dataset(source: Any, query: Any, dataset: str) -> Any:
    if not isinstance(source, Mapping):
        return source
    keys: list[Any] = []
    symbol = getattr(query, "symbol", None)
    interval = getattr(query, "interval", None)
    if symbol is not None and interval:
        keys.extend(
            [
                (symbol, interval, getattr(query, "venue", None), getattr(query, "dex", None)),
                (symbol, interval),
            ]
        )
    if symbol is not None:
        keys.append(symbol)
    keys.extend([dataset, "default"])
    for key in keys:
        if key in source:
            return source[key]
    return None


def _to_frame(value: Any) -> pd.DataFrame:
    if value is None:
        return pd.DataFrame()
    if isinstance(value, pd.DataFrame):
        return value.copy(deep=True)
    if isinstance(value, RepositorySlice):
        return value.to_frame()
    if isinstance(value, Mapping):
        return pd.DataFrame([dict(value)])
    return pd.DataFrame(list(value))


def _filter_frame(
    frame: pd.DataFrame,
    query: Any,
    dataset: str,
) -> tuple[pd.DataFrame, str]:
    if frame.empty:
        return frame.copy(), "not_applicable"
    result = frame.copy(deep=True)
    event_column = _event_column(result, dataset)
    if event_column is None:
        raise ValueError(f"{dataset} rows require an event-time column")
    result[event_column] = pd.to_datetime(result[event_column], utc=True, errors="coerce")
    result = result.loc[result[event_column].notna()]
    event_cutoff = pd.Timestamp(query.evaluation_at)
    result = result.loc[result[event_column] <= event_cutoff]
    if query.start_at is not None:
        result = result.loc[result[event_column] >= pd.Timestamp(query.start_at)]
    if query.end_at is not None:
        result = result.loc[result[event_column] <= pd.Timestamp(query.end_at)]
    if dataset == "candles" and getattr(query, "require_final", False) and "is_final" in result:
        result = result.loc[result["is_final"].fillna(False).astype(bool)]

    availability_column = _first_column(
        result,
        ("available_at", "received_at", "known_at", "observed_at"),
    )
    assumption = "recorded"
    if availability_column is not None:
        result[availability_column] = pd.to_datetime(
            result[availability_column], utc=True, errors="coerce"
        )
        result = result.loc[result[availability_column].notna()]
        if query.data_mode_value == "live_as_known":
            result = result.loc[
                result[availability_column] <= pd.Timestamp(query.feature_freeze_at)
            ]
    else:
        assumption = "event_time"
        if query.data_mode_value == "live_as_known":
            result = result.loc[result[event_column] <= pd.Timestamp(query.feature_freeze_at)]
    sort_columns = [event_column]
    if availability_column is not None and availability_column != event_column:
        sort_columns.append(availability_column)
    result = result.sort_values(sort_columns, kind="mergesort")
    if query.limit is not None:
        result = result.tail(query.limit)
    return result.reset_index(drop=True), assumption


def _event_column(frame: pd.DataFrame, dataset: str) -> str | None:
    choices = {
        "candles": ("close_time", "end_time", "time"),
        "trades": ("exchange_time", "event_time", "time"),
        "price_buckets": ("bucket_end_at", "close_time", "event_time", "time"),
        "asset_contexts": ("observed_at", "event_time", "time"),
        "funding": ("funding_time", "event_time", "time"),
        "oi_caps": ("observed_at", "event_time", "time"),
        "instrument_snapshots": ("observed_at", "event_time", "time"),
    }
    return _first_column(frame, choices.get(dataset, ("event_time", "time")))


def _first_column(frame: pd.DataFrame, choices: Sequence[str]) -> str | None:
    return next((name for name in choices if name in frame.columns), None)


def _safe_symbol(symbol: str) -> str:
    from qualla.storage import safe_coin

    return safe_coin(symbol)


def _newest_compatible(artifacts: Iterable[Any], query: Any, *, base: bool) -> Any | None:
    compatible: list[tuple[datetime, Any]] = []
    for artifact in artifacts:
        payload = _artifact_mapping(artifact)
        publication_status = _plain_value(
            payload.get("publication_status", payload.get("status", "production"))
        )
        if publication_status not in {"production", "walk_forward_calibrated"}:
            continue
        if payload.get("revoked_at") is not None:
            continue
        published_at = payload.get("published_at")
        published = datetime.min.replace(tzinfo=UTC)
        if published_at is not None:
            published_timestamp = pd.Timestamp(published_at)
            published_timestamp = (
                published_timestamp.tz_localize("UTC")
                if published_timestamp.tzinfo is None
                else published_timestamp.tz_convert("UTC")
            )
            published = published_timestamp.to_pydatetime()
            if published > query.calibration_as_of:
                continue
        if not _artifact_matches(payload, query, base=base):
            continue
        compatible.append((published, artifact))
    if not compatible:
        return None
    compatible.sort(key=lambda item: item[0], reverse=True)
    if len(compatible) > 1 and compatible[0][0] == compatible[1][0]:
        raise ValueError("multiple calibration artifacts share the same compatibility and publication time")
    return compatible[0][1]


def _artifact_matches(payload: Mapping[str, Any], query: Any, *, base: bool) -> bool:
    expected = {
        "strategy_id": query.strategy_id,
        "strategy_version": query.strategy_version,
        "setup_side": query.setup_side,
        "outcome_version": query.outcome_version,
        "data_mode": _plain_value(query.data_mode),
    }
    if not base:
        expected.update(
            {
                "module_id": query.module_id,
                "module_version": query.module_version,
                "feature_version": query.feature_version,
                "feature_mask": query.feature_mask,
            }
        )
    if query.analysis_interval is not None:
        expected["analysis_interval"] = query.analysis_interval
    if query.market_regime is not None:
        expected["market_regime"] = query.market_regime
    artifact_compatibility = dict(payload.get("compatibility", {}))
    if any(
        _plain_value(artifact_compatibility.get(key, payload.get(key)))
        != _plain_value(value)
        for key, value in expected.items()
    ):
        return False
    if any(
        _plain_value(artifact_compatibility.get(key, payload.get(key)))
        != _plain_value(value)
        for key, value in getattr(query, "compatibility", {}).items()
    ):
        return False
    return True


def _artifact_mapping(artifact: Any) -> dict[str, Any]:
    if isinstance(artifact, Mapping):
        return dict(artifact)
    if hasattr(artifact, "__dataclass_fields__"):
        return {
            name: getattr(artifact, name)
            for name in artifact.__dataclass_fields__
        }
    return dict(vars(artifact))


def _plain_value(value: Any) -> Any:
    return getattr(value, "value", value)

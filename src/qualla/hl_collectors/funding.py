"""Synchronous, paginated Hyperliquid funding-history collection."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Callable, Mapping, Protocol

from qualla.evidence.hashing import canonical_hash
from qualla.evidence.storage import EvidenceStore, ImmutableEnvelopeConflict
from qualla.hyperliquid import HyperliquidClient


FUNDING_DATASET = "funding"
FUNDING_PARSER_VERSION = "hl-funding-history/v1"
FUNDING_SOURCE = "hyperliquid.funding_history"


class FundingCollectorError(RuntimeError):
    """Raised when a funding response cannot be safely normalized."""


class InfoClient(Protocol):
    def post_info(self, payload: dict[str, Any]) -> Any: ...


@dataclass(frozen=True)
class FundingCollectionResult:
    symbol: str
    dex: str
    environment: str
    start_time_ms: int
    end_time_ms: int
    pages: int
    rows_saved: int
    duplicate_rows: int
    conflict_rows: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class FundingCollector:
    """Collect finalized funding rows without synthesizing missing intervals."""

    def __init__(
        self,
        store: EvidenceStore | str | Path,
        *,
        client: InfoClient | None = None,
        environment: str = "mainnet",
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.store = store if isinstance(store, EvidenceStore) else EvidenceStore(store)
        self.client = client or HyperliquidClient()
        self.environment = _nonempty_text(environment, "environment")
        self._clock = clock or _utc_now

    def collect(
        self,
        symbol: str,
        *,
        start_at: datetime | int,
        end_at: datetime | int,
        dex: str = "hyperliquid",
        max_pages: int = 10_000,
    ) -> FundingCollectionResult:
        """Synchronously paginate ``fundingHistory`` using a safe +1ms cursor."""

        symbol = _nonempty_text(symbol, "symbol")
        if not isinstance(dex, str):
            raise ValueError("dex must be a string")
        if max_pages <= 0:
            raise ValueError("max_pages must be positive")
        start_time_ms = _to_epoch_ms(start_at, "start_at")
        end_time_ms = _to_epoch_ms(end_at, "end_at")
        if start_time_ms > end_time_ms:
            raise ValueError("start_at must not be after end_at")

        cursor = start_time_ms
        pages = 0
        rows_saved = 0
        duplicate_rows = 0
        conflict_rows = 0
        attempted_rows = 0
        source_id = _source_id(self.environment)
        existing_rows_before = _count_source_rows(self.store, source_id, symbol, dex)
        last_observed_at = self._clock()

        try:
            while cursor <= end_time_ms:
                if pages >= max_pages:
                    raise FundingCollectorError("fundingHistory pagination exceeded max_pages")
                raw = self.client.post_info(
                    {
                        "type": "fundingHistory",
                        "coin": symbol,
                        "startTime": cursor,
                        "endTime": end_time_ms,
                    }
                )
                observed_at = self._clock()
                last_observed_at = observed_at
                if not isinstance(raw, list):
                    raise FundingCollectorError("fundingHistory must return an array")
                pages += 1
                if not raw:
                    break

                page_rows = parse_funding_history_response(
                    raw,
                    symbol=symbol,
                    dex=dex,
                    environment=self.environment,
                    observed_at=observed_at,
                )
                source_times = [int(row["source_time_ms"]) for row in page_rows]
                if not source_times:
                    raise FundingCollectorError("fundingHistory page did not contain usable rows")
                page_max = max(source_times)
                for row in page_rows:
                    time_ms = int(row["source_time_ms"])
                    if time_ms < start_time_ms or time_ms > end_time_ms:
                        continue
                    attempted_rows += 1
                    try:
                        self.store.put_market_row(
                            FUNDING_DATASET,
                            row,
                            source_id=source_id,
                            row_key=_funding_row_key(
                                environment=self.environment,
                                dex=dex,
                                symbol=symbol,
                                source_time_ms=time_ms,
                            ),
                            symbol=symbol,
                            event_at=row["funding_time"],
                            available_at=observed_at,
                            venue="hyperliquid",
                            dex=dex,
                            parser_version=FUNDING_PARSER_VERSION,
                            source_version="hyperliquid-info/v1",
                        )
                    except ImmutableEnvelopeConflict:
                        # The row key is a source event identity.  Never replace a
                        # finalized event with a conflicting version silently.
                        conflict_rows += 1
                if page_max < cursor:
                    raise FundingCollectorError("fundingHistory cursor did not advance")
                if page_max >= end_time_ms:
                    break
                cursor = page_max + 1
        except Exception as exc:
            self._record_health(
                observed_at=last_observed_at,
                status="degraded",
                metrics={
                    "symbol": symbol,
                    "dex": dex,
                    "pages": pages,
                    "conflict_rows": conflict_rows,
                    "error": type(exc).__name__,
                },
            )
            if isinstance(exc, FundingCollectorError):
                raise
            raise FundingCollectorError(str(exc)) from exc

        total_rows_after = _count_source_rows(self.store, source_id, symbol, dex)
        rows_saved = max(0, total_rows_after - existing_rows_before)
        duplicate_rows = max(0, attempted_rows - rows_saved - conflict_rows)
        self._record_health(
            observed_at=last_observed_at,
            status="degraded" if conflict_rows else "healthy",
            metrics={
                "symbol": symbol,
                "dex": dex,
                "pages": pages,
                "rows_saved": rows_saved,
                "conflict_rows": conflict_rows,
            },
        )
        return FundingCollectionResult(
            symbol=symbol,
            dex=dex,
            environment=self.environment,
            start_time_ms=start_time_ms,
            end_time_ms=end_time_ms,
            pages=pages,
            rows_saved=rows_saved,
            duplicate_rows=duplicate_rows,
            conflict_rows=conflict_rows,
        )

    def _record_health(self, *, observed_at: datetime, status: str, metrics: Mapping[str, Any]) -> None:
        try:
            self.store.put_source_health(
                {
                    "source_id": _source_id(self.environment),
                    "observed_at": observed_at,
                    "status": status,
                    "capabilities": ("funding",),
                    "metrics": dict(metrics),
                }
            )
        except ImmutableEnvelopeConflict:
            # Health records are immutable at millisecond precision. Keeping an
            # earlier heartbeat is safer than overwriting it with run metadata.
            return


def collect_funding_history(
    store: EvidenceStore | str | Path,
    symbol: str,
    *,
    start_at: datetime | int,
    end_at: datetime | int,
    dex: str = "hyperliquid",
    client: InfoClient | None = None,
    environment: str = "mainnet",
) -> FundingCollectionResult:
    """Convenience synchronous funding collection entry point."""

    return FundingCollector(store, client=client, environment=environment).collect(
        symbol,
        start_at=start_at,
        end_at=end_at,
        dex=dex,
    )


def parse_funding_history_response(
    raw: Any,
    *,
    symbol: str,
    dex: str,
    environment: str,
    observed_at: datetime,
) -> tuple[dict[str, Any], ...]:
    """Normalize finalized funding rows while retaining source milliseconds."""

    if not isinstance(raw, list):
        raise FundingCollectorError("fundingHistory must return an array")
    _ensure_utc(observed_at, "observed_at")
    rows: list[dict[str, Any]] = []
    for raw_row in raw:
        if not isinstance(raw_row, Mapping):
            raise FundingCollectorError("fundingHistory contains a non-object row")
        source_coin = raw_row.get("coin", symbol)
        if not isinstance(source_coin, str) or source_coin != symbol:
            raise FundingCollectorError("fundingHistory row coin does not match requested symbol")
        source_time_ms = _to_epoch_ms(raw_row.get("time"), "fundingHistory.time")
        funding_rate = _decimal_required(raw_row.get("fundingRate"), "fundingRate")
        premium = _decimal_optional(raw_row.get("premium"), "premium")
        rows.append(
            {
                "schema_version": "hl-perp-funding-history/v1",
                "source": "hyperliquid",
                "environment": _nonempty_text(environment, "environment"),
                "dex": dex,
                "coin": symbol,
                "symbol": symbol,
                "funding_time": _datetime_from_epoch_ms(source_time_ms),
                "source_time_ms": source_time_ms,
                "funding_rate": funding_rate,
                "premium": premium,
                "parser_version": FUNDING_PARSER_VERSION,
                "raw_row_hash": canonical_hash(dict(raw_row)),
            }
        )
    return tuple(rows)


def _count_source_rows(store: EvidenceStore, source_id: str, symbol: str, dex: str) -> int:
    """Return a bounded diagnostic count without changing immutable records."""

    with store.connection(read_only=True) as connection:
        row = connection.execute(
            """
            SELECT COUNT(*) AS count
            FROM evidence_market_rows
            WHERE dataset = ? AND source_id = ? AND symbol = ? AND dex = ?
            """,
            (FUNDING_DATASET, source_id, symbol, dex),
        ).fetchone()
    return int(row["count"])


def _funding_row_key(*, environment: str, dex: str, symbol: str, source_time_ms: int) -> str:
    return f"{environment}|{dex}|{symbol}|{source_time_ms}"


def _source_id(environment: str) -> str:
    return f"{FUNDING_SOURCE}.{environment}"


def _to_epoch_ms(value: datetime | int | Any, field: str) -> int:
    if isinstance(value, datetime):
        return int(_ensure_utc(value, field).timestamp() * 1_000)
    if isinstance(value, bool):
        raise FundingCollectorError(f"{field} must be an epoch-millisecond timestamp")
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError as exc:
            raise FundingCollectorError(f"{field} must be an epoch-millisecond timestamp") from exc
    raise FundingCollectorError(f"{field} must be an epoch-millisecond timestamp")


def _datetime_from_epoch_ms(value: int) -> datetime:
    return datetime(1970, 1, 1, tzinfo=UTC) + timedelta(milliseconds=value)


def _decimal_required(value: Any, field: str) -> Decimal:
    decimal_value = _decimal_optional(value, field)
    if decimal_value is None:
        raise FundingCollectorError(f"{field} is required")
    return decimal_value


def _decimal_optional(value: Any, field: str) -> Decimal | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise FundingCollectorError(f"{field} must be a decimal")
    try:
        decimal_value = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise FundingCollectorError(f"{field} is not a valid decimal") from exc
    if not decimal_value.is_finite():
        raise FundingCollectorError(f"{field} must be finite")
    return decimal_value


def _ensure_utc(value: datetime, field: str) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")
    if value.utcoffset() != UTC.utcoffset(value):
        raise ValueError(f"{field} must be UTC")
    return value.astimezone(UTC)


def _nonempty_text(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value


def _utc_now() -> datetime:
    return datetime.now(UTC)


__all__ = [
    "FUNDING_DATASET",
    "FUNDING_PARSER_VERSION",
    "FUNDING_SOURCE",
    "FundingCollectionResult",
    "FundingCollector",
    "FundingCollectorError",
    "collect_funding_history",
    "parse_funding_history_response",
]

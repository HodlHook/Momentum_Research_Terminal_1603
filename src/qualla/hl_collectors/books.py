"""Synchronous Hyperliquid L2-book snapshot collection."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from time import perf_counter
from typing import Any, Callable, Mapping, Protocol, Sequence

from qualla.evidence.hashing import canonical_hash
from qualla.evidence.storage import EvidenceStore, ImmutableEnvelopeConflict
from qualla.hyperliquid import HyperliquidClient


BOOK_DATASET = "l2_books"
BOOK_PARSER_VERSION = "hl-l2-book/v1"
BOOK_SOURCE = "hyperliquid.l2_book"


class BookCollectorError(RuntimeError):
    """Raised when an L2 response is malformed, crossed, or mismatched."""


class InfoClient(Protocol):
    def post_info(self, payload: dict[str, Any]) -> Any: ...


@dataclass(frozen=True)
class BookCollectionResult:
    symbol: str
    dex: str
    environment: str
    source_time: datetime
    observed_at: datetime
    bid_levels: int
    ask_levels: int
    request_latency_ms: int
    raw_payload_hash: str

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["source_time"] = self.source_time.isoformat().replace("+00:00", "Z")
        result["observed_at"] = self.observed_at.isoformat().replace("+00:00", "Z")
        return result


class BookSnapshotCollector:
    """Fetch a validated, full-precision L2 snapshot over REST."""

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
        dex: str = "hyperliquid",
        n_sig_figs: int | None = None,
        mantissa: int | None = None,
        observed_at: datetime | None = None,
    ) -> BookCollectionResult:
        """Collect one usable L2 snapshot synchronously.

        REST snapshots use the same canonical payload shape as the WebSocket
        channel so downstream feature code can consume either source without
        network access.
        """

        symbol = _nonempty_text(symbol, "symbol")
        _validate_aggregation(n_sig_figs, mantissa)
        if not isinstance(dex, str):
            raise ValueError("dex must be a string")
        request_started = _ensure_utc(observed_at, "observed_at") if observed_at else self._clock()
        payload: dict[str, Any] = {"type": "l2Book", "coin": symbol}
        if n_sig_figs is not None:
            payload["nSigFigs"] = n_sig_figs
        if mantissa is not None:
            payload["mantissa"] = mantissa

        started = perf_counter()
        try:
            raw = self.client.post_info(payload)
            received_at = _ensure_utc(observed_at, "observed_at") if observed_at else self._clock()
            latency_ms = max(0, round((perf_counter() - started) * 1_000))
            snapshot = parse_l2_book_response(
                raw,
                symbol=symbol,
                dex=dex,
                environment=self.environment,
                observed_at=received_at,
                aggregation_mode=_aggregation_mode(n_sig_figs, mantissa),
            )
            raw_payload_hash = canonical_hash(raw)
            self.store.put_market_row(
                BOOK_DATASET,
                snapshot,
                source_id=_source_id(self.environment),
                row_key=_book_row_key(
                    environment=self.environment,
                    dex=dex,
                    symbol=symbol,
                    source_time_ms=int(snapshot["source_time_ms"]),
                    aggregation_mode=str(snapshot["aggregation_mode"]),
                ),
                symbol=symbol,
                event_at=snapshot["source_time"],
                available_at=received_at,
                venue="hyperliquid",
                dex=dex,
                parser_version=BOOK_PARSER_VERSION,
                source_version="hyperliquid-info/v1",
            )
        except Exception as exc:
            self._record_health(
                observed_at=request_started,
                status="error",
                metrics={"symbol": symbol, "dex": dex, "error": type(exc).__name__},
            )
            if isinstance(exc, BookCollectorError):
                raise
            raise BookCollectorError(str(exc)) from exc

        self._record_health(
            observed_at=received_at,
            status="healthy",
            metrics={
                "symbol": symbol,
                "dex": dex,
                "bid_levels": len(snapshot["levels"][0]),
                "ask_levels": len(snapshot["levels"][1]),
                "request_latency_ms": latency_ms,
            },
        )
        return BookCollectionResult(
            symbol=symbol,
            dex=dex,
            environment=self.environment,
            source_time=snapshot["source_time"],
            observed_at=received_at,
            bid_levels=len(snapshot["levels"][0]),
            ask_levels=len(snapshot["levels"][1]),
            request_latency_ms=latency_ms,
            raw_payload_hash=raw_payload_hash,
        )

    def _record_health(self, *, observed_at: datetime, status: str, metrics: Mapping[str, Any]) -> None:
        try:
            self.store.put_source_health(
                {
                    "source_id": _source_id(self.environment),
                    "observed_at": observed_at,
                    "status": status,
                    "capabilities": ("l2_books",),
                    "metrics": dict(metrics),
                }
            )
        except ImmutableEnvelopeConflict:
            return


def collect_book_snapshot(
    store: EvidenceStore | str | Path,
    symbol: str,
    *,
    dex: str = "hyperliquid",
    n_sig_figs: int | None = None,
    mantissa: int | None = None,
    client: InfoClient | None = None,
    environment: str = "mainnet",
    observed_at: datetime | None = None,
) -> BookCollectionResult:
    """Convenience synchronous collection entry point for one L2 snapshot."""

    return BookSnapshotCollector(store, client=client, environment=environment).collect(
        symbol,
        dex=dex,
        n_sig_figs=n_sig_figs,
        mantissa=mantissa,
        observed_at=observed_at,
    )


def parse_l2_book_response(
    raw: Any,
    *,
    symbol: str,
    dex: str,
    environment: str,
    observed_at: datetime,
    aggregation_mode: str = "full_precision",
) -> dict[str, Any]:
    """Normalize and validate a complete L2 snapshot without float conversion."""

    if not isinstance(raw, Mapping):
        raise BookCollectorError("l2Book must return an object")
    coin = raw.get("coin")
    if not isinstance(coin, str) or coin != symbol:
        raise BookCollectorError("l2Book coin does not match requested symbol")
    source_time_ms = _epoch_ms(raw.get("time"), "l2Book.time")
    levels = raw.get("levels")
    if not isinstance(levels, Sequence) or isinstance(levels, (str, bytes)) or len(levels) != 2:
        raise BookCollectorError("l2Book requires exactly bid and ask level arrays")
    bids = _parse_side(levels[0], side="bid")
    asks = _parse_side(levels[1], side="ask")
    if not bids or not asks:
        raise BookCollectorError("l2Book must contain both bid and ask levels")
    _validate_book(bids, asks)
    source_time = _datetime_from_epoch_ms(source_time_ms)
    _ensure_utc(observed_at, "observed_at")
    return {
        "schema_version": "hl-l2-book-snapshot/v1",
        "source": "hyperliquid",
        "environment": _nonempty_text(environment, "environment"),
        "dex": dex,
        "coin": symbol,
        "symbol": symbol,
        "time": source_time,
        "source_time": source_time,
        "source_time_ms": source_time_ms,
        "aggregation_mode": aggregation_mode,
        "levels": [bids, asks],
        "parser_version": BOOK_PARSER_VERSION,
        "raw_payload_hash": canonical_hash(dict(raw)),
    }


def _parse_side(raw_levels: Any, *, side: str) -> list[dict[str, Any]]:
    if not isinstance(raw_levels, list):
        raise BookCollectorError(f"l2Book {side} levels must be an array")
    output: list[dict[str, Any]] = []
    for index, raw_level in enumerate(raw_levels):
        if not isinstance(raw_level, Mapping):
            raise BookCollectorError(f"l2Book {side} level must be an object")
        price = _decimal_positive(raw_level.get("px"), f"{side}.px")
        size = _decimal_positive(raw_level.get("sz"), f"{side}.sz")
        order_count = raw_level.get("n")
        if isinstance(order_count, bool) or not isinstance(order_count, int) or order_count < 0:
            raise BookCollectorError(f"{side}.n must be a non-negative integer")
        output.append(
            {
                "px": price,
                "sz": size,
                "n": order_count,
                "side": side,
                "level": index,
                "notional": price * size,
            }
        )
    return output


def _validate_book(bids: list[dict[str, Any]], asks: list[dict[str, Any]]) -> None:
    bid_prices = [Decimal(level["px"]) for level in bids]
    ask_prices = [Decimal(level["px"]) for level in asks]
    if len(set(bid_prices)) != len(bid_prices) or len(set(ask_prices)) != len(ask_prices):
        raise BookCollectorError("l2Book contains duplicate prices on one side")
    if bid_prices != sorted(bid_prices, reverse=True):
        raise BookCollectorError("l2Book bids must be sorted descending")
    if ask_prices != sorted(ask_prices):
        raise BookCollectorError("l2Book asks must be sorted ascending")
    if bid_prices[0] >= ask_prices[0]:
        raise BookCollectorError("l2Book is crossed or locked")


def _decimal_positive(value: Any, field: str) -> Decimal:
    if value is None or isinstance(value, bool):
        raise BookCollectorError(f"{field} must be a positive decimal")
    try:
        decimal_value = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise BookCollectorError(f"{field} is not a valid decimal") from exc
    if not decimal_value.is_finite() or decimal_value <= 0:
        raise BookCollectorError(f"{field} must be a positive finite decimal")
    return decimal_value


def _epoch_ms(value: Any, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise BookCollectorError(f"{field} must be an epoch-millisecond integer")
    return value


def _datetime_from_epoch_ms(value: int) -> datetime:
    return datetime(1970, 1, 1, tzinfo=UTC) + timedelta(milliseconds=value)


def _validate_aggregation(n_sig_figs: int | None, mantissa: int | None) -> None:
    if n_sig_figs not in {None, 2, 3, 4, 5}:
        raise ValueError("n_sig_figs must be one of 2, 3, 4, 5, or None")
    if mantissa is not None:
        if n_sig_figs != 5:
            raise ValueError("mantissa is only valid when n_sig_figs is 5")
        if mantissa not in {1, 2, 5}:
            raise ValueError("mantissa must be one of 1, 2, or 5")


def _aggregation_mode(n_sig_figs: int | None, mantissa: int | None) -> str:
    if n_sig_figs is None:
        return "full_precision"
    suffix = f"_mantissa_{mantissa}" if mantissa is not None else ""
    return f"n_sig_figs_{n_sig_figs}{suffix}"


def _book_row_key(
    *,
    environment: str,
    dex: str,
    symbol: str,
    source_time_ms: int,
    aggregation_mode: str,
) -> str:
    return f"{environment}|{dex}|{symbol}|{source_time_ms}|{aggregation_mode}"


def _source_id(environment: str) -> str:
    return f"{BOOK_SOURCE}.{environment}"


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
    "BOOK_DATASET",
    "BOOK_PARSER_VERSION",
    "BOOK_SOURCE",
    "BookCollectionResult",
    "BookCollectorError",
    "BookSnapshotCollector",
    "collect_book_snapshot",
    "parse_l2_book_response",
]

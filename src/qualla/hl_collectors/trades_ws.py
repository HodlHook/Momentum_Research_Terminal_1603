"""Optional WebSocket trade recorder with no import-time WebSocket dependency."""

from __future__ import annotations

import importlib
import json
import uuid
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, AsyncIterator, Callable, Iterable, Mapping

from qualla.evidence.hashing import canonical_hash
from qualla.evidence.storage import EvidenceStore, ImmutableEnvelopeConflict


DEFAULT_WS_URL = "wss://api.hyperliquid.xyz/ws"
TRADE_DATASET = "trades"
TRADE_PARSER_VERSION = "hl-trades-ws/v1"
TRADE_SOURCE = "hyperliquid.ws"


class TradeCollectorError(RuntimeError):
    """Raised when a public trade payload cannot be safely normalized."""


class WebSocketUnavailableError(TradeCollectorError):
    """Raised only when a caller actually asks to start WebSocket collection."""


@dataclass(frozen=True)
class TradeCollectionResult:
    session_id: str
    message_sequence: int
    trades_saved: int
    duplicate_trades: int
    conflict_trades: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class TradesWebSocketCollector:
    """Record normalized public trades and optionally consume the live feed.

    Importing this module, constructing the recorder, and parsing recorded
    messages require only the standard library.  The optional ``websockets``
    package is loaded inside :meth:`stream` so the base project remains usable
    without it.
    """

    def __init__(
        self,
        store: EvidenceStore | str | Path,
        *,
        environment: str = "mainnet",
        dex: str = "hyperliquid",
        clock: Callable[[], datetime] | None = None,
        session_id: str | None = None,
    ) -> None:
        self.store = store if isinstance(store, EvidenceStore) else EvidenceStore(store)
        self.environment = _nonempty_text(environment, "environment")
        if not isinstance(dex, str):
            raise ValueError("dex must be a string")
        self.dex = dex
        self._clock = clock or _utc_now
        self.session_id = session_id or str(uuid.uuid4())
        self._message_sequence = 0

    def record_message(
        self,
        message: str | bytes | Mapping[str, Any],
        *,
        subscribed_symbol: str | None = None,
        received_at: datetime | None = None,
    ) -> TradeCollectionResult:
        """Persist all normalized trades from one recorded WebSocket envelope."""

        received_at = _ensure_utc(received_at, "received_at") if received_at else self._clock()
        self._message_sequence += 1
        parsed = parse_trade_message(
            message,
            subscribed_symbol=subscribed_symbol,
            dex=self.dex,
            environment=self.environment,
        )
        saved = 0
        duplicates = 0
        conflicts = 0
        source_id = _source_id(self.environment)
        for trade in parsed:
            row_key = _trade_row_key(
                environment=self.environment,
                dex=self.dex,
                coin=str(trade["coin"]),
                source_time_ms=int(trade["source_time_ms"]),
                trade_id=str(trade["trade_id"]),
            )
            existed = _market_row_exists(self.store, TRADE_DATASET, source_id, row_key)
            try:
                self.store.put_market_row(
                    TRADE_DATASET,
                    trade,
                    source_id=source_id,
                    row_key=row_key,
                    symbol=str(trade["coin"]),
                    event_at=trade["exchange_time"],
                    available_at=received_at,
                    venue="hyperliquid",
                    dex=self.dex,
                    parser_version=TRADE_PARSER_VERSION,
                    source_version="hyperliquid-ws/v1",
                )
            except ImmutableEnvelopeConflict:
                conflicts += 1
            else:
                if existed:
                    duplicates += 1
                else:
                    saved += 1
        return TradeCollectionResult(
            session_id=self.session_id,
            message_sequence=self._message_sequence,
            trades_saved=saved,
            duplicate_trades=duplicates,
            conflict_trades=conflicts,
        )

    async def stream(
        self,
        symbols: Iterable[str],
        *,
        url: str = DEFAULT_WS_URL,
        max_messages: int | None = None,
        open_timeout: float = 10.0,
    ) -> tuple[TradeCollectionResult, ...]:
        """Subscribe to trades and write messages until cancelled or capped.

        This operational method is intentionally separate from evaluation.  A
        caller may use ``max_messages`` for a bounded smoke collection.
        """

        normalized_symbols = tuple(_nonempty_text(symbol, "symbol") for symbol in symbols)
        if not normalized_symbols:
            raise ValueError("at least one symbol is required")
        if max_messages is not None and max_messages <= 0:
            raise ValueError("max_messages must be positive when provided")
        websocket_module = _websockets_module()
        results: list[TradeCollectionResult] = []
        connected_at = self._clock()
        self._record_health(
            observed_at=connected_at,
            status="connecting",
            metrics={"symbols": normalized_symbols, "session_id": self.session_id},
        )
        try:
            async with websocket_module.connect(url, open_timeout=open_timeout) as socket:
                for symbol in normalized_symbols:
                    await socket.send(
                        json.dumps(
                            {
                                "method": "subscribe",
                                "subscription": {"type": "trades", "coin": symbol},
                            }
                        )
                    )
                async for message in _messages(socket):
                    result = self.record_message(message, received_at=self._clock())
                    results.append(result)
                    if max_messages is not None and len(results) >= max_messages:
                        break
        except Exception as exc:
            self._record_health(
                observed_at=self._clock(),
                status="error",
                metrics={
                    "symbols": normalized_symbols,
                    "session_id": self.session_id,
                    "error": type(exc).__name__,
                },
            )
            if isinstance(exc, WebSocketUnavailableError):
                raise
            raise TradeCollectorError(str(exc)) from exc
        self._record_health(
            observed_at=self._clock(),
            status="healthy",
            metrics={
                "symbols": normalized_symbols,
                "session_id": self.session_id,
                "messages": len(results),
                "trades_saved": sum(item.trades_saved for item in results),
                "conflict_trades": sum(item.conflict_trades for item in results),
            },
        )
        return tuple(results)

    collect = stream

    def _record_health(self, *, observed_at: datetime, status: str, metrics: Mapping[str, Any]) -> None:
        try:
            self.store.put_source_health(
                {
                    "source_id": _source_id(self.environment),
                    "observed_at": observed_at,
                    "status": status,
                    "capabilities": ("trades",),
                    "metrics": dict(metrics),
                }
            )
        except ImmutableEnvelopeConflict:
            return


def parse_trade_message(
    message: str | bytes | Mapping[str, Any],
    *,
    subscribed_symbol: str | None = None,
    dex: str = "hyperliquid",
    environment: str = "mainnet",
) -> tuple[dict[str, Any], ...]:
    """Parse a Hyperliquid ``trades`` channel envelope into normalized rows."""

    envelope = _message_mapping(message)
    channel = envelope.get("channel")
    if channel not in {None, "trades"}:
        return ()
    raw_trades = _trade_items(envelope)
    if raw_trades is None:
        if channel == "trades":
            raise TradeCollectorError("trades message is missing data")
        return ()
    output: list[dict[str, Any]] = []
    for raw_trade in raw_trades:
        if not isinstance(raw_trade, Mapping):
            raise TradeCollectorError("trades message contains a non-object trade")
        coin = raw_trade.get("coin")
        if not isinstance(coin, str) or not coin.strip():
            raise TradeCollectorError("trade is missing a canonical coin")
        if subscribed_symbol is not None and coin != subscribed_symbol:
            raise TradeCollectorError("trade coin does not match the subscribed symbol")
        source_time_ms = _epoch_ms(raw_trade.get("time"), "trade.time")
        trade_id = _trade_id(raw_trade.get("tid"))
        source_side, aggressor_side, flags = _side(raw_trade.get("side"))
        price = _decimal_positive(raw_trade.get("px"), "trade.px")
        size = _decimal_positive(raw_trade.get("sz"), "trade.sz")
        users = raw_trade.get("users")
        if users is not None and not isinstance(users, list):
            raise TradeCollectorError("trade.users must be an array when present")
        buyer = _user(users, 0)
        seller = _user(users, 1)
        output.append(
            {
                "schema_version": "hl-public-trade/v1",
                "source": "hyperliquid_ws",
                "environment": _nonempty_text(environment, "environment"),
                "dex": dex,
                "coin": coin,
                "symbol": coin,
                "exchange_time": _datetime_from_epoch_ms(source_time_ms),
                "source_time_ms": source_time_ms,
                "trade_id": trade_id,
                "source_side": source_side,
                "aggressor_side": aggressor_side,
                "price": price,
                "size_base": size,
                "notional": price * size,
                "tx_hash": _text_or_none(raw_trade.get("hash"), "trade.hash"),
                "buyer": buyer,
                "seller": seller,
                "self_match": buyer is not None and buyer == seller,
                "ordering_quality": "stream_ordered",
                "parser_version": TRADE_PARSER_VERSION,
                "raw_trade_hash": canonical_hash(dict(raw_trade)),
                "quality_flags": flags,
            }
        )
    return tuple(output)


def record_trade_message(
    store: EvidenceStore | str | Path,
    message: str | bytes | Mapping[str, Any],
    *,
    subscribed_symbol: str | None = None,
    dex: str = "hyperliquid",
    environment: str = "mainnet",
    received_at: datetime | None = None,
) -> TradeCollectionResult:
    """Convenience entry point for tests, replay, and non-network ingestion."""

    return TradesWebSocketCollector(
        store,
        dex=dex,
        environment=environment,
    ).record_message(
        message,
        subscribed_symbol=subscribed_symbol,
        received_at=received_at,
    )


def _messages(socket: Any) -> AsyncIterator[str | bytes | Mapping[str, Any]]:
    return socket


def _websockets_module() -> Any:
    try:
        return importlib.import_module("websockets")
    except ModuleNotFoundError as exc:
        raise WebSocketUnavailableError(
            "WebSocket collection requires the optional 'websockets' package"
        ) from exc


def _message_mapping(message: str | bytes | Mapping[str, Any]) -> Mapping[str, Any]:
    if isinstance(message, bytes):
        try:
            message = message.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise TradeCollectorError("WebSocket payload is not UTF-8") from exc
    if isinstance(message, str):
        try:
            message = json.loads(message)
        except json.JSONDecodeError as exc:
            raise TradeCollectorError("WebSocket payload is not JSON") from exc
    if not isinstance(message, Mapping):
        raise TradeCollectorError("WebSocket payload must be an object")
    return message


def _trade_items(envelope: Mapping[str, Any]) -> list[Any] | None:
    data = envelope.get("data")
    if isinstance(data, list):
        return data
    if isinstance(data, Mapping):
        trades = data.get("trades", data.get("data"))
        if isinstance(trades, list):
            return trades
    direct = envelope.get("trades")
    return direct if isinstance(direct, list) else None


def _market_row_exists(store: EvidenceStore, dataset: str, source_id: str, row_key: str) -> bool:
    with store.connection(read_only=True) as connection:
        row = connection.execute(
            """
            SELECT 1 FROM evidence_market_rows
            WHERE dataset = ? AND source_id = ? AND row_key = ?
            """,
            (dataset, source_id, row_key),
        ).fetchone()
    return row is not None


def _trade_row_key(
    *,
    environment: str,
    dex: str,
    coin: str,
    source_time_ms: int,
    trade_id: str,
) -> str:
    return f"{environment}|{dex}|{coin}|{source_time_ms}|{trade_id}"


def _source_id(environment: str) -> str:
    return f"{TRADE_SOURCE}.{environment}"


def _epoch_ms(value: Any, field: str) -> int:
    if isinstance(value, bool):
        raise TradeCollectorError(f"{field} must be an epoch-millisecond timestamp")
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError as exc:
            raise TradeCollectorError(f"{field} must be an epoch-millisecond timestamp") from exc
    raise TradeCollectorError(f"{field} must be an epoch-millisecond timestamp")


def _datetime_from_epoch_ms(value: int) -> datetime:
    return datetime(1970, 1, 1, tzinfo=UTC) + timedelta(milliseconds=value)


def _trade_id(value: Any) -> str:
    if isinstance(value, bool) or value is None:
        raise TradeCollectorError("trade.tid is required")
    if isinstance(value, int):
        return str(value)
    if isinstance(value, str) and value:
        return value
    raise TradeCollectorError("trade.tid must be an integer or non-empty string")


def _side(value: Any) -> tuple[str | None, str, tuple[str, ...]]:
    if value == "B":
        return "B", "buy", ()
    if value == "A":
        return "A", "sell", ()
    if isinstance(value, str):
        return value, "unknown", ("unknown_aggressor_side",)
    raise TradeCollectorError("trade.side must be a string")


def _decimal_positive(value: Any, field: str) -> Decimal:
    if value is None or isinstance(value, bool):
        raise TradeCollectorError(f"{field} must be a positive decimal")
    try:
        decimal_value = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise TradeCollectorError(f"{field} is not a valid decimal") from exc
    if not decimal_value.is_finite() or decimal_value <= 0:
        raise TradeCollectorError(f"{field} must be a positive finite decimal")
    return decimal_value


def _user(users: list[Any] | None, index: int) -> str | None:
    if users is None or len(users) <= index:
        return None
    return _text_or_none(users[index], "trade.users")


def _text_or_none(value: Any, field: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise TradeCollectorError(f"{field} must be a string")
    return value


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
    "DEFAULT_WS_URL",
    "TRADE_DATASET",
    "TRADE_PARSER_VERSION",
    "TRADE_SOURCE",
    "TradeCollectionResult",
    "TradeCollectorError",
    "TradesWebSocketCollector",
    "WebSocketUnavailableError",
    "parse_trade_message",
    "record_trade_message",
]

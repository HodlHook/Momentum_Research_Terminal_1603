"""Synchronous collection of Hyperliquid perpetual asset contexts."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from time import perf_counter
from typing import Any, Callable, Mapping, Protocol

from qualla.evidence.hashing import canonical_hash
from qualla.evidence.storage import EvidenceStore, ImmutableEnvelopeConflict, utc_epoch_ms
from qualla.hyperliquid import HyperliquidClient


ASSET_CONTEXT_DATASET = "asset_contexts"
ASSET_CONTEXT_PARSER_VERSION = "hl-asset-contexts/v1"
ASSET_CONTEXT_SOURCE = "hyperliquid.asset_contexts"


class AssetContextCollectorError(RuntimeError):
    """Raised when a Hyperliquid asset-context response is not safe to persist."""


class InfoClient(Protocol):
    def post_info(self, payload: dict[str, Any]) -> Any: ...


@dataclass(frozen=True)
class AssetContextCollectionResult:
    dex: str
    environment: str
    observed_at: datetime
    contexts_saved: int
    instruments_saved: int
    request_latency_ms: int
    raw_payload_hash: str

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["observed_at"] = self.observed_at.isoformat().replace("+00:00", "Z")
        return result


class AssetContextCollector:
    """Fetch and persist one atomic ``metaAndAssetCtxs`` checkpoint.

    Hyperliquid aligns perpetual metadata and contexts by position.  This
    collector always parses both arrays from the *same* response and retains
    exact decimal strings as :class:`Decimal` values until the EvidenceStore's
    canonical serializer persists them.
    """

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
        *,
        dex: str = "hyperliquid",
        observed_at: datetime | None = None,
    ) -> AssetContextCollectionResult:
        """Collect one REST checkpoint synchronously.

        ``dex='hyperliquid'`` is the repository default for the primary perp
        venue; it is sent to Hyperliquid as its required empty-dex selector.
        Passing ``dex=''`` preserves that empty selector in persisted rows.
        """

        _validate_dex(dex)
        request_started_at = _ensure_utc(observed_at, "observed_at") if observed_at else self._clock()
        started = perf_counter()
        try:
            raw = self.client.post_info(
                {"type": "metaAndAssetCtxs", "dex": _request_dex(dex)}
            )
            response_received_at = (
                _ensure_utc(observed_at, "observed_at") if observed_at else self._clock()
            )
            latency_ms = max(0, round((perf_counter() - started) * 1_000))
            rows = parse_asset_context_response(
                raw,
                dex=dex,
                environment=self.environment,
                request_started_at=request_started_at,
                response_received_at=response_received_at,
            )
            raw_payload_hash = canonical_hash(raw)
            cycle_id = canonical_hash(
                {
                    "dataset": ASSET_CONTEXT_DATASET,
                    "environment": self.environment,
                    "dex": dex,
                    "observed_at": response_received_at,
                    "raw_payload_hash": raw_payload_hash,
                }
            )
            contexts_saved = 0
            instruments_saved = 0
            source_id = _source_id(self.environment)
            for row in rows:
                payload = {
                    **row,
                    "collection_cycle_id": cycle_id,
                    "parser_version": ASSET_CONTEXT_PARSER_VERSION,
                    "raw_payload_hash": raw_payload_hash,
                }
                self.store.put_market_row(
                    ASSET_CONTEXT_DATASET,
                    payload,
                    source_id=source_id,
                    row_key=_context_row_key(
                        environment=self.environment,
                        dex=dex,
                        coin=str(row["coin"]),
                        observed_at=response_received_at,
                    ),
                    symbol=str(row["coin"]),
                    event_at=response_received_at,
                    available_at=response_received_at,
                    venue="hyperliquid",
                    dex=dex,
                    parser_version=ASSET_CONTEXT_PARSER_VERSION,
                    source_version="hyperliquid-info/v1",
                )
                contexts_saved += 1
                instrument = {
                    "schema_version": "hl-perp-instrument-snapshot/v1",
                    "source": "hyperliquid",
                    "environment": self.environment,
                    "dex": dex,
                    "coin": row["coin"],
                    "asset_index": row["asset_index"],
                    "observed_at": response_received_at,
                    "is_listed": row["is_listed"],
                    "is_delisted": row["is_delisted"],
                    "sz_decimals": row["sz_decimals"],
                    "max_leverage": row["max_leverage"],
                    "margin_mode": row["margin_mode"],
                    "instrument_class": row["instrument_class"],
                    "metadata": row["metadata"],
                    "parser_version": ASSET_CONTEXT_PARSER_VERSION,
                    "raw_payload_hash": raw_payload_hash,
                }
                self.store.put_instrument_snapshot(
                    instrument,
                    symbol=str(row["coin"]),
                    observed_at=response_received_at,
                    available_at=response_received_at,
                    underlying_id=str(row["coin"]),
                    venue="hyperliquid",
                    dex=dex,
                )
                instruments_saved += 1
        except Exception as exc:
            self._record_health(
                observed_at=request_started_at,
                status="error",
                capabilities=("asset_contexts", "instrument_snapshots"),
                metrics={"dex": dex, "error": type(exc).__name__},
            )
            if isinstance(exc, (AssetContextCollectorError, ImmutableEnvelopeConflict)):
                raise
            raise AssetContextCollectorError(str(exc)) from exc

        self._record_health(
            observed_at=response_received_at,
            status="healthy",
            capabilities=("asset_contexts", "instrument_snapshots"),
            metrics={
                "dex": dex,
                "contexts_saved": contexts_saved,
                "request_latency_ms": latency_ms,
            },
        )
        return AssetContextCollectionResult(
            dex=dex,
            environment=self.environment,
            observed_at=response_received_at,
            contexts_saved=contexts_saved,
            instruments_saved=instruments_saved,
            request_latency_ms=latency_ms,
            raw_payload_hash=raw_payload_hash,
        )

    def _record_health(
        self,
        *,
        observed_at: datetime,
        status: str,
        capabilities: tuple[str, ...],
        metrics: Mapping[str, Any],
    ) -> None:
        try:
            self.store.put_source_health(
                {
                    "source_id": _source_id(self.environment),
                    "observed_at": observed_at,
                    "status": status,
                    "capabilities": capabilities,
                    "metrics": dict(metrics),
                }
            )
        except ImmutableEnvelopeConflict:
            return


def collect_asset_contexts(
    store: EvidenceStore | str | Path,
    *,
    dex: str = "hyperliquid",
    client: InfoClient | None = None,
    environment: str = "mainnet",
    observed_at: datetime | None = None,
) -> AssetContextCollectionResult:
    """Convenience synchronous entry point for one asset-context checkpoint."""

    return AssetContextCollector(store, client=client, environment=environment).collect(
        dex=dex,
        observed_at=observed_at,
    )


def parse_asset_context_response(
    raw: Any,
    *,
    dex: str,
    environment: str,
    request_started_at: datetime,
    response_received_at: datetime,
) -> tuple[dict[str, Any], ...]:
    """Normalize a single positional ``metaAndAssetCtxs`` response."""

    if not isinstance(raw, list) or len(raw) != 2:
        raise AssetContextCollectorError("metaAndAssetCtxs must be a two-item array")
    metadata, contexts = raw
    if not isinstance(metadata, Mapping) or not isinstance(contexts, list):
        raise AssetContextCollectorError("metaAndAssetCtxs has an invalid metadata or context array")
    universe = metadata.get("universe")
    if not isinstance(universe, list):
        raise AssetContextCollectorError("metaAndAssetCtxs metadata is missing a universe array")
    if len(contexts) > len(universe):
        raise AssetContextCollectorError("asset context count exceeds perpetual universe count")

    request_started_at = _ensure_utc(request_started_at, "request_started_at")
    response_received_at = _ensure_utc(response_received_at, "response_received_at")
    output: list[dict[str, Any]] = []
    for index, metadata_row in enumerate(universe):
        if not isinstance(metadata_row, Mapping):
            raise AssetContextCollectorError("perpetual universe contains a non-object item")
        coin = metadata_row.get("name")
        if not isinstance(coin, str) or not coin.strip():
            raise AssetContextCollectorError("perpetual universe item is missing a canonical name")
        context = contexts[index] if index < len(contexts) else {}
        if not isinstance(context, Mapping):
            raise AssetContextCollectorError("asset context contains a non-object item")
        open_interest = _decimal_from(context.get("openInterest"), "openInterest")
        mark_price = _decimal_from(context.get("markPx"), "markPx")
        oracle_price = _decimal_from(context.get("oraclePx"), "oraclePx")
        output.append(
            {
                "schema_version": "hl-perp-asset-context/v1",
                "source": "hyperliquid",
                "environment": _nonempty_text(environment, "environment"),
                "dex": dex,
                "coin": coin,
                "symbol": coin,
                "asset_index": index,
                "observed_at": response_received_at,
                "request_started_at": request_started_at,
                "response_received_at": response_received_at,
                "is_listed": True,
                "is_delisted": _bool_or_none(metadata_row.get("isDelisted"), "isDelisted"),
                "sz_decimals": _integer_or_none(metadata_row.get("szDecimals"), "szDecimals"),
                "max_leverage": _decimal_from(metadata_row.get("maxLeverage"), "maxLeverage"),
                "margin_mode": _text_or_none(metadata_row.get("marginMode"), "marginMode"),
                "instrument_class": _instrument_class(metadata_row),
                "metadata": dict(metadata_row),
                "open_interest_size": open_interest,
                "open_interest_oracle_notional": _notional(open_interest, oracle_price),
                "open_interest_mark_notional": _notional(open_interest, mark_price),
                "funding_rate_current": _decimal_from(context.get("funding"), "funding"),
                "premium_current": _decimal_from(context.get("premium"), "premium"),
                "mark_price": mark_price,
                "oracle_price": oracle_price,
                "mid_price": _decimal_from(context.get("midPx"), "midPx"),
                "day_notional_volume": _decimal_from(context.get("dayNtlVlm"), "dayNtlVlm"),
                "day_base_volume": _decimal_from(context.get("dayBaseVlm"), "dayBaseVlm"),
                "is_at_oi_cap": None,
            }
        )
    return tuple(output)


def _decimal_from(value: Any, field: str) -> Decimal | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise AssetContextCollectorError(f"{field} must be a decimal string or number")
    try:
        result = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise AssetContextCollectorError(f"{field} is not a valid decimal") from exc
    if not result.is_finite():
        raise AssetContextCollectorError(f"{field} must be finite")
    return result


def _integer_or_none(value: Any, field: str) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise AssetContextCollectorError(f"{field} must be an integer")
    return value


def _bool_or_none(value: Any, field: str) -> bool | None:
    if value is None:
        return None
    if not isinstance(value, bool):
        raise AssetContextCollectorError(f"{field} must be a boolean")
    return value


def _text_or_none(value: Any, field: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise AssetContextCollectorError(f"{field} must be a string")
    return value


def _notional(size: Decimal | None, price: Decimal | None) -> Decimal | None:
    return None if size is None or price is None else size * price


def _instrument_class(metadata: Mapping[str, Any]) -> str:
    if metadata.get("isHyperliquid") is True:
        return "hyperp"
    return "vanilla_perp"


def _context_row_key(*, environment: str, dex: str, coin: str, observed_at: datetime) -> str:
    return f"{environment}|{dex}|{coin}|{utc_epoch_ms(observed_at)}"


def _source_id(environment: str) -> str:
    return f"{ASSET_CONTEXT_SOURCE}.{environment}"


def _request_dex(dex: str) -> str:
    return "" if dex == "hyperliquid" else dex


def _validate_dex(dex: str) -> None:
    if not isinstance(dex, str):
        raise ValueError("dex must be a string")


def _nonempty_text(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value


def _ensure_utc(value: datetime, field: str) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")
    if value.utcoffset() != UTC.utcoffset(value):
        raise ValueError(f"{field} must be UTC")
    return value.astimezone(UTC)


def _utc_now() -> datetime:
    return datetime.now(UTC)


__all__ = [
    "ASSET_CONTEXT_DATASET",
    "ASSET_CONTEXT_PARSER_VERSION",
    "ASSET_CONTEXT_SOURCE",
    "AssetContextCollectionResult",
    "AssetContextCollector",
    "AssetContextCollectorError",
    "collect_asset_contexts",
    "parse_asset_context_response",
]

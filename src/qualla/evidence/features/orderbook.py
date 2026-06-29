from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from math import exp, tanh
from typing import Any, Mapping, Sequence

import pandas as pd


ZERO = Decimal("0")
TEN_THOUSAND = Decimal("10000")


@dataclass(frozen=True)
class BookLevel:
    price: Decimal
    size: Decimal
    order_count: int

    @property
    def notional(self) -> Decimal:
        return self.price * self.size


@dataclass(frozen=True)
class NormalizedBookSnapshot:
    coin: str
    source_time: datetime | None
    bids: tuple[BookLevel, ...]
    asks: tuple[BookLevel, ...]


@dataclass(frozen=True)
class BookValidation:
    valid: bool
    reason: str | None
    one_sided: bool
    crossed: bool
    best_bid: Decimal | None
    best_ask: Decimal | None
    mid: Decimal | None
    spread: Decimal | None
    spread_bps: float | None
    microprice: Decimal | None
    microprice_displacement_bps: float | None


@dataclass(frozen=True)
class DepthBandResult:
    mid: Decimal
    bands_bps: tuple[int, ...]
    bid_base: Mapping[int, Decimal]
    ask_base: Mapping[int, Decimal]
    bid_notional: Mapping[int, Decimal]
    ask_notional: Mapping[int, Decimal]
    bid_status: Mapping[int, str]
    ask_status: Mapping[int, str]
    maximum_common_complete_band_bps: int | None


@dataclass(frozen=True)
class ImbalanceResult:
    top_imbalance: float | None
    banded: Mapping[int, float | None]
    weighted: Mapping[int, float | None]


@dataclass(frozen=True)
class ExecutionSimulation:
    side: str
    requested_notional: Decimal
    filled_notional: Decimal
    filled_size: Decimal
    fill_fraction: float
    vwap: Decimal | None
    slippage_bps: float | None
    complete: bool


@dataclass(frozen=True)
class OrderBookFeatures:
    metrics: Mapping[str, float | int | bool | str | None]
    missing: tuple[str, ...]
    feature_mask: str
    data_quality: float
    failure_score: float
    source_time: datetime | None


def normalize_l2_snapshot(
    payload: Mapping[str, Any] | pd.DataFrame | NormalizedBookSnapshot,
    *,
    coin: str | None = None,
) -> NormalizedBookSnapshot:
    if isinstance(payload, NormalizedBookSnapshot):
        return payload
    if isinstance(payload, pd.DataFrame):
        return _normalize_l2_frame(payload, coin=coin)
    if not isinstance(payload, Mapping):
        raise TypeError("L2 snapshot must be a mapping, DataFrame, or normalized snapshot")
    levels = payload.get("levels")
    if not isinstance(levels, Sequence) or isinstance(levels, (str, bytes)) or len(levels) != 2:
        raise ValueError("L2 snapshot requires two level arrays")
    snapshot_coin = payload.get("coin", coin)
    if not isinstance(snapshot_coin, str) or not snapshot_coin:
        raise ValueError("L2 snapshot requires coin")
    source_time = _normalize_time(payload.get("time"))
    bids = _normalize_levels(levels[0], side="bid")
    asks = _normalize_levels(levels[1], side="ask")
    return NormalizedBookSnapshot(
        coin=snapshot_coin,
        source_time=source_time,
        bids=tuple(sorted(bids, key=lambda level: level.price, reverse=True)),
        asks=tuple(sorted(asks, key=lambda level: level.price)),
    )


def validate_book(snapshot: NormalizedBookSnapshot) -> BookValidation:
    if not snapshot.bids or not snapshot.asks:
        return BookValidation(
            valid=False,
            reason="one_sided_book",
            one_sided=True,
            crossed=False,
            best_bid=snapshot.bids[0].price if snapshot.bids else None,
            best_ask=snapshot.asks[0].price if snapshot.asks else None,
            mid=None,
            spread=None,
            spread_bps=None,
            microprice=None,
            microprice_displacement_bps=None,
        )
    if any(level.price <= ZERO or level.size < ZERO for level in (*snapshot.bids, *snapshot.asks)):
        return _invalid_validation(snapshot, "invalid_level")
    if len({level.price for level in snapshot.bids}) != len(snapshot.bids):
        return _invalid_validation(snapshot, "duplicate_bid_price")
    if len({level.price for level in snapshot.asks}) != len(snapshot.asks):
        return _invalid_validation(snapshot, "duplicate_ask_price")

    best_bid = snapshot.bids[0].price
    best_ask = snapshot.asks[0].price
    if best_bid >= best_ask:
        return BookValidation(
            valid=False,
            reason="crossed_or_locked_book",
            one_sided=False,
            crossed=best_bid > best_ask,
            best_bid=best_bid,
            best_ask=best_ask,
            mid=None,
            spread=best_ask - best_bid,
            spread_bps=None,
            microprice=None,
            microprice_displacement_bps=None,
        )
    mid = (best_bid + best_ask) / Decimal("2")
    spread = best_ask - best_bid
    spread_bps = float(spread / mid * TEN_THOUSAND)
    denominator = snapshot.bids[0].size + snapshot.asks[0].size
    microprice = None
    displacement = None
    if denominator > ZERO:
        microprice = (
            best_ask * snapshot.bids[0].size
            + best_bid * snapshot.asks[0].size
        ) / denominator
        displacement = float((microprice - mid) / mid * TEN_THOUSAND)
    return BookValidation(
        valid=True,
        reason=None,
        one_sided=False,
        crossed=False,
        best_bid=best_bid,
        best_ask=best_ask,
        mid=mid,
        spread=spread,
        spread_bps=spread_bps,
        microprice=microprice,
        microprice_displacement_bps=displacement,
    )


def compute_depth_bands(
    snapshot: NormalizedBookSnapshot,
    bands_bps: tuple[int, ...] = (5, 10, 25, 50, 100),
) -> DepthBandResult:
    validation = validate_book(snapshot)
    if not validation.valid or validation.mid is None:
        raise ValueError(validation.reason or "invalid_book")
    if not bands_bps or any(band <= 0 for band in bands_bps):
        raise ValueError("bands_bps must contain positive integers")

    mid = validation.mid
    bid_base: dict[int, Decimal] = {}
    ask_base: dict[int, Decimal] = {}
    bid_notional: dict[int, Decimal] = {}
    ask_notional: dict[int, Decimal] = {}
    bid_status: dict[int, str] = {}
    ask_status: dict[int, str] = {}
    common_complete: list[int] = []
    for band in bands_bps:
        fraction = Decimal(band) / TEN_THOUSAND
        bid_lower = mid * (Decimal("1") - fraction)
        ask_upper = mid * (Decimal("1") + fraction)
        bid_levels = [level for level in snapshot.bids if level.price >= bid_lower]
        ask_levels = [level for level in snapshot.asks if level.price <= ask_upper]
        bid_base[band] = sum((level.size for level in bid_levels), ZERO)
        ask_base[band] = sum((level.size for level in ask_levels), ZERO)
        bid_notional[band] = sum((level.notional for level in bid_levels), ZERO)
        ask_notional[band] = sum((level.notional for level in ask_levels), ZERO)
        bid_status[band] = _band_status(
            snapshot.bids,
            reached_boundary=bool(snapshot.bids and snapshot.bids[-1].price <= bid_lower),
        )
        ask_status[band] = _band_status(
            snapshot.asks,
            reached_boundary=bool(snapshot.asks and snapshot.asks[-1].price >= ask_upper),
        )
        if bid_status[band] == "complete" and ask_status[band] == "complete":
            common_complete.append(band)
    return DepthBandResult(
        mid=mid,
        bands_bps=tuple(bands_bps),
        bid_base=bid_base,
        ask_base=ask_base,
        bid_notional=bid_notional,
        ask_notional=ask_notional,
        bid_status=bid_status,
        ask_status=ask_status,
        maximum_common_complete_band_bps=max(common_complete) if common_complete else None,
    )


def compute_book_imbalance(
    snapshot: NormalizedBookSnapshot,
    depth: DepthBandResult | None = None,
    *,
    distance_taus_bps: tuple[int, ...] = (5, 10, 25),
) -> ImbalanceResult:
    validation = validate_book(snapshot)
    if not validation.valid or validation.mid is None:
        return ImbalanceResult(top_imbalance=None, banded={}, weighted={})
    depth = depth or compute_depth_bands(snapshot)
    top = _imbalance(snapshot.bids[0].notional, snapshot.asks[0].notional)
    banded: dict[int, float | None] = {}
    for band in depth.bands_bps:
        if depth.bid_status[band] == "complete" and depth.ask_status[band] == "complete":
            banded[band] = _imbalance(
                depth.bid_notional[band],
                depth.ask_notional[band],
            )
        else:
            banded[band] = None

    weighted: dict[int, float | None] = {}
    for tau in distance_taus_bps:
        if tau <= 0:
            raise ValueError("distance taus must be positive")
        bid = _weighted_notional(snapshot.bids, validation.mid, tau)
        ask = _weighted_notional(snapshot.asks, validation.mid, tau)
        weighted[tau] = _imbalance(bid, ask)
    return ImbalanceResult(top_imbalance=top, banded=banded, weighted=weighted)


def simulate_visible_execution(
    snapshot: NormalizedBookSnapshot,
    side: str,
    requested_notional: Decimal | float | int | str,
) -> ExecutionSimulation:
    normalized_side = side.lower()
    if normalized_side not in {"buy", "sell"}:
        raise ValueError("side must be 'buy' or 'sell'")
    request = _decimal(requested_notional, "requested_notional")
    if request <= ZERO:
        raise ValueError("requested_notional must be positive")
    validation = validate_book(snapshot)
    if not validation.valid or validation.mid is None:
        return ExecutionSimulation(
            side=normalized_side,
            requested_notional=request,
            filled_notional=ZERO,
            filled_size=ZERO,
            fill_fraction=0.0,
            vwap=None,
            slippage_bps=None,
            complete=False,
        )

    levels = snapshot.asks if normalized_side == "buy" else snapshot.bids
    remaining = request
    filled_notional = ZERO
    filled_size = ZERO
    for level in levels:
        if remaining <= ZERO:
            break
        level_notional = level.notional
        take_notional = min(level_notional, remaining)
        take_size = take_notional / level.price
        filled_notional += take_notional
        filled_size += take_size
        remaining -= take_notional
    vwap = filled_notional / filled_size if filled_size > ZERO else None
    slippage = None
    if vwap is not None:
        if normalized_side == "buy":
            slippage = float((vwap - validation.mid) / validation.mid * TEN_THOUSAND)
        else:
            slippage = float((validation.mid - vwap) / validation.mid * TEN_THOUSAND)
    fraction = float(min(filled_notional / request, Decimal("1")))
    return ExecutionSimulation(
        side=normalized_side,
        requested_notional=request,
        filled_notional=filled_notional,
        filled_size=filled_size,
        fill_fraction=fraction,
        vwap=vwap,
        slippage_bps=slippage,
        complete=filled_notional >= request,
    )


def build_order_book_features(
    snapshot: Mapping[str, Any] | pd.DataFrame | NormalizedBookSnapshot,
    *,
    bands_bps: tuple[int, ...] = (5, 10, 25, 50, 100),
    strategy_order_notional: Decimal | float | int | str | None = None,
) -> OrderBookFeatures:
    normalized = normalize_l2_snapshot(snapshot)
    validation = validate_book(normalized)
    if not validation.valid:
        return OrderBookFeatures(
            metrics={
                "book_state": "stale_or_invalid",
                "invalid_reason": validation.reason,
                "bid_level_count": len(normalized.bids),
                "ask_level_count": len(normalized.asks),
            },
            missing=(validation.reason or "invalid_book",),
            feature_mask="unavailable_v1",
            data_quality=0.0,
            failure_score=0.0,
            source_time=normalized.source_time,
        )

    depth = compute_depth_bands(normalized, bands_bps)
    imbalance = compute_book_imbalance(normalized, depth)
    metrics: dict[str, float | int | bool | str | None] = {
        "best_bid": _float(validation.best_bid),
        "best_ask": _float(validation.best_ask),
        "mid": _float(validation.mid),
        "spread_bps": validation.spread_bps,
        "microprice": _float(validation.microprice),
        "microprice_displacement_bps": validation.microprice_displacement_bps,
        "top_imbalance": imbalance.top_imbalance,
        "bid_level_count": len(normalized.bids),
        "ask_level_count": len(normalized.asks),
        "maximum_common_complete_band_bps": depth.maximum_common_complete_band_bps,
    }
    complete_count = 0
    truncated_count = 0
    for band in bands_bps:
        metrics[f"bid_depth_{band}bps"] = _float(depth.bid_notional[band])
        metrics[f"ask_depth_{band}bps"] = _float(depth.ask_notional[band])
        metrics[f"bid_band_{band}bps_status"] = depth.bid_status[band]
        metrics[f"ask_band_{band}bps_status"] = depth.ask_status[band]
        metrics[f"imbalance_{band}bps"] = imbalance.banded.get(band)
        complete_count += int(
            depth.bid_status[band] == "complete" and depth.ask_status[band] == "complete"
        )
        truncated_count += int(
            depth.bid_status[band] == "truncated" or depth.ask_status[band] == "truncated"
        )
    for tau, value in imbalance.weighted.items():
        metrics[f"weighted_imbalance_{tau}bps"] = value

    buy: ExecutionSimulation | None = None
    sell: ExecutionSimulation | None = None
    if strategy_order_notional is not None:
        buy = simulate_visible_execution(normalized, "buy", strategy_order_notional)
        sell = simulate_visible_execution(normalized, "sell", strategy_order_notional)
        metrics.update(
            {
                "strategy_order_notional": float(buy.requested_notional),
                "buy_fill_fraction": buy.fill_fraction,
                "sell_fill_fraction": sell.fill_fraction,
                "buy_slippage_bps": buy.slippage_bps,
                "sell_slippage_bps": sell.slippage_bps,
            }
        )
        if buy.slippage_bps is not None and sell.slippage_bps is not None:
            difference = sell.slippage_bps - buy.slippage_bps
            denominator = abs(sell.slippage_bps) + abs(buy.slippage_bps)
            metrics["slippage_difference_bps"] = difference
            metrics["slippage_asymmetry"] = difference / denominator if denominator else 0.0

    core_imbalance = _first_not_none(
        imbalance.banded.get(10),
        imbalance.banded.get(5),
        imbalance.weighted.get(10),
        imbalance.top_imbalance,
    )
    book_state = _book_state(core_imbalance)
    metrics["book_state"] = book_state
    metrics["complete_band_count"] = complete_count
    metrics["truncated_band_count"] = truncated_count
    failure_score = _failure_score(
        imbalance=core_imbalance,
        microprice_displacement_bps=validation.microprice_displacement_bps,
        slippage_asymmetry=_number_or_none(metrics.get("slippage_asymmetry")),
    )
    quality = min(complete_count / max(min(len(bands_bps), 2), 1), 1.0)
    missing: list[str] = ["temporal_book_path", "replenishment", "persistent_walls"]
    if strategy_order_notional is None:
        missing.append("strategy_order_notional")
    elif buy is not None and sell is not None and (not buy.complete or not sell.complete):
        missing.append("complete_visible_execution")
    return OrderBookFeatures(
        metrics=metrics,
        missing=tuple(missing),
        feature_mask="state_core_v1",
        data_quality=float(quality),
        failure_score=failure_score,
        source_time=normalized.source_time,
    )


compute_order_book_features = build_order_book_features


def _failure_score(
    *,
    imbalance: float | None,
    microprice_displacement_bps: float | None,
    slippage_asymmetry: float | None,
) -> float:
    ask_pressure = 0.0 if imbalance is None else max(-2.0, min(-imbalance / 0.5, 2.0))
    fragility = 0.0 if slippage_asymmetry is None else max(-1.0, min(slippage_asymmetry, 1.0))
    microprice = (
        0.0
        if microprice_displacement_bps is None
        else max(-2.0, min(microprice_displacement_bps / 5.0, 2.0))
    )
    return float(tanh(0.55 * ask_pressure + 0.30 * fragility - 0.15 * microprice))


def _book_state(imbalance: float | None) -> str:
    if imbalance is None:
        return "mixed_microstructure"
    if imbalance <= -0.15:
        return "ask_pressure_persistent"
    if imbalance >= 0.15:
        return "bid_support_persistent"
    return "mixed_microstructure"


def _normalize_l2_frame(frame: pd.DataFrame, *, coin: str | None) -> NormalizedBookSnapshot:
    required = {"side", "price", "size"}
    if not required.issubset(frame.columns):
        raise ValueError(f"L2 frame is missing columns: {sorted(required.difference(frame.columns))}")
    snapshot_coin = coin
    if snapshot_coin is None and "coin" in frame.columns and not frame.empty:
        snapshot_coin = str(frame["coin"].iloc[0])
    if not snapshot_coin:
        raise ValueError("L2 frame requires coin")
    source_time = None
    if "time" in frame.columns and not frame.empty:
        source_time = _normalize_time(frame["time"].max())
    bids: list[BookLevel] = []
    asks: list[BookLevel] = []
    for row in frame.to_dict(orient="records"):
        side = str(row["side"]).lower()
        level = BookLevel(
            price=_decimal(row["price"], "price"),
            size=_decimal(row["size"], "size"),
            order_count=int(row.get("order_count", row.get("n", 0))),
        )
        if side in {"bid", "b"}:
            bids.append(level)
        elif side in {"ask", "a"}:
            asks.append(level)
        else:
            raise ValueError(f"invalid L2 side: {row['side']!r}")
    return NormalizedBookSnapshot(
        coin=snapshot_coin,
        source_time=source_time,
        bids=tuple(sorted(bids, key=lambda level: level.price, reverse=True)),
        asks=tuple(sorted(asks, key=lambda level: level.price)),
    )


def _normalize_levels(levels: Any, *, side: str) -> list[BookLevel]:
    if not isinstance(levels, Sequence) or isinstance(levels, (str, bytes)):
        raise ValueError(f"{side} levels must be an array")
    normalized: list[BookLevel] = []
    for item in levels:
        if not isinstance(item, Mapping):
            raise ValueError(f"{side} level must be an object")
        order_count = item.get("n", item.get("order_count", 0))
        if isinstance(order_count, bool):
            raise ValueError("order count must be a non-negative integer")
        try:
            order_count = int(order_count)
        except (TypeError, ValueError) as exc:
            raise ValueError("order count must be a non-negative integer") from exc
        if order_count < 0:
            raise ValueError("order count must be a non-negative integer")
        normalized.append(
            BookLevel(
                price=_decimal(item.get("px", item.get("price")), "price"),
                size=_decimal(item.get("sz", item.get("size")), "size"),
                order_count=order_count,
            )
        )
    return normalized


def _invalid_validation(snapshot: NormalizedBookSnapshot, reason: str) -> BookValidation:
    return BookValidation(
        valid=False,
        reason=reason,
        one_sided=not snapshot.bids or not snapshot.asks,
        crossed=False,
        best_bid=snapshot.bids[0].price if snapshot.bids else None,
        best_ask=snapshot.asks[0].price if snapshot.asks else None,
        mid=None,
        spread=None,
        spread_bps=None,
        microprice=None,
        microprice_displacement_bps=None,
    )


def _band_status(levels: Sequence[BookLevel], *, reached_boundary: bool) -> str:
    if not levels:
        return "empty"
    if len(levels) < 20 or reached_boundary:
        return "complete"
    return "truncated"


def _weighted_notional(
    levels: Sequence[BookLevel],
    mid: Decimal,
    tau_bps: int,
) -> Decimal:
    total = 0.0
    for level in levels:
        distance = float(abs(level.price - mid) / mid * TEN_THOUSAND)
        total += exp(-distance / tau_bps) * float(level.notional)
    return Decimal(str(total))


def _imbalance(bid: Decimal, ask: Decimal) -> float | None:
    denominator = bid + ask
    if denominator <= ZERO:
        return None
    return float((bid - ask) / denominator)


def _decimal(value: Any, field_name: str) -> Decimal:
    try:
        result = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be a finite decimal") from exc
    if not result.is_finite():
        raise ValueError(f"{field_name} must be a finite decimal")
    return result


def _normalize_time(value: Any) -> datetime | None:
    if value is None or value is pd.NaT:
        return None
    try:
        if isinstance(value, (int, float, Decimal)):
            timestamp = pd.to_datetime(value, unit="ms", utc=True)
        else:
            timestamp = pd.to_datetime(value, utc=True)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("invalid L2 snapshot time") from exc
    return timestamp.to_pydatetime()


def _float(value: Decimal | None) -> float | None:
    return float(value) if value is not None else None


def _number_or_none(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _first_not_none(*values: float | None) -> float | None:
    return next((value for value in values if value is not None), None)


__all__ = [
    "BookLevel",
    "BookValidation",
    "DepthBandResult",
    "ExecutionSimulation",
    "ImbalanceResult",
    "NormalizedBookSnapshot",
    "OrderBookFeatures",
    "build_order_book_features",
    "compute_book_imbalance",
    "compute_depth_bands",
    "compute_order_book_features",
    "normalize_l2_snapshot",
    "simulate_visible_execution",
    "validate_book",
]

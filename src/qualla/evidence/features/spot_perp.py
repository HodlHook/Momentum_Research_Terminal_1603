from __future__ import annotations

"""Synchronized spot/perpetual price and differential-flow features."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Mapping

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class SpotPerpConfig:
    interval: str = "1m"
    horizons_minutes: tuple[int, ...] = (15, 60, 360, 1440)
    basis_history_minutes: int = 7 * 24 * 60
    minimum_basis_history_minutes: int = 3 * 24 * 60
    minimum_price_coverage: float = 0.80
    minimum_side_coverage: float = 0.95
    minimum_trade_time_coverage: float = 0.80
    minimum_feature_coverage_full: float = 0.75
    minimum_feature_coverage_price_only: float = 0.80
    provisional_scales: Mapping[str, float] = field(
        default_factory=lambda: {
            "return_gap_bounce": 0.02,
            "return_gap_1h": 0.01,
            "return_gap_24h": 0.04,
            "cvd_gap_bounce": 0.20,
            "negative_basis_change_bounce": 0.01,
            "negative_basis_z": 1.0,
        }
    )


@dataclass(frozen=True)
class SpotPerpFeatures:
    metrics: Mapping[str, float | int | str | None]
    missing: tuple[str, ...]
    feature_mask: str
    feature_coverage: float
    failure_score: float
    last_price_at: pd.Timestamp | None
    source_mode: str


_SCORE_WEIGHTS: Mapping[str, float] = {
    "return_gap_bounce": 0.30,
    "return_gap_1h": 0.20,
    "return_gap_24h": 0.15,
    "cvd_gap_bounce": 0.20,
    "negative_basis_change_bounce": 0.10,
    "negative_basis_z": 0.05,
}


def normalize_price_buckets(
    records: Any,
    *,
    evaluation_at: datetime | pd.Timestamp | None = None,
    feature_freeze_at: datetime | pd.Timestamp | None = None,
) -> pd.DataFrame:
    """Return a canonical final-price series keyed by exact close time."""
    frame = _as_frame(records)
    if frame.empty:
        return pd.DataFrame(columns=["close_time", "price"])
    frame = frame.copy(deep=True)
    aliases = {
        "time": "close_time", "timestamp": "close_time", "end_time": "close_time",
        "bucket_end": "close_time", "mid": "price", "mid_price": "price",
        "mark_price": "price", "close": "price", "vwap": "price", "px": "price",
    }
    frame = frame.rename(columns={source: target for source, target in aliases.items() if source in frame and target not in frame})
    if "close_time" not in frame and "open_time" in frame:
        frame["close_time"] = frame["open_time"]
    if "close_time" not in frame or "price" not in frame:
        raise ValueError("price buckets require close_time and price")
    for name in ("close_time", "available_at"):
        if name in frame:
            frame[name] = pd.to_datetime(frame[name], utc=True, errors="coerce")
    frame["price"] = pd.to_numeric(frame["price"], errors="coerce")
    if "is_final" in frame:
        frame = frame.loc[frame["is_final"].fillna(True).astype(bool)]
    if evaluation_at is not None:
        frame = frame.loc[frame["close_time"] <= _utc(evaluation_at)]
    if feature_freeze_at is not None and "available_at" in frame:
        frame = frame.loc[frame["available_at"] <= _utc(feature_freeze_at)]
    frame = frame.loc[frame["close_time"].notna() & np.isfinite(frame["price"]) & (frame["price"] > 0)]
    frame = frame.sort_values("close_time", kind="mergesort")
    if frame["close_time"].duplicated().any():
        frame = frame.groupby("close_time", as_index=False, sort=True).last()
    return frame[["close_time", "price"]].reset_index(drop=True)


def normalize_signed_trades(
    records: Any,
    *,
    evaluation_at: datetime | pd.Timestamp | None = None,
    feature_freeze_at: datetime | pd.Timestamp | None = None,
) -> pd.DataFrame:
    """Normalize documented trade signs without inferring from price movement."""
    frame = _as_frame(records)
    columns = ["time", "notional", "sign", "known_notional", "total_notional"]
    if frame.empty:
        return pd.DataFrame(columns=columns)
    frame = frame.copy(deep=True)
    time_name = _first(frame, "exchange_time", "time", "timestamp", "ts")
    price_name = _first(frame, "price", "px", "trade_price")
    size_name = _first(frame, "size", "sz", "quantity", "base_size", "size_base")
    notional_name = _first(frame, "notional", "quote_notional", "usd_notional")
    if time_name is None or (notional_name is None and (price_name is None or size_name is None)):
        raise ValueError("trades require time and notional or price/size")
    frame["time"] = pd.to_datetime(frame[time_name], utc=True, errors="coerce")
    if notional_name is not None:
        frame["notional"] = pd.to_numeric(frame[notional_name], errors="coerce")
    else:
        frame["notional"] = pd.to_numeric(frame[price_name], errors="coerce") * pd.to_numeric(frame[size_name], errors="coerce")
    side_name = _first(frame, "aggressor_side", "side", "dir")
    frame["sign"] = frame[side_name].map(_side_sign) if side_name else 0
    if "available_at" in frame:
        frame["available_at"] = pd.to_datetime(frame["available_at"], utc=True, errors="coerce")
    frame = frame.loc[frame["time"].notna() & np.isfinite(frame["notional"]) & (frame["notional"] > 0)]
    if evaluation_at is not None:
        frame = frame.loc[frame["time"] <= _utc(evaluation_at)]
    if feature_freeze_at is not None and "available_at" in frame:
        frame = frame.loc[frame["available_at"] <= _utc(feature_freeze_at)]
    frame["known_notional"] = np.where(frame["sign"] != 0, frame["notional"], 0.0)
    frame["total_notional"] = frame["notional"]
    return frame[columns].sort_values("time", kind="mergesort").reset_index(drop=True)


def compute_spot_perp_features(
    spot_prices: Any,
    perp_prices: Any,
    *,
    evaluation_at: datetime | pd.Timestamp,
    bounce_start_at: datetime | pd.Timestamp | None = None,
    decline_start_at: datetime | pd.Timestamp | None = None,
    spot_trades: Any | None = None,
    perp_trades: Any | None = None,
    feature_freeze_at: datetime | pd.Timestamp | None = None,
    config: SpotPerpConfig | None = None,
) -> SpotPerpFeatures:
    config = config or SpotPerpConfig()
    cutoff = _utc(evaluation_at)
    spot = normalize_price_buckets(spot_prices, evaluation_at=cutoff, feature_freeze_at=feature_freeze_at)
    perp = normalize_price_buckets(perp_prices, evaluation_at=cutoff, feature_freeze_at=feature_freeze_at)
    aligned = spot.rename(columns={"price": "spot_price"}).merge(
        perp.rename(columns={"price": "perp_price"}), on="close_time", how="inner"
    ).sort_values("close_time", kind="mergesort").reset_index(drop=True)
    if aligned.empty:
        return SpotPerpFeatures({}, ("spot_perp_price_alignment_missing",), "insufficient-v1", 0.0, 0.0, None, "unavailable")
    aligned["log_basis"] = np.log(aligned["perp_price"] / aligned["spot_price"])
    aligned["basis_bps"] = 10_000.0 * (aligned["perp_price"] / aligned["spot_price"] - 1.0)
    metrics: dict[str, float | int | str | None] = {
        "aligned_price_buckets": len(aligned),
        "spot_price": float(aligned["spot_price"].iloc[-1]),
        "perp_price": float(aligned["perp_price"].iloc[-1]),
        "log_basis": float(aligned["log_basis"].iloc[-1]),
        "basis_bps": float(aligned["basis_bps"].iloc[-1]),
    }
    missing: list[str] = []
    for minutes, label in ((15, "15m"), (60, "1h"), (360, "6h"), (1440, "24h")):
        gap, basis_change = _return_and_basis_change(aligned, cutoff - pd.Timedelta(minutes=minutes))
        metrics[f"spot_return_{label}"] = _leg_return(aligned, "spot_price", cutoff - pd.Timedelta(minutes=minutes))
        metrics[f"perp_return_{label}"] = _leg_return(aligned, "perp_price", cutoff - pd.Timedelta(minutes=minutes))
        metrics[f"return_gap_{label}"] = gap
        metrics[f"basis_change_{label}"] = basis_change
    if bounce_start_at is None:
        missing.append("bounce_anchor_missing")
        metrics.update({"return_gap_bounce": None, "basis_change_bounce": None})
    else:
        anchor = _utc(bounce_start_at)
        gap, basis_change = _return_and_basis_change(aligned, anchor)
        metrics["return_gap_bounce"] = gap
        metrics["basis_change_bounce"] = basis_change
    if decline_start_at is None or bounce_start_at is None:
        metrics["return_gap_decline"] = None
    else:
        decline = _utc(decline_start_at)
        bounce_at = _utc(bounce_start_at)
        metrics["return_gap_decline"] = _return_gap_between(aligned, decline, bounce_at)

    basis_z = _basis_z(aligned, cutoff, config)
    metrics["basis_z"] = basis_z
    metrics["negative_basis_z"] = None if basis_z is None else -basis_z
    metrics["negative_basis_change_bounce"] = (
        None if metrics.get("basis_change_bounce") is None else -float(metrics["basis_change_bounce"])
    )
    if basis_z is None:
        missing.append("basis_history_insufficient")

    spot_signed = normalize_signed_trades(spot_trades, evaluation_at=cutoff, feature_freeze_at=feature_freeze_at) if spot_trades is not None else pd.DataFrame()
    perp_signed = normalize_signed_trades(perp_trades, evaluation_at=cutoff, feature_freeze_at=feature_freeze_at) if perp_trades is not None else pd.DataFrame()
    cvd = _differential_cvd(spot_signed, perp_signed, bounce_start_at, cutoff, config)
    metrics.update(cvd)
    source_mode = "price_only"
    if cvd["cvd_gap_bounce"] is not None:
        source_mode = "full"
    elif spot_trades is not None or perp_trades is not None:
        missing.append("differential_cvd_unavailable")

    failure_score, coverage, mask = build_spot_perp_score(metrics, source_mode=source_mode, config=config)
    minimum = config.minimum_feature_coverage_full if source_mode == "full" else config.minimum_feature_coverage_price_only
    price_coverage = len(aligned) / max(len(spot), len(perp), 1)
    if price_coverage < config.minimum_price_coverage:
        missing.append("price_alignment_coverage_low")
    if coverage < minimum or price_coverage < config.minimum_price_coverage:
        failure_score = 0.0
        mask = "insufficient-v1"
        missing.append("minimum_feature_coverage")
    elif source_mode == "price_only":
        mask = "price-only-v1" if mask == "spot-perp-core-v1" else "price-only-partial-v1"
    metrics["price_alignment_coverage"] = price_coverage
    metrics["feature_coverage"] = coverage
    metrics["source_mode"] = source_mode
    return SpotPerpFeatures(
        metrics=metrics,
        missing=tuple(dict.fromkeys(missing)),
        feature_mask=mask,
        feature_coverage=coverage,
        failure_score=failure_score,
        last_price_at=pd.Timestamp(aligned["close_time"].iloc[-1]),
        source_mode=source_mode,
    )


def build_spot_perp_score(
    metrics: Mapping[str, Any],
    *,
    source_mode: str,
    config: SpotPerpConfig | None = None,
) -> tuple[float, float, str]:
    config = config or SpotPerpConfig()
    configured = [name for name in _SCORE_WEIGHTS if source_mode != "price_only" or name != "cvd_gap_bounce"]
    available = [name for name in configured if _finite(metrics.get(name)) is not None]
    total = sum(abs(_SCORE_WEIGHTS[name]) for name in configured)
    available_weight = sum(abs(_SCORE_WEIGHTS[name]) for name in available)
    coverage = available_weight / total if total else 0.0
    if not available:
        return 0.0, 0.0, "insufficient-v1"
    denominator = sum(abs(_SCORE_WEIGHTS[name]) for name in available)
    strength = 0.0
    for name in available:
        scale = max(float(config.provisional_scales[name]), 1e-12)
        strength += _SCORE_WEIGHTS[name] / denominator * float(np.clip(float(metrics[name]) / scale, -3.0, 3.0))
    return float(np.clip(-strength / 3.0, -1.0, 1.0)), float(coverage), "spot-perp-core-v1" if len(available) == len(_SCORE_WEIGHTS) else "spot-perp-partial-v1"


def _return_and_basis_change(frame: pd.DataFrame, start: pd.Timestamp) -> tuple[float | None, float | None]:
    anchor = frame.loc[frame["close_time"] <= start]
    if anchor.empty or len(frame) < 2:
        return None, None
    first, current = anchor.iloc[-1], frame.iloc[-1]
    gap = np.log(float(current["spot_price"]) / float(first["spot_price"])) - np.log(float(current["perp_price"]) / float(first["perp_price"]))
    return float(gap), float(current["log_basis"] - first["log_basis"])


def _leg_return(frame: pd.DataFrame, leg: str, start: pd.Timestamp) -> float | None:
    anchor = frame.loc[frame["close_time"] <= start]
    if anchor.empty:
        return None
    return float(np.log(float(frame[leg].iloc[-1]) / float(anchor[leg].iloc[-1])))


def _return_gap_between(frame: pd.DataFrame, start: pd.Timestamp, end: pd.Timestamp) -> float | None:
    left = frame.loc[frame["close_time"] <= start]
    right = frame.loc[frame["close_time"] <= end]
    if left.empty or right.empty:
        return None
    first, current = left.iloc[-1], right.iloc[-1]
    return float(np.log(current["spot_price"] / first["spot_price"]) - np.log(current["perp_price"] / first["perp_price"]))


def _basis_z(frame: pd.DataFrame, cutoff: pd.Timestamp, config: SpotPerpConfig) -> float | None:
    history_start = cutoff - pd.Timedelta(minutes=config.basis_history_minutes)
    history_end = cutoff - pd.Timedelta(minutes=1)
    history = frame.loc[(frame["close_time"] >= history_start) & (frame["close_time"] <= history_end), "log_basis"].dropna()
    if len(history) < config.minimum_basis_history_minutes:
        return None
    median = float(history.median())
    scale = 1.4826 * float((history - median).abs().median())
    if scale <= 1e-12:
        return None
    return float(np.clip((float(frame["log_basis"].iloc[-1]) - median) / scale, -3.0, 3.0))


def _differential_cvd(
    spot: pd.DataFrame,
    perp: pd.DataFrame,
    bounce_start_at: datetime | pd.Timestamp | None,
    cutoff: pd.Timestamp,
    config: SpotPerpConfig,
) -> dict[str, float | int | None]:
    result: dict[str, float | int | None] = {
        "spot_cvd_imbalance_bounce": None, "perp_cvd_imbalance_bounce": None,
        "cvd_gap_bounce": None, "spot_signed_side_coverage_bounce": None,
        "perp_signed_side_coverage_bounce": None, "spot_trade_time_coverage_bounce": None,
        "perp_trade_time_coverage_bounce": None, "spot_notional_share_bounce": None,
    }
    if bounce_start_at is None or spot.empty or perp.empty:
        return result
    start = _utc(bounce_start_at)
    spot_stats = _cvd_stats(spot, start, cutoff)
    perp_stats = _cvd_stats(perp, start, cutoff)
    for prefix, stats in (("spot", spot_stats), ("perp", perp_stats)):
        result[f"{prefix}_cvd_imbalance_bounce"] = stats["imbalance"]
        result[f"{prefix}_signed_side_coverage_bounce"] = stats["side_coverage"]
        result[f"{prefix}_trade_time_coverage_bounce"] = stats["time_coverage"]
    if (
        spot_stats["imbalance"] is not None and perp_stats["imbalance"] is not None
        and spot_stats["side_coverage"] >= config.minimum_side_coverage
        and perp_stats["side_coverage"] >= config.minimum_side_coverage
        and spot_stats["time_coverage"] >= config.minimum_trade_time_coverage
        and perp_stats["time_coverage"] >= config.minimum_trade_time_coverage
    ):
        result["cvd_gap_bounce"] = float(spot_stats["imbalance"] - perp_stats["imbalance"])
        total = spot_stats["total_notional"] + perp_stats["total_notional"]
        result["spot_notional_share_bounce"] = float(spot_stats["total_notional"] / total) if total > 0 else None
    return result


def _cvd_stats(frame: pd.DataFrame, start: pd.Timestamp, end: pd.Timestamp) -> dict[str, float]:
    window = frame.loc[(frame["time"] >= start) & (frame["time"] <= end)]
    total = float(window["total_notional"].sum())
    known = float(window["known_notional"].sum())
    signed = float((window["notional"] * window["sign"]).sum())
    expected = max(int(np.ceil((end - start).total_seconds() / 60.0)), 1)
    observed = window["time"].dt.floor("min").nunique()
    return {
        "imbalance": signed / known if known > 0 else None,
        "side_coverage": known / total if total > 0 else 0.0,
        "time_coverage": min(observed / expected, 1.0),
        "total_notional": total,
    }


def _side_sign(value: Any) -> int:
    value = str(value).strip().lower()
    if value in {"b", "buy", "buyer", "bid", "1", "+1"}:
        return 1
    if value in {"a", "ask", "sell", "seller", "-1"}:
        return -1
    return 0


def _first(frame: pd.DataFrame, *names: str) -> str | None:
    return next((name for name in names if name in frame.columns), None)


def _as_frame(value: Any) -> pd.DataFrame:
    if isinstance(value, pd.DataFrame):
        return value.copy(deep=True)
    if isinstance(value, Mapping):
        return pd.DataFrame([dict(value)])
    if isinstance(value, (list, tuple)):
        return pd.DataFrame(list(value))
    rows = getattr(value, "rows", None)
    return pd.DataFrame(list(rows)) if isinstance(rows, (tuple, list)) else pd.DataFrame()


def _utc(value: datetime | pd.Timestamp) -> pd.Timestamp:
    stamp = pd.Timestamp(value)
    return stamp.tz_localize("UTC") if stamp.tzinfo is None else stamp.tz_convert("UTC")


def _finite(value: Any) -> float | None:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if np.isfinite(result) else None


compute_spot_perp = compute_spot_perp_features

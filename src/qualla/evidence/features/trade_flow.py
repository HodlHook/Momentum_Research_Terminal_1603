from __future__ import annotations

"""Point-in-time trade-flow, CVD, and trade-derived absorption features.

The functions in this module deliberately accept already collected records.  They
never access a repository or the network: callers supply raw trades or finalized
one-minute aggregate rows through the evidence context.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Mapping

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class TradeFlowConfig:
    recent_minutes: int = 15
    primary_minutes: int = 60
    baseline_minutes: int = 360
    minimum_baseline_buckets: int = 20
    minimum_directional_trades: int = 3
    minimum_side_coverage: float = 0.80
    minimum_connection_coverage: float = 0.80
    confirmation_minutes: int = 5
    response_target: float = 0.50
    sigma_floor: float = 0.001
    pressure_floor: float = 0.20
    absorption_threshold: float = 0.50
    minimum_feature_coverage: float = 0.70
    provisional_scales: Mapping[str, float] = field(
        default_factory=lambda: {
            "absorption_balance_60m": 0.30,
            "flow_price_gap_bounce": 1.0,
            "cvd_trend_60m": 0.20,
            "bounce_delta_share": 0.20,
            "sell_minus_buy_control_15m": 0.50,
        }
    )


@dataclass(frozen=True)
class TradeFlowFeatures:
    metrics: Mapping[str, float | int | str | bool | None]
    missing: tuple[str, ...]
    feature_mask: str
    feature_coverage: float
    failure_score: float
    last_observed_at: pd.Timestamp | None
    bucket_count: int


_SCORE_WEIGHTS: Mapping[str, float] = {
    "absorption_balance_60m": 0.30,
    "flow_price_gap_bounce": 0.25,
    "cvd_trend_60m": -0.10,
    "bounce_delta_share": -0.05,
    "sell_minus_buy_control_15m": 0.10,
}


def normalize_trade_buckets(
    records: Any,
    *,
    evaluation_at: datetime | pd.Timestamp | None = None,
    feature_freeze_at: datetime | pd.Timestamp | None = None,
) -> pd.DataFrame:
    """Normalize raw trades or one-minute aggregates into a canonical frame.

    Raw trade rows use a documented aggressor side when present.  Unknown-side
    trades are retained for volume/side-coverage accounting but never enter CVD.
    """
    frame = _as_frame(records)
    columns = [
        "bucket_start", "close_time", "open", "high", "low", "close",
        "buy_notional", "sell_notional", "unknown_notional", "delta_notional",
        "directional_notional", "trade_count", "buy_trade_count",
        "sell_trade_count", "unknown_trade_count", "side_coverage",
        "connection_coverage", "observed_at",
    ]
    if frame.empty:
        return pd.DataFrame(columns=columns)

    frame = frame.copy(deep=True)
    if _has_aggregate_columns(frame):
        return _normalize_aggregates(frame, evaluation_at, feature_freeze_at, columns)
    return _aggregate_raw_trades(frame, evaluation_at, feature_freeze_at, columns)


def compute_trade_flow_features(
    records: Any,
    *,
    evaluation_at: datetime | pd.Timestamp,
    bounce_start_at: datetime | pd.Timestamp | None,
    feature_freeze_at: datetime | pd.Timestamp | None = None,
    config: TradeFlowConfig | None = None,
) -> TradeFlowFeatures:
    """Compute CVD, response-gap, and confirmation-safe absorption metrics."""
    config = config or TradeFlowConfig()
    cutoff = _utc_timestamp(evaluation_at)
    buckets = normalize_trade_buckets(
        records,
        evaluation_at=cutoff,
        feature_freeze_at=feature_freeze_at,
    )
    if buckets.empty:
        return TradeFlowFeatures({}, ("trade_buckets_missing",), "insufficient-v1", 0.0, 0.0, None, 0)

    buckets = buckets.loc[buckets["bucket_start"] < cutoff].copy()
    if buckets.empty:
        return TradeFlowFeatures({}, ("trade_buckets_missing",), "insufficient-v1", 0.0, 0.0, None, 0)
    buckets = buckets.sort_values("bucket_start", kind="mergesort").reset_index(drop=True)
    buckets["total_notional"] = (
        buckets["buy_notional"] + buckets["sell_notional"] + buckets["unknown_notional"]
    )
    buckets["delta_ratio"] = np.where(
        buckets["directional_notional"] > 0,
        buckets["delta_notional"] / buckets["directional_notional"],
        np.nan,
    )
    buckets["minute_return"] = np.log(buckets["close"] / buckets["open"])
    buckets.loc[~np.isfinite(buckets["minute_return"]), "minute_return"] = np.nan

    recent_15 = _window(buckets, cutoff, config.recent_minutes)
    recent_60 = _window(buckets, cutoff, config.primary_minutes)
    previous_15 = _window(buckets, cutoff - pd.Timedelta(minutes=config.recent_minutes), config.recent_minutes)
    bounce = _bounce_window(buckets, bounce_start_at, cutoff)
    missing: list[str] = []
    metrics: dict[str, float | int | str | bool | None] = {
        "bucket_count": len(buckets),
        "completed_minutes_15m": len(recent_15),
        "completed_minutes_60m": len(recent_60),
        "directional_notional_60m": _finite_sum(recent_60["directional_notional"]),
        "trade_count_60m": int(_finite_sum(recent_60["trade_count"])),
        "side_coverage_60m": _coverage_mean(recent_60, "side_coverage", "total_notional"),
        "connection_coverage_60m": _coverage_mean(recent_60, "connection_coverage", None),
        "bounce_bucket_count": len(bounce),
        "bounce_delta_share": _delta_share(bounce),
        "delta_ratio_15m": _delta_share(recent_15),
        "delta_ratio_60m": _delta_share(recent_60),
        "cvd_trend_15m": _cvd_trend(recent_15),
        "cvd_trend_60m": _cvd_trend(recent_60),
        "cvd_acceleration_15m": None,
        "flow_price_gap_60m": _flow_price_gap(recent_60),
        "flow_price_gap_bounce": _flow_price_gap(bounce),
    }
    previous_trend = _cvd_trend(previous_15)
    if metrics["cvd_trend_15m"] is not None and previous_trend is not None:
        metrics["cvd_acceleration_15m"] = float(metrics["cvd_trend_15m"] - previous_trend)
    if bounce_start_at is None:
        missing.append("bounce_anchor_missing")
    elif bounce.empty:
        missing.append("bounce_trade_window_missing")

    absorption = _absorption_metrics(buckets, recent_60, recent_15, cutoff, config)
    metrics.update(absorption)
    if absorption["confirmed_absorption_bucket_count_60m"] == 0:
        missing.append("confirmed_absorption_missing")
    if len(recent_60) < config.primary_minutes:
        missing.append("minimum_60m_bucket_coverage")
    if metrics["trade_count_60m"] < config.minimum_directional_trades:
        missing.append("minimum_directional_trades")
    if (metrics["side_coverage_60m"] or 0.0) < config.minimum_side_coverage:
        missing.append("side_coverage_low")
    if (metrics["connection_coverage_60m"] or 0.0) < config.minimum_connection_coverage:
        missing.append("connection_coverage_low")

    failure_score, coverage, mask = build_trade_flow_score(metrics, config=config)
    cvd_ready = any(metrics.get(name) is not None for name in ("cvd_trend_60m", "bounce_delta_share"))
    response_ready = any(
        metrics.get(name) is not None
        for name in ("absorption_balance_60m", "flow_price_gap_bounce", "sell_minus_buy_control_15m")
    )
    quality_gate = (
        len(recent_60) >= config.primary_minutes
        and metrics["trade_count_60m"] >= config.minimum_directional_trades
        and (metrics["side_coverage_60m"] or 0.0) >= config.minimum_side_coverage
        and (metrics["connection_coverage_60m"] or 0.0) >= config.minimum_connection_coverage
    )
    if not (quality_gate and cvd_ready and response_ready and coverage >= config.minimum_feature_coverage):
        failure_score = 0.0
        mask = "insufficient-v1"
        missing.append("minimum_feature_coverage")
    metrics["feature_coverage"] = coverage
    metrics["cvd_ready"] = cvd_ready
    metrics["response_ready"] = response_ready
    last = pd.Timestamp(buckets["observed_at"].iloc[-1]) if buckets["observed_at"].notna().any() else pd.Timestamp(buckets["bucket_start"].iloc[-1])
    return TradeFlowFeatures(
        metrics=metrics,
        missing=tuple(dict.fromkeys(missing)),
        feature_mask=mask,
        feature_coverage=coverage,
        failure_score=failure_score,
        last_observed_at=last,
        bucket_count=len(buckets),
    )


def build_trade_flow_score(
    metrics: Mapping[str, Any],
    *,
    config: TradeFlowConfig | None = None,
) -> tuple[float, float, str]:
    """Build the fixed-scale provisional diagnostic score.

    Production calibration replaces the frozen scales with train-fold
    normalizers, while preserving the metric names and sign convention.
    """
    config = config or TradeFlowConfig()
    available = [
        name for name in _SCORE_WEIGHTS
        if _number(metrics.get(name)) is not None
    ]
    total = sum(abs(value) for value in _SCORE_WEIGHTS.values())
    available_weight = sum(abs(_SCORE_WEIGHTS[name]) for name in available)
    coverage = available_weight / total if total else 0.0
    if not available or coverage < config.minimum_feature_coverage:
        return 0.0, float(coverage), "insufficient-v1"
    denominator = sum(abs(_SCORE_WEIGHTS[name]) for name in available)
    signal = 0.0
    for name in available:
        scale = max(float(config.provisional_scales[name]), 1e-12)
        z_value = float(np.clip(float(metrics[name]) / scale, -3.0, 3.0))
        signal += _SCORE_WEIGHTS[name] / denominator * z_value
    mask = "flow-core-v1" if len(available) == len(_SCORE_WEIGHTS) else "flow-partial-v1"
    return float(np.clip(signal / 3.0, -1.0, 1.0)), float(coverage), mask


def _normalize_aggregates(
    frame: pd.DataFrame,
    evaluation_at: pd.Timestamp | None,
    feature_freeze_at: datetime | pd.Timestamp | None,
    columns: list[str],
) -> pd.DataFrame:
    aliases = {
        "time": "bucket_start", "timestamp": "bucket_start", "open_time": "bucket_start",
        "end_time": "close_time", "price_open": "open", "price_high": "high",
        "price_low": "low", "price_close": "close", "buy_volume": "buy_notional",
        "sell_volume": "sell_notional", "unknown_volume": "unknown_notional",
    }
    frame = frame.rename(columns={source: target for source, target in aliases.items() if source in frame and target not in frame})
    if "bucket_start" not in frame:
        raise ValueError("aggregate rows require bucket_start or timestamp")
    for name in ("bucket_start", "close_time", "available_at", "observed_at"):
        if name in frame:
            frame[name] = pd.to_datetime(frame[name], utc=True, errors="coerce")
    frame["bucket_start"] = frame["bucket_start"].dt.floor("min")
    if "close_time" not in frame:
        frame["close_time"] = frame["bucket_start"] + pd.Timedelta(minutes=1)
    if "observed_at" not in frame:
        frame["observed_at"] = frame["bucket_start"]
    if "is_final" in frame:
        frame = frame.loc[frame["is_final"].fillna(True).astype(bool)]
    if evaluation_at is not None:
        frame = frame.loc[frame["bucket_start"] < evaluation_at]
    if feature_freeze_at is not None and "available_at" in frame:
        frame = frame.loc[frame["available_at"] <= _utc_timestamp(feature_freeze_at)]
    defaults: Mapping[str, float] = {
        "buy_notional": 0.0, "sell_notional": 0.0, "unknown_notional": 0.0,
        "trade_count": 0.0, "buy_trade_count": 0.0, "sell_trade_count": 0.0,
        "unknown_trade_count": 0.0, "connection_coverage": 1.0,
    }
    for name, default in defaults.items():
        if name not in frame:
            frame[name] = default
        frame[name] = pd.to_numeric(frame[name], errors="coerce").fillna(default)
    for name in ("open", "high", "low", "close"):
        if name not in frame:
            frame[name] = np.nan
        frame[name] = pd.to_numeric(frame[name], errors="coerce")
    frame["directional_notional"] = frame["buy_notional"] + frame["sell_notional"]
    frame["delta_notional"] = frame["buy_notional"] - frame["sell_notional"]
    if "side_coverage" not in frame:
        total = frame["directional_notional"] + frame["unknown_notional"]
        frame["side_coverage"] = np.where(total > 0, frame["directional_notional"] / total, np.nan)
    else:
        frame["side_coverage"] = pd.to_numeric(frame["side_coverage"], errors="coerce")
    frame = frame.dropna(subset=["bucket_start"]).sort_values("bucket_start", kind="mergesort")
    if frame["bucket_start"].duplicated().any():
        frame = _combine_aggregate_duplicates(frame)
    return frame.reindex(columns=columns).reset_index(drop=True)


def _combine_aggregate_duplicates(frame: pd.DataFrame) -> pd.DataFrame:
    grouped: list[dict[str, Any]] = []
    additive = {
        "buy_notional", "sell_notional", "unknown_notional", "trade_count",
        "buy_trade_count", "sell_trade_count", "unknown_trade_count",
    }
    for bucket_start, group in frame.groupby("bucket_start", sort=True):
        row: dict[str, Any] = {"bucket_start": bucket_start, "close_time": group["close_time"].max()}
        for name in additive:
            row[name] = float(pd.to_numeric(group[name], errors="coerce").fillna(0.0).sum())
        row["open"] = group["open"].dropna().iloc[0] if group["open"].notna().any() else np.nan
        row["close"] = group["close"].dropna().iloc[-1] if group["close"].notna().any() else np.nan
        row["high"] = group["high"].max()
        row["low"] = group["low"].min()
        row["connection_coverage"] = float(group["connection_coverage"].mean())
        row["observed_at"] = group["observed_at"].max()
        grouped.append(row)
    return _normalize_aggregates(pd.DataFrame(grouped), None, None, list(frame.columns))


def _aggregate_raw_trades(
    frame: pd.DataFrame,
    evaluation_at: pd.Timestamp | None,
    feature_freeze_at: datetime | pd.Timestamp | None,
    columns: list[str],
) -> pd.DataFrame:
    time_name = _first_column(frame, "exchange_time", "time", "timestamp", "observed_at", "ts", "source_time_ms")
    price_name = _first_column(frame, "price", "px", "trade_price")
    size_name = _first_column(frame, "size", "sz", "quantity", "base_size", "size_base")
    if time_name is None or price_name is None or size_name is None:
        raise ValueError("raw trades require time, price, and size")
    frame["_time"] = pd.to_datetime(frame[time_name], utc=True, errors="coerce")
    frame["_price"] = pd.to_numeric(frame[price_name], errors="coerce")
    frame["_size"] = pd.to_numeric(frame[size_name], errors="coerce")
    if "available_at" in frame:
        frame["available_at"] = pd.to_datetime(frame["available_at"], utc=True, errors="coerce")
    valid = frame["_time"].notna() & np.isfinite(frame["_price"]) & np.isfinite(frame["_size"]) & (frame["_price"] > 0) & (frame["_size"] > 0)
    if "is_self_match" in frame:
        valid &= ~frame["is_self_match"].fillna(False).astype(bool)
    if "self_match" in frame:
        valid &= ~frame["self_match"].fillna(False).astype(bool)
    frame = frame.loc[valid].copy()
    if evaluation_at is not None:
        frame = frame.loc[frame["_time"] <= evaluation_at]
    if feature_freeze_at is not None and "available_at" in frame:
        frame = frame.loc[frame["available_at"] <= _utc_timestamp(feature_freeze_at)]
    if frame.empty:
        return pd.DataFrame(columns=columns)
    frame["_notional"] = frame["_price"] * frame["_size"]
    side_name = _first_column(frame, "aggressor_side", "side", "dir")
    frame["_sign"] = frame[side_name].map(_side_sign) if side_name else 0
    frame["bucket_start"] = frame["_time"].dt.floor("min")
    rows: list[dict[str, Any]] = []
    for bucket_start, group in frame.sort_values("_time", kind="mergesort").groupby("bucket_start", sort=True):
        buy = group.loc[group["_sign"] > 0, "_notional"]
        sell = group.loc[group["_sign"] < 0, "_notional"]
        unknown = group.loc[group["_sign"] == 0, "_notional"]
        directional = float(buy.sum() + sell.sum())
        total = directional + float(unknown.sum())
        rows.append({
            "bucket_start": bucket_start,
            "close_time": bucket_start + pd.Timedelta(minutes=1),
            "open": float(group["_price"].iloc[0]), "high": float(group["_price"].max()),
            "low": float(group["_price"].min()), "close": float(group["_price"].iloc[-1]),
            "buy_notional": float(buy.sum()), "sell_notional": float(sell.sum()),
            "unknown_notional": float(unknown.sum()), "delta_notional": float(buy.sum() - sell.sum()),
            "directional_notional": directional, "trade_count": int(len(group)),
            "buy_trade_count": int((group["_sign"] > 0).sum()),
            "sell_trade_count": int((group["_sign"] < 0).sum()),
            "unknown_trade_count": int((group["_sign"] == 0).sum()),
            "side_coverage": directional / total if total > 0 else np.nan,
            "connection_coverage": 1.0,
            "observed_at": group["_time"].max(),
        })
    return pd.DataFrame(rows).reindex(columns=columns).reset_index(drop=True)


def _absorption_metrics(
    all_buckets: pd.DataFrame,
    recent_60: pd.DataFrame,
    recent_15: pd.DataFrame,
    cutoff: pd.Timestamp,
    config: TradeFlowConfig,
) -> dict[str, float | int | None]:
    frame = all_buckets.copy(deep=True)
    frame["pressure"] = np.nan
    frame["aligned_response"] = np.nan
    frame["immediate_absorption"] = np.nan
    frame["confirmed_absorption"] = np.nan
    frame["flow_sign"] = np.sign(frame["delta_notional"])
    for index, row in frame.iterrows():
        prior = frame.iloc[max(0, index - config.baseline_minutes):index]
        prior = prior.dropna(subset=["delta_notional", "total_notional", "minute_return"])
        if len(prior) < config.minimum_baseline_buckets or row["flow_sign"] == 0:
            continue
        z_delta = _robust_z(abs(float(row["delta_notional"])), prior["delta_notional"].abs())
        z_volume = _robust_z(float(row["total_notional"]), prior["total_notional"])
        sigma = _robust_scale(prior["minute_return"])
        if z_delta is None or z_volume is None or sigma is None:
            continue
        pressure = float(np.clip(
            0.50 * max(z_delta, 0.0) / 3.0
            + 0.30 * max(z_volume, 0.0) / 3.0
            + (0.20 * abs(float(row["delta_ratio"])) if np.isfinite(row["delta_ratio"]) else 0.0),
            0.0, 1.0,
        ))
        aligned = float(row["flow_sign"] * row["minute_return"] / max(sigma, config.sigma_floor))
        immediate = float(np.clip((config.response_target - aligned) / (2 * config.response_target), 0.0, 1.0))
        frame.loc[index, ["pressure", "aligned_response", "immediate_absorption"]] = [pressure, aligned, pressure * immediate]
        future_index = index + config.confirmation_minutes
        if future_index >= len(frame):
            continue
        future = frame.iloc[future_index]
        if future["bucket_start"] != row["bucket_start"] + pd.Timedelta(minutes=config.confirmation_minutes):
            continue
        if future["bucket_start"] >= cutoff or not np.isfinite(future["close"]):
            continue
        follow = float(row["flow_sign"] * np.log(float(future["close"]) / float(row["close"])) / max(sigma * np.sqrt(config.confirmation_minutes), config.sigma_floor))
        confirmed_no_progress = float(np.clip((config.response_target - follow) / (2 * config.response_target), 0.0, 1.0))
        confirmed = pressure * (0.50 * immediate + 0.50 * confirmed_no_progress)
        frame.loc[index, "confirmed_absorption"] = confirmed

    primary = frame.merge(recent_60[["bucket_start"]], on="bucket_start", how="inner")
    short = frame.merge(recent_15[["bucket_start"]], on="bucket_start", how="inner")
    buy = _weighted_mean(primary.loc[primary["delta_notional"] > 0], "confirmed_absorption", "total_notional")
    sell = _weighted_mean(primary.loc[primary["delta_notional"] < 0], "confirmed_absorption", "total_notional")
    buy_persist = _persistence(primary, 1, config)
    sell_persist = _persistence(primary, -1, config)
    buy_control = _control(short, 1)
    sell_control = _control(short, -1)
    return {
        "buy_absorption_60m": buy,
        "sell_absorption_60m": sell,
        "absorption_balance_60m": None if buy is None or sell is None else buy - sell,
        "buy_absorption_persistence_60m": buy_persist,
        "sell_absorption_persistence_60m": sell_persist,
        "buy_control_15m": buy_control,
        "sell_control_15m": sell_control,
        "sell_minus_buy_control_15m": None if buy_control is None or sell_control is None else sell_control - buy_control,
        "confirmed_absorption_bucket_count_60m": int(primary["confirmed_absorption"].notna().sum()),
        "provisional_absorption_bucket_count_60m": int((primary["immediate_absorption"].notna() & primary["confirmed_absorption"].isna()).sum()),
    }


def _window(frame: pd.DataFrame, end: pd.Timestamp, minutes: int) -> pd.DataFrame:
    start = end - pd.Timedelta(minutes=minutes)
    return frame.loc[(frame["bucket_start"] >= start) & (frame["bucket_start"] < end)].copy()


def _bounce_window(frame: pd.DataFrame, bounce_start_at: datetime | pd.Timestamp | None, end: pd.Timestamp) -> pd.DataFrame:
    if bounce_start_at is None:
        return frame.iloc[0:0].copy()
    start = _utc_timestamp(bounce_start_at)
    return frame.loc[(frame["bucket_start"] >= start) & (frame["bucket_start"] < end)].copy()


def _delta_share(frame: pd.DataFrame) -> float | None:
    if frame.empty:
        return None
    directional = _finite_sum(frame["directional_notional"])
    return float(_finite_sum(frame["delta_notional"]) / directional) if directional > 0 else None


def _cvd_trend(frame: pd.DataFrame) -> float | None:
    valid = frame.dropna(subset=["delta_notional", "directional_notional"])
    if len(valid) < 2:
        return None
    total = _finite_sum(valid["directional_notional"])
    if total <= 0:
        return None
    cumulative = valid["delta_notional"].astype(float).cumsum().to_numpy()
    slope = float(np.polyfit(np.arange(len(cumulative), dtype=float), cumulative, 1)[0])
    return slope * len(cumulative) / total


def _flow_price_gap(frame: pd.DataFrame) -> float | None:
    share = _delta_share(frame)
    if share is None:
        return None
    prices = frame["close"].dropna()
    if len(prices) < 2 or prices.iloc[0] <= 0 or prices.iloc[-1] <= 0:
        return None
    price_return = float(np.log(float(prices.iloc[-1]) / float(prices.iloc[0])))
    return float(np.clip(share / 0.20, -3.0, 3.0) - np.clip(price_return / 0.02, -3.0, 3.0))


def _robust_z(value: float, history: pd.Series) -> float | None:
    values = pd.to_numeric(history, errors="coerce").dropna().to_numpy(dtype=float)
    if len(values) == 0:
        return None
    median = float(np.median(values))
    scale = 1.4826 * float(np.median(np.abs(values - median)))
    if not np.isfinite(scale) or scale <= 1e-12:
        return 0.0 if abs(value - median) <= 1e-12 else float(np.sign(value - median) * 3.0)
    return float(np.clip((value - median) / scale, -3.0, 3.0))


def _robust_scale(history: pd.Series) -> float | None:
    values = pd.to_numeric(history, errors="coerce").dropna().to_numpy(dtype=float)
    if len(values) == 0:
        return None
    median = float(np.median(values))
    return max(1.4826 * float(np.median(np.abs(values - median))), 0.0)


def _weighted_mean(frame: pd.DataFrame, value: str, weight: str) -> float | None:
    valid = frame.dropna(subset=[value, weight])
    valid = valid.loc[pd.to_numeric(valid[weight], errors="coerce") > 0]
    if valid.empty:
        return None
    weights = valid[weight].to_numpy(dtype=float)
    return float(np.average(valid[value].to_numpy(dtype=float), weights=weights))


def _persistence(frame: pd.DataFrame, sign: int, config: TradeFlowConfig) -> float | None:
    direction = frame.loc[np.sign(frame["delta_notional"]) == sign]
    eligible = direction.loc[direction["pressure"] >= config.pressure_floor]
    if eligible.empty:
        return None
    return float((eligible["confirmed_absorption"] >= config.absorption_threshold).sum() / len(eligible))


def _control(frame: pd.DataFrame, sign: int) -> float | None:
    direction = frame.loc[np.sign(frame["delta_notional"]) == sign].copy()
    if direction.empty:
        return None
    direction["control"] = direction["aligned_response"].clip(lower=0.0)
    return _weighted_mean(direction, "control", "pressure")


def _coverage_mean(frame: pd.DataFrame, name: str, weight: str | None) -> float | None:
    if frame.empty or name not in frame:
        return None
    values = pd.to_numeric(frame[name], errors="coerce")
    if weight is None:
        valid = values.dropna()
        return float(valid.mean()) if not valid.empty else None
    weights = pd.to_numeric(frame[weight], errors="coerce")
    valid = values.notna() & weights.notna() & (weights > 0)
    return float(np.average(values[valid], weights=weights[valid])) if valid.any() else None


def _finite_sum(values: pd.Series) -> float:
    numeric = pd.to_numeric(values, errors="coerce")
    return float(numeric[np.isfinite(numeric)].sum())


def _has_aggregate_columns(frame: pd.DataFrame) -> bool:
    return any(name in frame.columns for name in ("buy_notional", "sell_notional", "delta_notional", "bucket_start"))


def _side_sign(value: Any) -> int:
    normalized = str(value).strip().lower()
    if normalized in {"b", "buy", "buyer", "bid", "1", "+1"}:
        return 1
    if normalized in {"a", "ask", "sell", "seller", "-1"}:
        return -1
    return 0


def _first_column(frame: pd.DataFrame, *names: str) -> str | None:
    return next((name for name in names if name in frame.columns), None)


def _as_frame(value: Any) -> pd.DataFrame:
    if isinstance(value, pd.DataFrame):
        return value.copy(deep=True)
    if isinstance(value, Mapping):
        return pd.DataFrame([dict(value)])
    if isinstance(value, (list, tuple)):
        return pd.DataFrame(list(value))
    rows = getattr(value, "rows", None)
    return pd.DataFrame(list(rows)) if isinstance(rows, (list, tuple)) else pd.DataFrame()


def _utc_timestamp(value: datetime | pd.Timestamp) -> pd.Timestamp:
    timestamp = pd.Timestamp(value)
    return timestamp.tz_localize("UTC") if timestamp.tzinfo is None else timestamp.tz_convert("UTC")


def _number(value: Any) -> float | None:
    if value is None:
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if np.isfinite(result) else None


compute_trade_flow = compute_trade_flow_features

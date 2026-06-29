from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from math import exp, sqrt, tanh
from typing import Mapping

import numpy as np
import pandas as pd

from .relative_strength import normalize_candle_frame


@dataclass(frozen=True)
class AnchoredVWAPResult:
    avwap: float
    weighted_sigma: float
    base_volume: float
    quote_notional_proxy: float
    observation_count: int
    anchor_at: pd.Timestamp
    effective_anchor_at: pd.Timestamp
    anchor_alignment_delay_seconds: float
    first_close_time: pd.Timestamp
    last_close_time: pd.Timestamp
    coverage: float
    series: pd.DataFrame


@dataclass(frozen=True)
class AnchoredVWAPFeatures:
    metrics: Mapping[str, float | int | str | None]
    anchors: tuple[Mapping[str, float | int | str | None], ...]
    missing: tuple[str, ...]
    feature_mask: str
    feature_coverage: float
    failure_score: float


def typical_price(
    high: float | pd.Series | np.ndarray,
    low: float | pd.Series | np.ndarray,
    close: float | pd.Series | np.ndarray,
) -> float | pd.Series | np.ndarray:
    return (high + low + close) / 3.0


def candle_anchored_vwap(
    high: pd.Series | np.ndarray,
    low: pd.Series | np.ndarray,
    close: pd.Series | np.ndarray,
    base_volume: pd.Series | np.ndarray,
) -> float:
    prices = np.asarray(typical_price(high, low, close), dtype=float)
    weights = np.asarray(base_volume, dtype=float)
    valid = np.isfinite(prices) & np.isfinite(weights) & (prices > 0) & (weights > 0)
    denominator = float(weights[valid].sum())
    if denominator <= 0:
        raise ValueError("profile_denominator_zero")
    return float(np.dot(prices[valid], weights[valid]) / denominator)


def anchored_vwap_series(candles: pd.DataFrame) -> pd.DataFrame:
    frame = candles.copy(deep=True)
    prices = typical_price(frame["high"], frame["low"], frame["close"]).astype(float)
    weights = pd.to_numeric(frame["base_volume"], errors="coerce").astype(float)
    valid = np.isfinite(prices) & np.isfinite(weights) & (prices > 0) & (weights > 0)
    weighted = (prices.where(valid, 0.0) * weights.where(valid, 0.0)).cumsum()
    cumulative_volume = weights.where(valid, 0.0).cumsum()
    avwap = weighted / cumulative_volume.replace(0.0, np.nan)
    weighted_second = (
        np.square(prices).where(valid, 0.0) * weights.where(valid, 0.0)
    ).cumsum()
    variance = weighted_second / cumulative_volume.replace(0.0, np.nan) - np.square(avwap)
    frame["typical_price"] = prices
    frame["cumulative_base_volume"] = cumulative_volume
    frame["cumulative_quote_notional_proxy"] = weighted
    frame["avwap"] = avwap
    frame["avwap_sigma"] = np.sqrt(variance.clip(lower=0.0))
    return frame


def compute_candle_avwap(
    candles: pd.DataFrame,
    *,
    anchor_at: datetime | pd.Timestamp,
    evaluation_at: datetime | pd.Timestamp,
    feature_freeze_at: datetime | pd.Timestamp | None = None,
    interval: str | None = None,
) -> AnchoredVWAPResult:
    frame = normalize_candle_frame(
        candles,
        evaluation_at=evaluation_at,
        feature_freeze_at=feature_freeze_at,
    )
    if "base_volume" not in frame.columns:
        raise ValueError("candle_volume_missing")
    anchor = _utc_timestamp(anchor_at)
    eligible = frame.loc[frame["open_time"] >= anchor].copy()
    # When the anchor falls inside a candle, the partial source bucket is
    # excluded rather than prorated.
    partial = frame.loc[(frame["open_time"] < anchor) & (frame["close_time"] > anchor)]
    if not partial.empty:
        partial_close = pd.Timestamp(partial.iloc[-1]["close_time"])
        eligible = eligible.loc[eligible["open_time"] >= partial_close]
    eligible["base_volume"] = pd.to_numeric(eligible["base_volume"], errors="coerce")
    eligible = eligible.loc[
        np.isfinite(eligible["base_volume"]) & (eligible["base_volume"] > 0)
    ]
    if eligible.empty:
        raise ValueError("anchor_source_history_missing")
    series = anchored_vwap_series(eligible.reset_index(drop=True))
    final = series.iloc[-1]
    expected = len(series)
    if interval:
        seconds = _interval_seconds(interval)
        expected = max(
            1,
            int(
                (
                    pd.Timestamp(series["close_time"].iloc[-1])
                    - pd.Timestamp(series["open_time"].iloc[0])
                ).total_seconds()
                // seconds
            )
            + 1,
        )
    observed = len(series)
    return AnchoredVWAPResult(
        avwap=float(final["avwap"]),
        weighted_sigma=float(final["avwap_sigma"]),
        base_volume=float(final["cumulative_base_volume"]),
        quote_notional_proxy=float(final["cumulative_quote_notional_proxy"]),
        observation_count=observed,
        anchor_at=anchor,
        effective_anchor_at=pd.Timestamp(series["open_time"].iloc[0]),
        anchor_alignment_delay_seconds=float(
            (pd.Timestamp(series["open_time"].iloc[0]) - anchor).total_seconds()
        ),
        first_close_time=pd.Timestamp(series["close_time"].iloc[0]),
        last_close_time=pd.Timestamp(series["close_time"].iloc[-1]),
        coverage=float(np.clip(observed / expected, 0.0, 1.0)),
        series=series,
    )


def compute_avwap_distance_features(
    result: AnchoredVWAPResult,
    *,
    reference_price: float,
    atr: float | None = None,
) -> dict[str, float | None]:
    if reference_price <= 0 or not np.isfinite(reference_price):
        raise ValueError("reference_price_missing")
    distance = (reference_price - result.avwap) / result.avwap
    distance_atr = None
    overhead_distance_atr = None
    if atr is not None and np.isfinite(atr) and atr > 0:
        distance_atr = (reference_price - result.avwap) / atr
        overhead_distance_atr = max(result.avwap - reference_price, 0.0) / atr
    return {
        "avwap": result.avwap,
        "avwap_sigma": result.weighted_sigma,
        "distance_fraction": float(distance),
        "distance_atr": None if distance_atr is None else float(distance_atr),
        "overhead_distance_atr": None
        if overhead_distance_atr is None
        else float(overhead_distance_atr),
    }


def classify_avwap_interaction(
    avwap_series_frame: pd.DataFrame,
    *,
    atr: float,
    test_buffer_atr: float = 0.05,
    acceptance_buffer_atr: float = 0.05,
    acceptance_closes: int = 2,
    failed_reclaim_window_bars: int = 4,
) -> str:
    """Replay a conservative line-zone interaction from completed candles."""
    if avwap_series_frame.empty or atr <= 0 or not np.isfinite(atr):
        return "untested_below"
    frame = avwap_series_frame.reset_index(drop=True)
    tested = False
    rejected = False
    reclaim_index: int | None = None
    consecutive_above = 0
    accepted = False
    for index, row in frame.iterrows():
        line = float(row["avwap"])
        test_buffer = test_buffer_atr * atr
        acceptance_buffer = acceptance_buffer_atr * atr
        if float(row["high"]) >= line - test_buffer:
            tested = True
        if float(row["close"]) > line + acceptance_buffer:
            consecutive_above += 1
            reclaim_index = index if reclaim_index is None else reclaim_index
            if consecutive_above >= acceptance_closes:
                accepted = True
        else:
            if (
                reclaim_index is not None
                and index - reclaim_index <= failed_reclaim_window_bars
                and float(row["close"]) < line - test_buffer
            ):
                return "failed_reclaim"
            consecutive_above = 0
            if tested and float(row["close"]) < line - test_buffer:
                rejected = True
    final = frame.iloc[-1]
    final_line = float(final["avwap"])
    if accepted and float(final["close"]) > final_line:
        return "accepted_above"
    if reclaim_index is not None and float(final["close"]) > final_line:
        return "reclaimed" if consecutive_above >= acceptance_closes else "reclaim_pending"
    if rejected:
        return "rejected"
    if tested:
        return "testing_from_below"
    if float(final["close"]) < final_line:
        return "approaching_below"
    return "invalidated"


def compute_overhead_avwap_features(
    candles: pd.DataFrame,
    *,
    evaluation_at: datetime | pd.Timestamp,
    anchors: Mapping[str, datetime | pd.Timestamp],
    feature_freeze_at: datetime | pd.Timestamp | None = None,
    interval: str | None = None,
) -> AnchoredVWAPFeatures:
    frame = normalize_candle_frame(
        candles,
        evaluation_at=evaluation_at,
        feature_freeze_at=feature_freeze_at,
    )
    if frame.empty:
        return AnchoredVWAPFeatures(
            metrics={},
            anchors=(),
            missing=("target_history_missing",),
            feature_mask="insufficient-history",
            feature_coverage=0.0,
            failure_score=0.0,
        )
    reference = float(frame["close"].iloc[-1])
    atr = _robust_atr(frame)
    anchor_rows: list[Mapping[str, float | int | str | None]] = []
    missing: list[str] = []
    directional_components: list[float] = []
    for role, anchor_at in anchors.items():
        try:
            result = compute_candle_avwap(
                frame,
                anchor_at=anchor_at,
                evaluation_at=evaluation_at,
                feature_freeze_at=feature_freeze_at,
                interval=interval,
            )
        except ValueError as exc:
            missing.append(f"{role}:{exc}")
            continue
        distance = compute_avwap_distance_features(
            result,
            reference_price=reference,
            atr=atr,
        )
        state = classify_avwap_interaction(result.series, atr=atr) if atr else "untested_below"
        row = {
            "anchor_id": f"{role}:{result.anchor_at.isoformat()}",
            "anchor_type": role,
            "role": role,
            "anchor_at": result.anchor_at.isoformat(),
            "effective_anchor_at": result.effective_anchor_at.isoformat(),
            "anchor_alignment_delay_seconds": result.anchor_alignment_delay_seconds,
            "avwap": result.avwap,
            "avwap_sigma": result.weighted_sigma,
            "distance_fraction": distance["distance_fraction"],
            "distance_atr": distance["distance_atr"],
            "overhead_distance_atr": distance["overhead_distance_atr"],
            "state": state,
            "coverage": result.coverage,
            "observation_count": result.observation_count,
        }
        anchor_rows.append(row)
        directional_components.append(
            _anchor_failure_component(
                role=role,
                distance_atr=distance["distance_atr"],
                state=state,
            )
        )
    if not anchor_rows:
        return AnchoredVWAPFeatures(
            metrics={"reference_price": reference, "atr": atr},
            anchors=(),
            missing=tuple(missing or ["eligible_anchor_missing"]),
            feature_mask="insufficient-history",
            feature_coverage=0.0,
            failure_score=0.0,
        )
    primary = anchor_rows[0]
    failure_score = float(tanh(float(np.mean(directional_components))))
    metrics = {
        "reference_price": reference,
        "atr": atr,
        "primary_avwap": primary["avwap"],
        "primary_avwap_distance_atr": primary["distance_atr"],
        "primary_interaction_state": primary["state"],
        "anchor_count": len(anchor_rows),
    }
    coverage = float(np.mean([float(row["coverage"]) for row in anchor_rows]))
    return AnchoredVWAPFeatures(
        metrics=metrics,
        anchors=tuple(anchor_rows),
        missing=tuple(dict.fromkeys(missing)),
        feature_mask="hl-candle-proxy-v1",
        feature_coverage=coverage,
        failure_score=failure_score,
    )


def _anchor_failure_component(
    *,
    role: str,
    distance_atr: float | None,
    state: str,
) -> float:
    state_prior = {
        "failed_reclaim": 1.00,
        "rejected": 0.70,
        "approaching_below": 0.25,
        "untested_below": 0.10,
        "testing_from_below": 0.0,
        "reclaim_pending": -0.25,
        "reclaimed": -0.60,
        "accepted_above": -1.00,
        "invalidated": -0.75,
    }.get(state, 0.0)
    if distance_atr is None:
        distance_relevance = 0.5
    elif distance_atr < 0:
        distance_relevance = exp(-abs(distance_atr))
    else:
        distance_relevance = 1.0
    component = state_prior * distance_relevance
    if role == "bounce_cost_basis" and distance_atr is not None:
        # Remaining above the bounce AVWAP is holding evidence.
        component += -0.35 if distance_atr > 0 else 0.35
    return float(np.clip(component, -1.5, 1.5))


def _robust_atr(frame: pd.DataFrame, window: int = 20) -> float | None:
    previous = frame["close"].shift(1)
    true_range = pd.concat(
        [
            frame["high"] - frame["low"],
            (frame["high"] - previous).abs(),
            (frame["low"] - previous).abs(),
        ],
        axis=1,
    ).max(axis=1)
    values = true_range.dropna().tail(window)
    if values.empty:
        return None
    atr = float(values.median())
    return atr if atr > 0 and np.isfinite(atr) else None


def _utc_timestamp(value: datetime | pd.Timestamp) -> pd.Timestamp:
    timestamp = pd.Timestamp(value)
    return timestamp.tz_localize("UTC") if timestamp.tzinfo is None else timestamp.tz_convert("UTC")


def _interval_seconds(interval: str) -> int:
    unit = interval[-1]
    amount = int(interval[:-1])
    multiplier = {"m": 60, "h": 3_600, "d": 86_400}.get(unit)
    if multiplier is None:
        raise ValueError(f"Unsupported interval: {interval}")
    return amount * multiplier


compute_anchored_vwap = compute_candle_avwap

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from math import log, tanh
from typing import Mapping

import numpy as np
import pandas as pd

from .relative_strength import normalize_candle_frame


@dataclass(frozen=True)
class ParticipationIntervalProfile:
    name: str
    interval: str
    recent_bars: int
    prior_bars: int
    medium_bars: int
    baseline_bars: int
    minimum_baseline_bars: int


@dataclass(frozen=True)
class BaselinePolicy:
    quote_floor: float = 1.0
    count_floor: float = 1.0
    minimum_log_scale: float = 0.10
    minimum_log_count_scale: float = 0.10
    maximum_missing_fraction: float = 0.10


@dataclass(frozen=True)
class ActivityBaseline:
    quote_median: float
    quote_log_median: float
    quote_log_scale: float
    count_median: float | None
    count_log_median: float | None
    count_log_scale: float | None
    bucket_count: int
    coverage: float


@dataclass(frozen=True)
class VolatilityBaseline:
    atr_pct: float
    bucket_count: int


@dataclass(frozen=True)
class ParticipationWindows:
    recent: pd.DataFrame
    prior: pd.DataFrame
    medium: pd.DataFrame
    baseline: pd.DataFrame
    anchored: pd.DataFrame


@dataclass(frozen=True)
class ActivityTrendFeatures:
    values: Mapping[str, float | int | None]


@dataclass(frozen=True)
class ActivityConcentrationFeatures:
    values: Mapping[str, float | int | None]


@dataclass(frozen=True)
class ProgressAlignmentFeatures:
    values: Mapping[str, float | bool | None]


@dataclass(frozen=True)
class ParticipationStateThresholds:
    quiet_z: float = -0.75
    elevated_z: float = 0.75
    extreme_z: float = 1.50
    rising_ratio: float = 1.25
    declining_ratio: float = 0.80
    rising_scaled_slope: float = 0.20
    declining_scaled_slope: float = -0.20
    diffuse_effective_ratio: float = 0.70
    balanced_effective_ratio: float = 0.45
    diffuse_top_bucket_share: float = 0.35
    concentrated_top_bucket_share: float = 0.55
    single_burst_top_bucket_share: float = 0.70
    fresh_level_z: float = 0.75
    fresh_max_age_buckets: int = 2
    fresh_min_active_bucket_fraction: float = 0.50
    progress_confirmation_atr: float = 0.75
    low_progress_atr: float = 0.25


@dataclass(frozen=True)
class ParticipationStates:
    activity_level_state: str
    quote_trend_state: str
    count_trend_state: str | None
    combined_trend_state: str
    concentration_state: str
    participation_recency_state: str
    progress_alignment_state: str
    combined_state: str


@dataclass(frozen=True)
class ParticipationFeatures:
    metrics: Mapping[str, float | int | str | bool | None]
    states: ParticipationStates
    missing: tuple[str, ...]
    feature_mask: str
    feature_coverage: float
    failure_score: float
    windows: ParticipationWindows | None


PROFILES: Mapping[str, ParticipationIntervalProfile] = {
    "1d-v1": ParticipationIntervalProfile("1d-v1", "1d", 3, 3, 7, 60, 40),
    "4h-v1": ParticipationIntervalProfile("4h-v1", "4h", 6, 6, 18, 90, 60),
    "1h-v1": ParticipationIntervalProfile("1h-v1", "1h", 24, 24, 72, 240, 160),
}


def candle_quote_notional(
    high: float,
    low: float,
    close: float,
    base_volume: float,
) -> float:
    values = (high, low, close, base_volume)
    if not all(np.isfinite(value) for value in values):
        return float("nan")
    if high <= 0 or low <= 0 or close <= 0 or base_volume < 0:
        return float("nan")
    return float(base_volume * (high + low + close) / 3.0)


def prepare_participation_buckets(
    candles: pd.DataFrame,
    *,
    evaluation_at: datetime | pd.Timestamp,
    feature_freeze_at: datetime | pd.Timestamp | None = None,
) -> pd.DataFrame:
    frame = normalize_candle_frame(
        candles,
        evaluation_at=evaluation_at,
        feature_freeze_at=feature_freeze_at,
    )
    if "base_volume" not in frame.columns:
        raise ValueError("candle_volume_missing")
    volume = pd.to_numeric(frame["base_volume"], errors="coerce")
    if (volume.dropna() < 0).any():
        raise ValueError("negative_volume")
    frame["base_volume"] = volume
    frame["quote_notional"] = (
        frame["base_volume"] * (frame["high"] + frame["low"] + frame["close"]) / 3.0
    )
    if "trade_count" in frame.columns:
        count = pd.to_numeric(frame["trade_count"], errors="coerce")
        invalid = count.dropna()
        if (invalid < 0).any() or not np.allclose(invalid, np.round(invalid)):
            raise ValueError("invalid_trade_count")
        frame["trade_count"] = count
    return frame


def build_participation_windows(
    buckets: pd.DataFrame,
    evaluation_at: datetime | pd.Timestamp,
    profile: ParticipationIntervalProfile,
    bounce_start_at: datetime | pd.Timestamp | None,
) -> ParticipationWindows:
    cutoff = _utc_timestamp(evaluation_at)
    frame = buckets.loc[buckets["close_time"] <= cutoff].copy()
    frame = frame.sort_values("close_time", kind="mergesort").reset_index(drop=True)
    if len(frame) < profile.recent_bars + profile.prior_bars:
        raise ValueError("recent_window_insufficient")
    recent = frame.tail(profile.recent_bars).copy()
    preceding = frame.iloc[: -profile.recent_bars]
    prior = preceding.tail(profile.prior_bars).copy()
    if len(prior) < profile.prior_bars:
        raise ValueError("prior_window_insufficient")
    medium = frame.tail(profile.medium_bars).copy()
    if len(medium) < profile.medium_bars:
        raise ValueError("medium_window_insufficient")
    baseline_candidates = frame.loc[
        frame["close_time"] < pd.Timestamp(prior["open_time"].iloc[0])
    ]
    baseline = baseline_candidates.tail(profile.baseline_bars).copy()
    if len(baseline) < profile.minimum_baseline_bars:
        raise ValueError("baseline_window_insufficient")

    anchored = frame.iloc[0:0].copy()
    if bounce_start_at is not None:
        anchor = _utc_timestamp(bounce_start_at)
        partial = frame.loc[(frame["open_time"] < anchor) & (frame["close_time"] > anchor)]
        aligned = pd.Timestamp(partial.iloc[-1]["close_time"]) if not partial.empty else anchor
        anchored = frame.loc[frame["open_time"] >= aligned].copy()
    return ParticipationWindows(
        recent=recent.reset_index(drop=True),
        prior=prior.reset_index(drop=True),
        medium=medium.reset_index(drop=True),
        baseline=baseline.reset_index(drop=True),
        anchored=anchored.reset_index(drop=True),
    )


def compute_activity_baseline(
    quote_notional: pd.Series,
    trade_count: pd.Series | None,
    policy: BaselinePolicy | None = None,
) -> ActivityBaseline:
    policy = policy or BaselinePolicy()
    quote = pd.to_numeric(quote_notional, errors="coerce")
    coverage = float(quote.notna().mean()) if len(quote) else 0.0
    valid = quote.dropna()
    if valid.empty or coverage < 1.0 - policy.maximum_missing_fraction:
        raise ValueError("baseline_coverage_low")
    quote_median = float(valid.median())
    if quote_median <= 0:
        raise ValueError("baseline_quote_zero")
    logged = np.log(np.maximum(valid.to_numpy(dtype=float), policy.quote_floor))
    log_median = float(np.median(logged))
    log_scale = max(
        1.4826 * float(np.median(np.abs(logged - log_median))),
        policy.minimum_log_scale,
    )

    count_median = count_log_median = count_log_scale = None
    if trade_count is not None:
        count = pd.to_numeric(trade_count, errors="coerce")
        count_valid = count.dropna()
        if len(count_valid) == len(valid) and not count_valid.empty:
            count_median = float(count_valid.median())
            logged_count = np.log1p(count_valid.to_numpy(dtype=float))
            count_log_median = float(np.median(logged_count))
            count_log_scale = max(
                1.4826
                * float(np.median(np.abs(logged_count - count_log_median))),
                policy.minimum_log_count_scale,
            )
    return ActivityBaseline(
        quote_median=quote_median,
        quote_log_median=log_median,
        quote_log_scale=float(log_scale),
        count_median=count_median,
        count_log_median=count_log_median,
        count_log_scale=count_log_scale,
        bucket_count=len(valid),
        coverage=coverage,
    )


def compute_volatility_baseline(baseline: pd.DataFrame) -> VolatilityBaseline:
    previous = baseline["close"].shift(1)
    true_range = pd.concat(
        [
            baseline["high"] - baseline["low"],
            (baseline["high"] - previous).abs(),
            (baseline["low"] - previous).abs(),
        ],
        axis=1,
    ).max(axis=1)
    tr_pct = (true_range / previous).replace([np.inf, -np.inf], np.nan).dropna()
    if tr_pct.empty:
        raise ValueError("volatility_baseline_missing")
    atr = float(tr_pct.median())
    if atr <= 0 or not np.isfinite(atr):
        raise ValueError("volatility_baseline_missing")
    return VolatilityBaseline(atr_pct=atr, bucket_count=len(tr_pct))


def quote_activity_z(
    quote_notional: pd.Series,
    baseline: ActivityBaseline,
    *,
    quote_floor: float = 1.0,
) -> pd.Series:
    quote = pd.to_numeric(quote_notional, errors="coerce")
    logged = np.log(np.maximum(quote, quote_floor))
    return (logged - baseline.quote_log_median) / baseline.quote_log_scale


def trade_count_z(
    trade_count: pd.Series,
    baseline: ActivityBaseline,
) -> pd.Series:
    if baseline.count_log_median is None or baseline.count_log_scale is None:
        return pd.Series(np.nan, index=trade_count.index, dtype=float)
    count = pd.to_numeric(trade_count, errors="coerce")
    return (np.log1p(count) - baseline.count_log_median) / baseline.count_log_scale


def compute_activity_trends(
    recent: pd.DataFrame,
    prior: pd.DataFrame,
    medium: pd.DataFrame,
    baseline: ActivityBaseline,
) -> ActivityTrendFeatures:
    quote_recent = float(recent["quote_notional"].sum())
    quote_prior = float(prior["quote_notional"].sum())
    quote_ratio = _safe_ratio(quote_recent, quote_prior)
    quote_slope = theil_sen_slope(
        np.log(np.maximum(medium["quote_notional"].to_numpy(dtype=float), 1.0))
    )
    midpoint = len(medium) // 2
    prior_slope = theil_sen_slope(
        np.log(np.maximum(medium["quote_notional"].iloc[:midpoint].to_numpy(dtype=float), 1.0))
    )
    latest_slope = theil_sen_slope(
        np.log(np.maximum(medium["quote_notional"].iloc[midpoint:].to_numpy(dtype=float), 1.0))
    )
    values: dict[str, float | int | None] = {
        "quote_notional_recent": quote_recent,
        "quote_notional_prior": quote_prior,
        "relative_quote_activity_recent": quote_recent
        / max(len(recent) * baseline.quote_median, 1.0),
        "quote_recent_prior_ratio": quote_ratio,
        "quote_recent_prior_log_change": None
        if quote_ratio is None
        else log(max(quote_ratio, 1e-12)),
        "quote_slope": quote_slope,
        "quote_slope_scaled": quote_slope / baseline.quote_log_scale,
        "quote_acceleration": latest_slope - prior_slope,
        "recent_quote_activity_z": float(
            quote_activity_z(recent["quote_notional"], baseline).median()
        ),
    }
    if (
        "trade_count" in recent.columns
        and baseline.count_median is not None
        and baseline.count_log_scale is not None
    ):
        recent_count = float(recent["trade_count"].sum())
        prior_count = float(prior["trade_count"].sum())
        count_ratio = _safe_ratio(recent_count, prior_count)
        count_slope = theil_sen_slope(np.log1p(medium["trade_count"].to_numpy(dtype=float)))
        values.update(
            {
                "trade_count_recent": recent_count,
                "trade_count_prior": prior_count,
                "relative_trade_count_recent": recent_count
                / max(len(recent) * float(baseline.count_median), 1.0),
                "count_recent_prior_ratio": count_ratio,
                "count_recent_prior_log_change": None
                if count_ratio is None
                else log(max(count_ratio, 1e-12)),
                "count_slope": count_slope,
                "count_slope_scaled": count_slope / baseline.count_log_scale,
                "average_trade_notional_recent": _safe_ratio(
                    quote_recent, recent_count
                ),
            }
        )
    else:
        values.update(
            {
                "trade_count_recent": None,
                "trade_count_prior": None,
                "relative_trade_count_recent": None,
                "count_recent_prior_ratio": None,
                "count_recent_prior_log_change": None,
                "count_slope": None,
                "count_slope_scaled": None,
                "average_trade_notional_recent": None,
            }
        )
    return ActivityTrendFeatures(values=values)


def compute_activity_concentration(
    quote_notional: pd.Series,
    trade_count: pd.Series | None,
) -> ActivityConcentrationFeatures:
    quote = pd.to_numeric(quote_notional, errors="coerce").dropna()
    values: dict[str, float | int | None] = _concentration_values(quote, "quote")
    if trade_count is not None:
        count = pd.to_numeric(trade_count, errors="coerce").dropna()
        values.update(_concentration_values(count, "count"))
    else:
        values.update(
            {
                "top_bucket_count_share": None,
                "top_two_count_share": None,
                "count_hhi": None,
                "count_hhi_normalized": None,
                "effective_count_bucket_ratio": None,
            }
        )
    return ActivityConcentrationFeatures(values=values)


def compute_progress_alignment(
    buckets: pd.DataFrame,
    baseline: ActivityBaseline,
    volatility: VolatilityBaseline,
    strategy_direction: str = "up",
    *,
    progress_floor_atr: float = 0.25,
    active_quote_z_threshold: float = 0.0,
) -> ProgressAlignmentFeatures:
    if buckets.empty:
        raise ValueError("price_history_missing")
    previous_close = (
        float(buckets["previous_close"].iloc[0])
        if "previous_close" in buckets.columns
        and pd.notna(buckets["previous_close"].iloc[0])
        else float(buckets["open"].iloc[0])
    )
    endpoint_return = log(float(buckets["close"].iloc[-1]) / previous_close)
    direction = 1.0 if strategy_direction in {"up", "long", "bounce"} else -1.0
    directional_return = direction * endpoint_return
    positive_progress = max(directional_return, 0.0)
    progress_atr = positive_progress / max(volatility.atr_pct, 1e-8)
    relative_quote_sum = float(
        (buckets["quote_notional"] / baseline.quote_median).sum()
    )
    effort = relative_quote_sum / max(progress_atr, progress_floor_atr)
    activity_z = quote_activity_z(buckets["quote_notional"], baseline)
    returns = np.log(buckets["close"]).diff()
    returns.iloc[0] = log(float(buckets["close"].iloc[0]) / previous_close)
    directional = direction * returns
    positive = directional.clip(lower=0.0)
    total_positive = float(positive.sum())
    active_positive = float(positive.loc[activity_z >= active_quote_z_threshold].sum())
    progress_on_active = (
        active_positive / total_positive if total_positive > 1e-12 else None
    )
    correlation = None
    valid = pd.concat(
        [activity_z.rename("activity"), directional.rename("return")], axis=1
    ).dropna()
    if len(valid) >= 3 and valid["activity"].nunique() > 1 and valid["return"].nunique() > 1:
        # Spearman is Pearson correlation over ranks. Ranking explicitly keeps
        # this feature deterministic without pandas' optional SciPy dependency.
        correlation = float(
            valid["activity"].rank(method="average").corr(
                valid["return"].rank(method="average")
            )
        )
    return ProgressAlignmentFeatures(
        values={
            "window_log_return": endpoint_return,
            "positive_progress_atr": progress_atr,
            "relative_quote_sum": relative_quote_sum,
            "quote_effort_per_progress": effort,
            "progress_censored": progress_atr <= progress_floor_atr,
            "positive_progress_on_active_quote_buckets": progress_on_active,
            "activity_return_rank_correlation": correlation,
            "active_quote_bucket_fraction": float(
                (activity_z >= active_quote_z_threshold).mean()
            ),
        }
    )


def classify_participation_states(
    features: Mapping[str, float | int | str | bool | None] | ParticipationFeatures,
    thresholds: ParticipationStateThresholds | None = None,
) -> ParticipationStates:
    thresholds = thresholds or ParticipationStateThresholds()
    values = features.metrics if isinstance(features, ParticipationFeatures) else features
    activity_z = float(values.get("recent_quote_activity_z") or 0.0)
    if activity_z <= thresholds.quiet_z:
        activity = "quiet"
    elif activity_z < thresholds.elevated_z:
        activity = "normal"
    elif activity_z < thresholds.extreme_z:
        activity = "elevated"
    else:
        activity = "extreme"

    quote_trend = _trend_state(
        values.get("quote_recent_prior_ratio"),
        values.get("quote_slope_scaled"),
        thresholds,
    )
    count_trend = None
    if values.get("count_recent_prior_ratio") is not None:
        count_trend = _trend_state(
            values.get("count_recent_prior_ratio"),
            values.get("count_slope_scaled"),
            thresholds,
        )
    if count_trend is None:
        combined_trend = quote_trend
    elif quote_trend == count_trend == "rising":
        combined_trend = "confirmed_rising"
    elif quote_trend == count_trend == "declining":
        combined_trend = "confirmed_declining"
    elif quote_trend == "rising":
        combined_trend = "notional_led_rising"
    elif count_trend == "rising":
        combined_trend = "count_led_rising"
    else:
        combined_trend = "mixed"

    effective = float(values.get("effective_quote_bucket_ratio") or 0.0)
    top_share = float(values.get("top_bucket_quote_share") or 0.0)
    if top_share > thresholds.single_burst_top_bucket_share:
        concentration = "single_burst"
    elif (
        effective >= thresholds.diffuse_effective_ratio
        and top_share <= thresholds.diffuse_top_bucket_share
    ):
        concentration = "diffuse"
    elif (
        effective >= thresholds.balanced_effective_ratio
        and top_share <= thresholds.concentrated_top_bucket_share
    ):
        concentration = "balanced"
    else:
        concentration = "concentrated"

    active_fraction = float(values.get("active_quote_bucket_fraction") or 0.0)
    if (
        activity in {"elevated", "extreme"}
        and quote_trend == "rising"
        and concentration != "single_burst"
        and active_fraction >= thresholds.fresh_min_active_bucket_fraction
    ):
        recency = "fresh_participation"
    elif (
        activity in {"elevated", "extreme"}
        and quote_trend in {"stable", "rising"}
        and effective >= thresholds.balanced_effective_ratio
    ):
        recency = "sustained_participation"
    elif quote_trend == "declining":
        recency = "declining_participation"
    elif activity == "quiet" and quote_trend in {"stable", "declining"}:
        recency = "dormant_participation"
    else:
        recency = "mixed_participation"

    progress = float(values.get("positive_progress_atr") or 0.0)
    if (
        progress >= thresholds.progress_confirmation_atr
        and quote_trend in {"rising", "stable"}
        and concentration not in {"concentrated", "single_burst"}
    ):
        progress_state = "confirmed_progress"
    elif progress >= thresholds.progress_confirmation_atr and quote_trend == "declining":
        progress_state = "price_without_participation"
    elif activity in {"elevated", "extreme"} and progress <= thresholds.low_progress_atr:
        progress_state = "activity_without_progress"
    elif activity == "quiet" and progress <= thresholds.low_progress_atr:
        progress_state = "quiet_no_progress"
    else:
        progress_state = "mixed_alignment"

    if progress_state == "activity_without_progress":
        combined = "high_activity_low_progress"
    elif progress_state == "price_without_participation":
        combined = "price_progress_without_participation"
    elif concentration == "single_burst" and activity in {"elevated", "extreme"}:
        combined = "fresh_concentrated_spike"
    elif recency == "fresh_participation" and progress_state == "confirmed_progress":
        combined = "fresh_broad_confirmation"
    elif recency == "sustained_participation" and progress_state == "confirmed_progress":
        combined = "healthy_sustained_participation"
    elif recency == "declining_participation":
        combined = "declining_participation"
    elif recency == "dormant_participation":
        combined = "dormant_participation"
    else:
        combined = "mixed_participation"
    return ParticipationStates(
        activity_level_state=activity,
        quote_trend_state=quote_trend,
        count_trend_state=count_trend,
        combined_trend_state=combined_trend,
        concentration_state=concentration,
        participation_recency_state=recency,
        progress_alignment_state=progress_state,
        combined_state=combined,
    )


def compute_participation_features(
    candles: pd.DataFrame,
    *,
    evaluation_at: datetime | pd.Timestamp,
    feature_freeze_at: datetime | pd.Timestamp | None = None,
    bounce_start_at: datetime | pd.Timestamp | None = None,
    profile: ParticipationIntervalProfile | str = "4h-v1",
    baseline_policy: BaselinePolicy | None = None,
    state_thresholds: ParticipationStateThresholds | None = None,
) -> ParticipationFeatures:
    selected = PROFILES[profile] if isinstance(profile, str) else profile
    missing: list[str] = []
    try:
        buckets = prepare_participation_buckets(
            candles,
            evaluation_at=evaluation_at,
            feature_freeze_at=feature_freeze_at,
        )
        windows = build_participation_windows(
            buckets,
            evaluation_at,
            selected,
            bounce_start_at,
        )
        count_series = (
            windows.baseline["trade_count"]
            if "trade_count" in windows.baseline.columns
            and windows.baseline["trade_count"].notna().all()
            else None
        )
        baseline = compute_activity_baseline(
            windows.baseline["quote_notional"],
            count_series,
            baseline_policy,
        )
        volatility = compute_volatility_baseline(windows.baseline)
    except (ValueError, KeyError) as exc:
        empty_states = classify_participation_states({})
        return ParticipationFeatures(
            metrics={},
            states=empty_states,
            missing=(str(exc),),
            feature_mask="insufficient-v1",
            feature_coverage=0.0,
            failure_score=0.0,
            windows=None,
        )

    trends = compute_activity_trends(
        windows.recent,
        windows.prior,
        windows.medium,
        baseline,
    ).values
    count_recent = (
        windows.recent["trade_count"]
        if "trade_count" in windows.recent.columns
        and windows.recent["trade_count"].notna().all()
        else None
    )
    if count_recent is None:
        missing.append("candle_trade_count_missing")
    concentration = compute_activity_concentration(
        windows.recent["quote_notional"],
        count_recent,
    ).values
    prior_close = buckets.loc[
        buckets["close_time"] < windows.recent["open_time"].iloc[0], "close"
    ]
    progress_frame = windows.recent.copy()
    if not prior_close.empty:
        progress_frame["previous_close"] = np.nan
        progress_frame.loc[progress_frame.index[0], "previous_close"] = float(
            prior_close.iloc[-1]
        )
    progress = compute_progress_alignment(
        progress_frame,
        baseline,
        volatility,
        "up",
    ).values
    metrics: dict[str, float | int | str | bool | None] = {
        "source_mode": (
            "hl_candle_volume_count_v1"
            if count_recent is not None
            else "hl_candle_volume_only_v1"
        ),
        "interval_profile": selected.name,
        "baseline_quote_median": baseline.quote_median,
        "baseline_log_quote_scale": baseline.quote_log_scale,
        "baseline_bucket_count": baseline.bucket_count,
        "baseline_atr_pct": volatility.atr_pct,
        **trends,
        **concentration,
        **progress,
    }
    activity_z_values = quote_activity_z(windows.recent["quote_notional"], baseline)
    metrics["active_quote_bucket_fraction"] = float((activity_z_values >= 0).mean())
    states = classify_participation_states(metrics, state_thresholds)
    metrics.update(
        {
            "activity_level_state": states.activity_level_state,
            "quote_trend_state": states.quote_trend_state,
            "count_trend_state": states.count_trend_state,
            "combined_trend_state": states.combined_trend_state,
            "concentration_state": states.concentration_state,
            "participation_recency_state": states.participation_recency_state,
            "progress_alignment_state": states.progress_alignment_state,
            "combined_state": states.combined_state,
        }
    )
    failure_score, feature_coverage = _build_participation_score(
        metrics,
        include_count=count_recent is not None,
    )
    mask = (
        "candle-volume-count-v1"
        if count_recent is not None
        else "candle-volume-core-v1"
    )
    return ParticipationFeatures(
        metrics=metrics,
        states=states,
        missing=tuple(dict.fromkeys(missing)),
        feature_mask=mask,
        feature_coverage=feature_coverage,
        failure_score=failure_score,
        windows=windows,
    )


def theil_sen_slope(values: np.ndarray | pd.Series) -> float:
    array = np.asarray(values, dtype=float)
    slopes: list[float] = []
    for left in range(len(array) - 1):
        if not np.isfinite(array[left]):
            continue
        for right in range(left + 1, len(array)):
            if np.isfinite(array[right]):
                slopes.append((array[right] - array[left]) / (right - left))
    return float(np.median(slopes)) if slopes else 0.0


def _build_participation_score(
    metrics: Mapping[str, float | int | str | bool | None],
    *,
    include_count: bool,
) -> tuple[float, float]:
    quote_change = _finite(metrics.get("quote_recent_prior_log_change"))
    quote_slope = _finite(metrics.get("quote_slope_scaled"))
    count_change = _finite(metrics.get("count_recent_prior_log_change"))
    persistence = _finite(metrics.get("effective_quote_bucket_ratio"))
    concentration = _finite(metrics.get("quote_hhi_normalized"))
    active = _finite(metrics.get("active_quote_bucket_fraction"))
    effort = _finite(metrics.get("quote_effort_per_progress"))
    progress_on_active = _finite(
        metrics.get("positive_progress_on_active_quote_buckets")
    )
    correlation = _finite(metrics.get("activity_return_rank_correlation"))
    progress_health_values = [
        None if progress_on_active is None else (progress_on_active - 0.5) / 0.25,
        correlation,
        None if effort is None else -(np.log1p(effort) - np.log(5.0)) / 1.0,
    ]
    progress_health = _mean_finite(progress_health_values)
    freshness_health = _mean_finite(
        [
            _finite(metrics.get("quote_acceleration")),
            None if active is None else (active - 0.5) / 0.25,
            None if concentration is None else (0.35 - concentration) / 0.25,
        ]
    )
    components: dict[str, tuple[float | None, float]]
    if include_count:
        components = {
            "quote_trend": (None if quote_change is None else quote_change / 0.40, 0.20),
            "quote_slope": (quote_slope, 0.15),
            "count_trend": (None if count_change is None else count_change / 0.40, 0.15),
            "persistence": (
                None if persistence is None else (persistence - 0.55) / 0.20,
                0.15,
            ),
            "concentration": (
                None if concentration is None else (0.35 - concentration) / 0.25,
                0.10,
            ),
            "progress": (progress_health, 0.15),
            "freshness": (freshness_health, 0.10),
        }
    else:
        components = {
            "quote_trend": (None if quote_change is None else quote_change / 0.40, 0.27),
            "quote_slope": (quote_slope, 0.18),
            "persistence": (
                None if persistence is None else (persistence - 0.55) / 0.20,
                0.18,
            ),
            "concentration": (
                None if concentration is None else (0.35 - concentration) / 0.25,
                0.12,
            ),
            "progress": (progress_health, 0.15),
            "freshness": (freshness_health, 0.10),
        }
    total_weight = sum(weight for _, weight in components.values())
    available = {
        name: (float(np.clip(value, -3.0, 3.0)), weight)
        for name, (value, weight) in components.items()
        if value is not None and np.isfinite(value)
    }
    covered = sum(weight for _, weight in available.values())
    coverage = covered / total_weight if total_weight else 0.0
    if coverage < 0.70:
        return 0.0, float(coverage)
    health = sum(value * weight for value, weight in available.values()) / covered
    return float(np.clip(-tanh(health / 2.0), -1.0, 1.0)), float(coverage)


def _concentration_values(series: pd.Series, prefix: str) -> dict[str, float | None]:
    total = float(series.sum())
    count = len(series)
    if total <= 0 or count == 0:
        return {
            f"top_bucket_{prefix}_share": None,
            f"top_two_{prefix}_share": None,
            f"{prefix}_hhi": None,
            f"{prefix}_hhi_normalized": None,
            f"effective_{prefix}_bucket_ratio": None,
        }
    shares = np.sort(series.to_numpy(dtype=float) / total)[::-1]
    hhi = float(np.square(shares).sum())
    normalized = 0.0 if count == 1 else (hhi - 1.0 / count) / (1.0 - 1.0 / count)
    return {
        f"top_bucket_{prefix}_share": float(shares[0]),
        f"top_two_{prefix}_share": float(shares[:2].sum()),
        f"{prefix}_hhi": hhi,
        f"{prefix}_hhi_normalized": float(np.clip(normalized, 0.0, 1.0)),
        f"effective_{prefix}_bucket_ratio": float((1.0 / hhi) / count),
    }


def _trend_state(
    ratio: object,
    slope: object,
    thresholds: ParticipationStateThresholds,
) -> str:
    ratio_value = _finite(ratio)
    slope_value = _finite(slope)
    if ratio_value is None or slope_value is None:
        return "stable"
    if ratio_value >= thresholds.rising_ratio and slope_value >= thresholds.rising_scaled_slope:
        return "rising"
    if ratio_value <= thresholds.declining_ratio and slope_value <= thresholds.declining_scaled_slope:
        return "declining"
    if (
        ratio_value >= thresholds.rising_ratio
        and slope_value <= thresholds.declining_scaled_slope
    ) or (
        ratio_value <= thresholds.declining_ratio
        and slope_value >= thresholds.rising_scaled_slope
    ):
        return "mixed"
    return "stable"


def _safe_ratio(numerator: float, denominator: float) -> float | None:
    if not np.isfinite(numerator) or not np.isfinite(denominator) or denominator <= 0:
        return None
    return float(numerator / denominator)


def _finite(value: object) -> float | None:
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if np.isfinite(number) else None


def _mean_finite(values: list[float | None]) -> float | None:
    valid = [float(value) for value in values if value is not None and np.isfinite(value)]
    return float(np.mean(valid)) if valid else None


def _utc_timestamp(value: datetime | pd.Timestamp) -> pd.Timestamp:
    timestamp = pd.Timestamp(value)
    return timestamp.tz_localize("UTC") if timestamp.tzinfo is None else timestamp.tz_convert("UTC")


build_participation_features = compute_participation_features

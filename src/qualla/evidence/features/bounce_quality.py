from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from math import log, sqrt, tanh
from typing import Mapping, Sequence

import numpy as np
import pandas as pd

from .relative_strength import normalize_candle_frame


@dataclass(frozen=True)
class BounceQualityConfig:
    minimum_core_bars: int = 3
    recommended_full_bars: int = 5
    volatility_window: int = 20
    minimum_volatility_bars: int = 15
    volume_window: int = 20
    minimum_volume_baseline_bars: int = 15
    trend_window: int = 20
    recent_window: int = 3
    progress_floor_atr: float = 0.25
    volatility_floor: float = 1e-8
    normalization_floor: float = 1e-8
    path_epsilon: float = 1e-12
    excursion_floor: float = 1e-6
    score_scale: float = 2.0
    minimum_feature_coverage: float = 0.70
    moving_average_windows: tuple[int, ...] = (10, 20, 50)
    ma_confirmation_bars: int = 2


@dataclass(frozen=True)
class BounceWindow:
    baseline: pd.DataFrame
    measurement: pd.DataFrame
    anchor: pd.Series
    anchor_price: float
    anchor_open_time: pd.Timestamp
    anchor_close_time: pd.Timestamp
    expected_bars: int
    observed_bars: int
    coverage: float


@dataclass(frozen=True)
class PrebounceScale:
    atr_pct: float
    return_scale: float
    trend_slope_atr: float | None
    baseline_bars: int


@dataclass(frozen=True)
class BounceQualityFeatures:
    metrics: Mapping[str, float | int | str | None]
    family_scores: Mapping[str, float | None]
    missing: tuple[str, ...]
    feature_mask: str
    feature_coverage: float
    failure_score: float
    window: BounceWindow | None


_FAMILY_WEIGHTS: Mapping[str, float] = {
    "duration_efficiency": 0.10,
    "path": 0.20,
    "volume_progress": 0.10,
    "close_location": 0.15,
    "rejection": 0.10,
    "ma_reclaim": 0.15,
    "pullback": 0.20,
}


def validate_candle_frame(
    candles: pd.DataFrame,
    *,
    evaluation_at: datetime | pd.Timestamp | None = None,
    feature_freeze_at: datetime | pd.Timestamp | None = None,
) -> pd.DataFrame:
    return normalize_candle_frame(
        candles,
        evaluation_at=evaluation_at,
        feature_freeze_at=feature_freeze_at,
    )


def resolve_bounce_window(
    candles: pd.DataFrame,
    *,
    evaluation_at: datetime | pd.Timestamp,
    bounce_start_at: datetime | pd.Timestamp,
    bounce_anchor_price: float | None = None,
    feature_freeze_at: datetime | pd.Timestamp | None = None,
    interval: str | None = None,
) -> BounceWindow:
    frame = validate_candle_frame(
        candles,
        evaluation_at=evaluation_at,
        feature_freeze_at=feature_freeze_at,
    )
    if frame.empty:
        raise ValueError("target_candles_missing")
    anchor_at = _utc_timestamp(bounce_start_at)
    exact = frame.loc[frame["open_time"] == anchor_at]
    if len(exact) == 1:
        anchor = exact.iloc[0]
    else:
        containing = frame.loc[
            (frame["open_time"] <= anchor_at) & (frame["close_time"] >= anchor_at)
        ]
        if len(containing) != 1:
            raise ValueError(
                "bounce_anchor_candle_missing"
                if containing.empty
                else "bounce_anchor_ambiguous"
            )
        anchor = containing.iloc[0]

    price = float(anchor["low"]) if bounce_anchor_price is None else float(bounce_anchor_price)
    if not np.isfinite(price) or price <= 0:
        raise ValueError("bounce_anchor_price_missing")
    tolerance = max(abs(price) * 1e-10, 1e-12)
    if price < float(anchor["low"]) - tolerance or price > float(anchor["high"]) + tolerance:
        raise ValueError("bounce_anchor_price_mismatch")

    anchor_close = pd.Timestamp(anchor["close_time"])
    measurement = frame.loc[frame["open_time"] >= anchor_close].copy()
    # Some legacy daily frames use one timestamp for both boundaries. In that
    # representation, excluding the selected row is the conservative rule.
    measurement = measurement.loc[measurement.index != anchor.name]
    measurement = measurement.sort_values("open_time", kind="mergesort").reset_index(drop=True)
    baseline = frame.loc[frame["close_time"] < pd.Timestamp(anchor["open_time"])].copy()
    baseline = baseline.sort_values("close_time", kind="mergesort").reset_index(drop=True)

    expected = len(measurement)
    if interval and not measurement.empty:
        seconds = _interval_seconds(interval)
        first = measurement["open_time"].iloc[0]
        cutoff = _utc_timestamp(evaluation_at)
        expected = max(1, int((cutoff - first).total_seconds() // seconds) + 1)
    observed = len(measurement)
    coverage = float(np.clip(observed / expected, 0.0, 1.0)) if expected else 0.0
    return BounceWindow(
        baseline=baseline,
        measurement=measurement,
        anchor=anchor.copy(),
        anchor_price=price,
        anchor_open_time=pd.Timestamp(anchor["open_time"]),
        anchor_close_time=anchor_close,
        expected_bars=expected,
        observed_bars=observed,
        coverage=coverage,
    )


def compute_prebounce_scale(
    baseline: pd.DataFrame,
    *,
    config: BounceQualityConfig | None = None,
) -> PrebounceScale:
    config = config or BounceQualityConfig()
    frame = baseline.tail(max(config.volatility_window, config.trend_window) + 1).copy()
    previous_close = frame["close"].shift(1)
    true_range = pd.concat(
        [
            frame["high"] - frame["low"],
            (frame["high"] - previous_close).abs(),
            (frame["low"] - previous_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    tr_pct = (true_range / previous_close).replace([np.inf, -np.inf], np.nan).dropna()
    tr_pct = tr_pct.tail(config.volatility_window)
    if len(tr_pct) < config.minimum_volatility_bars:
        raise ValueError("volatility_history_missing")
    atr_pct = float(tr_pct.median())
    if not np.isfinite(atr_pct) or atr_pct <= config.volatility_floor:
        raise ValueError("volatility_scale_zero")

    returns = np.log(frame["close"]).diff().replace([np.inf, -np.inf], np.nan).dropna()
    median_return = float(returns.median())
    return_mad = float((returns - median_return).abs().median())
    return_scale = max(
        1.4826 * return_mad,
        atr_pct,
        config.normalization_floor,
    )

    trend_frame = frame.tail(config.trend_window)
    trend_slope_atr: float | None = None
    if len(trend_frame) >= config.minimum_volatility_bars:
        slope = np.polyfit(
            np.arange(len(trend_frame), dtype=float),
            np.log(trend_frame["close"].to_numpy(dtype=float)),
            1,
        )[0]
        trend_slope_atr = float(slope / atr_pct)
    return PrebounceScale(
        atr_pct=atr_pct,
        return_scale=float(return_scale),
        trend_slope_atr=trend_slope_atr,
        baseline_bars=len(frame),
    )


def compute_duration_progress(
    measurement: pd.DataFrame,
    *,
    anchor_price: float,
    atr_pct_pre: float,
    return_scale_pre: float,
    anchor_close_time: datetime | pd.Timestamp | None = None,
    volatility_floor: float = 1e-8,
    normalization_floor: float = 1e-8,
) -> dict[str, float | int]:
    if measurement.empty:
        raise ValueError("no_completed_post_anchor_candle")
    highs = measurement["high"].to_numpy(dtype=float)
    peak = float(np.max(highs))
    peak_index_zero = int(np.flatnonzero(highs == peak)[0])
    peak_index = peak_index_zero + 1
    terminal = float(measurement["close"].iloc[-1])
    bars = len(measurement)
    close_log = log(terminal / anchor_price)
    peak_log = log(peak / anchor_price)
    elapsed = 0.0
    if anchor_close_time is not None:
        elapsed = (
            pd.Timestamp(measurement["close_time"].iloc[-1])
            - pd.Timestamp(anchor_close_time)
        ).total_seconds()
    return {
        "bounce_bars": bars,
        "bounce_elapsed_seconds": float(elapsed),
        "peak_price": peak,
        "peak_index": peak_index,
        "bars_to_peak": peak_index,
        "bars_since_peak": bars - peak_index,
        "close_progress_log": close_log,
        "peak_progress_log": peak_log,
        "close_progress_pct": terminal / anchor_price - 1.0,
        "peak_progress_pct": peak / anchor_price - 1.0,
        "close_progress_atr": close_log / max(atr_pct_pre, volatility_floor),
        "peak_progress_atr": peak_log / max(atr_pct_pre, volatility_floor),
        "close_progress_per_bar_atr": close_log
        / max(bars * atr_pct_pre, volatility_floor),
        "peak_progress_per_bar_atr": peak_log
        / max(peak_index * atr_pct_pre, volatility_floor),
        "close_progress_sqrt_time": close_log
        / max(sqrt(bars) * return_scale_pre, normalization_floor),
    }


def compute_path_efficiency(
    measurement: pd.DataFrame,
    *,
    anchor_price: float,
    peak_index: int | None = None,
    path_epsilon: float = 1e-12,
) -> dict[str, float | None]:
    if measurement.empty:
        raise ValueError("no_completed_post_anchor_candle")
    closes = np.log(measurement["close"].to_numpy(dtype=float))
    points = np.concatenate(([log(anchor_price)], closes))
    path_length = float(np.abs(np.diff(points)).sum())
    endpoint = float(points[-1] - points[0])
    if path_length <= path_epsilon:
        terminal_efficiency = None
        signed_efficiency = None
    else:
        terminal_efficiency = max(endpoint, 0.0) / path_length
        signed_efficiency = endpoint / path_length

    highs = measurement["high"].to_numpy(dtype=float)
    if peak_index is None:
        peak_index = int(np.flatnonzero(highs == highs.max())[0]) + 1
    peak_zero = peak_index - 1
    peak = float(highs[peak_zero])
    prior_points = points[:peak_index]
    prior_variation = float(np.abs(np.diff(prior_points)).sum()) if len(prior_points) > 1 else 0.0
    prior_close = float(prior_points[-1])
    peak_path_length = prior_variation + abs(log(peak) - prior_close)
    peak_progress = max(log(peak / anchor_price), 0.0)
    peak_efficiency = (
        peak_progress / peak_path_length if peak_path_length > path_epsilon else None
    )
    transitions = np.diff(points)
    up_fraction = float(np.mean(transitions > 0)) if len(transitions) else None
    running_high = np.maximum.accumulate(highs)
    new_highs = np.concatenate(([True], highs[1:] > running_high[:-1]))
    return {
        "close_path_length": path_length,
        "path_efficiency_close": terminal_efficiency,
        "signed_path_efficiency": signed_efficiency,
        "path_efficiency_peak": peak_efficiency,
        "up_close_fraction": up_fraction,
        "new_high_fraction": float(new_highs.mean()),
    }


def compute_volume_progress(
    baseline: pd.DataFrame,
    measurement: pd.DataFrame,
    *,
    close_progress_atr: float,
    peak_progress_atr: float,
    peak_index: int,
    config: BounceQualityConfig | None = None,
) -> dict[str, float | bool | None]:
    config = config or BounceQualityConfig()
    if "base_volume" not in baseline.columns or "base_volume" not in measurement.columns:
        return {
            "baseline_notional": None,
            "relative_volume_sum": None,
            "relative_volume_mean": None,
            "relative_volume_peak": None,
            "volume_per_atr_close_progress": None,
            "volume_per_atr_peak_progress": None,
        }
    baseline_notional = _candle_notional(baseline).tail(config.volume_window).dropna()
    if len(baseline_notional) < config.minimum_volume_baseline_bars:
        raise ValueError("volume_baseline_missing")
    baseline_median = float(baseline_notional.median())
    if baseline_median <= config.normalization_floor:
        raise ValueError("volume_baseline_zero")
    relative = _candle_notional(measurement) / baseline_median
    if relative.isna().any():
        raise ValueError("volume_missing")
    total = float(relative.sum())
    to_peak = float(relative.iloc[:peak_index].sum())
    return {
        "baseline_notional": baseline_median,
        "relative_volume_sum": total,
        "relative_volume_mean": float(relative.mean()),
        "relative_volume_peak": float(relative.max()),
        "volume_per_atr_close_progress": total
        / max(max(close_progress_atr, 0.0), config.progress_floor_atr),
        "volume_per_atr_peak_progress": to_peak
        / max(max(peak_progress_atr, 0.0), config.progress_floor_atr),
        "close_progress_censored": close_progress_atr <= config.progress_floor_atr,
    }


def compute_close_location(
    measurement: pd.DataFrame,
    *,
    relative_volume: pd.Series | None = None,
    recent_window: int = 3,
) -> dict[str, float | int | None]:
    candle_range = measurement["high"] - measurement["low"]
    clv = ((measurement["close"] - measurement["low"]) / candle_range).where(
        candle_range > 0
    )
    valid = clv.dropna()
    weighted: float | None = None
    if relative_volume is not None:
        weights = pd.to_numeric(relative_volume, errors="coerce")
        mask = clv.notna() & weights.notna() & (weights >= 0)
        denominator = float(weights.loc[mask].sum())
        if denominator > 0:
            weighted = float((clv.loc[mask] * weights.loc[mask]).sum() / denominator)
    return {
        "terminal_clv": None if pd.isna(clv.iloc[-1]) else float(clv.iloc[-1]),
        "mean_clv": None if valid.empty else float(valid.mean()),
        "recent_clv": None if valid.empty else float(valid.tail(recent_window).mean()),
        "volume_weighted_clv": weighted,
        "upper_half_close_fraction": None
        if valid.empty
        else float((valid >= 0.5).mean()),
        "zero_range_bars": int((candle_range == 0).sum()),
    }


def compute_wick_rejection(
    measurement: pd.DataFrame,
    *,
    peak_index: int,
    relative_volume: pd.Series | None = None,
    recent_window: int = 3,
    rejection_threshold: float = 0.40,
) -> dict[str, float | None]:
    candle_range = measurement["high"] - measurement["low"]
    body_high = measurement[["open", "close"]].max(axis=1)
    body_low = measurement[["open", "close"]].min(axis=1)
    upper = ((measurement["high"] - body_high) / candle_range).where(candle_range > 0)
    lower = ((body_low - measurement["low"]) / candle_range).where(candle_range > 0)
    balance = upper - lower
    clv = ((measurement["close"] - measurement["low"]) / candle_range).where(
        candle_range > 0
    )
    weighted_balance: float | None = None
    if relative_volume is not None:
        weights = pd.to_numeric(relative_volume, errors="coerce")
        mask = balance.notna() & weights.notna() & (weights >= 0)
        denominator = float(weights.loc[mask].sum())
        if denominator > 0:
            weighted_balance = float(
                (balance.loc[mask] * weights.loc[mask]).sum() / denominator
            )
    peak = measurement.iloc[peak_index - 1]
    peak_range = float(peak["high"] - peak["low"])
    return {
        "mean_upper_wick_fraction": None if upper.dropna().empty else float(upper.mean()),
        "recent_upper_wick_fraction": None
        if upper.dropna().empty
        else float(upper.dropna().tail(recent_window).mean()),
        "volume_weighted_rejection_balance": weighted_balance,
        "upper_rejection_fraction": None
        if upper.dropna().empty
        else float(((upper >= rejection_threshold) & (clv < 0.5)).sum() / upper.notna().sum()),
        "peak_upper_wick_fraction": None
        if peak_range <= 0
        else float((peak["high"] - max(peak["open"], peak["close"])) / peak_range),
        "peak_close_off_high": None
        if peak_range <= 0
        else float((peak["high"] - peak["close"]) / peak_range),
        "peak_close_drawdown_pct": float(peak["high"] / peak["close"] - 1.0),
    }


def compute_pullback_depth(
    measurement: pd.DataFrame,
    *,
    anchor_price: float,
    peak_index: int,
    atr_pct_pre: float,
    excursion_floor: float = 1e-6,
    volatility_floor: float = 1e-8,
) -> dict[str, float | bool]:
    peak = float(measurement["high"].max())
    terminal = float(measurement["close"].iloc[-1])
    peak_excursion = max(log(peak / anchor_price), 0.0)
    terminal_giveback = log(peak / terminal)
    denominator = max(peak_excursion, excursion_floor)
    terminal_depth = terminal_giveback / denominator
    post_peak = measurement.iloc[peak_index - 1 :]
    post_low = float(post_peak["low"].min())
    post_drawdown = log(peak / post_low)
    bars_since_peak = len(measurement) - peak_index
    return {
        "peak_excursion": peak_excursion,
        "terminal_giveback": terminal_giveback,
        "terminal_pullback_depth": terminal_depth,
        "retained_progress": 1.0 - terminal_depth,
        "max_post_peak_pullback_depth": post_drawdown / denominator,
        "post_peak_drawdown_atr": post_drawdown / max(atr_pct_pre, volatility_floor),
        "giveback_per_bar_atr": 0.0
        if bars_since_peak == 0
        else terminal_giveback
        / max(bars_since_peak * atr_pct_pre, volatility_floor),
        "peak_excursion_censored": peak_excursion < excursion_floor,
    }


def classify_ma_reclaims(
    candles: pd.DataFrame,
    measurement: pd.DataFrame,
    *,
    anchor_price: float,
    windows: Sequence[int] = (10, 20, 50),
    confirmation_bars: int = 2,
) -> dict[str, float | int | None]:
    if measurement.empty:
        return {
            "eligible_ma_count": 0,
            "attempted_ma_count": 0,
            "ma_failure_fraction": None,
            "ma_confirmed_fraction": None,
        }
    full = candles.copy()
    eligible = attempted = failed = confirmed = 0
    for window in windows:
        ma = full["close"].rolling(window, min_periods=window).mean()
        lookup = pd.Series(ma.to_numpy(), index=full["close_time"])
        values = measurement["close_time"].map(lookup)
        if values.isna().any():
            continue
        first_ma = float(values.iloc[0])
        if first_ma <= anchor_price:
            continue
        eligible += 1
        attempt = bool((measurement["high"].to_numpy() >= values.to_numpy()).any())
        if not attempt:
            continue
        attempted += 1
        closes_above = measurement["close"].to_numpy() > values.to_numpy()
        confirmed_here = (
            len(closes_above) >= confirmation_bars
            and bool(np.all(closes_above[-confirmation_bars:]))
        )
        if confirmed_here:
            confirmed += 1
        elif float(measurement["close"].iloc[-1]) < float(values.iloc[-1]):
            failed += 1
    return {
        "eligible_ma_count": eligible,
        "attempted_ma_count": attempted,
        "ma_failure_fraction": None if attempted == 0 else failed / attempted,
        "ma_confirmed_fraction": None if eligible == 0 else confirmed / eligible,
    }


def build_bounce_quality_score(
    family_scores: Mapping[str, float | None],
    *,
    config: BounceQualityConfig | None = None,
) -> tuple[float, float, str]:
    config = config or BounceQualityConfig()
    available = [
        name
        for name in _FAMILY_WEIGHTS
        if family_scores.get(name) is not None
        and np.isfinite(float(family_scores[name]))
    ]
    total = sum(abs(weight) for weight in _FAMILY_WEIGHTS.values())
    covered = sum(abs(_FAMILY_WEIGHTS[name]) for name in available)
    coverage = covered / total if total else 0.0
    if not available or coverage < config.minimum_feature_coverage:
        return 0.0, float(coverage), "insufficient-v1"
    weight_sum = sum(_FAMILY_WEIGHTS[name] for name in available)
    latent = sum(
        (_FAMILY_WEIGHTS[name] / weight_sum) * float(family_scores[name])
        for name in available
    )
    score = float(np.clip(tanh(latent / config.score_scale), -1.0, 1.0))
    has_volume = "volume_progress" in available
    has_ma = "ma_reclaim" in available
    if has_volume and has_ma and len(available) == len(_FAMILY_WEIGHTS):
        mask = "full-v1"
    elif has_ma:
        mask = "price-ma-v1"
    elif has_volume:
        mask = "price-volume-v1"
    else:
        mask = "price-core-v1"
    return score, float(coverage), mask


def compute_bounce_quality_features(
    candles: pd.DataFrame,
    *,
    evaluation_at: datetime | pd.Timestamp,
    bounce_start_at: datetime | pd.Timestamp,
    bounce_anchor_price: float | None,
    feature_freeze_at: datetime | pd.Timestamp | None = None,
    interval: str | None = None,
    config: BounceQualityConfig | None = None,
) -> BounceQualityFeatures:
    config = config or BounceQualityConfig()
    try:
        window = resolve_bounce_window(
            candles,
            evaluation_at=evaluation_at,
            bounce_start_at=bounce_start_at,
            bounce_anchor_price=bounce_anchor_price,
            feature_freeze_at=feature_freeze_at,
            interval=interval,
        )
    except ValueError as exc:
        return BounceQualityFeatures(
            metrics={},
            family_scores={},
            missing=(str(exc),),
            feature_mask="insufficient-v1",
            feature_coverage=0.0,
            failure_score=0.0,
            window=None,
        )
    if window.observed_bars < config.minimum_core_bars:
        return BounceQualityFeatures(
            metrics={"bounce_bars": window.observed_bars},
            family_scores={},
            missing=("minimum_bounce_bars",),
            feature_mask="insufficient-v1",
            feature_coverage=0.0,
            failure_score=0.0,
            window=window,
        )

    missing: list[str] = []
    try:
        scale = compute_prebounce_scale(window.baseline, config=config)
    except ValueError as exc:
        return BounceQualityFeatures(
            metrics={"bounce_bars": window.observed_bars},
            family_scores={},
            missing=(str(exc),),
            feature_mask="insufficient-v1",
            feature_coverage=0.0,
            failure_score=0.0,
            window=window,
        )

    metrics: dict[str, float | int | str | None] = {
        "atr_pct_pre": scale.atr_pct,
        "return_scale_pre": scale.return_scale,
        "trend_slope_atr": scale.trend_slope_atr,
    }
    progress = compute_duration_progress(
        window.measurement,
        anchor_price=window.anchor_price,
        atr_pct_pre=scale.atr_pct,
        return_scale_pre=scale.return_scale,
        anchor_close_time=window.anchor_close_time,
        volatility_floor=config.volatility_floor,
        normalization_floor=config.normalization_floor,
    )
    metrics.update(progress)
    path = compute_path_efficiency(
        window.measurement,
        anchor_price=window.anchor_price,
        peak_index=int(progress["peak_index"]),
        path_epsilon=config.path_epsilon,
    )
    metrics.update(path)
    if path["path_efficiency_close"] is None:
        missing.append("flat_path")

    relative_volume: pd.Series | None = None
    volume_metrics: dict[str, float | bool | None]
    try:
        volume_metrics = compute_volume_progress(
            window.baseline,
            window.measurement,
            close_progress_atr=float(progress["close_progress_atr"]),
            peak_progress_atr=float(progress["peak_progress_atr"]),
            peak_index=int(progress["peak_index"]),
            config=config,
        )
        if volume_metrics["baseline_notional"] is not None:
            relative_volume = (
                _candle_notional(window.measurement)
                / float(volume_metrics["baseline_notional"])
            )
    except ValueError as exc:
        missing.append(str(exc))
        volume_metrics = {
            "baseline_notional": None,
            "relative_volume_sum": None,
            "relative_volume_mean": None,
            "relative_volume_peak": None,
            "volume_per_atr_close_progress": None,
            "volume_per_atr_peak_progress": None,
        }
    metrics.update(volume_metrics)
    metrics.update(
        compute_close_location(
            window.measurement,
            relative_volume=relative_volume,
            recent_window=config.recent_window,
        )
    )
    metrics.update(
        compute_wick_rejection(
            window.measurement,
            peak_index=int(progress["peak_index"]),
            relative_volume=relative_volume,
            recent_window=config.recent_window,
        )
    )
    metrics.update(
        compute_pullback_depth(
            window.measurement,
            anchor_price=window.anchor_price,
            peak_index=int(progress["peak_index"]),
            atr_pct_pre=scale.atr_pct,
            excursion_floor=config.excursion_floor,
            volatility_floor=config.volatility_floor,
        )
    )
    if bool(metrics["peak_excursion_censored"]):
        missing.append("insufficient_peak_excursion")
    full_frame = validate_candle_frame(
        candles,
        evaluation_at=evaluation_at,
        feature_freeze_at=feature_freeze_at,
    )
    ma = classify_ma_reclaims(
        full_frame,
        window.measurement,
        anchor_price=window.anchor_price,
        windows=config.moving_average_windows,
        confirmation_bars=config.ma_confirmation_bars,
    )
    metrics.update(ma)
    if int(ma["eligible_ma_count"]) == 0:
        missing.append("ma_history_missing")

    families = _provisional_family_scores(metrics)
    failure_score, feature_coverage, feature_mask = build_bounce_quality_score(
        families,
        config=config,
    )
    if feature_coverage < config.minimum_feature_coverage:
        missing.append("minimum_feature_coverage")
    return BounceQualityFeatures(
        metrics=metrics,
        family_scores=families,
        missing=tuple(dict.fromkeys(missing)),
        feature_mask=feature_mask,
        feature_coverage=feature_coverage,
        failure_score=failure_score,
        window=window,
    )


def _provisional_family_scores(
    metrics: Mapping[str, float | int | str | bool | None],
) -> dict[str, float | None]:
    path_efficiency = _finite(metrics.get("path_efficiency_close"))
    terminal_clv = _finite(metrics.get("terminal_clv"))
    recent_clv = _finite(metrics.get("recent_clv"))
    recent_upper = _finite(metrics.get("recent_upper_wick_fraction"))
    peak_off_high = _finite(metrics.get("peak_close_off_high"))
    volume_effort = _finite(metrics.get("volume_per_atr_close_progress"))
    ma_failure = _finite(metrics.get("ma_failure_fraction"))
    ma_confirmed = _finite(metrics.get("ma_confirmed_fraction"))
    pullback = _finite(metrics.get("terminal_pullback_depth"))
    post_pullback = _finite(metrics.get("max_post_peak_pullback_depth"))
    giveback_speed = _finite(metrics.get("giveback_per_bar_atr"))
    return {
        "duration_efficiency": float(
            np.clip(-float(metrics["close_progress_per_bar_atr"]) / 0.35, -3.0, 3.0)
        ),
        "path": None
        if path_efficiency is None
        else float(np.clip((0.50 - path_efficiency) / 0.20, -3.0, 3.0)),
        "volume_progress": None
        if volume_effort is None
        else float(np.clip((np.log1p(volume_effort) - np.log(5.0)) / 0.8, -3.0, 3.0)),
        "close_location": None
        if terminal_clv is None and recent_clv is None
        else float(
            np.clip(
                np.mean(
                    [
                        (0.5 - value) / 0.20
                        for value in (terminal_clv, recent_clv)
                        if value is not None
                    ]
                ),
                -3.0,
                3.0,
            )
        ),
        "rejection": None
        if recent_upper is None and peak_off_high is None
        else float(
            np.clip(
                np.mean(
                    [
                        score
                        for score in (
                            None if recent_upper is None else (recent_upper - 0.25) / 0.20,
                            None if peak_off_high is None else (peak_off_high - 0.40) / 0.25,
                        )
                        if score is not None
                    ]
                ),
                -3.0,
                3.0,
            )
        ),
        "ma_reclaim": None
        if ma_failure is None and ma_confirmed is None
        else float(np.clip((ma_failure or 0.0) - (ma_confirmed or 0.0), -3.0, 3.0)),
        "pullback": None
        if pullback is None
        else float(
            np.clip(
                np.mean(
                    [
                        (pullback - 0.35) / 0.25,
                        0.0 if post_pullback is None else (post_pullback - 0.50) / 0.35,
                        0.0 if giveback_speed is None else giveback_speed / 0.50,
                    ]
                ),
                -3.0,
                3.0,
            )
        ),
    }


def _candle_notional(frame: pd.DataFrame) -> pd.Series:
    if "base_volume" not in frame.columns:
        return pd.Series(np.nan, index=frame.index, dtype=float)
    typical = (frame["high"] + frame["low"] + frame["close"]) / 3.0
    volume = pd.to_numeric(frame["base_volume"], errors="coerce")
    return typical * volume


def _finite(value: object) -> float | None:
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if np.isfinite(number) else None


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


build_bounce_quality_features = compute_bounce_quality_features

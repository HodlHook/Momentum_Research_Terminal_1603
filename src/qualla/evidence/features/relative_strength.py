from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from math import exp, log
from typing import Mapping

import numpy as np
import pandas as pd


_SCORE_WEIGHTS: Mapping[str, float] = {
    "residual_1d": 0.20,
    "residual_3d": 0.15,
    "down_residual": 0.20,
    "up_residual": 0.15,
    "drawdown_resilience": 0.10,
    "bounce_residual": 0.15,
    "relative_trend": 0.05,
}


@dataclass(frozen=True)
class RelativeStrengthConfig:
    interval: str = "4h"
    btc_weight: float = 0.70
    eth_weight: float = 0.30
    beta_window: int = 60
    minimum_beta_bars: int = 30
    capture_window: int = 60
    minimum_directional_bars: int = 8
    trend_fast_span: int = 6
    trend_slow_span: int = 18
    drawdown_window: int = 60
    minimum_feature_coverage: float = 0.70
    beta_min: float = 0.25
    beta_max: float = 3.50
    denominator_epsilon: float = 1e-12
    # Frozen research scales make provisional scores deterministic. Production
    # scoring must replace them with training-only median/MAD normalizers.
    provisional_scales: Mapping[str, float] = field(
        default_factory=lambda: {
            "residual_1d": 0.04,
            "residual_3d": 0.08,
            "down_residual": 0.015,
            "up_residual": 0.015,
            "drawdown_resilience": 0.08,
            "bounce_residual": 0.06,
            "relative_trend": 0.04,
        }
    )

    def __post_init__(self) -> None:
        weights = (self.btc_weight, self.eth_weight)
        if any(weight < 0 or not np.isfinite(weight) for weight in weights):
            raise ValueError("Benchmark weights must be finite and non-negative")
        if not np.isclose(sum(weights), 1.0, atol=1e-12):
            raise ValueError("Benchmark weights must sum to one")


@dataclass(frozen=True)
class RelativeStrengthFeatures:
    metrics: Mapping[str, float | int | str | None]
    missing: tuple[str, ...]
    feature_mask: str
    feature_coverage: float
    failure_score: float
    aligned_bars: int
    last_complete_close_time: pd.Timestamp | None


def normalize_candle_frame(
    candles: pd.DataFrame,
    *,
    evaluation_at: datetime | pd.Timestamp | None = None,
    feature_freeze_at: datetime | pd.Timestamp | None = None,
) -> pd.DataFrame:
    """Return canonical, completed candles without mutating the caller's frame."""
    if not isinstance(candles, pd.DataFrame):
        raise TypeError("candles must be a pandas DataFrame")
    if candles.empty:
        return pd.DataFrame(
            columns=[
                "open_time",
                "close_time",
                "open",
                "high",
                "low",
                "close",
                "base_volume",
            ]
        )

    frame = candles.copy(deep=True)
    aliases = {
        "time": "open_time",
        "end_time": "close_time",
        "volume": "base_volume",
        "trades": "trade_count",
    }
    for source, target in aliases.items():
        if source in frame.columns and target not in frame.columns:
            frame[target] = frame[source]
    if "open_time" not in frame.columns and "close_time" in frame.columns:
        frame["open_time"] = frame["close_time"]
    if "close_time" not in frame.columns and "open_time" in frame.columns:
        frame["close_time"] = frame["open_time"]

    required = {"open_time", "close_time", "open", "high", "low", "close"}
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"Missing candle columns: {sorted(missing)}")

    for column in ("open_time", "close_time", "available_at"):
        if column in frame.columns:
            frame[column] = pd.to_datetime(frame[column], utc=True, errors="coerce")
    for column in ("open", "high", "low", "close", "base_volume", "trade_count"):
        if column in frame.columns:
            frame[column] = pd.to_numeric(frame[column], errors="coerce")

    frame = frame.dropna(subset=["open_time", "close_time", "open", "high", "low", "close"])
    if "is_final" in frame.columns:
        frame = frame.loc[frame["is_final"].fillna(False).astype(bool)]
    if evaluation_at is not None:
        cutoff = pd.Timestamp(evaluation_at)
        cutoff = cutoff.tz_localize("UTC") if cutoff.tzinfo is None else cutoff.tz_convert("UTC")
        frame = frame.loc[frame["close_time"] <= cutoff]
    if feature_freeze_at is not None and "available_at" in frame.columns:
        freeze = pd.Timestamp(feature_freeze_at)
        freeze = freeze.tz_localize("UTC") if freeze.tzinfo is None else freeze.tz_convert("UTC")
        frame = frame.loc[frame["available_at"] <= freeze]

    values = frame[["open", "high", "low", "close"]]
    valid = (
        np.isfinite(values).all(axis=1)
        & (values > 0).all(axis=1)
        & (frame["high"] >= frame[["open", "close"]].max(axis=1))
        & (frame["low"] <= frame[["open", "close"]].min(axis=1))
    )
    frame = frame.loc[valid].sort_values(["close_time", "open_time"], kind="mergesort")
    if frame["close_time"].duplicated().any():
        raise ValueError("duplicate_candles")
    return frame.reset_index(drop=True)


def align_candles(
    target: pd.DataFrame,
    btc: pd.DataFrame,
    eth: pd.DataFrame,
    *,
    evaluation_at: datetime | pd.Timestamp | None = None,
    feature_freeze_at: datetime | pd.Timestamp | None = None,
) -> pd.DataFrame:
    """Inner-align target, BTC, and ETH candles on exact completed close time."""
    normalized = {}
    for name, source in (("target", target), ("btc", btc), ("eth", eth)):
        frame = normalize_candle_frame(
            source,
            evaluation_at=evaluation_at,
            feature_freeze_at=feature_freeze_at,
        )
        normalized[name] = frame[["close_time", "close"]].rename(columns={"close": f"{name}_close"})

    aligned = normalized["target"].merge(normalized["btc"], on="close_time", how="inner")
    aligned = aligned.merge(normalized["eth"], on="close_time", how="inner")
    return aligned.sort_values("close_time", kind="mergesort").reset_index(drop=True)


def build_benchmark_returns(
    aligned: pd.DataFrame,
    *,
    btc_weight: float = 0.70,
    eth_weight: float = 0.30,
) -> pd.DataFrame:
    frame = aligned.copy(deep=True)
    for name in ("target", "btc", "eth"):
        frame[f"{name}_return"] = np.log(frame[f"{name}_close"]).diff()
    frame["benchmark_return"] = (
        btc_weight * frame["btc_return"] + eth_weight * frame["eth_return"]
    )
    frame["benchmark_wealth"] = np.exp(frame["benchmark_return"].fillna(0.0).cumsum())
    return frame


def estimate_beta(
    target_returns: pd.Series,
    benchmark_returns: pd.Series,
    *,
    minimum_bars: int = 30,
    beta_min: float = 0.25,
    beta_max: float = 3.50,
    variance_epsilon: float = 1e-12,
) -> tuple[float | None, float | None, int, float]:
    paired = pd.concat(
        [
            pd.to_numeric(target_returns, errors="coerce").rename("target"),
            pd.to_numeric(benchmark_returns, errors="coerce").rename("benchmark"),
        ],
        axis=1,
    ).dropna()
    count = len(paired)
    if count < minimum_bars:
        return None, None, count, float("nan")
    benchmark = paired["benchmark"].to_numpy(dtype=float)
    target = paired["target"].to_numpy(dtype=float)
    variance_sum = float(np.square(benchmark - benchmark.mean()).sum())
    if variance_sum <= variance_epsilon:
        return None, None, count, variance_sum
    covariance_sum = float(
        ((benchmark - benchmark.mean()) * (target - target.mean())).sum()
    )
    beta_raw = covariance_sum / variance_sum
    return (
        float(np.clip(beta_raw, beta_min, beta_max)),
        float(beta_raw),
        count,
        variance_sum,
    )


def compute_relative_strength_features(
    target: pd.DataFrame,
    btc: pd.DataFrame,
    eth: pd.DataFrame,
    *,
    evaluation_at: datetime | pd.Timestamp,
    bounce_start_at: datetime | pd.Timestamp | None = None,
    feature_freeze_at: datetime | pd.Timestamp | None = None,
    config: RelativeStrengthConfig | None = None,
) -> RelativeStrengthFeatures:
    config = config or RelativeStrengthConfig()
    aligned = align_candles(
        target,
        btc,
        eth,
        evaluation_at=evaluation_at,
        feature_freeze_at=feature_freeze_at,
    )
    if len(aligned) < 2:
        return RelativeStrengthFeatures(
            metrics={},
            missing=("target_history_missing", "btc_history_missing", "eth_history_missing"),
            feature_mask="insufficient-history",
            feature_coverage=0.0,
            failure_score=0.0,
            aligned_bars=len(aligned),
            last_complete_close_time=None if aligned.empty else aligned["close_time"].iloc[-1],
        )

    frame = build_benchmark_returns(
        aligned,
        btc_weight=config.btc_weight,
        eth_weight=config.eth_weight,
    )
    bars_1d = _bars_for_duration("1d", config.interval)
    bars_3d = _bars_for_duration("3d", config.interval)
    longest_measurement = max(bars_3d, config.trend_slow_span)
    beta_cutoff_index = max(1, len(frame) - max(config.capture_window, longest_measurement))
    if bounce_start_at is not None:
        bounce_cutoff = pd.Timestamp(bounce_start_at)
        bounce_cutoff = (
            bounce_cutoff.tz_localize("UTC")
            if bounce_cutoff.tzinfo is None
            else bounce_cutoff.tz_convert("UTC")
        )
        eligible = np.flatnonzero((frame["close_time"] <= bounce_cutoff).to_numpy())
        if len(eligible):
            beta_cutoff_index = min(beta_cutoff_index, int(eligible[-1]))
    beta_start = max(1, beta_cutoff_index - config.beta_window)
    beta, beta_raw, beta_bars, benchmark_variance = estimate_beta(
        frame["target_return"].iloc[beta_start:beta_cutoff_index],
        frame["benchmark_return"].iloc[beta_start:beta_cutoff_index],
        minimum_bars=config.minimum_beta_bars,
        beta_min=config.beta_min,
        beta_max=config.beta_max,
        variance_epsilon=config.denominator_epsilon,
    )

    missing: list[str] = []
    metrics: dict[str, float | int | str | None] = {
        "aligned_bars": len(frame),
        "beta": beta,
        "beta_raw": beta_raw,
        "beta_bars": beta_bars,
        "benchmark_variance": benchmark_variance if np.isfinite(benchmark_variance) else None,
        "benchmark_version": (
            f"btc{int(round(config.btc_weight * 100))}-"
            f"eth{int(round(config.eth_weight * 100))}-{config.interval}-v1"
        ),
    }
    if beta is None:
        missing.append(
            "zero_benchmark_variance"
            if beta_bars >= config.minimum_beta_bars
            else "minimum_beta_history"
        )
    else:
        metrics["residual_1d"] = _horizon_residual(frame, bars_1d, beta)
        metrics["residual_3d"] = _horizon_residual(frame, bars_3d, beta)
        capture = frame.dropna(subset=["target_return", "benchmark_return"]).tail(
            config.capture_window
        )
        up = capture.loc[capture["benchmark_return"] > 0]
        prior_threshold = (
            frame["benchmark_return"]
            .shift(1)
            .rolling(20, min_periods=8)
            .quantile(0.20)
        )
        capture_with_threshold = capture.join(prior_threshold.rename("down_threshold"))
        down = capture_with_threshold.loc[
            capture_with_threshold["benchmark_return"]
            < capture_with_threshold["down_threshold"]
        ]
        _capture_metrics(metrics, missing, up, down, beta, config)
        _drawdown_metrics(metrics, frame, beta, config)
        _bounce_metrics(metrics, missing, frame, beta, bounce_start_at, config)
        _trend_metrics(metrics, frame, beta, config)

    for name in _SCORE_WEIGHTS:
        if name not in metrics or metrics[name] is None or not np.isfinite(float(metrics[name])):
            metrics[name] = None
    failure_score, coverage, mask = build_relative_strength_score(metrics, config=config)
    if coverage < config.minimum_feature_coverage:
        missing.append("minimum_feature_coverage")
        failure_score = 0.0

    return RelativeStrengthFeatures(
        metrics=metrics,
        missing=tuple(dict.fromkeys(missing)),
        feature_mask=mask,
        feature_coverage=coverage,
        failure_score=failure_score,
        aligned_bars=len(frame),
        last_complete_close_time=frame["close_time"].iloc[-1],
    )


def build_relative_strength_score(
    metrics: Mapping[str, float | int | str | None],
    *,
    config: RelativeStrengthConfig | None = None,
) -> tuple[float, float, str]:
    """Build the frozen provisional score; calibrated code supplies train z-scores."""
    config = config or RelativeStrengthConfig()
    available = [
        name
        for name in _SCORE_WEIGHTS
        if metrics.get(name) is not None and np.isfinite(float(metrics[name]))
    ]
    total_weight = sum(abs(weight) for weight in _SCORE_WEIGHTS.values())
    available_weight = sum(abs(_SCORE_WEIGHTS[name]) for name in available)
    coverage = available_weight / total_weight if total_weight else 0.0
    if not available or coverage < config.minimum_feature_coverage:
        return 0.0, float(coverage), "insufficient-history"

    signed_total = sum(_SCORE_WEIGHTS[name] for name in available)
    strength = 0.0
    for name in available:
        scale = max(float(config.provisional_scales[name]), config.denominator_epsilon)
        z_value = float(np.clip(float(metrics[name]) / scale, -3.0, 3.0))
        strength += (_SCORE_WEIGHTS[name] / signed_total) * z_value
    failure_score = float(np.clip(-strength / 3.0, -1.0, 1.0))
    mask = "core-v1" if len(available) == len(_SCORE_WEIGHTS) else "partial-core-v1"
    return failure_score, float(coverage), mask


def _capture_metrics(
    metrics: dict[str, float | int | str | None],
    missing: list[str],
    up: pd.DataFrame,
    down: pd.DataFrame,
    beta: float,
    config: RelativeStrengthConfig,
) -> None:
    if len(up) < config.minimum_directional_bars:
        missing.append("minimum_up_bars")
        metrics.update({"up_capture": None, "up_residual": None})
    else:
        denominator = float(up["benchmark_return"].sum())
        metrics["up_capture"] = (
            float(up["target_return"].sum() / denominator)
            if abs(denominator) > config.denominator_epsilon
            else None
        )
        metrics["up_residual"] = float(
            (up["target_return"] - beta * up["benchmark_return"]).median()
        )

    if len(down) < config.minimum_directional_bars:
        missing.append("minimum_down_bars")
        metrics.update({"down_capture": None, "down_residual": None})
    else:
        denominator = float(down["benchmark_return"].sum())
        metrics["down_capture"] = (
            float(down["target_return"].sum() / denominator)
            if abs(denominator) > config.denominator_epsilon
            else None
        )
        metrics["down_residual"] = float(
            (down["target_return"] - beta * down["benchmark_return"]).median()
        )


def _drawdown_metrics(
    metrics: dict[str, float | int | str | None],
    frame: pd.DataFrame,
    beta: float,
    config: RelativeStrengthConfig,
) -> None:
    window = frame.tail(config.drawdown_window)
    coin_drawdown = float(window["target_close"].iloc[-1] / window["target_close"].max() - 1.0)
    benchmark_drawdown = float(
        window["benchmark_wealth"].iloc[-1] / window["benchmark_wealth"].max() - 1.0
    )
    metrics["coin_drawdown"] = coin_drawdown
    metrics["benchmark_drawdown"] = benchmark_drawdown
    metrics["drawdown_resilience"] = coin_drawdown - beta * benchmark_drawdown


def _bounce_metrics(
    metrics: dict[str, float | int | str | None],
    missing: list[str],
    frame: pd.DataFrame,
    beta: float,
    bounce_start_at: datetime | pd.Timestamp | None,
    config: RelativeStrengthConfig,
) -> None:
    if bounce_start_at is None:
        metrics.update({"bounce_residual": None, "bounce_capture": None})
        missing.append("bounce_anchor_missing")
        return
    anchor_at = pd.Timestamp(bounce_start_at)
    anchor_at = anchor_at.tz_localize("UTC") if anchor_at.tzinfo is None else anchor_at.tz_convert("UTC")
    anchors = frame.loc[frame["close_time"] <= anchor_at]
    if anchors.empty:
        metrics.update({"bounce_residual": None, "bounce_capture": None})
        missing.append("bounce_anchor_missing")
        return
    anchor = anchors.iloc[-1]
    current = frame.iloc[-1]
    coin_bounce = log(float(current["target_close"]) / float(anchor["target_close"]))
    benchmark_bounce = log(
        float(current["benchmark_wealth"]) / float(anchor["benchmark_wealth"])
    )
    expected = beta * benchmark_bounce
    metrics["coin_bounce"] = coin_bounce
    metrics["benchmark_bounce"] = benchmark_bounce
    metrics["bounce_residual"] = coin_bounce - expected
    metrics["bounce_capture"] = (
        coin_bounce / expected
        if expected > config.denominator_epsilon
        else None
    )


def _trend_metrics(
    metrics: dict[str, float | int | str | None],
    frame: pd.DataFrame,
    beta: float,
    config: RelativeStrengthConfig,
) -> None:
    window = frame.tail(max(config.trend_slow_span, 2)).copy()
    relative_log = (
        np.log(window["target_close"] / window["target_close"].iloc[0])
        - beta
        * np.log(window["benchmark_wealth"] / window["benchmark_wealth"].iloc[0])
    )
    fast = relative_log.ewm(span=config.trend_fast_span, adjust=False).mean().iloc[-1]
    slow = relative_log.ewm(span=config.trend_slow_span, adjust=False).mean().iloc[-1]
    metrics["relative_trend"] = exp(float(fast - slow)) - 1.0
    if len(relative_log) >= 2:
        metrics["relative_slope"] = float(
            np.polyfit(np.arange(len(relative_log), dtype=float), relative_log, 1)[0]
        )
    else:
        metrics["relative_slope"] = None


def _horizon_residual(frame: pd.DataFrame, bars: int, beta: float) -> float | None:
    returns = frame.dropna(subset=["target_return", "benchmark_return"])
    if len(returns) < bars:
        return None
    window = returns.tail(bars)
    return float(window["target_return"].sum() - beta * window["benchmark_return"].sum())


def _bars_for_duration(duration: str, interval: str) -> int:
    duration_seconds = _interval_seconds(duration)
    interval_seconds = _interval_seconds(interval)
    return max(1, int(round(duration_seconds / interval_seconds)))


def _interval_seconds(interval: str) -> int:
    value = interval.strip()
    unit = value[-1]
    amount = int(value[:-1])
    multipliers = {"m": 60, "h": 3_600, "d": 86_400, "w": 604_800}
    if unit not in multipliers:
        raise ValueError(f"Unsupported interval: {interval}")
    return amount * multipliers[unit]


compute_relative_strength = compute_relative_strength_features
fit_beta = estimate_beta

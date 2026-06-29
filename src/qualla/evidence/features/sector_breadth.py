from __future__ import annotations

"""Leave-one-out sector residual and breadth calculations.

All inputs are frozen candle and universe records.  The target is excluded from
the sector factor by construction, preventing mechanical self-correlation.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Mapping

import numpy as np
import pandas as pd

from .relative_strength import normalize_candle_frame


@dataclass(frozen=True)
class SectorBreadthConfig:
    interval: str = "4h"
    btc_weight: float = 0.70
    eth_weight: float = 0.30
    residual_1d_bars: int | None = None
    residual_3d_bars: int | None = None
    beta_window_bars: int = 90
    minimum_beta_bars: int = 45
    minimum_peers_for_benchmark: int = 4
    minimum_effective_peer_count: float = 3.0
    maximum_peer_weight: float = 0.25
    weight_floor: float = 2_000_000.0
    beta_epsilon: float = 1e-12
    smoothing_alpha: float = 2.0
    smoothing_beta: float = 2.0
    trend_ema_bars: int = 20
    trend_slope_bars: int = 18
    breadth_change_bars: int = 6
    minimum_feature_coverage: float = 0.70
    provisional_scales: Mapping[str, float] = field(
        default_factory=lambda: {
            "sector_residual_1d": 0.04,
            "sector_residual_3d": 0.08,
            "sector_residual_bounce": 0.06,
            "sector_factor_1d": 0.03,
            "sector_factor_3d": 0.06,
            "residual_breadth_3d_centered": 0.25,
            "bounce_breadth_centered": 0.25,
            "breadth_change": 0.25,
        }
    )


@dataclass(frozen=True)
class SectorFactorResult:
    raw_return: pd.Series
    factor: pd.Series
    beta: float | None
    peer_count: pd.Series
    effective_peer_count: pd.Series
    maximum_weight: float


@dataclass(frozen=True)
class TargetResidualResult:
    residual: pd.Series
    market_beta: float | None
    sector_loading: float | None


@dataclass(frozen=True)
class SectorBreadthFeatures:
    metrics: Mapping[str, float | int | str | None]
    missing: tuple[str, ...]
    feature_mask: str
    feature_coverage: float
    failure_score: float
    last_complete_close_time: pd.Timestamp | None
    peer_symbols: tuple[str, ...]


_SCORE_WEIGHTS: Mapping[str, float] = {
    "sector_residual_1d": 0.20,
    "sector_residual_3d": 0.25,
    "sector_residual_bounce": 0.15,
    "sector_factor_1d": 0.10,
    "sector_factor_3d": 0.10,
    "residual_breadth_3d_centered": 0.10,
    "bounce_breadth_centered": 0.05,
    "breadth_change": 0.05,
}


def compute_capped_sqrt_weights(
    peer_notional: Mapping[str, float] | pd.Series,
    *,
    weight_floor: float = 2_000_000.0,
    maximum_weight: float = 0.25,
) -> pd.Series:
    """Capped square-root notional weights with deterministic re-normalization."""
    values = pd.Series(peer_notional, dtype=float).replace([np.inf, -np.inf], np.nan).fillna(weight_floor)
    values = values.clip(lower=weight_floor)
    raw = np.sqrt(values)
    weights = raw / raw.sum() if raw.sum() > 0 else pd.Series(1.0 / len(raw), index=raw.index)
    # Repeatedly lock capped peers then renormalize the remaining free peers.
    for _ in range(len(weights) + 1):
        capped = weights > maximum_weight + 1e-12
        if not capped.any():
            break
        capped_count = int(capped.sum())
        if capped_count * maximum_weight >= 1.0 - 1e-12:
            # A valid policy must leave room for at least four peers; equal
            # weights are the least concentrated feasible choice here.
            return pd.Series(1.0 / len(weights), index=weights.index)
        remainder = 1.0 - capped_count * maximum_weight
        free = ~capped
        weights.loc[capped] = maximum_weight
        free_sum = raw.loc[free].sum()
        weights.loc[free] = raw.loc[free] / free_sum * remainder if free_sum > 0 else remainder / free.sum()
    return weights / weights.sum()


def compute_sector_factor(
    peer_returns: pd.DataFrame,
    market_returns: pd.Series,
    peer_weights: pd.Series,
    fit_mask: pd.Series,
    *,
    minimum_peers: int = 4,
    minimum_effective_peer_count: float = 3.0,
    minimum_fit_bars: int = 2,
    beta_epsilon: float = 1e-12,
) -> SectorFactorResult:
    """Construct leave-one-out raw sector returns and their market-neutral factor."""
    returns = peer_returns.reindex(columns=peer_weights.index).copy()
    raw = pd.Series(index=returns.index, dtype=float)
    counts = pd.Series(index=returns.index, dtype=float)
    effective = pd.Series(index=returns.index, dtype=float)
    for timestamp, row in returns.iterrows():
        valid = row.dropna().index
        if len(valid) < minimum_peers:
            raw.loc[timestamp] = np.nan
            counts.loc[timestamp] = len(valid)
            effective.loc[timestamp] = 0.0
            continue
        weights = peer_weights.loc[valid]
        weights = weights / weights.sum()
        effective_count = float(1.0 / np.square(weights).sum())
        counts.loc[timestamp] = len(valid)
        effective.loc[timestamp] = effective_count
        raw.loc[timestamp] = float(np.dot(row.loc[valid].to_numpy(dtype=float), weights.to_numpy(dtype=float))) if effective_count >= minimum_effective_peer_count else np.nan
    paired = pd.concat([raw.rename("sector"), market_returns.rename("market"), fit_mask.rename("fit")], axis=1).dropna()
    paired = paired.loc[paired["fit"].astype(bool)]
    beta = _beta(paired["sector"], paired["market"], beta_epsilon, minimum_fit_bars)
    factor = raw - beta * market_returns if beta is not None else pd.Series(np.nan, index=raw.index)
    return SectorFactorResult(
        raw_return=raw,
        factor=factor,
        beta=beta,
        peer_count=counts,
        effective_peer_count=effective,
        maximum_weight=float(peer_weights.max()) if not peer_weights.empty else 0.0,
    )


def compute_target_sector_residual(
    target_returns: pd.Series,
    market_returns: pd.Series,
    sector_factor: pd.Series,
    fit_mask: pd.Series,
    *,
    beta_epsilon: float = 1e-12,
    minimum_fit_bars: int = 2,
) -> TargetResidualResult:
    """Staged market then sector residualization fitted only on `fit_mask`."""
    fit = pd.concat(
        [target_returns.rename("target"), market_returns.rename("market"), sector_factor.rename("sector"), fit_mask.rename("fit")], axis=1
    ).dropna()
    fit = fit.loc[fit["fit"].astype(bool)]
    market_beta = _beta(fit["target"], fit["market"], beta_epsilon, minimum_fit_bars)
    if market_beta is None:
        return TargetResidualResult(pd.Series(np.nan, index=target_returns.index), None, None)
    target_market_residual = target_returns - market_beta * market_returns
    sector_loading = _beta(target_market_residual.loc[fit.index], sector_factor.loc[fit.index], beta_epsilon, minimum_fit_bars)
    if sector_loading is None:
        return TargetResidualResult(pd.Series(np.nan, index=target_returns.index), market_beta, None)
    residual = target_market_residual - sector_loading * sector_factor
    return TargetResidualResult(residual=residual, market_beta=market_beta, sector_loading=sector_loading)


def compute_breadth(
    peer_returns: pd.DataFrame,
    peer_market_residuals: pd.DataFrame,
    peer_closes: pd.DataFrame,
    *,
    bars_1d: int,
    bars_3d: int,
    bounce_start_at: datetime | pd.Timestamp | None,
    alpha: float = 2.0,
    beta: float = 2.0,
    trend_ema_bars: int = 20,
    trend_slope_bars: int = 18,
    change_bars: int = 6,
) -> dict[str, float | int | None]:
    """Compute raw, market-residual, trend, and smoothed breadth metrics."""
    out: dict[str, float | int | None] = {}
    for bars, label in ((bars_1d, "1d"), (bars_3d, "3d")):
        raw = _peer_horizon(peer_returns, bars)
        residual = _peer_horizon(peer_market_residuals, bars)
        out.update(_breadth_counts(raw, f"advance_breadth_{label}", f"decline_breadth_{label}"))
        positive = residual.dropna()
        out[f"residual_breadth_{label}"] = float((positive > 0).mean()) if not positive.empty else None
        out[f"smoothed_residual_breadth_{label}"] = _smoothed_fraction(int((positive > 0).sum()), len(positive), alpha, beta) if not positive.empty else None
        out[f"peer_residual_dispersion_{label}"] = _mad_scale(positive) if not positive.empty else None
    if bounce_start_at is not None:
        anchor = _utc(bounce_start_at)
        returns = peer_returns.loc[peer_returns.index > anchor].sum(min_count=1)
        residual = peer_market_residuals.loc[peer_market_residuals.index > anchor].sum(min_count=1)
        out.update(_breadth_counts(returns, "advance_breadth_bounce", "decline_breadth_bounce"))
        valid = residual.dropna()
        out["bounce_breadth"] = float((valid > 0).mean()) if not valid.empty else None
        out["smoothed_bounce_breadth"] = _smoothed_fraction(int((valid > 0).sum()), len(valid), alpha, beta) if not valid.empty else None
        out["median_peer_bounce_residual"] = float(valid.median()) if not valid.empty else None
    else:
        out.update({"advance_breadth_bounce": None, "decline_breadth_bounce": None, "bounce_breadth": None, "smoothed_bounce_breadth": None, "median_peer_bounce_residual": None})
    latest_residual = _peer_horizon(peer_market_residuals, change_bars)
    previous = peer_market_residuals.iloc[-2 * change_bars:-change_bars].sum(min_count=change_bars)
    now = latest_residual.dropna()
    prior = previous.dropna()
    out["residual_breadth_now"] = float((now > 0).mean()) if not now.empty else None
    out["residual_breadth_prior"] = float((prior > 0).mean()) if not prior.empty else None
    out["breadth_change"] = None if out["residual_breadth_now"] is None or out["residual_breadth_prior"] is None else float(out["residual_breadth_now"] - out["residual_breadth_prior"])
    ema_valid: list[bool] = []
    slope_valid: list[bool] = []
    for symbol in peer_closes.columns:
        closes = peer_closes[symbol].dropna()
        if len(closes) >= trend_ema_bars:
            ema = closes.iloc[-trend_ema_bars:].ewm(span=trend_ema_bars, adjust=False).mean().iloc[-1]
            ema_valid.append(bool(closes.iloc[-1] > ema))
        if len(closes) >= trend_slope_bars:
            slope = np.polyfit(np.arange(trend_slope_bars, dtype=float), np.log(closes.iloc[-trend_slope_bars:].to_numpy(dtype=float)), 1)[0]
            slope_valid.append(bool(slope > 0))
    out["above_ema_20_breadth"] = float(np.mean(ema_valid)) if ema_valid else None
    out["positive_slope_breadth"] = float(np.mean(slope_valid)) if slope_valid else None
    composite_components = (
        ("smoothed_residual_breadth_3d", 0.45), ("smoothed_residual_breadth_1d", 0.20),
        ("above_ema_20_breadth", 0.20), ("positive_slope_breadth", 0.15),
    )
    available = [(name, weight) for name, weight in composite_components if out.get(name) is not None]
    available_weight = sum(weight for _, weight in available)
    out["breadth_composite"] = sum(float(out[name]) * weight for name, weight in available) / available_weight if available_weight >= 0.70 else None
    return out


def compute_sector_breadth_features(
    candles_by_symbol: Mapping[str, Any],
    universe: Any,
    *,
    target_symbol: str,
    evaluation_at: datetime | pd.Timestamp,
    bounce_start_at: datetime | pd.Timestamp | None = None,
    feature_freeze_at: datetime | pd.Timestamp | None = None,
    config: SectorBreadthConfig | None = None,
) -> SectorBreadthFeatures:
    config = config or SectorBreadthConfig()
    cutoff = _utc(evaluation_at)
    universe_frame = _as_frame(universe)
    if universe_frame.empty:
        return SectorBreadthFeatures({}, ("sector_universe_missing",), "insufficient-v1", 0.0, 0.0, None, ())
    universe_frame = _normalize_universe(universe_frame)
    target_row = universe_frame.loc[universe_frame["coin"].str.upper() == target_symbol.upper()]
    if target_row.empty or not target_row.iloc[-1]["sector_id"]:
        return SectorBreadthFeatures({}, ("target_sector_missing",), "insufficient-v1", 0.0, 0.0, None, ())
    sector_id = str(target_row.iloc[-1]["sector_id"])
    peers = universe_frame.loc[
        (universe_frame["sector_id"] == sector_id)
        & (universe_frame["coin"].str.upper() != target_symbol.upper())
        & ~universe_frame["coin"].str.upper().isin({"BTC", "ETH"})
        & universe_frame["is_eligible"]
    ].copy().sort_values("coin", kind="mergesort")
    peer_symbols = tuple(peers["coin"].astype(str))
    if len(peer_symbols) < config.minimum_peers_for_benchmark:
        return SectorBreadthFeatures({"sector_id": sector_id, "peer_count": len(peer_symbols)}, ("minimum_sector_peers",), "insufficient-v1", 0.0, 0.0, None, peer_symbols)

    normalized: dict[str, pd.DataFrame] = {}
    for symbol in (target_symbol, "BTC", "ETH", *peer_symbols):
        value = _symbol_candles(candles_by_symbol, symbol)
        if value is None:
            continue
        frame = normalize_candle_frame(_as_frame(value), evaluation_at=cutoff, feature_freeze_at=feature_freeze_at)
        if not frame.empty:
            normalized[symbol.upper()] = frame[["close_time", "close"]].rename(columns={"close": symbol.upper()})
    required = {target_symbol.upper(), "BTC", "ETH"}
    if not required.issubset(normalized):
        return SectorBreadthFeatures({"sector_id": sector_id}, ("target_or_market_candles_missing",), "insufficient-v1", 0.0, 0.0, None, peer_symbols)
    peer_symbols = tuple(symbol for symbol in peer_symbols if symbol.upper() in normalized)
    if len(peer_symbols) < config.minimum_peers_for_benchmark:
        return SectorBreadthFeatures({"sector_id": sector_id, "peer_count": len(peer_symbols)}, ("peer_candles_missing",), "insufficient-v1", 0.0, 0.0, None, peer_symbols)

    core = normalized[target_symbol.upper()].merge(normalized["BTC"], on="close_time", how="inner").merge(normalized["ETH"], on="close_time", how="inner")
    core = core.sort_values("close_time", kind="mergesort").set_index("close_time")
    if len(core) < 3:
        return SectorBreadthFeatures({"sector_id": sector_id}, ("aligned_market_history_missing",), "insufficient-v1", 0.0, 0.0, None, peer_symbols)
    peer_closes = pd.DataFrame(index=core.index)
    for symbol in peer_symbols:
        series = normalized[symbol.upper()].set_index("close_time")[symbol.upper()]
        peer_closes[symbol] = series.reindex(core.index)
    target_close = core[target_symbol.upper()]
    target_return = np.log(target_close).diff()
    market_return = config.btc_weight * np.log(core["BTC"]).diff() + config.eth_weight * np.log(core["ETH"]).diff()
    peer_returns = np.log(peer_closes).diff()
    bars_1d = config.residual_1d_bars or max(1, round(86_400 / _interval_seconds(config.interval)))
    bars_3d = config.residual_3d_bars or max(1, round(3 * 86_400 / _interval_seconds(config.interval)))
    fit_end = len(core) - bars_3d
    if bounce_start_at is not None:
        anchor = _utc(bounce_start_at)
        locations = np.flatnonzero(core.index <= anchor)
        if len(locations):
            fit_end = min(fit_end, int(locations[-1]))
    fit_start = max(1, fit_end - config.beta_window_bars)
    fit_mask = pd.Series(False, index=core.index)
    if fit_end > fit_start:
        fit_mask.iloc[fit_start:fit_end] = True
    weights = compute_capped_sqrt_weights(
        peers.set_index("coin")["lagged_notional"].reindex(peer_symbols),
        weight_floor=config.weight_floor,
        maximum_weight=config.maximum_peer_weight,
    )
    factor = compute_sector_factor(peer_returns, market_return, weights, fit_mask, minimum_peers=config.minimum_peers_for_benchmark, minimum_effective_peer_count=config.minimum_effective_peer_count, beta_epsilon=config.beta_epsilon, minimum_fit_bars=config.minimum_beta_bars)
    residual = compute_target_sector_residual(target_return, market_return, factor.factor, fit_mask, beta_epsilon=config.beta_epsilon, minimum_fit_bars=config.minimum_beta_bars)
    peer_betas: dict[str, float] = {}
    peer_market_residuals = pd.DataFrame(index=peer_returns.index)
    for symbol in peer_symbols:
        beta = _beta(peer_returns.loc[fit_mask, symbol], market_return.loc[fit_mask], config.beta_epsilon, config.minimum_beta_bars)
        if beta is not None:
            peer_betas[symbol] = beta
            peer_market_residuals[symbol] = peer_returns[symbol] - beta * market_return
        else:
            peer_market_residuals[symbol] = np.nan
    breadth = compute_breadth(peer_returns, peer_market_residuals, peer_closes, bars_1d=bars_1d, bars_3d=bars_3d, bounce_start_at=bounce_start_at, alpha=config.smoothing_alpha, beta=config.smoothing_beta, trend_ema_bars=config.trend_ema_bars, trend_slope_bars=config.trend_slope_bars, change_bars=config.breadth_change_bars)
    metrics: dict[str, float | int | str | None] = {
        "sector_id": sector_id, "effective_sector_id": sector_id,
        "peer_count": len(peer_symbols), "peer_effective_count": float(1.0 / np.square(weights).sum()),
        "peer_weight_maximum": float(weights.max()), "sector_market_beta": factor.beta,
        "target_market_beta": residual.market_beta, "target_sector_loading": residual.sector_loading,
        "fit_bar_count": int(fit_mask.sum()), "sector_factor_1d": _horizon_sum(factor.factor, bars_1d),
        "sector_factor_3d": _horizon_sum(factor.factor, bars_3d), "sector_residual_1d": _horizon_sum(residual.residual, bars_1d),
        "sector_residual_3d": _horizon_sum(residual.residual, bars_3d),
        "sector_factor_bounce": _bounce_sum(factor.factor, bounce_start_at),
        "sector_residual_bounce": _bounce_sum(residual.residual, bounce_start_at),
        "market_return_1d": _horizon_sum(market_return, bars_1d), "target_return_1d": _horizon_sum(target_return, bars_1d),
    }
    metrics.update(breadth)
    metrics["residual_breadth_3d_centered"] = None if metrics.get("residual_breadth_3d") is None else float(metrics["residual_breadth_3d"] - 0.5)
    metrics["bounce_breadth_centered"] = None if metrics.get("bounce_breadth") is None else float(metrics["bounce_breadth"] - 0.5)
    missing: list[str] = []
    if bounce_start_at is None:
        missing.append("bounce_anchor_missing")
    if factor.beta is None:
        missing.append("sector_beta_history_insufficient")
    if residual.market_beta is None or residual.sector_loading is None:
        missing.append("target_beta_history_insufficient")
    if metrics["sector_residual_1d"] is None or metrics["sector_residual_3d"] is None:
        missing.append("residual_horizon_missing")
    failure_score, coverage, mask = build_sector_breadth_score(metrics, config=config)
    if coverage < config.minimum_feature_coverage or residual.sector_loading is None:
        failure_score = 0.0
        mask = "insufficient-v1"
        missing.append("minimum_feature_coverage")
    metrics["feature_coverage"] = coverage
    return SectorBreadthFeatures(metrics, tuple(dict.fromkeys(missing)), mask, coverage, failure_score, core.index[-1], peer_symbols)


def build_sector_breadth_score(metrics: Mapping[str, Any], *, config: SectorBreadthConfig | None = None) -> tuple[float, float, str]:
    config = config or SectorBreadthConfig()
    available = [name for name in _SCORE_WEIGHTS if _finite(metrics.get(name)) is not None]
    total = sum(abs(weight) for weight in _SCORE_WEIGHTS.values())
    available_weight = sum(abs(_SCORE_WEIGHTS[name]) for name in available)
    coverage = available_weight / total if total else 0.0
    if not available or coverage < config.minimum_feature_coverage:
        return 0.0, float(coverage), "insufficient-v1"
    target_names = ("sector_residual_1d", "sector_residual_3d", "sector_residual_bounce")
    context_names = tuple(name for name in _SCORE_WEIGHTS if name not in target_names)
    target_strength = _weighted_scaled_mean(metrics, target_names, config)
    context_strength = _weighted_scaled_mean(metrics, context_names, config)
    if target_strength is not None and context_strength is not None and abs(target_strength) > 1e-12:
        # Peer context is confirming evidence only when interpreted against the
        # target's own residual. A strong sector with a lagging target is
        # failure-supportive; the same strong sector with a participating target
        # is hold/pump-supportive.
        strength = 0.75 * target_strength + 0.25 * float(np.sign(target_strength) * abs(context_strength))
    else:
        strength = _weighted_scaled_mean(metrics, tuple(available), config) or 0.0
    return float(np.clip(-strength / 3.0, -1.0, 1.0)), float(coverage), "sector-breadth-v1" if len(available) == len(_SCORE_WEIGHTS) else "sector-breadth-partial-v1"


def _weighted_scaled_mean(metrics: Mapping[str, Any], names: tuple[str, ...], config: SectorBreadthConfig) -> float | None:
    available = [name for name in names if _finite(metrics.get(name)) is not None]
    if not available:
        return None
    denominator = sum(_SCORE_WEIGHTS[name] for name in available)
    if denominator <= 0:
        return None
    strength = 0.0
    for name in available:
        scale = max(float(config.provisional_scales[name]), 1e-12)
        strength += _SCORE_WEIGHTS[name] / denominator * float(np.clip(float(metrics[name]) / scale, -3.0, 3.0))
    return float(strength)


def _beta(target: pd.Series, benchmark: pd.Series, epsilon: float, minimum_bars: int = 2) -> float | None:
    paired = pd.concat([target.rename("target"), benchmark.rename("benchmark")], axis=1).dropna()
    if len(paired) < minimum_bars:
        return None
    variance = float(np.var(paired["benchmark"].to_numpy(dtype=float), ddof=0))
    covariance = float(np.mean((paired["target"] - paired["target"].mean()) * (paired["benchmark"] - paired["benchmark"].mean())))
    return float(np.clip(covariance / max(variance, epsilon), 0.0, 3.0))


def _peer_horizon(frame: pd.DataFrame, bars: int) -> pd.Series:
    if len(frame) < bars:
        return pd.Series(dtype=float)
    return frame.tail(bars).sum(min_count=bars)


def _breadth_counts(values: pd.Series, advance_key: str, decline_key: str) -> dict[str, float | int | None]:
    valid = values.dropna()
    if valid.empty:
        return {advance_key: None, decline_key: None, advance_key.replace("advance", "unchanged_count"): None}
    return {
        advance_key: float((valid > 0).mean()), decline_key: float((valid < 0).mean()),
        advance_key.replace("advance", "unchanged_count"): int((valid.abs() <= 1e-12).sum()),
    }


def _smoothed_fraction(positive: int, total: int, alpha: float, beta: float) -> float | None:
    return (positive + alpha) / (total + alpha + beta) if total > 0 else None


def _mad_scale(values: pd.Series) -> float | None:
    if values.empty:
        return None
    median = float(values.median())
    return 1.4826 * float((values - median).abs().median())


def _horizon_sum(values: pd.Series, bars: int) -> float | None:
    window = values.dropna().tail(bars)
    return float(window.sum()) if len(window) >= bars else None


def _bounce_sum(values: pd.Series, bounce_start_at: datetime | pd.Timestamp | None) -> float | None:
    if bounce_start_at is None:
        return None
    window = values.loc[values.index > _utc(bounce_start_at)].dropna()
    return float(window.sum()) if not window.empty else None


def _normalize_universe(frame: pd.DataFrame) -> pd.DataFrame:
    aliases = {"symbol": "coin", "asset": "coin", "sector": "sector_id", "day_notional_volume": "lagged_notional", "notional": "lagged_notional"}
    frame = frame.rename(columns={key: value for key, value in aliases.items() if key in frame and value not in frame})
    if "coin" not in frame or "sector_id" not in frame:
        raise ValueError("universe requires coin and sector_id")
    frame["coin"] = frame["coin"].astype(str)
    frame["sector_id"] = frame["sector_id"].where(frame["sector_id"].notna(), None)
    frame["is_eligible"] = frame["is_eligible"].fillna(True).astype(bool) if "is_eligible" in frame else True
    frame["lagged_notional"] = pd.to_numeric(frame.get("lagged_notional", 2_000_000.0), errors="coerce").fillna(2_000_000.0)
    return frame


def _symbol_candles(candles_by_symbol: Mapping[str, Any], symbol: str) -> Any | None:
    for candidate in (symbol, symbol.upper(), symbol.lower()):
        if candidate in candles_by_symbol:
            return candles_by_symbol[candidate]
    return None


def _as_frame(value: Any) -> pd.DataFrame:
    if isinstance(value, pd.DataFrame):
        return value.copy(deep=True)
    if isinstance(value, Mapping):
        return pd.DataFrame([dict(value)])
    if isinstance(value, (tuple, list)):
        return pd.DataFrame(list(value))
    rows = getattr(value, "rows", None)
    return pd.DataFrame(list(rows)) if isinstance(rows, (tuple, list)) else pd.DataFrame()


def _utc(value: datetime | pd.Timestamp) -> pd.Timestamp:
    stamp = pd.Timestamp(value)
    return stamp.tz_localize("UTC") if stamp.tzinfo is None else stamp.tz_convert("UTC")


def _interval_seconds(interval: str) -> int:
    multipliers = {"m": 60, "h": 3600, "d": 86400}
    return int(interval[:-1]) * multipliers[interval[-1]]


def _finite(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if np.isfinite(number) else None


compute_sector_breadth = compute_sector_breadth_features

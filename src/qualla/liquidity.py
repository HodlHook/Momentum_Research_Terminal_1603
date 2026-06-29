from __future__ import annotations

import math

import pandas as pd

from .config import LiquidityConfig


def annotate_liquidity(df: pd.DataFrame, config: LiquidityConfig = LiquidityConfig()) -> pd.DataFrame:
    if df.empty:
        return df
    result = df.copy()
    if "open_interest_notional" not in result.columns and {"openInterest", "markPx"}.issubset(result.columns):
        result["open_interest_notional"] = (
            pd.to_numeric(result["openInterest"], errors="coerce")
            * pd.to_numeric(result["markPx"], errors="coerce")
        )
    for column in ["dayNtlVlm", "openInterest", "open_interest_notional", "impact_spread_bps", "funding"]:
        if column in result.columns:
            result[column] = pd.to_numeric(result[column], errors="coerce")
    result["liquidity_score"] = result.apply(lambda row: liquidity_score(row, config), axis=1)
    result["passes_liquidity"] = result.apply(lambda row: passes_liquidity(row, config), axis=1)
    return result


def passes_liquidity(row: pd.Series, config: LiquidityConfig = LiquidityConfig()) -> bool:
    volume = float(row.get("dayNtlVlm") or 0.0)
    open_interest = float(row.get("open_interest_notional") or row.get("openInterest") or 0.0)
    spread = row.get("impact_spread_bps")
    spread_ok = pd.isna(spread) or float(spread) <= config.max_impact_spread_bps
    return (
        volume >= config.min_day_notional_volume
        and open_interest >= config.min_open_interest_notional
        and spread_ok
    )


def liquidity_score(row: pd.Series, config: LiquidityConfig = LiquidityConfig()) -> float:
    volume = max(float(row.get("dayNtlVlm") or 0.0), 1.0)
    open_interest = max(float(row.get("open_interest_notional") or row.get("openInterest") or 0.0), 1.0)
    spread = row.get("impact_spread_bps")
    volume_score = min(math.log10(volume / config.min_day_notional_volume + 1.0), 2.0) / 2.0
    oi_score = min(math.log10(open_interest / config.min_open_interest_notional + 1.0), 2.0) / 2.0
    if pd.isna(spread):
        spread_score = 0.75
    else:
        spread_score = max(0.0, 1.0 - float(spread) / max(config.max_impact_spread_bps, 1.0))
    return round(100.0 * (0.45 * volume_score + 0.35 * oi_score + 0.20 * spread_score), 2)

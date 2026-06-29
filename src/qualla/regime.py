from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class RegimeConfig:
    fast_ma: int = 10
    slow_ma: int = 20
    structure_lookback: int = 20


def classify_regime(
    btc: pd.DataFrame | None,
    eth: pd.DataFrame | None = None,
    config: RegimeConfig = RegimeConfig(),
) -> pd.DataFrame:
    frames = []
    for coin, df in [("BTC", btc), ("ETH", eth)]:
        if df is None or df.empty:
            continue
        frames.append(_coin_regime(df, coin, config))
    if not frames:
        return pd.DataFrame(columns=["time", "regime"])
    merged = frames[0]
    for frame in frames[1:]:
        merged = pd.merge_asof(
            merged.sort_values("time"),
            frame.sort_values("time"),
            on="time",
            direction="nearest",
            tolerance=pd.Timedelta("36h"),
        )
    regime_columns = [column for column in merged.columns if column.endswith("_regime")]
    merged["regime"] = merged[regime_columns].apply(_combine_regimes, axis=1)
    return merged[["time", "regime"]].sort_values("time")


def regime_at(regimes: pd.DataFrame, timestamp: pd.Timestamp) -> str:
    if regimes.empty:
        return "unknown"
    ts = pd.Timestamp(timestamp)
    if ts.tzinfo is None:
        ts = ts.tz_localize("UTC")
    rows = regimes[regimes["time"] <= ts]
    if rows.empty:
        return "unknown"
    return str(rows.iloc[-1]["regime"])


def _coin_regime(df: pd.DataFrame, coin: str, config: RegimeConfig) -> pd.DataFrame:
    data = df.copy().sort_values("time")
    close = pd.to_numeric(data["close"], errors="coerce")
    fast = close.rolling(config.fast_ma).mean()
    slow = close.rolling(config.slow_ma).mean()
    previous = close.shift(config.structure_lookback)
    bull = (close > fast) & (fast > slow) & (close > previous)
    bear = (close < fast) & (fast < slow) & (close < previous)
    data[f"{coin}_regime"] = "sideways"
    data.loc[bull, f"{coin}_regime"] = "bull"
    data.loc[bear, f"{coin}_regime"] = "bear"
    return data[["time", f"{coin}_regime"]]


def _combine_regimes(values: pd.Series) -> str:
    regimes = {str(value) for value in values.dropna()}
    if "bull" in regimes:
        return "bull"
    if "bear" in regimes:
        return "bear"
    if "sideways" in regimes:
        return "sideways"
    return "unknown"

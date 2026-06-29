from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal

import numpy as np
import pandas as pd

from .config import SignalConfig

Side = Literal["long", "short"]


@dataclass(frozen=True)
class SetupCandidate:
    coin: str
    side: Side
    setup_score: float
    trigger: float
    stop: float
    target: float
    risk_reward: float
    liquidity_score: float
    regime: str
    funding: float
    invalidation_reason: str
    signal_time: pd.Timestamp
    first_leg_start: pd.Timestamp
    first_leg_end: pd.Timestamp
    consolidation_start: pd.Timestamp
    consolidation_end: pd.Timestamp
    first_leg_return: float
    consolidation_bars: int
    level_touches: int
    occupancy: float
    adr_pct: float = 0.0
    ret_7d: float = 0.0
    ret_30d: float = 0.0
    ret_90d: float = 0.0

    def to_dict(self) -> dict[str, object]:
        values = asdict(self)
        for key in [
            "signal_time",
            "first_leg_start",
            "first_leg_end",
            "consolidation_start",
            "consolidation_end",
        ]:
            values[key] = pd.Timestamp(values[key]).isoformat()
        return values


def prepare_ohlcv(df: pd.DataFrame) -> pd.DataFrame:
    data = df.copy()
    if "time" not in data.columns:
        raise ValueError("OHLCV data must include a time column")
    data["time"] = pd.to_datetime(data["time"], utc=True)
    for column in ["open", "high", "low", "close", "volume"]:
        if column in data.columns:
            data[column] = pd.to_numeric(data[column], errors="coerce")
    data = data.dropna(subset=["time", "open", "high", "low", "close"])
    return data.sort_values("time").reset_index(drop=True)


def detect_historical_setups(
    df: pd.DataFrame,
    coin: str,
    side: Side,
    config: SignalConfig = SignalConfig(),
    liquidity_score: float = 0.0,
    funding: float = 0.0,
    regime_lookup: dict[pd.Timestamp, str] | None = None,
) -> list[SetupCandidate]:
    data = _with_indicators(prepare_ohlcv(df), config)
    arrays = _array_context(data)
    min_index = config.ma_slow - 1
    candidates: list[SetupCandidate] = []
    for end_idx in range(min_index, len(data)):
        at_index = _detect_at_index_fast(
            data,
            arrays,
            coin,
            side,
            end_idx,
            config,
            liquidity_score=liquidity_score,
            funding=funding,
            regime_lookup=regime_lookup,
        )
        if at_index:
            candidates.append(max(at_index, key=lambda candidate: candidate.setup_score))
    return _dedupe_candidates(candidates)


def detect_latest_setup(
    df: pd.DataFrame,
    coin: str,
    side: Side,
    config: SignalConfig = SignalConfig(),
    liquidity_score: float = 0.0,
    funding: float = 0.0,
    regime: str = "unknown",
) -> SetupCandidate | None:
    data = _with_indicators(prepare_ohlcv(df), config)
    if data.empty:
        return None
    arrays = _array_context(data)
    lookup = {pd.Timestamp(data.iloc[-1]["time"]): regime}
    candidates = _detect_at_index_fast(
        data,
        arrays,
        coin,
        side,
        len(data) - 1,
        config,
        liquidity_score=liquidity_score,
        funding=funding,
        regime_lookup=lookup,
    )
    if not candidates:
        return None
    return max(candidates, key=lambda candidate: candidate.setup_score)


def invalid_scan_row(
    coin: str,
    side: Side,
    reason: str,
    liquidity_score: float = 0.0,
    regime: str = "unknown",
    funding: float = 0.0,
) -> dict[str, object]:
    return {
        "coin": coin,
        "side": side,
        "setup_score": 0.0,
        "trigger": None,
        "stop": None,
        "target": None,
        "risk_reward": None,
        "liquidity_score": liquidity_score,
        "regime": regime,
        "funding": funding,
        "invalidation_reason": reason,
    }


def _with_indicators(df: pd.DataFrame, config: SignalConfig) -> pd.DataFrame:
    data = df.copy()
    data["ma_fast"] = data["close"].rolling(config.ma_fast).mean()
    data["ma_slow"] = data["close"].rolling(config.ma_slow).mean()
    data["adr_pct"] = (data["high"] / data["low"] - 1.0).rolling(20).mean()
    data["ret_7d"] = data["close"] / data["close"].shift(7) - 1.0
    data["ret_30d"] = data["close"] / data["close"].shift(30) - 1.0
    data["ret_90d"] = data["close"] / data["close"].shift(90) - 1.0
    return data


def _array_context(data: pd.DataFrame) -> dict[str, object]:
    return {
        "time": list(data["time"]),
        "high": data["high"].to_numpy(dtype=float),
        "low": data["low"].to_numpy(dtype=float),
        "close": data["close"].to_numpy(dtype=float),
        "ma_fast": data["ma_fast"].to_numpy(dtype=float),
        "ma_slow": data["ma_slow"].to_numpy(dtype=float),
        "adr_pct": data["adr_pct"].to_numpy(dtype=float),
        "ret_7d": data["ret_7d"].to_numpy(dtype=float),
        "ret_30d": data["ret_30d"].to_numpy(dtype=float),
        "ret_90d": data["ret_90d"].to_numpy(dtype=float),
    }


def _detect_at_index_fast(
    data: pd.DataFrame,
    arrays: dict[str, object],
    coin: str,
    side: Side,
    end_idx: int,
    config: SignalConfig,
    liquidity_score: float,
    funding: float,
    regime_lookup: dict[pd.Timestamp, str] | None,
) -> list[SetupCandidate]:
    ma_slow = arrays["ma_slow"]  # type: ignore[assignment]
    if end_idx <= 0 or not np.isfinite(ma_slow[end_idx]):  # type: ignore[index]
        return []
    found: list[SetupCandidate] = []
    for consolidation_bars in range(config.consolidation_min_bars, config.consolidation_max_bars + 1):
        cons_start_idx = end_idx - consolidation_bars + 1
        if cons_start_idx <= 0:
            continue
        for leg_bars in range(config.first_leg_min_bars, config.first_leg_max_bars + 1):
            leg_start_idx = cons_start_idx - leg_bars
            leg_end_idx = cons_start_idx - 1
            if leg_start_idx < 0:
                continue
            candidate = _candidate_from_indices(
                data,
                arrays,
                coin,
                side,
                leg_start_idx,
                leg_end_idx,
                cons_start_idx,
                end_idx,
                config,
                liquidity_score,
                funding,
                regime_lookup,
            )
            if candidate is not None:
                found.append(candidate)
    return found


def _candidate_from_indices(
    data: pd.DataFrame,
    arrays: dict[str, object],
    coin: str,
    side: Side,
    leg_start_idx: int,
    leg_end_idx: int,
    cons_start_idx: int,
    cons_end_idx: int,
    config: SignalConfig,
    liquidity_score: float,
    funding: float,
    regime_lookup: dict[pd.Timestamp, str] | None,
) -> SetupCandidate | None:
    time = arrays["time"]  # type: ignore[assignment]
    high_arr = arrays["high"]  # type: ignore[assignment]
    low_arr = arrays["low"]  # type: ignore[assignment]
    close_arr = arrays["close"]  # type: ignore[assignment]
    fast_arr = arrays["ma_fast"]  # type: ignore[assignment]
    slow_arr = arrays["ma_slow"]  # type: ignore[assignment]
    adr_arr = arrays["adr_pct"]  # type: ignore[assignment]
    ret_7d_arr = arrays["ret_7d"]  # type: ignore[assignment]
    ret_30d_arr = arrays["ret_30d"]  # type: ignore[assignment]
    ret_90d_arr = arrays["ret_90d"]  # type: ignore[assignment]

    leg_start_close = float(close_arr[leg_start_idx])  # type: ignore[index]
    leg_end_close = float(close_arr[leg_end_idx])  # type: ignore[index]
    if leg_start_close <= 0:
        return None
    first_leg_return = leg_end_close / leg_start_close - 1.0
    if side == "long" and first_leg_return < config.first_leg_min_move:
        return None
    if side == "short" and first_leg_return > -config.first_leg_min_move:
        return None

    adr_pct = _finite_float(adr_arr[cons_end_idx])  # type: ignore[index]
    ret_7d = _finite_float(ret_7d_arr[cons_end_idx])  # type: ignore[index]
    ret_30d = _finite_float(ret_30d_arr[cons_end_idx])  # type: ignore[index]
    ret_90d = _finite_float(ret_90d_arr[cons_end_idx])  # type: ignore[index]
    if adr_pct < config.min_adr_pct:
        return None
    if side == "long" and ret_30d < config.min_long_30d_return:
        return None
    if side == "short" and ret_30d > config.max_short_30d_return:
        return None

    fast = float(fast_arr[cons_end_idx])  # type: ignore[index]
    slow = float(slow_arr[cons_end_idx])  # type: ignore[index]
    if side == "long" and not fast > slow:
        return None
    if side == "short" and not fast < slow:
        return None

    cons_high = high_arr[cons_start_idx : cons_end_idx + 1]  # type: ignore[index]
    cons_low = low_arr[cons_start_idx : cons_end_idx + 1]  # type: ignore[index]
    cons_close = close_arr[cons_start_idx : cons_end_idx + 1]  # type: ignore[index]
    high = float(np.max(cons_high))
    low = float(np.min(cons_low))
    if high <= low:
        return None
    midpoint = low + (high - low) / 2.0
    if side == "long":
        occupancy = float(np.mean(cons_close >= midpoint))
        level = high
        touches = int(np.sum(cons_high >= level * (1.0 - config.touch_tolerance_pct)))
        stop = low
        trigger = level
        target = trigger * (1.0 + abs(first_leg_return))
        retracement = max(0.0, leg_end_close - low)
        leg_move = max(leg_end_close - leg_start_close, 1e-12)
    else:
        occupancy = float(np.mean(cons_close <= midpoint))
        level = low
        touches = int(np.sum(cons_low <= level * (1.0 + config.touch_tolerance_pct)))
        stop = high
        trigger = level
        target = trigger * (1.0 - abs(first_leg_return))
        retracement = max(0.0, high - leg_end_close)
        leg_move = max(leg_start_close - leg_end_close, 1e-12)

    if occupancy < config.consolidation_occupancy_min:
        return None
    if touches < config.min_level_touches:
        return None
    if retracement / leg_move > config.max_retracement_of_leg:
        return None

    risk = abs(trigger - stop)
    reward = abs(target - trigger)
    if risk <= 0 or reward <= 0:
        return None
    risk_reward = reward / risk
    if risk_reward <= 0 or risk_reward < config.min_risk_reward:
        return None

    signal_time = pd.Timestamp(time[cons_end_idx])  # type: ignore[index]
    regime = _lookup_regime(regime_lookup, signal_time)
    score = _score_setup(first_leg_return, occupancy, high, low, leg_move, touches, adr_pct, ret_30d, side, config)
    return SetupCandidate(
        coin=coin,
        side=side,
        setup_score=score,
        trigger=round(trigger, 10),
        stop=round(stop, 10),
        target=round(target, 10),
        risk_reward=round(risk_reward, 4),
        liquidity_score=liquidity_score,
        regime=regime,
        funding=funding,
        invalidation_reason="",
        signal_time=signal_time,
        first_leg_start=pd.Timestamp(time[leg_start_idx]),  # type: ignore[index]
        first_leg_end=pd.Timestamp(time[leg_end_idx]),  # type: ignore[index]
        consolidation_start=pd.Timestamp(time[cons_start_idx]),  # type: ignore[index]
        consolidation_end=pd.Timestamp(time[cons_end_idx]),  # type: ignore[index]
        first_leg_return=round(first_leg_return, 6),
        consolidation_bars=cons_end_idx - cons_start_idx + 1,
        level_touches=touches,
        occupancy=round(occupancy, 4),
        adr_pct=round(adr_pct, 6),
        ret_7d=round(ret_7d, 6),
        ret_30d=round(ret_30d, 6),
        ret_90d=round(ret_90d, 6),
    )


def _detect_at_index(
    data: pd.DataFrame,
    coin: str,
    side: Side,
    end_idx: int,
    config: SignalConfig,
    liquidity_score: float,
    funding: float,
    regime_lookup: dict[pd.Timestamp, str] | None,
) -> list[SetupCandidate]:
    found: list[SetupCandidate] = []
    if end_idx <= 0 or pd.isna(data.iloc[end_idx]["ma_slow"]):
        return found
    for consolidation_bars in range(config.consolidation_min_bars, config.consolidation_max_bars + 1):
        cons_start_idx = end_idx - consolidation_bars + 1
        cons_end_idx = end_idx
        if cons_start_idx <= 0:
            continue
        consolidation = data.iloc[cons_start_idx : cons_end_idx + 1]
        for leg_bars in range(config.first_leg_min_bars, config.first_leg_max_bars + 1):
            leg_start_idx = cons_start_idx - leg_bars
            leg_end_idx = cons_start_idx - 1
            if leg_start_idx < 0:
                continue
            first_leg = data.iloc[leg_start_idx : leg_end_idx + 1]
            candidate = _build_candidate(
                data,
                first_leg,
                consolidation,
                coin,
                side,
                config,
                liquidity_score,
                funding,
                regime_lookup,
            )
            if candidate is not None:
                found.append(candidate)
    return found


def _build_candidate(
    data: pd.DataFrame,
    first_leg: pd.DataFrame,
    consolidation: pd.DataFrame,
    coin: str,
    side: Side,
    config: SignalConfig,
    liquidity_score: float,
    funding: float,
    regime_lookup: dict[pd.Timestamp, str] | None,
) -> SetupCandidate | None:
    leg_start_close = float(first_leg.iloc[0]["close"])
    leg_end_close = float(first_leg.iloc[-1]["close"])
    if leg_start_close <= 0:
        return None
    first_leg_return = leg_end_close / leg_start_close - 1.0
    if side == "long" and first_leg_return < config.first_leg_min_move:
        return None
    if side == "short" and first_leg_return > -config.first_leg_min_move:
        return None

    adr_pct = _finite_float(consolidation.iloc[-1].get("adr_pct"), 0.0)
    ret_7d = _finite_float(consolidation.iloc[-1].get("ret_7d"), 0.0)
    ret_30d = _finite_float(consolidation.iloc[-1].get("ret_30d"), 0.0)
    ret_90d = _finite_float(consolidation.iloc[-1].get("ret_90d"), 0.0)
    if adr_pct < config.min_adr_pct:
        return None
    if side == "long" and ret_30d < config.min_long_30d_return:
        return None
    if side == "short" and ret_30d > config.max_short_30d_return:
        return None

    fast = float(consolidation.iloc[-1]["ma_fast"])
    slow = float(consolidation.iloc[-1]["ma_slow"])
    if side == "long" and not fast > slow:
        return None
    if side == "short" and not fast < slow:
        return None

    high = float(consolidation["high"].max())
    low = float(consolidation["low"].min())
    if high <= low:
        return None
    midpoint = low + (high - low) / 2.0
    closes = consolidation["close"].astype(float)
    if side == "long":
        occupancy = float((closes >= midpoint).mean())
        level = high
        touches = int((consolidation["high"].astype(float) >= level * (1.0 - config.touch_tolerance_pct)).sum())
        stop = low
        trigger = level
        target = trigger * (1.0 + abs(first_leg_return))
        retracement = max(0.0, leg_end_close - low)
        leg_move = max(leg_end_close - leg_start_close, 1e-12)
    else:
        occupancy = float((closes <= midpoint).mean())
        level = low
        touches = int((consolidation["low"].astype(float) <= level * (1.0 + config.touch_tolerance_pct)).sum())
        stop = high
        trigger = level
        target = trigger * (1.0 - abs(first_leg_return))
        retracement = max(0.0, high - leg_end_close)
        leg_move = max(leg_start_close - leg_end_close, 1e-12)

    if occupancy < config.consolidation_occupancy_min:
        return None
    if touches < config.min_level_touches:
        return None
    if retracement / leg_move > config.max_retracement_of_leg:
        return None

    risk = abs(trigger - stop)
    reward = abs(target - trigger)
    if risk <= 0 or reward <= 0:
        return None
    risk_reward = reward / risk
    if risk_reward <= 0 or risk_reward < config.min_risk_reward:
        return None

    signal_time = pd.Timestamp(consolidation.iloc[-1]["time"])
    regime = _lookup_regime(regime_lookup, signal_time)
    score = _score_setup(first_leg_return, occupancy, high, low, leg_move, touches, adr_pct, ret_30d, side, config)
    return SetupCandidate(
        coin=coin,
        side=side,
        setup_score=score,
        trigger=round(trigger, 10),
        stop=round(stop, 10),
        target=round(target, 10),
        risk_reward=round(risk_reward, 4),
        liquidity_score=liquidity_score,
        regime=regime,
        funding=funding,
        invalidation_reason="",
        signal_time=signal_time,
        first_leg_start=pd.Timestamp(first_leg.iloc[0]["time"]),
        first_leg_end=pd.Timestamp(first_leg.iloc[-1]["time"]),
        consolidation_start=pd.Timestamp(consolidation.iloc[0]["time"]),
        consolidation_end=pd.Timestamp(consolidation.iloc[-1]["time"]),
        first_leg_return=round(first_leg_return, 6),
        consolidation_bars=len(consolidation),
        level_touches=touches,
        occupancy=round(occupancy, 4),
        adr_pct=round(adr_pct, 6),
        ret_7d=round(ret_7d, 6),
        ret_30d=round(ret_30d, 6),
        ret_90d=round(ret_90d, 6),
    )


def _score_setup(
    first_leg_return: float,
    occupancy: float,
    high: float,
    low: float,
    leg_move: float,
    touches: int,
    adr_pct: float,
    ret_30d: float,
    side: Side,
    config: SignalConfig,
) -> float:
    leg_score = min(abs(first_leg_return) / 0.50, 1.0)
    range_score = max(0.0, 1.0 - ((high - low) / leg_move))
    touch_score = min(touches / max(config.min_level_touches + 1, 1), 1.0)
    adr_score = min(max(adr_pct / 0.08, 0.0), 1.0)
    momentum_score = min(max(abs(ret_30d) / 0.60, 0.0), 1.0)
    score = 100.0 * (
        0.30 * leg_score
        + 0.25 * occupancy
        + 0.15 * range_score
        + 0.10 * touch_score
        + 0.10 * adr_score
        + 0.05 * momentum_score
        + 0.05
    )
    return round(score, 2)


def _finite_float(value: object, default: float = 0.0) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return default
    if not np.isfinite(result):
        return default
    return result


def _lookup_regime(regime_lookup: dict[pd.Timestamp, str] | None, timestamp: pd.Timestamp) -> str:
    if not regime_lookup:
        return "unknown"
    if timestamp in regime_lookup:
        return regime_lookup[timestamp]
    eligible = [key for key in regime_lookup if key <= timestamp]
    if not eligible:
        return "unknown"
    return regime_lookup[max(eligible)]


def _dedupe_candidates(candidates: list[SetupCandidate]) -> list[SetupCandidate]:
    best_by_key: dict[tuple[str, str, pd.Timestamp], SetupCandidate] = {}
    for candidate in candidates:
        key = (candidate.coin, candidate.side, candidate.signal_time)
        current = best_by_key.get(key)
        if current is None or candidate.setup_score > current.setup_score:
            best_by_key[key] = candidate
    return sorted(best_by_key.values(), key=lambda candidate: candidate.signal_time)

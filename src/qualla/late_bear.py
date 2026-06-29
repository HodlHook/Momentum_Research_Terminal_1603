from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal

import numpy as np
import pandas as pd

from .ev import empty_ev_breakdown, ev_breakdown
from .signals import prepare_ohlcv


@dataclass(frozen=True)
class LateBearConfig:
    min_adr_pct: float = 0.04
    max_ret_30d: float = 0.0
    max_ret_90d: float = -0.10
    max_ret_180d: float = -0.20
    low_lookback_bars: int = 60
    min_bounce_pct: float = 0.10
    max_bounce_pct: float = 0.35
    trigger_lookback_bars: int = 5
    watch_distance_pct: float = 0.03
    max_chase_pct: float = 0.05
    stop_buffer_pct: float = 0.005


@dataclass(frozen=True)
class SizingConfig:
    account_equity: float | None = None
    risk_pct: float = 0.005
    max_day_volume_pct: float = 0.01
    max_open_interest_pct: float = 0.02


@dataclass(frozen=True)
class LateBearBacktestConfig:
    fee_rate_bps: float = 5.0
    slippage_bps: float = 5.0
    max_hold_bars: int = 60
    trigger_expiration_bars: int = 5
    target_r: float = 2.0
    enter_on: Literal["aggressive", "clean", "ma10_fail"] = "aggressive"
    stop_model: Literal["pullback_high", "ma20_reclaim"] = "pullback_high"
    exit_model: Literal["fixed", "runner"] = "fixed"
    partial_r: float = 2.0
    partial_fraction: float = 0.5
    trail_ma: int = 10
    move_stop_to_breakeven: bool = True


@dataclass(frozen=True)
class LateBearCandidate:
    coin: str
    status: str
    setup_score: float
    signal_time: pd.Timestamp
    close: float
    planned_entry: float
    aggressive_trigger: float
    clean_trigger: float
    stop: float
    risk_pct: float
    target_2r: float
    target_3r: float
    adr_pct: float
    ret_30d: float
    ret_90d: float
    ret_180d: float
    ret_365d: float
    ma10: float
    ma20: float
    ma50: float
    ma100: float
    ma200: float
    local_low: float
    local_low_time: pd.Timestamp
    pullback_high: float
    pullback_high_time: pd.Timestamp
    bounce_pct: float
    distance_to_aggressive_trigger_pct: float
    day_notional_volume: float
    open_interest_notional: float
    liquidity_score: float
    volume_cap_notional: float
    oi_cap_notional: float
    risk_cap_notional: float | None
    suggested_max_notional: float
    liquidity_warning: str
    invalidation_reason: str = ""

    def to_dict(self) -> dict[str, object]:
        values = asdict(self)
        values["signal_time"] = pd.Timestamp(values["signal_time"]).isoformat()
        values["local_low_time"] = pd.Timestamp(values["local_low_time"]).isoformat()
        values["pullback_high_time"] = pd.Timestamp(values["pullback_high_time"]).isoformat()
        return values


@dataclass(frozen=True)
class LateBearTrade:
    coin: str
    signal_time: pd.Timestamp
    entry_time: pd.Timestamp
    exit_time: pd.Timestamp
    status_at_signal: str
    exit_model: str
    entry: float
    stop: float
    target: float
    exit: float
    exit_reason: str
    partial_exit_time: pd.Timestamp | None
    partial_exit: float
    partial_fraction: float
    trail_ma: int
    gross_pct: float
    net_pct: float
    risk_pct: float
    gross_r: float
    net_r: float
    mfe_r: float
    mae_r: float
    holding_bars: int
    setup_score: float
    adr_pct: float
    ret_30d: float
    ret_90d: float
    ret_180d: float
    bounce_pct: float
    liquidity_score: float

    def to_dict(self) -> dict[str, object]:
        values = asdict(self)
        for key in ["signal_time", "entry_time", "exit_time", "partial_exit_time"]:
            if values[key] is not None:
                values[key] = pd.Timestamp(values[key]).isoformat()
        return values


def detect_late_bear_short(
    df: pd.DataFrame,
    coin: str,
    context: pd.Series | None = None,
    config: LateBearConfig = LateBearConfig(),
    sizing: SizingConfig = SizingConfig(),
) -> LateBearCandidate | None:
    data = _with_indicators(prepare_ohlcv(df))
    required_bars = max(220, config.low_lookback_bars + 5)
    if len(data) < required_bars:
        return None
    latest = data.iloc[-1]
    invalid = _invalid_reason(data, latest, config)
    if invalid:
        return None

    window = data.tail(config.low_lookback_bars)
    local_low_idx = int(window["low"].idxmin())
    after_low = data.loc[local_low_idx:]
    if len(after_low) < 2:
        return None
    pullback_high_idx = int(after_low["high"].idxmax())
    local_low = float(data.loc[local_low_idx, "low"])
    pullback_high = float(data.loc[pullback_high_idx, "high"])
    if local_low <= 0:
        return None
    bounce_pct = pullback_high / local_low - 1.0
    if bounce_pct < config.min_bounce_pct or bounce_pct > config.max_bounce_pct:
        return None

    pullback_row = data.loc[pullback_high_idx]
    if not _pullback_failed_below_mas(pullback_high, pullback_row):
        return None

    aggressive_trigger = float(data["low"].shift(1).tail(config.trigger_lookback_bars).min())
    clean_trigger = local_low
    close = float(latest["close"])
    stop = pullback_high * (1.0 + config.stop_buffer_pct)
    status = _status(close, aggressive_trigger, clean_trigger, config)
    if status == "too_far":
        return None

    planned_entry = _planned_entry(close, aggressive_trigger, clean_trigger, status)
    risk_pct = max(stop / planned_entry - 1.0, 0.0) if planned_entry > 0 else 0.0
    if risk_pct <= 0:
        return None

    day_notional_volume = _context_float(context, "dayNtlVlm")
    open_interest_notional = _context_float(context, "open_interest_notional")
    liquidity_score = _context_float(context, "liquidity_score")
    volume_cap = day_notional_volume * sizing.max_day_volume_pct if day_notional_volume > 0 else float("inf")
    oi_cap = open_interest_notional * sizing.max_open_interest_pct if open_interest_notional > 0 else float("inf")
    risk_cap = None
    if sizing.account_equity and sizing.account_equity > 0:
        risk_cap = sizing.account_equity * sizing.risk_pct / risk_pct
    suggested = _suggested_cap(volume_cap, oi_cap, risk_cap)
    warning = _liquidity_warning(day_notional_volume, open_interest_notional, suggested)

    score = _score(latest, bounce_pct, status, liquidity_score, risk_pct)
    risk_abs = stop - planned_entry
    return LateBearCandidate(
        coin=coin,
        status=status,
        setup_score=score,
        signal_time=pd.Timestamp(latest["time"]),
        close=round(close, 10),
        planned_entry=round(planned_entry, 10),
        aggressive_trigger=round(aggressive_trigger, 10),
        clean_trigger=round(clean_trigger, 10),
        stop=round(stop, 10),
        risk_pct=round(risk_pct, 6),
        target_2r=round(planned_entry - 2.0 * risk_abs, 10),
        target_3r=round(planned_entry - 3.0 * risk_abs, 10),
        adr_pct=round(float(latest["adr_pct"]), 6),
        ret_30d=round(float(latest["ret_30d"]), 6),
        ret_90d=round(float(latest["ret_90d"]), 6),
        ret_180d=round(float(latest["ret_180d"]), 6),
        ret_365d=round(float(latest["ret_365d"]), 6),
        ma10=round(float(latest["ma10"]), 10),
        ma20=round(float(latest["ma20"]), 10),
        ma50=round(float(latest["ma50"]), 10),
        ma100=round(float(latest["ma100"]), 10),
        ma200=round(float(latest["ma200"]), 10),
        local_low=round(local_low, 10),
        local_low_time=pd.Timestamp(data.loc[local_low_idx, "time"]),
        pullback_high=round(pullback_high, 10),
        pullback_high_time=pd.Timestamp(data.loc[pullback_high_idx, "time"]),
        bounce_pct=round(bounce_pct, 6),
        distance_to_aggressive_trigger_pct=round(close / aggressive_trigger - 1.0, 6),
        day_notional_volume=round(day_notional_volume, 2),
        open_interest_notional=round(open_interest_notional, 2),
        liquidity_score=round(liquidity_score, 2),
        volume_cap_notional=round(volume_cap, 2) if np.isfinite(volume_cap) else 0.0,
        oi_cap_notional=round(oi_cap, 2) if np.isfinite(oi_cap) else 0.0,
        risk_cap_notional=round(risk_cap, 2) if risk_cap is not None else None,
        suggested_max_notional=round(suggested, 2) if np.isfinite(suggested) else 0.0,
        liquidity_warning=warning,
    )


def detect_late_bear_ma_failure(
    df: pd.DataFrame,
    coin: str,
    context: pd.Series | None = None,
    config: LateBearConfig = LateBearConfig(),
    sizing: SizingConfig = SizingConfig(),
) -> LateBearCandidate | None:
    data = _with_indicators(prepare_ohlcv(df))
    required_bars = max(220, config.low_lookback_bars + 5)
    if len(data) < required_bars:
        return None
    latest = data.iloc[-1]
    invalid = _invalid_reason(data, latest, config)
    if invalid or not _ma10_crossed_down(data):
        return None

    window = data.tail(config.low_lookback_bars)
    local_low_idx = int(window["low"].idxmin())
    after_low = data.loc[local_low_idx:]
    if len(after_low) < 2:
        return None
    pullback_high_idx = int(after_low["high"].idxmax())
    local_low = float(data.loc[local_low_idx, "low"])
    pullback_high = float(data.loc[pullback_high_idx, "high"])
    if local_low <= 0:
        return None
    bounce_pct = pullback_high / local_low - 1.0
    if bounce_pct < config.min_bounce_pct or bounce_pct > config.max_bounce_pct:
        return None
    pullback_row = data.loc[pullback_high_idx]
    if not _pullback_failed_below_mas(pullback_high, pullback_row):
        return None

    aggressive_trigger = float(data["low"].shift(1).tail(config.trigger_lookback_bars).min())
    clean_trigger = local_low
    close = float(latest["close"])
    stop = float(latest["ma20"])
    if stop <= close:
        return None
    planned_entry = close
    risk_pct = max(stop / planned_entry - 1.0, 0.0)
    if risk_pct <= 0:
        return None

    day_notional_volume = _context_float(context, "dayNtlVlm")
    open_interest_notional = _context_float(context, "open_interest_notional")
    liquidity_score = _context_float(context, "liquidity_score")
    volume_cap = day_notional_volume * sizing.max_day_volume_pct if day_notional_volume > 0 else float("inf")
    oi_cap = open_interest_notional * sizing.max_open_interest_pct if open_interest_notional > 0 else float("inf")
    risk_cap = None
    if sizing.account_equity and sizing.account_equity > 0:
        risk_cap = sizing.account_equity * sizing.risk_pct / risk_pct
    suggested = _suggested_cap(volume_cap, oi_cap, risk_cap)
    warning = _liquidity_warning(day_notional_volume, open_interest_notional, suggested)
    score = _score(latest, bounce_pct, "ma10_fail", liquidity_score, risk_pct)
    risk_abs = stop - planned_entry
    return LateBearCandidate(
        coin=coin,
        status="ma10_fail",
        setup_score=score,
        signal_time=pd.Timestamp(latest["time"]),
        close=round(close, 10),
        planned_entry=round(planned_entry, 10),
        aggressive_trigger=round(aggressive_trigger, 10),
        clean_trigger=round(clean_trigger, 10),
        stop=round(stop, 10),
        risk_pct=round(risk_pct, 6),
        target_2r=round(planned_entry - 2.0 * risk_abs, 10),
        target_3r=round(planned_entry - 3.0 * risk_abs, 10),
        adr_pct=round(float(latest["adr_pct"]), 6),
        ret_30d=round(float(latest["ret_30d"]), 6),
        ret_90d=round(float(latest["ret_90d"]), 6),
        ret_180d=round(float(latest["ret_180d"]), 6),
        ret_365d=round(float(latest["ret_365d"]), 6),
        ma10=round(float(latest["ma10"]), 10),
        ma20=round(float(latest["ma20"]), 10),
        ma50=round(float(latest["ma50"]), 10),
        ma100=round(float(latest["ma100"]), 10),
        ma200=round(float(latest["ma200"]), 10),
        local_low=round(local_low, 10),
        local_low_time=pd.Timestamp(data.loc[local_low_idx, "time"]),
        pullback_high=round(pullback_high, 10),
        pullback_high_time=pd.Timestamp(data.loc[pullback_high_idx, "time"]),
        bounce_pct=round(bounce_pct, 6),
        distance_to_aggressive_trigger_pct=round(close / aggressive_trigger - 1.0, 6),
        day_notional_volume=round(day_notional_volume, 2),
        open_interest_notional=round(open_interest_notional, 2),
        liquidity_score=round(liquidity_score, 2),
        volume_cap_notional=round(volume_cap, 2) if np.isfinite(volume_cap) else 0.0,
        oi_cap_notional=round(oi_cap, 2) if np.isfinite(oi_cap) else 0.0,
        risk_cap_notional=round(risk_cap, 2) if risk_cap is not None else None,
        suggested_max_notional=round(suggested, 2) if np.isfinite(suggested) else 0.0,
        liquidity_warning=warning,
    )


def run_late_bear_backtest(
    df: pd.DataFrame,
    coin: str,
    context: pd.Series | None = None,
    config: LateBearConfig = LateBearConfig(),
    sizing: SizingConfig = SizingConfig(),
    backtest: LateBearBacktestConfig = LateBearBacktestConfig(),
) -> list[LateBearTrade]:
    data = _with_indicators(prepare_ohlcv(df))
    trades: list[LateBearTrade] = []
    min_idx = max(220, config.low_lookback_bars + 5)
    blocked_until_idx = -1
    for signal_idx in range(min_idx, len(data) - 1):
        if signal_idx <= blocked_until_idx:
            continue
        if backtest.enter_on == "ma10_fail":
            candidate = detect_late_bear_ma_failure(
                data.iloc[: signal_idx + 1],
                coin=coin,
                context=context,
                config=config,
                sizing=sizing,
            )
        else:
            candidate = detect_late_bear_short(
                data.iloc[: signal_idx + 1],
                coin=coin,
                context=context,
                config=config,
                sizing=sizing,
            )
        if candidate is None:
            continue
        if backtest.enter_on == "ma10_fail":
            trigger = float(data.iloc[signal_idx + 1]["open"])
            entry_idx = signal_idx + 1
        else:
            trigger = candidate.clean_trigger if backtest.enter_on == "clean" else candidate.aggressive_trigger
            entry_idx = _find_short_trigger(data, signal_idx + 1, trigger, backtest.trigger_expiration_bars)
        if entry_idx is None:
            continue
        trade = _simulate_late_bear_trade(data, coin, candidate, entry_idx, trigger, backtest)
        if trade is not None:
            trades.append(trade)
            blocked_until_idx = int(data.index[data["time"] == trade.exit_time].tolist()[-1])
    return trades


def summarize_late_bear_trades(trades: list[LateBearTrade]) -> pd.DataFrame:
    if not trades:
        return pd.DataFrame(
            [
                {
                    "group": "all",
                    "trades": 0,
                    "win_rate": 0.0,
                    "expectancy_r": 0.0,
                    "median_r": 0.0,
                    "avg_win_r": 0.0,
                    "avg_loss_r": 0.0,
                    "max_r": 0.0,
                    "p95_r": 0.0,
                    "wins_ge_3r": 0,
                    "wins_ge_5r": 0,
                    "wins_ge_10r": 0,
                    "avg_mfe_r": 0.0,
                    "p95_mfe_r": 0.0,
                    "profit_factor": 0.0,
                    "max_drawdown_r": 0.0,
                    "avg_holding_bars": 0.0,
                    **empty_ev_breakdown(),
                }
            ]
        )
    df = pd.DataFrame([trade.to_dict() for trade in trades])
    rows = [_late_bear_summary_row("all", df)]
    rows.extend(_late_bear_summary_row(str(status), frame) for status, frame in df.groupby("status_at_signal"))
    return pd.DataFrame(rows)


def late_bear_trades_to_frame(trades: list[LateBearTrade]) -> pd.DataFrame:
    columns = list(LateBearTrade.__dataclass_fields__.keys())
    if not trades:
        return pd.DataFrame(columns=columns)
    return pd.DataFrame([trade.to_dict() for trade in trades])


def invalid_late_bear_row(coin: str, reason: str) -> dict[str, object]:
    return {"coin": coin, "status": "invalid", "setup_score": 0.0, "invalidation_reason": reason}


def _find_short_trigger(data: pd.DataFrame, start_idx: int, trigger: float, expiration_bars: int) -> int | None:
    end_idx = min(len(data), start_idx + expiration_bars)
    for idx in range(start_idx, end_idx):
        if float(data.iloc[idx]["low"]) <= trigger:
            return idx
    return None


def _simulate_late_bear_trade(
    data: pd.DataFrame,
    coin: str,
    candidate: LateBearCandidate,
    entry_idx: int,
    trigger: float,
    config: LateBearBacktestConfig,
) -> LateBearTrade | None:
    entry = trigger * (1.0 - config.slippage_bps / 10_000.0)
    if config.stop_model == "ma20_reclaim":
        ma20_at_entry = float(data.iloc[entry_idx]["ma20"])
        if not np.isfinite(ma20_at_entry) or ma20_at_entry <= entry:
            return None
        stop = ma20_at_entry
    else:
        stop = candidate.stop
    risk_abs = stop - entry
    if entry <= 0 or risk_abs <= 0:
        return None
    risk_pct = risk_abs / entry
    target = entry - config.target_r * risk_abs
    if config.exit_model == "runner":
        return _simulate_late_bear_runner(
            data=data,
            coin=coin,
            candidate=candidate,
            entry_idx=entry_idx,
            entry=entry,
            stop=stop,
            risk_abs=risk_abs,
            risk_pct=risk_pct,
            config=config,
        )
    end_idx = min(len(data) - 1, entry_idx + config.max_hold_bars - 1)
    exit_idx = end_idx
    exit_price = float(data.iloc[end_idx]["close"])
    exit_reason = "time"
    for idx in range(entry_idx, end_idx + 1):
        row = data.iloc[idx]
        high = float(row["high"])
        low = float(row["low"])
        active_stop = stop
        if config.stop_model == "ma20_reclaim":
            ma20_value = float(row["ma20"])
            if np.isfinite(ma20_value) and ma20_value > entry:
                active_stop = ma20_value
        if high >= active_stop:
            exit_idx = idx
            exit_price = active_stop
            exit_reason = "ma20_reclaim" if config.stop_model == "ma20_reclaim" else "stop"
            break
        if low <= target:
            exit_idx = idx
            exit_price = target
            exit_reason = "target"
            break
    exit_price = exit_price * (1.0 + config.slippage_bps / 10_000.0)
    gross_pct = _short_gross_pct(entry, exit_price)
    cost_pct = 2.0 * config.fee_rate_bps / 10_000.0
    net_pct = gross_pct - cost_pct
    mfe_r, mae_r = _short_mfe_mae(data, entry_idx, exit_idx, entry, stop)
    return LateBearTrade(
        coin=coin,
        signal_time=candidate.signal_time,
        entry_time=pd.Timestamp(data.iloc[entry_idx]["time"]),
        exit_time=pd.Timestamp(data.iloc[exit_idx]["time"]),
        status_at_signal=candidate.status,
        exit_model=config.exit_model,
        entry=round(entry, 10),
        stop=round(stop, 10),
        target=round(target, 10),
        exit=round(exit_price, 10),
        exit_reason=exit_reason,
        partial_exit_time=None,
        partial_exit=0.0,
        partial_fraction=0.0,
        trail_ma=0,
        gross_pct=round(gross_pct, 8),
        net_pct=round(net_pct, 8),
        risk_pct=round(risk_pct, 8),
        gross_r=round(gross_pct / risk_pct, 6),
        net_r=round(net_pct / risk_pct, 6),
        mfe_r=round(mfe_r, 6),
        mae_r=round(mae_r, 6),
        holding_bars=int(exit_idx - entry_idx + 1),
        setup_score=candidate.setup_score,
        adr_pct=candidate.adr_pct,
        ret_30d=candidate.ret_30d,
        ret_90d=candidate.ret_90d,
        ret_180d=candidate.ret_180d,
        bounce_pct=candidate.bounce_pct,
        liquidity_score=candidate.liquidity_score,
    )


def _simulate_late_bear_runner(
    data: pd.DataFrame,
    coin: str,
    candidate: LateBearCandidate,
    entry_idx: int,
    entry: float,
    stop: float,
    risk_abs: float,
    risk_pct: float,
    config: LateBearBacktestConfig,
) -> LateBearTrade | None:
    if config.trail_ma <= 0:
        return None
    partial_fraction = max(0.0, min(config.partial_fraction, 1.0))
    partial_target = entry - config.partial_r * risk_abs
    current_stop = stop
    partial_done = False
    partial_exit = 0.0
    partial_exit_time: pd.Timestamp | None = None
    remaining_fraction = 1.0
    gross_pct = 0.0
    end_idx = min(len(data) - 1, entry_idx + config.max_hold_bars - 1)
    exit_idx = end_idx
    exit_price = float(data.iloc[end_idx]["close"])
    exit_reason = "time"
    trail = pd.to_numeric(data["close"], errors="coerce").rolling(config.trail_ma).mean()

    for idx in range(entry_idx, end_idx + 1):
        row = data.iloc[idx]
        high = float(row["high"])
        low = float(row["low"])
        close = float(row["close"])
        active_stop = current_stop
        stop_reason = "partial_then_stop" if partial_done else "stop"
        if not partial_done and config.stop_model == "ma20_reclaim":
            ma20_value = float(row["ma20"])
            if np.isfinite(ma20_value) and ma20_value > entry:
                active_stop = ma20_value
                stop_reason = "ma20_reclaim"

        if high >= active_stop:
            exit_idx = idx
            exit_price = active_stop * (1.0 + config.slippage_bps / 10_000.0)
            gross_pct += remaining_fraction * _short_gross_pct(entry, exit_price)
            exit_reason = stop_reason
            break

        if not partial_done and low <= partial_target:
            partial_done = True
            partial_exit = partial_target * (1.0 + config.slippage_bps / 10_000.0)
            partial_exit_time = pd.Timestamp(row["time"])
            gross_pct += partial_fraction * _short_gross_pct(entry, partial_exit)
            remaining_fraction = 1.0 - partial_fraction
            if config.move_stop_to_breakeven:
                current_stop = entry

        if partial_done and remaining_fraction > 0:
            ma_value = trail.iloc[idx]
            if pd.notna(ma_value) and close > float(ma_value):
                exit_idx = idx
                exit_price = close * (1.0 + config.slippage_bps / 10_000.0)
                gross_pct += remaining_fraction * _short_gross_pct(entry, exit_price)
                exit_reason = f"trail_{config.trail_ma}ma"
                break
    else:
        exit_idx = end_idx
        exit_price = float(data.iloc[exit_idx]["close"]) * (1.0 + config.slippage_bps / 10_000.0)
        gross_pct += remaining_fraction * _short_gross_pct(entry, exit_price)
        if partial_done:
            exit_reason = "partial_then_time"

    cost_pct = 2.0 * config.fee_rate_bps / 10_000.0
    net_pct = gross_pct - cost_pct
    mfe_r, mae_r = _short_mfe_mae(data, entry_idx, exit_idx, entry, stop)
    weighted_exit = partial_exit * partial_fraction + exit_price * remaining_fraction if partial_done else exit_price
    return LateBearTrade(
        coin=coin,
        signal_time=candidate.signal_time,
        entry_time=pd.Timestamp(data.iloc[entry_idx]["time"]),
        exit_time=pd.Timestamp(data.iloc[exit_idx]["time"]),
        status_at_signal=candidate.status,
        exit_model=config.exit_model,
        entry=round(entry, 10),
        stop=round(stop, 10),
        target=round(partial_target, 10),
        exit=round(weighted_exit, 10),
        exit_reason=exit_reason,
        partial_exit_time=partial_exit_time,
        partial_exit=round(partial_exit, 10),
        partial_fraction=round(partial_fraction if partial_done else 0.0, 4),
        trail_ma=config.trail_ma,
        gross_pct=round(gross_pct, 8),
        net_pct=round(net_pct, 8),
        risk_pct=round(risk_pct, 8),
        gross_r=round(gross_pct / risk_pct, 6),
        net_r=round(net_pct / risk_pct, 6),
        mfe_r=round(mfe_r, 6),
        mae_r=round(mae_r, 6),
        holding_bars=int(exit_idx - entry_idx + 1),
        setup_score=candidate.setup_score,
        adr_pct=candidate.adr_pct,
        ret_30d=candidate.ret_30d,
        ret_90d=candidate.ret_90d,
        ret_180d=candidate.ret_180d,
        bounce_pct=candidate.bounce_pct,
        liquidity_score=candidate.liquidity_score,
    )


def _short_mfe_mae(
    data: pd.DataFrame,
    entry_idx: int,
    exit_idx: int,
    entry: float,
    stop: float,
) -> tuple[float, float]:
    risk_abs = max(stop - entry, 1e-12)
    window = data.iloc[entry_idx : exit_idx + 1]
    best = float(window["low"].min())
    worst = float(window["high"].max())
    return max(entry - best, 0.0) / risk_abs, max(worst - entry, 0.0) / risk_abs


def _short_gross_pct(entry: float, exit_price: float) -> float:
    return (entry - exit_price) / entry if entry > 0 else 0.0


def _ma10_crossed_down(data: pd.DataFrame) -> bool:
    if len(data) < 2:
        return False
    previous = data.iloc[-2]
    latest = data.iloc[-1]
    if pd.isna(previous["ma10"]) or pd.isna(latest["ma10"]):
        return False
    return float(previous["close"]) >= float(previous["ma10"]) and float(latest["close"]) < float(latest["ma10"])


def _late_bear_summary_row(label: str, frame: pd.DataFrame) -> dict[str, object]:
    net_r = pd.to_numeric(frame["net_r"], errors="coerce").fillna(0.0)
    wins = net_r[net_r > 0]
    losses = net_r[net_r < 0]
    gross_profit = float(wins.sum())
    gross_loss = abs(float(losses.sum()))
    cumulative = net_r.cumsum()
    drawdown = cumulative - cumulative.cummax()
    mfe = pd.to_numeric(frame["mfe_r"], errors="coerce").fillna(0.0)
    return {
        "group": label,
        "trades": int(len(frame)),
        "win_rate": round(float((net_r > 0).mean()), 4),
        "expectancy_r": round(float(net_r.mean()), 6),
        "median_r": round(float(net_r.median()), 6),
        "avg_win_r": round(float(wins.mean()), 6) if not wins.empty else 0.0,
        "avg_loss_r": round(float(losses.mean()), 6) if not losses.empty else 0.0,
        "max_r": round(float(net_r.max()), 6),
        "p95_r": round(float(net_r.quantile(0.95)), 6),
        "wins_ge_3r": int((net_r >= 3.0).sum()),
        "wins_ge_5r": int((net_r >= 5.0).sum()),
        "wins_ge_10r": int((net_r >= 10.0).sum()),
        "avg_mfe_r": round(float(mfe.mean()), 6),
        "p95_mfe_r": round(float(mfe.quantile(0.95)), 6),
        "profit_factor": round(gross_profit / gross_loss, 6) if gross_loss > 0 else float("inf"),
        "max_drawdown_r": round(abs(float(drawdown.min())), 6),
        "avg_holding_bars": round(float(pd.to_numeric(frame["holding_bars"], errors="coerce").mean()), 2),
        **ev_breakdown(net_r),
    }


def _with_indicators(df: pd.DataFrame) -> pd.DataFrame:
    data = df.copy()
    close = data["close"].astype(float)
    for window in [10, 20, 50, 100, 200]:
        data[f"ma{window}"] = close.rolling(window).mean()
    data["adr_pct"] = (data["high"] / data["low"] - 1.0).rolling(20).mean()
    for window in [30, 90, 180, 365]:
        data[f"ret_{window}d"] = close / close.shift(window) - 1.0
    return data


def _invalid_reason(data: pd.DataFrame, latest: pd.Series, config: LateBearConfig) -> str:
    for column in ["ma10", "ma20", "ma50", "ma100", "ma200", "adr_pct", "ret_30d", "ret_90d", "ret_180d"]:
        if pd.isna(latest[column]):
            return f"missing {column}"
    close = float(latest["close"])
    if not close < min(float(latest["ma20"]), float(latest["ma50"]), float(latest["ma100"]), float(latest["ma200"])):
        return "not below 20/50/100/200 moving averages"
    if not float(latest["ma10"]) < float(latest["ma20"]) < float(latest["ma50"]) < float(latest["ma100"]) < float(latest["ma200"]):
        return "moving averages not in bearish stack"
    if float(latest["adr_pct"]) < config.min_adr_pct:
        return "ADR below threshold"
    if float(latest["ret_30d"]) > config.max_ret_30d:
        return "30d return too strong"
    if float(latest["ret_90d"]) > config.max_ret_90d:
        return "90d return too strong"
    if float(latest["ret_180d"]) > config.max_ret_180d:
        return "180d return too strong"
    if not close < float(latest["ma10"]):
        return "not failing below 10MA"
    return ""


def _pullback_failed_below_mas(pullback_high: float, pullback_row: pd.Series) -> bool:
    ma20 = float(pullback_row["ma20"]) if pd.notna(pullback_row["ma20"]) else float("nan")
    ma50 = float(pullback_row["ma50"]) if pd.notna(pullback_row["ma50"]) else float("nan")
    if not np.isfinite(ma20) or not np.isfinite(ma50):
        return False
    return pullback_high <= max(ma20, ma50) * 1.02


def _status(close: float, aggressive_trigger: float, clean_trigger: float, config: LateBearConfig) -> str:
    if close < clean_trigger:
        if clean_trigger > 0 and close < clean_trigger * (1.0 - config.max_chase_pct):
            return "too_far"
        return "triggered_clean"
    if close < aggressive_trigger:
        return "triggered_aggressive"
    if aggressive_trigger > 0 and close <= aggressive_trigger * (1.0 + config.watch_distance_pct):
        return "watchlist"
    return "too_far"


def _planned_entry(close: float, aggressive_trigger: float, clean_trigger: float, status: str) -> float:
    if status == "triggered_clean":
        return close
    if status == "triggered_aggressive":
        return close
    if status == "watchlist":
        return aggressive_trigger
    return clean_trigger


def _context_float(context: pd.Series | None, column: str) -> float:
    if context is None or context.empty:
        return 0.0
    try:
        value = float(context.get(column) or 0.0)
    except (TypeError, ValueError):
        return 0.0
    return value if np.isfinite(value) else 0.0


def _suggested_cap(volume_cap: float, oi_cap: float, risk_cap: float | None) -> float:
    finite_caps = [value for value in [volume_cap, oi_cap, risk_cap or float("inf")] if np.isfinite(value)]
    return min(finite_caps) if finite_caps else 0.0


def _liquidity_warning(day_notional: float, oi_notional: float, suggested: float) -> str:
    warnings = []
    if day_notional < 250_000:
        warnings.append("thin daily volume")
    if oi_notional < 500_000:
        warnings.append("thin open interest")
    if suggested < 1_000:
        warnings.append("size cap below $1k")
    return "; ".join(warnings)


def _score(latest: pd.Series, bounce_pct: float, status: str, liquidity_score: float, risk_pct: float) -> float:
    trend_score = min(abs(float(latest["ret_180d"])) / 0.60, 1.0)
    adr_score = min(float(latest["adr_pct"]) / 0.10, 1.0)
    bounce_score = max(0.0, 1.0 - abs(bounce_pct - 0.18) / 0.18)
    status_score = {"triggered_clean": 1.0, "triggered_aggressive": 0.9, "ma10_fail": 0.85, "watchlist": 0.75}.get(status, 0.0)
    liquidity_component = min(liquidity_score / 100.0, 1.0)
    risk_score = max(0.0, min(1.0, 0.35 / max(risk_pct, 1e-9)))
    score = 100.0 * (
        0.25 * trend_score
        + 0.20 * adr_score
        + 0.20 * bounce_score
        + 0.15 * status_score
        + 0.10 * liquidity_component
        + 0.10 * risk_score
    )
    return round(score, 2)

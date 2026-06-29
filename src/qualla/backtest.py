from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal

import pandas as pd

from .config import BacktestConfig, SignalConfig
from .ev import empty_ev_breakdown, ev_breakdown
from .regime import regime_at
from .signals import SetupCandidate, detect_historical_setups, prepare_ohlcv

SideFilter = Literal["long", "short", "both"]


@dataclass(frozen=True)
class Trade:
    coin: str
    side: str
    signal_time: pd.Timestamp
    entry_time: pd.Timestamp
    exit_time: pd.Timestamp
    entry: float
    stop: float
    target: float
    exit: float
    exit_reason: str
    gross_pct: float
    net_pct: float
    risk_pct: float
    gross_r: float
    net_r: float
    funding_pct: float
    cost_pct: float
    holding_bars: int
    regime: str
    setup_score: float
    funding_source: str
    exit_model: str
    partial_exit_time: pd.Timestamp | None
    partial_exit: float
    partial_fraction: float
    mfe_r: float
    mae_r: float
    mfe_pct: float
    mae_pct: float
    adr_pct: float
    ret_30d: float
    theoretical_risk_reward: float

    def to_dict(self) -> dict[str, object]:
        values = asdict(self)
        for key in ["signal_time", "entry_time", "exit_time", "partial_exit_time"]:
            if values[key] is not None:
                values[key] = pd.Timestamp(values[key]).isoformat()
        return values


def run_backtest_for_coin(
    coin: str,
    candles: pd.DataFrame,
    side: SideFilter,
    signal_config: SignalConfig = SignalConfig(),
    backtest_config: BacktestConfig = BacktestConfig(),
    regimes: pd.DataFrame | None = None,
    liquidity_score: float = 0.0,
    latest_funding_rate: float = 0.0,
    funding_history: pd.DataFrame | None = None,
) -> list[Trade]:
    data = prepare_ohlcv(candles)
    if data.empty:
        return []
    regime_lookup = _regime_lookup_for_data(data, regimes)
    sides = ["long", "short"] if side == "both" else [side]
    candidates: list[SetupCandidate] = []
    for setup_side in sides:
        candidates.extend(
            detect_historical_setups(
                data,
                coin=coin,
                side=setup_side,  # type: ignore[arg-type]
                config=signal_config,
                liquidity_score=liquidity_score,
                funding=latest_funding_rate,
                regime_lookup=regime_lookup,
            )
        )
    candidates = sorted(candidates, key=lambda candidate: candidate.signal_time)
    trades: list[Trade] = []
    blocked_until: pd.Timestamp | None = None
    for candidate in candidates:
        if blocked_until is not None and candidate.signal_time <= blocked_until:
            continue
        if backtest_config.require_regime and not _candidate_passes_regime(candidate, signal_config):
            continue
        trade = _simulate_candidate(
            candidate,
            data,
            backtest_config,
            latest_funding_rate,
            funding_history,
        )
        if trade is not None:
            trades.append(trade)
            blocked_until = trade.exit_time
    return trades


def summarize_trades(trades: list[Trade]) -> pd.DataFrame:
    rows = []
    trade_dicts = [trade.to_dict() for trade in trades]
    trade_df = pd.DataFrame(trade_dicts)
    groups: list[tuple[str, pd.DataFrame]]
    if trade_df.empty:
        groups = [("all", trade_df)]
    else:
        groups = [("all", trade_df)]
        groups.extend((str(side), frame) for side, frame in trade_df.groupby("side"))
        groups.extend((f"regime_{regime}", frame) for regime, frame in trade_df.groupby("regime"))
        groups.extend((f"{side}_{regime}", frame) for (side, regime), frame in trade_df.groupby(["side", "regime"]))
    for label, frame in groups:
        rows.append(_summary_row(label, frame))
    return pd.DataFrame(rows)


def trades_to_frame(trades: list[Trade]) -> pd.DataFrame:
    columns = list(Trade.__dataclass_fields__.keys())
    if not trades:
        return pd.DataFrame(columns=columns)
    return pd.DataFrame([trade.to_dict() for trade in trades])


def _simulate_candidate(
    candidate: SetupCandidate,
    data: pd.DataFrame,
    config: BacktestConfig,
    latest_funding_rate: float,
    funding_history: pd.DataFrame | None,
) -> Trade | None:
    signal_rows = data.index[data["time"] == candidate.signal_time].tolist()
    if not signal_rows:
        return None
    signal_idx = signal_rows[-1]
    trigger_idx = _find_trigger_index(candidate, data, signal_idx + 1, config.trigger_expiration_bars)
    if trigger_idx is None:
        return None

    trigger_row = data.iloc[trigger_idx]
    if config.stop_model == "trigger_candle":
        entry = float(trigger_row["close"])
        stop = float(trigger_row["low"] if candidate.side == "long" else trigger_row["high"])
    else:
        entry = float(candidate.trigger)
        stop = float(candidate.stop)
    entry = _apply_entry_slippage(entry, candidate.side, config.slippage_bps)

    risk_pct = _risk_pct(entry, stop, candidate.side)
    if risk_pct <= 0:
        return None
    target = _target_price(entry, stop, candidate, config)
    if config.exit_model == "home_run":
        outcome = _find_home_run_exit(candidate.side, data, trigger_idx, entry, stop, config)
    else:
        outcome = _find_fixed_exit(candidate.side, data, trigger_idx, entry, target, stop, config)
    funding_pct, funding_source = _funding_pct(
        candidate.side,
        pd.Timestamp(data.iloc[trigger_idx]["time"]),
        pd.Timestamp(data.iloc[outcome["exit_idx"]]["time"]),
        latest_funding_rate,
        funding_history,
    )
    cost_pct = 2.0 * (config.fee_rate_bps / 10_000.0)
    gross_pct = float(outcome["gross_pct"])
    net_pct = gross_pct - cost_pct + funding_pct
    return Trade(
        coin=candidate.coin,
        side=candidate.side,
        signal_time=candidate.signal_time,
        entry_time=pd.Timestamp(data.iloc[trigger_idx]["time"]),
        exit_time=pd.Timestamp(data.iloc[outcome["exit_idx"]]["time"]),
        entry=round(entry, 10),
        stop=round(stop, 10),
        target=round(target, 10),
        exit=round(float(outcome["exit_price"]), 10),
        exit_reason=str(outcome["exit_reason"]),
        gross_pct=round(gross_pct, 8),
        net_pct=round(net_pct, 8),
        risk_pct=round(risk_pct, 8),
        gross_r=round(gross_pct / risk_pct, 6),
        net_r=round(net_pct / risk_pct, 6),
        funding_pct=round(funding_pct, 8),
        cost_pct=round(cost_pct, 8),
        holding_bars=int(outcome["exit_idx"] - trigger_idx + 1),
        regime=candidate.regime,
        setup_score=candidate.setup_score,
        funding_source=funding_source,
        exit_model=config.exit_model,
        partial_exit_time=outcome["partial_exit_time"],
        partial_exit=round(float(outcome["partial_exit"]), 10),
        partial_fraction=round(float(outcome["partial_fraction"]), 4),
        mfe_r=round(float(outcome["mfe_r"]), 6),
        mae_r=round(float(outcome["mae_r"]), 6),
        mfe_pct=round(float(outcome["mfe_pct"]), 8),
        mae_pct=round(float(outcome["mae_pct"]), 8),
        adr_pct=candidate.adr_pct,
        ret_30d=candidate.ret_30d,
        theoretical_risk_reward=candidate.risk_reward,
    )


def _find_trigger_index(
    candidate: SetupCandidate,
    data: pd.DataFrame,
    start_idx: int,
    expiration_bars: int,
) -> int | None:
    end_idx = min(len(data), start_idx + expiration_bars)
    for idx in range(start_idx, end_idx):
        row = data.iloc[idx]
        if candidate.side == "long" and float(row["high"]) >= candidate.trigger:
            return idx
        if candidate.side == "short" and float(row["low"]) <= candidate.trigger:
            return idx
    return None


def _find_fixed_exit(
    side: str,
    data: pd.DataFrame,
    entry_idx: int,
    entry: float,
    target: float,
    stop: float,
    config: BacktestConfig,
) -> dict[str, object]:
    exit_idx, exit_price, exit_reason = _find_exit_index(side, data, entry_idx, target, stop, config.max_hold_bars)
    slipped_exit = _apply_exit_slippage(exit_price, side, config.slippage_bps)
    mfe_r, mae_r, mfe_pct, mae_pct = _mfe_mae(side, data, entry_idx, exit_idx, entry, stop)
    return {
        "exit_idx": exit_idx,
        "exit_price": slipped_exit,
        "exit_reason": exit_reason,
        "gross_pct": _gross_pct(entry, slipped_exit, side),
        "partial_exit_time": None,
        "partial_exit": 0.0,
        "partial_fraction": 0.0,
        "mfe_r": mfe_r,
        "mae_r": mae_r,
        "mfe_pct": mfe_pct,
        "mae_pct": mae_pct,
    }


def _find_home_run_exit(
    side: str,
    data: pd.DataFrame,
    entry_idx: int,
    entry: float,
    stop: float,
    config: BacktestConfig,
) -> dict[str, object]:
    risk_abs = abs(entry - stop)
    partial_target = entry + risk_abs * config.partial_r if side == "long" else entry - risk_abs * config.partial_r
    partial_done = False
    partial_fraction = max(0.0, min(config.partial_fraction, 1.0))
    remaining_fraction = 1.0
    current_stop = stop
    gross_pct = 0.0
    partial_exit = 0.0
    partial_exit_time: pd.Timestamp | None = None
    exit_idx = min(len(data) - 1, entry_idx + config.max_hold_bars - 1)
    exit_price = float(data.iloc[exit_idx]["close"])
    exit_reason = "time"
    trail = pd.to_numeric(data["close"], errors="coerce").rolling(config.trail_ma).mean()
    end_idx = min(len(data) - 1, entry_idx + config.max_hold_bars - 1)

    for idx in range(entry_idx, end_idx + 1):
        row = data.iloc[idx]
        high = float(row["high"])
        low = float(row["low"])
        close = float(row["close"])

        if _hits_stop(side, high, low, current_stop):
            exit_idx = idx
            exit_price = _apply_exit_slippage(current_stop, side, config.slippage_bps)
            gross_pct += remaining_fraction * _gross_pct(entry, exit_price, side)
            exit_reason = "partial_then_stop" if partial_done else "stop"
            break

        if not partial_done and _hits_target(side, high, low, partial_target):
            partial_done = True
            partial_exit = _apply_exit_slippage(partial_target, side, config.slippage_bps)
            partial_exit_time = pd.Timestamp(row["time"])
            gross_pct += partial_fraction * _gross_pct(entry, partial_exit, side)
            remaining_fraction = 1.0 - partial_fraction
            if config.move_stop_to_breakeven:
                current_stop = entry

        if partial_done and remaining_fraction > 0:
            ma_value = trail.iloc[idx]
            if pd.notna(ma_value) and _breaks_trailing_ma(side, close, float(ma_value)):
                exit_idx = idx
                exit_price = _apply_exit_slippage(close, side, config.slippage_bps)
                gross_pct += remaining_fraction * _gross_pct(entry, exit_price, side)
                exit_reason = f"trail_{config.trail_ma}ma"
                break
    else:
        exit_idx = end_idx
        exit_price = _apply_exit_slippage(float(data.iloc[exit_idx]["close"]), side, config.slippage_bps)
        gross_pct += remaining_fraction * _gross_pct(entry, exit_price, side)

    mfe_r, mae_r, mfe_pct, mae_pct = _mfe_mae(side, data, entry_idx, exit_idx, entry, stop)
    weighted_exit = partial_exit * partial_fraction + exit_price * remaining_fraction if partial_done else exit_price
    return {
        "exit_idx": exit_idx,
        "exit_price": weighted_exit,
        "exit_reason": exit_reason,
        "gross_pct": gross_pct,
        "partial_exit_time": partial_exit_time,
        "partial_exit": partial_exit,
        "partial_fraction": partial_fraction if partial_done else 0.0,
        "mfe_r": mfe_r,
        "mae_r": mae_r,
        "mfe_pct": mfe_pct,
        "mae_pct": mae_pct,
    }


def _find_exit_index(
    side: str,
    data: pd.DataFrame,
    entry_idx: int,
    target: float,
    stop: float,
    max_hold_bars: int,
) -> tuple[int, float, str]:
    end_idx = min(len(data) - 1, entry_idx + max_hold_bars - 1)
    for idx in range(entry_idx, end_idx + 1):
        row = data.iloc[idx]
        high = float(row["high"])
        low = float(row["low"])
        if side == "long":
            hit_stop = low <= stop
            hit_target = high >= target
            if hit_stop:
                return idx, stop, "stop"
            if hit_target:
                return idx, target, "target"
        else:
            hit_stop = high >= stop
            hit_target = low <= target
            if hit_stop:
                return idx, stop, "stop"
            if hit_target:
                return idx, target, "target"
    return end_idx, float(data.iloc[end_idx]["close"]), "time"


def _hits_stop(side: str, high: float, low: float, stop: float) -> bool:
    return low <= stop if side == "long" else high >= stop


def _hits_target(side: str, high: float, low: float, target: float) -> bool:
    return high >= target if side == "long" else low <= target


def _breaks_trailing_ma(side: str, close: float, ma_value: float) -> bool:
    return close < ma_value if side == "long" else close > ma_value


def _mfe_mae(
    side: str,
    data: pd.DataFrame,
    entry_idx: int,
    exit_idx: int,
    entry: float,
    stop: float,
) -> tuple[float, float, float, float]:
    risk_abs = max(abs(entry - stop), 1e-12)
    window = data.iloc[entry_idx : exit_idx + 1]
    if side == "long":
        best = float(window["high"].max())
        worst = float(window["low"].min())
        mfe_pct = best / entry - 1.0
        mae_pct = max(entry / worst - 1.0, 0.0)
        return (best - entry) / risk_abs, max(entry - worst, 0.0) / risk_abs, mfe_pct, mae_pct
    best = float(window["low"].min())
    worst = float(window["high"].max())
    mfe_pct = entry / best - 1.0
    mae_pct = max(worst / entry - 1.0, 0.0)
    return (entry - best) / risk_abs, max(worst - entry, 0.0) / risk_abs, mfe_pct, mae_pct


def _target_price(entry: float, stop: float, candidate: SetupCandidate, config: BacktestConfig) -> float:
    if config.target_model == "r_multiple":
        risk = abs(entry - stop)
        return entry + risk * config.r_multiple if candidate.side == "long" else entry - risk * config.r_multiple
    return float(candidate.target)


def _risk_pct(entry: float, stop: float, side: str) -> float:
    if entry <= 0:
        return 0.0
    if side == "long":
        return max((entry - stop) / entry, 0.0)
    return max((stop - entry) / entry, 0.0)


def _gross_pct(entry: float, exit_price: float, side: str) -> float:
    if side == "long":
        return exit_price / entry - 1.0
    return (entry - exit_price) / entry if entry > 0 else 0.0


def _apply_entry_slippage(price: float, side: str, slippage_bps: float) -> float:
    slip = slippage_bps / 10_000.0
    return price * (1.0 + slip) if side == "long" else price * (1.0 - slip)


def _apply_exit_slippage(price: float, side: str, slippage_bps: float) -> float:
    slip = slippage_bps / 10_000.0
    return price * (1.0 - slip) if side == "long" else price * (1.0 + slip)


def _funding_pct(
    side: str,
    entry_time: pd.Timestamp,
    exit_time: pd.Timestamp,
    latest_funding_rate: float,
    funding_history: pd.DataFrame | None,
) -> tuple[float, str]:
    side_multiplier = -1.0 if side == "long" else 1.0
    if funding_history is not None and not funding_history.empty:
        history = funding_history.copy()
        history["time"] = pd.to_datetime(history["time"], utc=True)
        mask = (history["time"] >= entry_time) & (history["time"] <= exit_time)
        rates = pd.to_numeric(history.loc[mask, "funding_rate"], errors="coerce").dropna()
        if not rates.empty:
            return side_multiplier * float(rates.sum()), "history"
    hours = max((exit_time - entry_time).total_seconds() / 3600.0, 0.0)
    return side_multiplier * float(latest_funding_rate or 0.0) * hours, "latest_context"


def _candidate_passes_regime(candidate: SetupCandidate, config: SignalConfig) -> bool:
    if candidate.side == "long":
        return candidate.regime in config.long_allowed_regimes
    return candidate.regime in config.short_allowed_regimes


def _regime_lookup_for_data(data: pd.DataFrame, regimes: pd.DataFrame | None) -> dict[pd.Timestamp, str]:
    if regimes is None or regimes.empty:
        return {pd.Timestamp(time): "unknown" for time in data["time"]}
    return {pd.Timestamp(time): regime_at(regimes, pd.Timestamp(time)) for time in data["time"]}


def _summary_row(label: str, frame: pd.DataFrame) -> dict[str, object]:
    if frame.empty:
        return {
            "group": label,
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
            "funding_sources": "",
            **empty_ev_breakdown(),
        }
    net_r = pd.to_numeric(frame["net_r"], errors="coerce").fillna(0.0)
    wins = net_r[net_r > 0]
    losses = net_r[net_r < 0]
    gross_profit = float(wins.sum())
    gross_loss = abs(float(losses.sum()))
    cumulative = net_r.cumsum()
    drawdown = cumulative - cumulative.cummax()
    mfe_r = pd.to_numeric(frame.get("mfe_r", pd.Series(dtype=float)), errors="coerce").fillna(0.0)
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
        "avg_mfe_r": round(float(mfe_r.mean()), 6),
        "p95_mfe_r": round(float(mfe_r.quantile(0.95)), 6),
        "profit_factor": round(gross_profit / gross_loss, 6) if gross_loss > 0 else float("inf"),
        "max_drawdown_r": round(abs(float(drawdown.min())), 6),
        "avg_holding_bars": round(float(pd.to_numeric(frame["holding_bars"], errors="coerce").mean()), 2),
        "funding_sources": ",".join(sorted({str(value) for value in frame["funding_source"].dropna()})),
        **ev_breakdown(net_r),
    }

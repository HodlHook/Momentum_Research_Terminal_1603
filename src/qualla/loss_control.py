from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .ev import ev_breakdown
from .signals import prepare_ohlcv
from .storage import ensure_dir, load_candles


@dataclass(frozen=True)
class LossControlRule:
    rule_id: str
    description: str
    ma_reclaim: int | None = None
    ma_reclaim_before_r: float | None = None
    close_beyond_entry_after_bars: int | None = None
    failed_breakdown_bars: int | None = None
    no_mfe_r: float | None = None
    no_mfe_bars: int | None = None
    activate_stop_after_r: float | None = None
    activated_stop_r: float = 0.0
    retest_entry_r: float | None = None
    retest_entry_bars: int | None = None
    pilot_fraction: float | None = None
    pilot_confirm_r: float | None = None
    pilot_confirm_bars: int | None = None


@dataclass(frozen=True)
class BaselineSpec:
    baseline_id: str
    trades_path: Path
    data_dir: Path
    filter_id: str
    description: str


@dataclass(frozen=True)
class LossControlCostConfig:
    fee_rate_bps: float = 5.0
    slippage_bps: float = 5.0


def default_loss_control_rules() -> list[LossControlRule]:
    rules = [
        LossControlRule("baseline", "Reported baseline trade outcomes"),
        LossControlRule("ma10_reclaim_before_1r", "Exit if close reclaims 10MA before +1R", ma_reclaim=10, ma_reclaim_before_r=1.0),
    ]
    rules.extend(
        LossControlRule(
            f"close_beyond_entry_after_{bars}b",
            f"Exit if close is beyond entry after {bars} bar(s)",
            close_beyond_entry_after_bars=bars,
        )
        for bars in [1, 2, 3]
    )
    rules.extend(
        LossControlRule(
            f"failed_breakdown_close_{bars}b",
            f"Exit if breakdown fails and closes beyond entry within {bars} bar(s)",
            failed_breakdown_bars=bars,
        )
        for bars in [1, 2, 3]
    )
    rules.extend(
        LossControlRule(
            f"no_{threshold:g}r_followthrough_by_{bars}b",
            f"Exit if trade has not reached +{threshold:g}R by {bars} bar(s)",
            no_mfe_r=threshold,
            no_mfe_bars=bars,
        )
        for threshold, bars in [(0.5, 1), (0.5, 2), (0.5, 3), (1.0, 3), (1.0, 5), (1.0, 7)]
    )
    rules.extend(
        [
            LossControlRule(
                "retest_entry_0.25r_within_3b",
                "Enter only on a 0.25R retest toward invalidation within 3 bars",
                retest_entry_r=0.25,
                retest_entry_bars=3,
            ),
            LossControlRule(
                "retest_entry_0.5r_within_3b",
                "Enter only on a 0.5R retest toward invalidation within 3 bars",
                retest_entry_r=0.5,
                retest_entry_bars=3,
            ),
            LossControlRule(
                "retest_entry_0.25r_within_5b",
                "Enter only on a 0.25R retest toward invalidation within 5 bars",
                retest_entry_r=0.25,
                retest_entry_bars=5,
            ),
            LossControlRule(
                "pilot_half_confirm_0.5r_by_2b",
                "Half-size unless trade confirms with +0.5R by 2 bars",
                pilot_fraction=0.5,
                pilot_confirm_r=0.5,
                pilot_confirm_bars=2,
            ),
            LossControlRule(
                "pilot_half_confirm_1r_by_3b",
                "Half-size unless trade confirms with +1R by 3 bars",
                pilot_fraction=0.5,
                pilot_confirm_r=1.0,
                pilot_confirm_bars=3,
            ),
            LossControlRule(
                "breakeven_after_1r",
                "After +1R, move stop to breakeven",
                activate_stop_after_r=1.0,
                activated_stop_r=0.0,
            ),
            LossControlRule(
                "soft_be_minus_0.25r_after_1r",
                "After +1R, move stop to -0.25R",
                activate_stop_after_r=1.0,
                activated_stop_r=-0.25,
            ),
            LossControlRule(
                "no_0.5r_by_2b_plus_breakeven_after_1r",
                "Exit if no +0.5R by 2 bars, then breakeven after +1R",
                no_mfe_r=0.5,
                no_mfe_bars=2,
                activate_stop_after_r=1.0,
                activated_stop_r=0.0,
            ),
            LossControlRule(
                "ma10_reclaim_plus_breakeven_after_1r",
                "10MA reclaim before +1R, then breakeven after +1R",
                ma_reclaim=10,
                ma_reclaim_before_r=1.0,
                activate_stop_after_r=1.0,
                activated_stop_r=0.0,
            ),
        ]
    )
    return rules


def default_baselines() -> list[BaselineSpec]:
    return [
        BaselineSpec(
            baseline_id="original_short_bear",
            trades_path=Path("reports/trades.csv"),
            data_dir=Path("data"),
            filter_id="original_short_bear",
            description="Original short breakout trades in bear regime",
        ),
        BaselineSpec(
            baseline_id="home_run_short_weak_bear",
            trades_path=Path("reports/home_run_short_weak/trades.csv"),
            data_dir=Path("data"),
            filter_id="home_run_short_weak_bear",
            description="Home-run weak short trades in bear regime",
        ),
        BaselineSpec(
            baseline_id="raw_10ma_fail",
            trades_path=Path("reports/binance_futures_late_bear_optimize_10ma/optimization_base_trades.csv"),
            data_dir=Path("data/binance_futures"),
            filter_id="raw_10ma_fail",
            description="Raw Binance futures 10MA-fail late-bear shorts",
        ),
        BaselineSpec(
            baseline_id="strict_filtered_10ma_fail",
            trades_path=Path("reports/binance_futures_late_bear_optimize_10ma/optimization_base_trades.csv"),
            data_dir=Path("data/binance_futures"),
            filter_id="strict_filtered_10ma_fail",
            description="10MA fail with risk <= 8%, bounce 12-25%, ret90 <= -40%, BTC 20d >= 0",
        ),
    ]


def run_loss_control_study(
    baselines: list[BaselineSpec],
    rules: list[LossControlRule],
    reports_dir: Path,
    interval: str = "1d",
    costs: LossControlCostConfig = LossControlCostConfig(),
) -> tuple[pd.DataFrame, pd.DataFrame]:
    ensure_dir(reports_dir)
    all_trades: list[pd.DataFrame] = []
    all_summaries: list[pd.DataFrame] = []
    for baseline in baselines:
        trades = load_baseline_trades(baseline)
        if trades.empty:
            continue
        simulated = simulate_loss_control_baseline(trades, baseline, rules, interval=interval, costs=costs)
        summary = summarize_loss_control(simulated)
        baseline_summary = summary[summary["rule_id"] == "baseline"]
        if not baseline_summary.empty:
            base = baseline_summary.iloc[0]
            summary["expectancy_delta_r"] = summary["expectancy_r"] - float(base["expectancy_r"])
            summary["opportunity_expectancy_delta_r"] = summary["opportunity_expectancy_r"] - float(base["opportunity_expectancy_r"])
            summary["avg_win_delta_r"] = summary["avg_win_r"] - float(base["avg_win_r"])
            summary["avg_loss_delta_r"] = summary["avg_loss_r"] - float(base["avg_loss_r"])
            summary["median_win_delta_r"] = summary["median_win_r"] - float(base["median_win_r"])
            summary["median_loss_delta_r"] = summary["median_loss_r"] - float(base["median_loss_r"])
        all_trades.append(simulated)
        all_summaries.append(summary)

    trades_df = pd.concat(all_trades, ignore_index=True) if all_trades else pd.DataFrame()
    summary_df = pd.concat(all_summaries, ignore_index=True) if all_summaries else pd.DataFrame()
    summary_path = reports_dir / "loss_control_summary.csv"
    trades_path = reports_dir / "loss_control_trades.csv"
    markdown_path = reports_dir / "loss_control_summary.md"
    summary_df.to_csv(summary_path, index=False)
    trades_df.to_csv(trades_path, index=False)
    markdown_path.write_text(loss_control_markdown(summary_df), encoding="utf-8")
    return summary_df, trades_df


def load_baseline_trades(spec: BaselineSpec) -> pd.DataFrame:
    if not spec.trades_path.exists():
        return pd.DataFrame()
    trades = pd.read_csv(spec.trades_path)
    if trades.empty:
        return trades
    if "side" not in trades.columns:
        trades["side"] = "short"
    filtered = _filter_baseline_trades(trades, spec.filter_id).copy()
    filtered["baseline_id"] = spec.baseline_id
    filtered["baseline_description"] = spec.description
    return filtered.reset_index(drop=True)


def simulate_loss_control_baseline(
    trades: pd.DataFrame,
    baseline: BaselineSpec,
    rules: list[LossControlRule],
    interval: str = "1d",
    costs: LossControlCostConfig = LossControlCostConfig(),
) -> pd.DataFrame:
    candles_cache: dict[str, pd.DataFrame] = {}
    rows: list[dict[str, object]] = []
    for _, trade in trades.iterrows():
        coin = str(trade["coin"])
        if coin not in candles_cache:
            candles_cache[coin] = _with_loss_indicators(load_candles(coin, interval, baseline.data_dir))
        candles = candles_cache[coin]
        for rule in rules:
            rows.append(simulate_trade_with_rule(trade, candles, rule, costs))
    return pd.DataFrame(rows)


def simulate_trade_with_rule(
    trade: pd.Series,
    candles: pd.DataFrame,
    rule: LossControlRule,
    costs: LossControlCostConfig = LossControlCostConfig(),
) -> dict[str, object]:
    base = _base_result(trade, rule)
    if rule.rule_id == "baseline" or candles.empty:
        return base

    entry_time = pd.Timestamp(trade["entry_time"])
    exit_time = pd.Timestamp(trade["exit_time"])
    entry_idx = _index_at_or_after(candles, entry_time)
    baseline_exit_idx = _index_at_or_after(candles, exit_time)
    if entry_idx is None or baseline_exit_idx is None or baseline_exit_idx < entry_idx:
        base["sim_warning"] = "missing candle path"
        return base

    side = str(trade.get("side", "short") or "short")
    entry = _float_value(trade.get("entry"), 0.0)
    stop = _float_value(trade.get("stop"), 0.0)
    risk_abs = abs(entry - stop)
    risk_pct = _float_value(trade.get("risk_pct"), risk_abs / entry if entry > 0 else 0.0)
    if entry <= 0 or risk_abs <= 0 or risk_pct <= 0:
        base["sim_warning"] = "invalid risk"
        return base

    if rule.pilot_fraction is not None:
        base = _apply_pilot_sizing(base, trade, candles, entry_idx, baseline_exit_idx, side, entry, risk_abs, rule)

    if rule.retest_entry_r is not None:
        retest_idx = _find_retest_entry_index(
            candles=candles,
            side=side,
            start_idx=entry_idx,
            end_idx=baseline_exit_idx,
            entry=entry,
            stop=stop,
            risk_abs=risk_abs,
            retest_r=rule.retest_entry_r,
            retest_bars=rule.retest_entry_bars or 1,
        )
        if retest_idx is None:
            base.update(
                {
                    "count_trade": False,
                    "rule_triggered": True,
                    "exit_reason": "missed_retest_entry",
                    "gross_pct": 0.0,
                    "net_pct": 0.0,
                    "gross_r": 0.0,
                    "net_r": 0.0,
                    "holding_bars": 0,
                    "mfe_r": 0.0,
                    "mae_r": 0.0,
                }
            )
            return base
        entry_idx = retest_idx
        entry = _retest_entry_price(side, entry, risk_abs, rule.retest_entry_r)
        risk_abs = abs(entry - stop)
        risk_pct = risk_abs / entry if entry > 0 else 0.0
        if entry <= 0 or risk_abs <= 0 or risk_pct <= 0:
            base.update({"count_trade": False, "rule_triggered": True, "exit_reason": "invalid_retest_risk"})
            return base
        base.update(
            {
                "entry_time": pd.Timestamp(candles.iloc[entry_idx]["time"]).isoformat(),
                "entry": round(float(entry), 10),
                "risk_pct": round(float(risk_pct), 8),
                "rule_triggered": True,
            }
        )

    current_mfe = 0.0
    activated_stop_price: float | None = None
    activated_from_idx: int | None = None
    early_exit: tuple[int, float, str] | None = None

    for idx in range(entry_idx, baseline_exit_idx + 1):
        row = candles.iloc[idx]
        bars_held = idx - entry_idx + 1
        high = float(row["high"])
        low = float(row["low"])
        close = float(row["close"])
        current_mfe = max(current_mfe, _bar_mfe_r(side, high, low, entry, risk_abs))

        if (
            activated_stop_price is not None
            and activated_from_idx is not None
            and idx >= activated_from_idx
            and _hits_stop(side, high, low, activated_stop_price)
        ):
            early_exit = (idx, activated_stop_price, f"activated_stop_{rule.activated_stop_r:g}r")
            break

        if _ma_reclaim_exit(side, row, rule, current_mfe):
            early_exit = (idx, close, f"ma{rule.ma_reclaim}_reclaim")
            break

        if _close_beyond_entry_exit(side, close, entry, bars_held, rule.close_beyond_entry_after_bars):
            early_exit = (idx, close, f"close_beyond_entry_after_{rule.close_beyond_entry_after_bars}b")
            break

        if _failed_breakdown_exit(side, close, entry, bars_held, rule.failed_breakdown_bars):
            early_exit = (idx, close, f"failed_breakdown_close_{rule.failed_breakdown_bars}b")
            break

        if (
            rule.no_mfe_r is not None
            and rule.no_mfe_bars is not None
            and bars_held == rule.no_mfe_bars
            and current_mfe < rule.no_mfe_r
        ):
            early_exit = (idx, close, f"no_{rule.no_mfe_r:g}r_by_{rule.no_mfe_bars}b")
            break

        if (
            rule.activate_stop_after_r is not None
            and activated_stop_price is None
            and current_mfe >= rule.activate_stop_after_r
        ):
            activated_stop_price = _price_at_r(side, entry, risk_abs, rule.activated_stop_r)
            activated_from_idx = idx + 1

    if early_exit is None:
        if rule.retest_entry_r is not None:
            return _reprice_baseline_exit(base, trade, candles, entry_idx, baseline_exit_idx, side, entry, stop, risk_pct, costs)
        return base

    exit_idx, raw_exit_price, exit_reason = early_exit
    exit_price = _apply_exit_slippage(raw_exit_price, side, costs.slippage_bps)
    gross_pct = _gross_pct(entry, exit_price, side)
    cost_pct = _cost_pct(trade, costs)
    funding_pct = _prorated_funding_pct(trade, exit_idx - entry_idx + 1)
    net_pct = gross_pct - cost_pct + funding_pct
    net_r = net_pct / risk_pct
    mfe_r, mae_r = _mfe_mae(side, candles, entry_idx, exit_idx, entry, stop)

    base.update(
        {
            "exit_time": pd.Timestamp(candles.iloc[exit_idx]["time"]).isoformat(),
            "exit": round(float(exit_price), 10),
            "exit_reason": exit_reason,
            "rule_triggered": True,
            "gross_pct": round(float(gross_pct), 8),
            "net_pct": round(float(net_pct), 8),
            "gross_r": round(float(gross_pct / risk_pct), 6),
            "net_r": round(float(net_r), 6),
            "funding_pct": round(float(funding_pct), 8),
            "cost_pct": round(float(cost_pct), 8),
            "holding_bars": int(exit_idx - entry_idx + 1),
            "mfe_r": round(float(mfe_r), 6),
            "mae_r": round(float(mae_r), 6),
            "sim_warning": "",
        }
    )
    return base


def summarize_loss_control(trades: pd.DataFrame) -> pd.DataFrame:
    if trades.empty:
        return pd.DataFrame()
    rows = []
    for (baseline_id, rule_id), frame in trades.groupby(["baseline_id", "rule_id"], sort=False):
        baseline_description = str(frame["baseline_description"].iloc[0])
        rule_description = str(frame["rule_description"].iloc[0])
        rows.append(_summary_row(str(baseline_id), baseline_description, str(rule_id), rule_description, frame))
    return pd.DataFrame(rows)


def loss_control_markdown(summary: pd.DataFrame) -> str:
    lines = ["# Loss-Control Study", ""]
    if summary.empty:
        lines.append("No results.")
        return "\n".join(lines) + "\n"
    for baseline_id, frame in summary.groupby("baseline_id", sort=False):
        lines.extend([f"## {baseline_id}", ""])
        ranked = frame.sort_values(["expectancy_r", "profit_factor"], ascending=[False, False]).head(8)
        columns = [
            "rule_id",
            "trades",
            "missed_trades",
            "triggered_trades",
            "win_rate",
            "expectancy_r",
            "opportunity_expectancy_r",
            "expectancy_delta_r",
            "opportunity_expectancy_delta_r",
            "avg_win_r",
            "median_win_r",
            "avg_loss_r",
            "median_loss_r",
            "profit_factor",
            "max_drawdown_r",
            "ev_r",
            "adjusted_ev_r",
            "ev_verdict",
        ]
        lines.append(_markdown_table(ranked[[column for column in columns if column in ranked.columns]]))
        lines.append("")
    return "\n".join(lines)


def _filter_baseline_trades(trades: pd.DataFrame, filter_id: str) -> pd.DataFrame:
    if filter_id == "original_short_bear":
        return trades[(trades["side"].astype(str) == "short") & (trades["regime"].astype(str) == "bear")]
    if filter_id == "home_run_short_weak_bear":
        return trades[(trades["side"].astype(str) == "short") & (trades["regime"].astype(str) == "bear")]
    if filter_id == "strict_filtered_10ma_fail":
        return trades[
            (pd.to_numeric(trades["risk_pct"], errors="coerce") <= 0.08)
            & (pd.to_numeric(trades["bounce_pct"], errors="coerce").between(0.12, 0.25))
            & (pd.to_numeric(trades["ret_90d"], errors="coerce") <= -0.40)
            & (pd.to_numeric(trades["btc_ret_20d"], errors="coerce") >= 0.0)
        ]
    return trades


def _base_result(trade: pd.Series, rule: LossControlRule) -> dict[str, object]:
    return {
        "baseline_id": trade.get("baseline_id", ""),
        "baseline_description": trade.get("baseline_description", ""),
        "rule_id": rule.rule_id,
        "rule_description": rule.description,
        "coin": trade.get("coin", ""),
        "side": trade.get("side", "short"),
        "signal_time": _iso_or_blank(trade.get("signal_time")),
        "entry_time": _iso_or_blank(trade.get("entry_time")),
        "exit_time": _iso_or_blank(trade.get("exit_time")),
        "entry": _float_value(trade.get("entry"), 0.0),
        "stop": _float_value(trade.get("stop"), 0.0),
        "exit": _float_value(trade.get("exit"), 0.0),
        "exit_reason": trade.get("exit_reason", ""),
        "rule_triggered": False,
        "count_trade": True,
        "gross_pct": _float_value(trade.get("gross_pct"), 0.0),
        "net_pct": _float_value(trade.get("net_pct"), 0.0),
        "risk_pct": _float_value(trade.get("risk_pct"), 0.0),
        "gross_r": _float_value(trade.get("gross_r"), 0.0),
        "net_r": _float_value(trade.get("net_r"), 0.0),
        "funding_pct": _float_value(trade.get("funding_pct"), 0.0),
        "cost_pct": _float_value(trade.get("cost_pct"), 0.0),
        "holding_bars": int(_float_value(trade.get("holding_bars"), 0.0)),
        "mfe_r": _float_value(trade.get("mfe_r"), 0.0),
        "mae_r": _float_value(trade.get("mae_r"), 0.0),
        "sim_warning": "",
    }


def _summary_row(
    baseline_id: str,
    baseline_description: str,
    rule_id: str,
    rule_description: str,
    frame: pd.DataFrame,
) -> dict[str, object]:
    if "count_trade" in frame.columns:
        active = frame[pd.Series(frame["count_trade"], index=frame.index).astype(bool)]
    else:
        active = frame
    net = pd.to_numeric(active["net_r"], errors="coerce").fillna(0.0)
    opportunity_net = pd.to_numeric(frame["net_r"], errors="coerce").fillna(0.0)
    wins = net[net > 0]
    losses = net[net < 0]
    cumulative = net.cumsum()
    drawdown = cumulative - cumulative.cummax()
    gross_profit = float(wins.sum())
    gross_loss = abs(float(losses.sum()))
    return {
        "baseline_id": baseline_id,
        "baseline_description": baseline_description,
        "rule_id": rule_id,
        "rule_description": rule_description,
        "candidate_trades": int(len(frame)),
        "trades": int(len(active)),
        "missed_trades": int(len(frame) - len(active)),
        "triggered_trades": int(pd.Series(frame["rule_triggered"]).astype(bool).sum()),
        "win_rate": round(float((net > 0).mean()), 4),
        "expectancy_r": round(float(net.mean()), 6),
        "opportunity_expectancy_r": round(float(opportunity_net.mean()), 6),
        "median_r": round(float(net.median()), 6),
        "avg_win_r": round(float(wins.mean()), 6) if not wins.empty else 0.0,
        "median_win_r": round(float(wins.median()), 6) if not wins.empty else 0.0,
        "p75_win_r": round(float(wins.quantile(0.75)), 6) if not wins.empty else 0.0,
        "p90_win_r": round(float(wins.quantile(0.90)), 6) if not wins.empty else 0.0,
        "avg_loss_r": round(float(losses.mean()), 6) if not losses.empty else 0.0,
        "median_loss_r": round(float(losses.median()), 6) if not losses.empty else 0.0,
        "p10_loss_r": round(float(losses.quantile(0.10)), 6) if not losses.empty else 0.0,
        "profit_factor": round(gross_profit / gross_loss, 6) if gross_loss > 0 else float("inf"),
        "max_r": round(float(net.max()), 6),
        "wins_ge_3r": int((net >= 3.0).sum()),
        "wins_ge_5r": int((net >= 5.0).sum()),
        "max_drawdown_r": round(abs(float(drawdown.min())), 6),
        "avg_holding_bars": round(float(pd.to_numeric(active["holding_bars"], errors="coerce").mean()), 2) if not active.empty else 0.0,
        "mfe_ge_1r": round(float((pd.to_numeric(active["mfe_r"], errors="coerce") >= 1.0).mean()), 4) if not active.empty else 0.0,
        "mfe_ge_2r": round(float((pd.to_numeric(active["mfe_r"], errors="coerce") >= 2.0).mean()), 4) if not active.empty else 0.0,
        "mfe_ge_3r": round(float((pd.to_numeric(active["mfe_r"], errors="coerce") >= 3.0).mean()), 4) if not active.empty else 0.0,
        **ev_breakdown(net),
    }


def _with_loss_indicators(candles: pd.DataFrame) -> pd.DataFrame:
    if candles.empty:
        return candles
    data = prepare_ohlcv(candles)
    close = pd.to_numeric(data["close"], errors="coerce")
    for window in [10, 20]:
        data[f"ma{window}"] = close.rolling(window).mean()
    return data


def _index_at_or_after(candles: pd.DataFrame, timestamp: pd.Timestamp) -> int | None:
    if candles.empty:
        return None
    time = pd.to_datetime(candles["time"], utc=True)
    ts = pd.Timestamp(timestamp)
    if ts.tzinfo is None:
        ts = ts.tz_localize("UTC")
    else:
        ts = ts.tz_convert("UTC")
    matches = time[time >= ts]
    if matches.empty:
        return None
    return int(matches.index[0])


def _apply_pilot_sizing(
    base: dict[str, object],
    trade: pd.Series,
    candles: pd.DataFrame,
    entry_idx: int,
    exit_idx: int,
    side: str,
    entry: float,
    risk_abs: float,
    rule: LossControlRule,
) -> dict[str, object]:
    fraction = max(0.0, min(float(rule.pilot_fraction or 0.0), 1.0))
    confirm_r = rule.pilot_confirm_r
    confirm_bars = rule.pilot_confirm_bars
    if fraction <= 0.0 or confirm_r is None or confirm_bars is None:
        return base
    confirmed = _confirmed_mfe_within_bars(candles, side, entry_idx, exit_idx, entry, risk_abs, confirm_r, confirm_bars)
    if confirmed:
        return base
    for key in ["gross_pct", "net_pct", "gross_r", "net_r", "funding_pct", "cost_pct"]:
        base[key] = round(_float_value(base.get(key), 0.0) * fraction, 8 if key.endswith("_pct") else 6)
    base["rule_triggered"] = True
    base["exit_reason"] = f"pilot_unconfirmed_{base.get('exit_reason', '')}"
    base["sim_warning"] = "pilot result scales reported baseline PnL by pilot fraction when confirmation is absent"
    return base


def _confirmed_mfe_within_bars(
    candles: pd.DataFrame,
    side: str,
    entry_idx: int,
    exit_idx: int,
    entry: float,
    risk_abs: float,
    confirm_r: float,
    confirm_bars: int,
) -> bool:
    end_idx = min(exit_idx, entry_idx + max(confirm_bars, 1) - 1)
    current_mfe = 0.0
    for idx in range(entry_idx, end_idx + 1):
        row = candles.iloc[idx]
        current_mfe = max(current_mfe, _bar_mfe_r(side, float(row["high"]), float(row["low"]), entry, risk_abs))
        if current_mfe >= confirm_r:
            return True
    return False


def _find_retest_entry_index(
    candles: pd.DataFrame,
    side: str,
    start_idx: int,
    end_idx: int,
    entry: float,
    stop: float,
    risk_abs: float,
    retest_r: float,
    retest_bars: int,
) -> int | None:
    limit = _retest_entry_price(side, entry, risk_abs, retest_r)
    search_end = min(end_idx, start_idx + max(retest_bars, 1))
    for idx in range(start_idx + 1, search_end + 1):
        row = candles.iloc[idx]
        high = float(row["high"])
        low = float(row["low"])
        if _hits_stop(side, high, low, stop):
            return None
        if side == "long" and low <= limit:
            return idx
        if side == "short" and high >= limit:
            return idx
    return None


def _retest_entry_price(side: str, entry: float, risk_abs: float, retest_r: float) -> float:
    return entry - retest_r * risk_abs if side == "long" else entry + retest_r * risk_abs


def _reprice_baseline_exit(
    base: dict[str, object],
    trade: pd.Series,
    candles: pd.DataFrame,
    entry_idx: int,
    exit_idx: int,
    side: str,
    entry: float,
    stop: float,
    risk_pct: float,
    costs: LossControlCostConfig,
) -> dict[str, object]:
    exit_price = _float_value(trade.get("exit"), 0.0)
    gross_pct = _gross_pct(entry, exit_price, side)
    cost_pct = _cost_pct(trade, costs)
    funding_pct = _prorated_funding_pct(trade, exit_idx - entry_idx + 1)
    net_pct = gross_pct - cost_pct + funding_pct
    mfe_r, mae_r = _mfe_mae(side, candles, entry_idx, exit_idx, entry, stop)
    base.update(
        {
            "exit_time": pd.Timestamp(candles.iloc[exit_idx]["time"]).isoformat(),
            "exit": round(float(exit_price), 10),
            "exit_reason": f"retest_{trade.get('exit_reason', '')}",
            "rule_triggered": True,
            "gross_pct": round(float(gross_pct), 8),
            "net_pct": round(float(net_pct), 8),
            "gross_r": round(float(gross_pct / risk_pct), 6),
            "net_r": round(float(net_pct / risk_pct), 6),
            "funding_pct": round(float(funding_pct), 8),
            "cost_pct": round(float(cost_pct), 8),
            "holding_bars": int(exit_idx - entry_idx + 1),
            "mfe_r": round(float(mfe_r), 6),
            "mae_r": round(float(mae_r), 6),
            "sim_warning": "retest entry reuses the baseline exit event with the improved entry price",
        }
    )
    return base


def _ma_reclaim_exit(side: str, row: pd.Series, rule: LossControlRule, current_mfe: float) -> bool:
    if rule.ma_reclaim is None:
        return False
    if rule.ma_reclaim_before_r is not None and current_mfe >= rule.ma_reclaim_before_r:
        return False
    ma_value = row.get(f"ma{rule.ma_reclaim}")
    if pd.isna(ma_value):
        return False
    close = float(row["close"])
    return close < float(ma_value) if side == "long" else close > float(ma_value)


def _close_beyond_entry_exit(side: str, close: float, entry: float, bars_held: int, after_bars: int | None) -> bool:
    if after_bars is None or bars_held < after_bars:
        return False
    return close < entry if side == "long" else close > entry


def _failed_breakdown_exit(side: str, close: float, entry: float, bars_held: int, within_bars: int | None) -> bool:
    if within_bars is None or bars_held > within_bars:
        return False
    return close < entry if side == "long" else close > entry


def _bar_mfe_r(side: str, high: float, low: float, entry: float, risk_abs: float) -> float:
    if risk_abs <= 0:
        return 0.0
    return max(high - entry, 0.0) / risk_abs if side == "long" else max(entry - low, 0.0) / risk_abs


def _price_at_r(side: str, entry: float, risk_abs: float, r_value: float) -> float:
    return entry + r_value * risk_abs if side == "long" else entry - r_value * risk_abs


def _hits_stop(side: str, high: float, low: float, stop: float) -> bool:
    return low <= stop if side == "long" else high >= stop


def _gross_pct(entry: float, exit_price: float, side: str) -> float:
    if entry <= 0:
        return 0.0
    return exit_price / entry - 1.0 if side == "long" else (entry - exit_price) / entry


def _apply_exit_slippage(price: float, side: str, slippage_bps: float) -> float:
    slip = slippage_bps / 10_000.0
    return price * (1.0 - slip) if side == "long" else price * (1.0 + slip)


def _mfe_mae(
    side: str,
    data: pd.DataFrame,
    entry_idx: int,
    exit_idx: int,
    entry: float,
    stop: float,
) -> tuple[float, float]:
    risk_abs = max(abs(entry - stop), 1e-12)
    window = data.iloc[entry_idx : exit_idx + 1]
    if side == "long":
        best = float(window["high"].max())
        worst = float(window["low"].min())
        return max(best - entry, 0.0) / risk_abs, max(entry - worst, 0.0) / risk_abs
    best = float(window["low"].min())
    worst = float(window["high"].max())
    return max(entry - best, 0.0) / risk_abs, max(worst - entry, 0.0) / risk_abs


def _cost_pct(trade: pd.Series, costs: LossControlCostConfig) -> float:
    value = _float_value(trade.get("cost_pct"), float("nan"))
    if pd.notna(value) and value > 0:
        return value
    return 2.0 * costs.fee_rate_bps / 10_000.0


def _prorated_funding_pct(trade: pd.Series, new_holding_bars: int) -> float:
    original = _float_value(trade.get("funding_pct"), 0.0)
    original_holding = max(int(_float_value(trade.get("holding_bars"), new_holding_bars)), 1)
    return original * min(max(new_holding_bars, 0), original_holding) / original_holding


def _float_value(value: object, default: float = 0.0) -> float:
    parsed = pd.to_numeric(pd.Series([value]), errors="coerce").iloc[0]
    return float(default if pd.isna(parsed) else parsed)


def _iso_or_blank(value: object) -> str:
    if value is None or pd.isna(value):
        return ""
    return pd.Timestamp(value).isoformat()


def _markdown_table(df: pd.DataFrame) -> str:
    if df.empty:
        return ""
    headers = list(df.columns)
    body = [[_format_cell(value) for value in row] for row in df.itertuples(index=False, name=None)]
    widths = [max(len(str(header)), *(len(row[index]) for row in body)) for index, header in enumerate(headers)]
    lines = [
        "| " + " | ".join(str(header).ljust(widths[index]) for index, header in enumerate(headers)) + " |",
        "| " + " | ".join("-" * widths[index] for index in range(len(headers))) + " |",
    ]
    lines.extend("| " + " | ".join(row[index].ljust(widths[index]) for index in range(len(headers))) + " |" for row in body)
    return "\n".join(lines)


def _format_cell(value: object) -> str:
    if pd.isna(value):
        return ""
    if isinstance(value, float):
        return f"{value:.6g}"
    return str(value)

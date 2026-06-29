from __future__ import annotations

from dataclasses import asdict, dataclass
from itertools import product

import pandas as pd

from .ev import empty_ev_breakdown, ev_breakdown


@dataclass(frozen=True)
class LateBearOptimizationVariant:
    variant_id: str
    stop_model: str
    trail_ma: int
    market_filter: str | None = None
    max_risk_pct: float | None = None
    min_bounce_pct: float | None = None
    max_bounce_pct: float | None = None
    min_ret_30d: float | None = None
    max_ret_30d: float | None = None
    max_ret_90d: float | None = None
    max_ret_180d: float | None = None
    min_adr_pct: float | None = None
    max_adr_pct: float | None = None
    min_liquidity_score: float | None = None


@dataclass(frozen=True)
class LateBearOptimizationConfig:
    train_fraction: float = 0.60
    min_train_trades: int = 25
    min_test_trades: int = 15
    min_profit_factor: float = 1.20
    max_largest_win_share: float = 0.50
    walk_train_days: int = 240
    walk_test_days: int = 60


def build_late_bear_variants(
    stop_models: list[str],
    trail_mas: list[int],
    market_filters: list[str | None],
    max_risk_pcts: list[float | None],
    bounce_ranges: list[tuple[float | None, float | None]],
    min_ret_30ds: list[float | None],
    max_ret_30ds: list[float | None],
    max_ret_90ds: list[float | None],
    max_ret_180ds: list[float | None],
    min_adr_pcts: list[float | None],
    max_adr_pcts: list[float | None],
    min_liquidity_scores: list[float | None],
) -> list[LateBearOptimizationVariant]:
    variants: list[LateBearOptimizationVariant] = []
    for stop_model, trail_ma, market_filter, max_risk, bounce, min_ret30, max_ret30, ret90, ret180, min_adr, max_adr, min_liq in product(
        stop_models,
        trail_mas,
        market_filters,
        max_risk_pcts,
        bounce_ranges,
        min_ret_30ds,
        max_ret_30ds,
        max_ret_90ds,
        max_ret_180ds,
        min_adr_pcts,
        max_adr_pcts,
        min_liquidity_scores,
    ):
        min_bounce, max_bounce = bounce
        variant = LateBearOptimizationVariant(
            variant_id=_variant_id(
                stop_model,
                trail_ma,
                market_filter,
                max_risk,
                min_bounce,
                max_bounce,
                min_ret30,
                max_ret30,
                ret90,
                ret180,
                min_adr,
                max_adr,
                min_liq,
            ),
            stop_model=stop_model,
            trail_ma=trail_ma,
            market_filter=market_filter,
            max_risk_pct=max_risk,
            min_bounce_pct=min_bounce,
            max_bounce_pct=max_bounce,
            min_ret_30d=min_ret30,
            max_ret_30d=max_ret30,
            max_ret_90d=ret90,
            max_ret_180d=ret180,
            min_adr_pct=min_adr,
            max_adr_pct=max_adr,
            min_liquidity_score=min_liq,
        )
        variants.append(variant)
    return variants


def run_late_bear_optimization(
    trades: pd.DataFrame,
    variants: list[LateBearOptimizationVariant],
    config: LateBearOptimizationConfig = LateBearOptimizationConfig(),
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    prepared = _prepare_trades(trades)
    summary_rows: list[dict[str, object]] = []
    filtered_by_variant: dict[str, pd.DataFrame] = {}

    for variant in variants:
        filtered = _apply_late_bear_variant_prepared(prepared, variant)
        filtered_by_variant[variant.variant_id] = filtered
        train, test = _chronological_train_test_split_prepared(filtered, config.train_fraction)
        all_metrics = summarize_trade_frame(filtered)
        train_metrics = summarize_trade_frame(train)
        test_metrics = summarize_trade_frame(test)
        row = asdict(variant)
        row.update(_prefix_metrics("all", all_metrics))
        row.update(_prefix_metrics("train", train_metrics))
        row.update(_prefix_metrics("test", test_metrics))
        row["selection_score"] = _selection_score(train_metrics, config)
        row["passes_acceptance"] = row["selection_score"] != float("-inf") and _passes_acceptance(test_metrics, config)
        summary_rows.append(row)

    summary = pd.DataFrame(summary_rows)
    if not summary.empty:
        summary = summary.sort_values(
            ["passes_acceptance", "test_expectancy_r", "test_profit_factor", "test_trades", "train_expectancy_r"],
            ascending=[False, False, False, False, False],
        ).reset_index(drop=True)
    walk_forward, walk_trades = _walk_forward_select_filtered(filtered_by_variant, variants, config)
    return summary, walk_forward, walk_trades


def apply_late_bear_variant(trades: pd.DataFrame, variant: LateBearOptimizationVariant) -> pd.DataFrame:
    return _apply_late_bear_variant_prepared(_prepare_trades(trades), variant)


def _apply_late_bear_variant_prepared(trades: pd.DataFrame, variant: LateBearOptimizationVariant) -> pd.DataFrame:
    if trades.empty:
        return trades.copy()
    data = trades
    mask = pd.Series(True, index=data.index)
    if "stop_model" in data.columns:
        mask &= data["stop_model"].astype(str).eq(variant.stop_model)
    if "trail_ma" in data.columns:
        mask &= pd.to_numeric(data["trail_ma"], errors="coerce").eq(variant.trail_ma)
    mask &= _market_filter(data, variant.market_filter)
    mask &= _max_filter(data, "risk_pct", variant.max_risk_pct)
    mask &= _min_filter(data, "bounce_pct", variant.min_bounce_pct)
    mask &= _max_filter(data, "bounce_pct", variant.max_bounce_pct)
    mask &= _min_filter(data, "ret_30d", variant.min_ret_30d)
    mask &= _max_filter(data, "ret_30d", variant.max_ret_30d)
    mask &= _max_filter(data, "ret_90d", variant.max_ret_90d)
    mask &= _max_filter(data, "ret_180d", variant.max_ret_180d)
    mask &= _min_filter(data, "adr_pct", variant.min_adr_pct)
    mask &= _max_filter(data, "adr_pct", variant.max_adr_pct)
    mask &= _min_filter(data, "liquidity_score", variant.min_liquidity_score)
    return data.loc[mask].sort_values("entry_time").reset_index(drop=True)


def add_market_context_features(trades: pd.DataFrame, btc: pd.DataFrame | None, eth: pd.DataFrame | None) -> pd.DataFrame:
    data = _prepare_trades(trades)
    if data.empty:
        return data
    context_key = "signal_time" if "signal_time" in data.columns else "entry_time"
    result = data.copy().sort_values(context_key)
    for prefix, candles in [("btc", btc), ("eth", eth)]:
        context = _market_context_frame(candles, prefix)
        if context.empty:
            result[f"{prefix}_regime"] = "unknown"
            result[f"{prefix}_ret_20d"] = float("nan")
            result[f"{prefix}_ret_60d"] = float("nan")
            result[f"{prefix}_below_ma20"] = False
            result[f"{prefix}_ma10_below_ma20"] = False
            continue
        result = pd.merge_asof(
            result.sort_values(context_key),
            context.sort_values("time"),
            left_on=context_key,
            right_on="time",
            direction="backward",
            tolerance=pd.Timedelta("3D"),
        ).drop(columns=["time"], errors="ignore")
    result["market_bear_count"] = (
        result.get("btc_regime", pd.Series(index=result.index, dtype=object)).eq("bear").astype(int)
        + result.get("eth_regime", pd.Series(index=result.index, dtype=object)).eq("bear").astype(int)
    )
    result["market_bull_count"] = (
        result.get("btc_regime", pd.Series(index=result.index, dtype=object)).eq("bull").astype(int)
        + result.get("eth_regime", pd.Series(index=result.index, dtype=object)).eq("bull").astype(int)
    )
    result["market_regime"] = result.apply(_combined_market_regime, axis=1)
    return result.sort_values("entry_time").reset_index(drop=True)


def chronological_train_test_split(frame: pd.DataFrame, train_fraction: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    return _chronological_train_test_split_prepared(_prepare_trades(frame), train_fraction)


def _chronological_train_test_split_prepared(frame: pd.DataFrame, train_fraction: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    if frame.empty:
        return frame.copy(), frame.copy()
    data = frame.sort_values("entry_time").reset_index(drop=True)
    fraction = min(max(train_fraction, 0.05), 0.95)
    start = data["entry_time"].min()
    end = data["entry_time"].max()
    if start == end:
        split_idx = max(1, min(len(data) - 1, int(len(data) * fraction)))
        return data.iloc[:split_idx].copy(), data.iloc[split_idx:].copy()
    split_time = start + (end - start) * fraction
    train = data[data["entry_time"] < split_time].copy()
    test = data[data["entry_time"] >= split_time].copy()
    if train.empty or test.empty:
        split_idx = max(1, min(len(data) - 1, int(len(data) * fraction)))
        train = data.iloc[:split_idx].copy()
        test = data.iloc[split_idx:].copy()
    return train.reset_index(drop=True), test.reset_index(drop=True)


def walk_forward_select(
    trades: pd.DataFrame,
    variants: list[LateBearOptimizationVariant],
    config: LateBearOptimizationConfig = LateBearOptimizationConfig(),
) -> tuple[pd.DataFrame, pd.DataFrame]:
    prepared = _prepare_trades(trades)
    if prepared.empty:
        return pd.DataFrame(), pd.DataFrame()
    filtered_by_variant = {variant.variant_id: _apply_late_bear_variant_prepared(prepared, variant) for variant in variants}
    return _walk_forward_select_filtered(filtered_by_variant, variants, config)


def _walk_forward_select_filtered(
    filtered_by_variant: dict[str, pd.DataFrame],
    variants: list[LateBearOptimizationVariant],
    config: LateBearOptimizationConfig,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    non_empty = [frame for frame in filtered_by_variant.values() if not frame.empty]
    if not non_empty:
        return pd.DataFrame(), pd.DataFrame()
    combined_times = pd.concat([frame[["entry_time"]] for frame in non_empty], ignore_index=True)
    start = combined_times["entry_time"].min() + pd.Timedelta(days=config.walk_train_days)
    end = combined_times["entry_time"].max()
    rows: list[dict[str, object]] = []
    trade_frames: list[pd.DataFrame] = []
    cursor = start
    while cursor < end:
        train_start = cursor - pd.Timedelta(days=config.walk_train_days)
        train_end = cursor
        test_end = cursor + pd.Timedelta(days=config.walk_test_days)
        selected: tuple[LateBearOptimizationVariant, dict[str, object], pd.DataFrame, float] | None = None
        for variant in variants:
            filtered = filtered_by_variant.get(variant.variant_id, pd.DataFrame())
            if filtered.empty:
                continue
            train = filtered[(filtered["entry_time"] >= train_start) & (filtered["entry_time"] < train_end)]
            metrics = summarize_trade_frame(train)
            score = _selection_score(metrics, config)
            if score == float("-inf"):
                continue
            if selected is None or score > selected[3]:
                selected = (variant, metrics, filtered, score)
        if selected is None:
            rows.append(
                {
                    "train_start": train_start.isoformat(),
                    "train_end": train_end.isoformat(),
                    "test_end": test_end.isoformat(),
                    "variant_id": "",
                    "selected": False,
                    "reason": "no qualifying train variant",
                }
            )
            cursor = test_end
            continue
        variant, train_metrics, filtered, score = selected
        test = filtered[(filtered["entry_time"] >= train_end) & (filtered["entry_time"] < test_end)].copy()
        test_metrics = summarize_trade_frame(test)
        row = {
            "train_start": train_start.isoformat(),
            "train_end": train_end.isoformat(),
            "test_end": test_end.isoformat(),
            "variant_id": variant.variant_id,
            "selected": True,
            "selection_score": round(score, 6),
        }
        row.update(asdict(variant))
        row.update(_prefix_metrics("train", train_metrics))
        row.update(_prefix_metrics("test", test_metrics))
        rows.append(row)
        if not test.empty:
            test = test.copy()
            test["walk_train_start"] = train_start.isoformat()
            test["walk_train_end"] = train_end.isoformat()
            test["walk_test_end"] = test_end.isoformat()
            test["selected_variant_id"] = variant.variant_id
            trade_frames.append(test)
        cursor = test_end

    walk_forward = pd.DataFrame(rows)
    walk_trades = pd.concat(trade_frames, ignore_index=True) if trade_frames else pd.DataFrame()
    return walk_forward, walk_trades


def summarize_trade_frame(frame: pd.DataFrame) -> dict[str, object]:
    if frame.empty:
        return _empty_metrics()
    net_r = pd.to_numeric(frame["net_r"], errors="coerce").fillna(0.0)
    wins = net_r[net_r > 0]
    losses = net_r[net_r < 0]
    gross_profit = float(wins.sum())
    gross_loss = abs(float(losses.sum()))
    cumulative = net_r.cumsum()
    drawdown = cumulative - cumulative.cummax()
    mfe = pd.to_numeric(frame.get("mfe_r", pd.Series(index=frame.index, dtype=float)), errors="coerce").fillna(0.0)
    largest_win_share = float(wins.max() / gross_profit) if gross_profit > 0 and not wins.empty else 0.0
    return {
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
        "largest_win_share": round(largest_win_share, 6),
        "avg_holding_bars": round(float(pd.to_numeric(frame.get("holding_bars", pd.Series(index=frame.index, dtype=float)), errors="coerce").mean()), 2),
        **ev_breakdown(net_r),
    }


def _passes_acceptance(metrics: dict[str, object], config: LateBearOptimizationConfig) -> bool:
    return (
        int(metrics["trades"]) >= config.min_test_trades
        and float(metrics["expectancy_r"]) > 0.0
        and float(metrics["profit_factor"]) >= config.min_profit_factor
        and float(metrics["largest_win_share"]) <= config.max_largest_win_share
    )


def _selection_score(metrics: dict[str, object], config: LateBearOptimizationConfig) -> float:
    if int(metrics["trades"]) < config.min_train_trades:
        return float("-inf")
    if float(metrics["expectancy_r"]) <= 0:
        return float("-inf")
    if float(metrics["profit_factor"]) < config.min_profit_factor:
        return float("-inf")
    if float(metrics["largest_win_share"]) > config.max_largest_win_share:
        return float("-inf")
    return (
        float(metrics["expectancy_r"])
        + 0.05 * min(float(metrics["profit_factor"]), 3.0)
        + 0.01 * min(int(metrics["wins_ge_3r"]), 20)
        - 0.002 * float(metrics["max_drawdown_r"])
    )


def _prepare_trades(trades: pd.DataFrame) -> pd.DataFrame:
    data = trades.copy()
    if data.empty:
        return data
    for column in ["signal_time", "entry_time", "exit_time", "partial_exit_time"]:
        if column in data.columns:
            data[column] = pd.to_datetime(data[column], utc=True, errors="coerce")
    return data


def _prefix_metrics(prefix: str, metrics: dict[str, object]) -> dict[str, object]:
    return {f"{prefix}_{key}": value for key, value in metrics.items()}


def _empty_metrics() -> dict[str, object]:
    return {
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
        "largest_win_share": 0.0,
        "avg_holding_bars": 0.0,
        **empty_ev_breakdown(),
    }


def _max_filter(data: pd.DataFrame, column: str, value: float | None) -> pd.Series:
    if value is None or column not in data.columns:
        return pd.Series(True, index=data.index)
    return pd.to_numeric(data[column], errors="coerce") <= value


def _min_filter(data: pd.DataFrame, column: str, value: float | None) -> pd.Series:
    if value is None or column not in data.columns:
        return pd.Series(True, index=data.index)
    return pd.to_numeric(data[column], errors="coerce") >= value


def _market_filter(data: pd.DataFrame, value: str | None) -> pd.Series:
    if value is None or value in {"", "any"}:
        return pd.Series(True, index=data.index)
    if value == "not_bull":
        return data.get("market_regime", pd.Series("unknown", index=data.index)).astype(str).ne("bull")
    if value in {"bull", "bear", "sideways", "unknown"}:
        return data.get("market_regime", pd.Series("unknown", index=data.index)).astype(str).eq(value)
    if value == "btc_below_ma20":
        return data.get("btc_below_ma20", pd.Series(False, index=data.index)).fillna(False).astype(bool)
    if value == "btc_above_ma20":
        return ~data.get("btc_below_ma20", pd.Series(True, index=data.index)).fillna(True).astype(bool)
    if value == "btc_ret20_le_0":
        return pd.to_numeric(data.get("btc_ret_20d", pd.Series(index=data.index, dtype=float)), errors="coerce") <= 0.0
    if value == "btc_ret20_ge_0":
        return pd.to_numeric(data.get("btc_ret_20d", pd.Series(index=data.index, dtype=float)), errors="coerce") >= 0.0
    if value == "btc_bear":
        return data.get("btc_regime", pd.Series("unknown", index=data.index)).astype(str).eq("bear")
    if value == "btc_bull":
        return data.get("btc_regime", pd.Series("unknown", index=data.index)).astype(str).eq("bull")
    if value == "btc_not_bear":
        return data.get("btc_regime", pd.Series("unknown", index=data.index)).astype(str).ne("bear")
    if value == "relative_weak_btc":
        coin_weak = pd.to_numeric(data.get("ret_30d", pd.Series(index=data.index, dtype=float)), errors="coerce") <= -0.20
        btc_ok = pd.to_numeric(data.get("btc_ret_20d", pd.Series(index=data.index, dtype=float)), errors="coerce") >= 0.0
        return coin_weak & btc_ok
    if value == "btc_and_eth_below_ma20":
        btc = data.get("btc_below_ma20", pd.Series(False, index=data.index)).fillna(False).astype(bool)
        eth = data.get("eth_below_ma20", pd.Series(False, index=data.index)).fillna(False).astype(bool)
        return btc & eth
    if value == "bear_or_btcweak":
        regime = data.get("market_regime", pd.Series("unknown", index=data.index)).astype(str).eq("bear")
        btc_below = data.get("btc_below_ma20", pd.Series(False, index=data.index)).fillna(False).astype(bool)
        btc_ret = pd.to_numeric(data.get("btc_ret_20d", pd.Series(index=data.index, dtype=float)), errors="coerce") <= 0.0
        return regime | (btc_below & btc_ret)
    raise ValueError(f"unknown market filter: {value}")


def _market_context_frame(candles: pd.DataFrame | None, prefix: str) -> pd.DataFrame:
    if candles is None or candles.empty:
        return pd.DataFrame()
    data = candles.copy().sort_values("time")
    data["time"] = pd.to_datetime(data["time"], utc=True, errors="coerce")
    close = pd.to_numeric(data["close"], errors="coerce")
    ma10 = close.rolling(10).mean()
    ma20 = close.rolling(20).mean()
    previous = close.shift(20)
    regime = pd.Series("sideways", index=data.index)
    regime[(close > ma10) & (ma10 > ma20) & (close > previous)] = "bull"
    regime[(close < ma10) & (ma10 < ma20) & (close < previous)] = "bear"
    return pd.DataFrame(
        {
            "time": data["time"],
            f"{prefix}_regime": regime,
            f"{prefix}_close": close,
            f"{prefix}_ma10": ma10,
            f"{prefix}_ma20": ma20,
            f"{prefix}_ret_20d": close / close.shift(20) - 1.0,
            f"{prefix}_ret_60d": close / close.shift(60) - 1.0,
            f"{prefix}_below_ma20": close < ma20,
            f"{prefix}_ma10_below_ma20": ma10 < ma20,
        }
    ).dropna(subset=["time"])


def _combined_market_regime(row: pd.Series) -> str:
    btc = str(row.get("btc_regime", "unknown"))
    eth = str(row.get("eth_regime", "unknown"))
    regimes = {btc, eth}
    if "bull" in regimes:
        return "bull"
    if "bear" in regimes:
        return "bear"
    if "sideways" in regimes:
        return "sideways"
    return "unknown"


def _variant_id(
    stop_model: str,
    trail_ma: int,
    market_filter: str | None,
    max_risk_pct: float | None,
    min_bounce_pct: float | None,
    max_bounce_pct: float | None,
    min_ret_30d: float | None,
    max_ret_30d: float | None,
    max_ret_90d: float | None,
    max_ret_180d: float | None,
    min_adr_pct: float | None,
    max_adr_pct: float | None,
    min_liquidity_score: float | None,
) -> str:
    parts = [
        f"stop_{stop_model}",
        f"trail_{trail_ma}",
        f"market_{market_filter or 'any'}",
        f"risk_le_{_fmt_pct(max_risk_pct)}",
        f"bounce_{_fmt_pct(min_bounce_pct)}_{_fmt_pct(max_bounce_pct)}",
        f"ret30_ge_{_fmt_pct(min_ret_30d)}",
        f"ret30_le_{_fmt_pct(max_ret_30d)}",
        f"ret90_le_{_fmt_pct(max_ret_90d)}",
        f"ret180_le_{_fmt_pct(max_ret_180d)}",
        f"adr_{_fmt_pct(min_adr_pct)}_{_fmt_pct(max_adr_pct)}",
        f"liq_ge_{_fmt_number(min_liquidity_score)}",
    ]
    return "__".join(parts)


def _fmt_pct(value: float | None) -> str:
    if value is None:
        return "any"
    return str(round(value * 100.0, 4)).replace(".", "p").replace("-", "m")


def _fmt_number(value: float | None) -> str:
    if value is None:
        return "any"
    return str(round(value, 4)).replace(".", "p").replace("-", "m")

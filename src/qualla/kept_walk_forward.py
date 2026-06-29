from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .storage import ensure_dir


@dataclass(frozen=True)
class KeptWalkForwardConfig:
    train_days: int = 240
    test_days: int = 60
    min_train_trades: int = 10
    min_profit_factor: float = 1.20
    max_largest_win_share: float = 0.50


@dataclass(frozen=True)
class KeptWalkForwardPaths:
    original_trades: Path = Path("reports/trades.csv")
    home_run_trades: Path = Path("reports/home_run_short_weak/trades.csv")
    ten_ma_base_trades: Path = Path("reports/binance_futures_late_bear_optimize_10ma/optimization_base_trades.csv")
    loss_control_trades: Path = Path("reports/loss_control_entry_tests/loss_control_trades.csv")


def run_kept_variants_walk_forward(
    reports_dir: Path,
    paths: KeptWalkForwardPaths = KeptWalkForwardPaths(),
    config: KeptWalkForwardConfig = KeptWalkForwardConfig(),
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    ensure_dir(reports_dir)
    variants = build_kept_variant_frames(paths)
    rows: list[dict[str, object]] = []
    walk_trades: list[pd.DataFrame] = []
    rollups: list[dict[str, object]] = []

    for variant_id, frame in variants.items():
        family = str(frame["family"].iloc[0]) if not frame.empty else ""
        description = str(frame["variant_description"].iloc[0]) if not frame.empty else ""
        walk, selected_trades = walk_forward_variant(frame, config)
        if not walk.empty:
            rows.extend(walk.to_dict("records"))
        if not selected_trades.empty:
            walk_trades.append(selected_trades)
        rollup = {
            "family": family,
            "variant_id": variant_id,
            "variant_description": description,
            "all_trades": int(len(frame)),
        }
        rollup.update(_prefix_metrics("all", summarize_frame(frame)))
        rollup.update(_prefix_metrics("walk", summarize_frame(selected_trades)))
        rollup["selected_windows"] = int(walk["selected"].sum()) if not walk.empty and "selected" in walk.columns else 0
        rollup["total_windows"] = int(len(walk))
        rollups.append(rollup)

    walk_df = pd.DataFrame(rows)
    trades_df = pd.concat(walk_trades, ignore_index=True) if walk_trades else pd.DataFrame()
    rollup_df = pd.DataFrame(rollups)
    if not rollup_df.empty:
        rollup_df = rollup_df.sort_values(
            ["walk_expectancy_r", "walk_profit_factor", "walk_trades"],
            ascending=[False, False, False],
        ).reset_index(drop=True)

    rollup_df.to_csv(reports_dir / "kept_walk_forward_rollup.csv", index=False)
    walk_df.to_csv(reports_dir / "kept_walk_forward_windows.csv", index=False)
    trades_df.to_csv(reports_dir / "kept_walk_forward_trades.csv", index=False)
    (reports_dir / "kept_walk_forward_summary.md").write_text(_walk_markdown(rollup_df), encoding="utf-8")
    return rollup_df, walk_df, trades_df


def build_kept_variant_frames(paths: KeptWalkForwardPaths = KeptWalkForwardPaths()) -> dict[str, pd.DataFrame]:
    variants: dict[str, pd.DataFrame] = {}

    original = _read_trades(paths.original_trades)
    if not original.empty:
        original_short_bear = original[(original["side"].astype(str) == "short") & (original["regime"].astype(str) == "bear")]
        _add_variant(
            variants,
            "original_short_bear_baseline",
            "original_short_bear",
            "Original short bear baseline",
            original_short_bear,
        )
        _add_variant(
            variants,
            "original_short_bear_score_ge_50",
            "original_short_bear",
            "Original short bear with setup_score >= 50",
            original_short_bear[pd.to_numeric(original_short_bear["setup_score"], errors="coerce") >= 50],
        )

    home = _read_trades(paths.home_run_trades)
    if not home.empty:
        home_short_bear = home[(home["side"].astype(str) == "short") & (home["regime"].astype(str) == "bear")]
        _add_variant(
            variants,
            "home_run_short_weak_bear_baseline",
            "home_run_short_weak_bear",
            "Home-run weak short bear baseline runner",
            home_short_bear,
        )
        _add_variant(
            variants,
            "home_run_short_weak_bear_adr_gt_10",
            "home_run_short_weak_bear",
            "Home-run weak short bear with ADR > 10%",
            home_short_bear[pd.to_numeric(home_short_bear["adr_pct"], errors="coerce") > 0.10],
        )
        _add_variant(
            variants,
            "home_run_short_weak_bear_adr_gt_10_ret30_le_m20",
            "home_run_short_weak_bear",
            "Home-run weak short bear with ADR > 10% and ret_30d <= -20%",
            home_short_bear[
                (pd.to_numeric(home_short_bear["adr_pct"], errors="coerce") > 0.10)
                & (pd.to_numeric(home_short_bear["ret_30d"], errors="coerce") <= -0.20)
            ],
        )

    ten_ma = _strict_ten_ma_loss_control(paths)
    if not ten_ma.empty:
        _add_variant(
            variants,
            "strict_10ma_baseline",
            "strict_filtered_10ma_fail",
            "Strict filtered 10MA fail baseline",
            ten_ma[ten_ma["rule_id"].eq("baseline")],
        )
        _add_variant(
            variants,
            "strict_10ma_pilot_1r_by_3b",
            "strict_filtered_10ma_fail",
            "Strict 10MA with half-size pilot unless +1R by 3 bars",
            ten_ma[ten_ma["rule_id"].eq("pilot_half_confirm_1r_by_3b")],
        )
        _add_variant(
            variants,
            "strict_10ma_pilot_0p5r_by_2b",
            "strict_filtered_10ma_fail",
            "Strict 10MA with half-size pilot unless +0.5R by 2 bars",
            ten_ma[ten_ma["rule_id"].eq("pilot_half_confirm_0.5r_by_2b")],
        )
        _add_variant(
            variants,
            "strict_10ma_ret30_le_m20_no_0p5r_by_2b",
            "strict_filtered_10ma_fail",
            "Strict 10MA ret_30d <= -20% with no +0.5R by 2 bars",
            ten_ma[
                ten_ma["rule_id"].eq("no_0.5r_followthrough_by_2b")
                & (pd.to_numeric(ten_ma["ret_30d"], errors="coerce") <= -0.20)
            ],
        )
        _add_variant(
            variants,
            "strict_10ma_ret30_m50_to_m20",
            "strict_filtered_10ma_fail",
            "Strict 10MA baseline with ret_30d between -50% and -20%",
            ten_ma[
                ten_ma["rule_id"].eq("baseline")
                & (pd.to_numeric(ten_ma["ret_30d"], errors="coerce").between(-0.50, -0.20))
            ],
        )

    return {key: frame for key, frame in variants.items() if not frame.empty}


def walk_forward_variant(frame: pd.DataFrame, config: KeptWalkForwardConfig = KeptWalkForwardConfig()) -> tuple[pd.DataFrame, pd.DataFrame]:
    data = _prepare(frame)
    if data.empty:
        return pd.DataFrame(), pd.DataFrame()
    variant_id = str(data["variant_id"].iloc[0])
    family = str(data["family"].iloc[0])
    description = str(data["variant_description"].iloc[0])
    start = data["entry_time"].min() + pd.Timedelta(days=config.train_days)
    end = data["entry_time"].max()
    rows: list[dict[str, object]] = []
    selected_trades: list[pd.DataFrame] = []
    cursor = start
    while cursor < end:
        train_start = cursor - pd.Timedelta(days=config.train_days)
        train_end = cursor
        test_end = cursor + pd.Timedelta(days=config.test_days)
        train = data[(data["entry_time"] >= train_start) & (data["entry_time"] < train_end)]
        test = data[(data["entry_time"] >= train_end) & (data["entry_time"] < test_end)].copy()
        train_metrics = summarize_frame(train)
        test_metrics = summarize_frame(test)
        selected = _passes_train_selection(train_metrics, config)
        row = {
            "family": family,
            "variant_id": variant_id,
            "variant_description": description,
            "train_start": train_start.isoformat(),
            "train_end": train_end.isoformat(),
            "test_end": test_end.isoformat(),
            "selected": selected,
        }
        row.update(_prefix_metrics("train", train_metrics))
        row.update(_prefix_metrics("test", test_metrics))
        rows.append(row)
        if selected and not test.empty:
            test["walk_train_start"] = train_start.isoformat()
            test["walk_train_end"] = train_end.isoformat()
            test["walk_test_end"] = test_end.isoformat()
            selected_trades.append(test)
        cursor = test_end
    return pd.DataFrame(rows), pd.concat(selected_trades, ignore_index=True) if selected_trades else pd.DataFrame()


def summarize_frame(frame: pd.DataFrame) -> dict[str, object]:
    if frame.empty:
        return _empty_metrics()
    net = pd.to_numeric(frame["net_r"], errors="coerce").fillna(0.0)
    wins = net[net > 0]
    losses = net[net < 0]
    gross_profit = float(wins.sum())
    gross_loss = abs(float(losses.sum()))
    cumulative = net.cumsum()
    drawdown = cumulative - cumulative.cummax()
    largest_win_share = float(wins.max() / gross_profit) if gross_profit > 0 and not wins.empty else 0.0
    return {
        "trades": int(len(frame)),
        "win_rate": round(float((net > 0).mean()), 4),
        "expectancy_r": round(float(net.mean()), 6),
        "median_r": round(float(net.median()), 6),
        "avg_win_r": round(float(wins.mean()), 6) if not wins.empty else 0.0,
        "median_win_r": round(float(wins.median()), 6) if not wins.empty else 0.0,
        "avg_loss_r": round(float(losses.mean()), 6) if not losses.empty else 0.0,
        "median_loss_r": round(float(losses.median()), 6) if not losses.empty else 0.0,
        "profit_factor": round(gross_profit / gross_loss, 6) if gross_loss > 0 else float("inf"),
        "max_r": round(float(net.max()), 6),
        "wins_ge_3r": int((net >= 3.0).sum()),
        "wins_ge_5r": int((net >= 5.0).sum()),
        "max_drawdown_r": round(abs(float(drawdown.min())), 6),
        "largest_win_share": round(largest_win_share, 6),
    }


def _strict_ten_ma_loss_control(paths: KeptWalkForwardPaths) -> pd.DataFrame:
    loss = _read_trades(paths.loss_control_trades)
    base = _read_trades(paths.ten_ma_base_trades)
    if loss.empty or base.empty:
        return pd.DataFrame()
    strict = loss[loss["baseline_id"].astype(str).eq("strict_filtered_10ma_fail")].copy()
    for frame in [strict, base]:
        for column in ["signal_time", "entry_time"]:
            frame[column] = pd.to_datetime(frame[column], utc=True, errors="coerce")
    feature_columns = [
        "coin",
        "signal_time",
        "entry_time",
        "ret_30d",
        "ret_90d",
        "ret_180d",
        "bounce_pct",
        "adr_pct",
        "risk_pct",
        "btc_ret_20d",
        "market_regime",
    ]
    features = base[[column for column in feature_columns if column in base.columns]].drop_duplicates(["coin", "signal_time", "entry_time"])
    merged = strict.merge(features, on=["coin", "signal_time", "entry_time"], how="left", suffixes=("", "_feature"))
    if "risk_pct_feature" in merged.columns:
        merged["original_risk_pct"] = merged["risk_pct_feature"]
        merged = merged.drop(columns=["risk_pct_feature"])
    return merged


def _add_variant(
    variants: dict[str, pd.DataFrame],
    variant_id: str,
    family: str,
    description: str,
    frame: pd.DataFrame,
) -> None:
    if frame.empty:
        return
    data = _prepare(frame).copy()
    data["variant_id"] = variant_id
    data["family"] = family
    data["variant_description"] = description
    variants[variant_id] = data.sort_values("entry_time").reset_index(drop=True)


def _read_trades(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def _prepare(frame: pd.DataFrame) -> pd.DataFrame:
    data = frame.copy()
    if data.empty:
        return data
    for column in ["signal_time", "entry_time", "exit_time"]:
        if column in data.columns:
            data[column] = pd.to_datetime(data[column], utc=True, errors="coerce")
    if "count_trade" in data.columns:
        data = data[pd.Series(data["count_trade"], index=data.index).astype(bool)].copy()
    data["net_r"] = pd.to_numeric(data["net_r"], errors="coerce")
    data = data.dropna(subset=["entry_time", "net_r"])
    return data.sort_values("entry_time").reset_index(drop=True)


def _passes_train_selection(metrics: dict[str, object], config: KeptWalkForwardConfig) -> bool:
    return (
        int(metrics["trades"]) >= config.min_train_trades
        and float(metrics["expectancy_r"]) > 0.0
        and float(metrics["profit_factor"]) >= config.min_profit_factor
        and float(metrics["largest_win_share"]) <= config.max_largest_win_share
    )


def _prefix_metrics(prefix: str, metrics: dict[str, object]) -> dict[str, object]:
    return {f"{prefix}_{key}": value for key, value in metrics.items()}


def _empty_metrics() -> dict[str, object]:
    return {
        "trades": 0,
        "win_rate": 0.0,
        "expectancy_r": 0.0,
        "median_r": 0.0,
        "avg_win_r": 0.0,
        "median_win_r": 0.0,
        "avg_loss_r": 0.0,
        "median_loss_r": 0.0,
        "profit_factor": 0.0,
        "max_r": 0.0,
        "wins_ge_3r": 0,
        "wins_ge_5r": 0,
        "max_drawdown_r": 0.0,
        "largest_win_share": 0.0,
    }


def _walk_markdown(rollup: pd.DataFrame) -> str:
    lines = ["# Kept Variants Walk-Forward", ""]
    if rollup.empty:
        lines.append("No walk-forward results.")
        return "\n".join(lines) + "\n"
    columns = [
        "family",
        "variant_id",
        "all_trades",
        "all_expectancy_r",
        "walk_trades",
        "walk_win_rate",
        "walk_expectancy_r",
        "walk_avg_win_r",
        "walk_median_win_r",
        "walk_avg_loss_r",
        "walk_median_loss_r",
        "walk_profit_factor",
        "walk_max_drawdown_r",
        "selected_windows",
        "total_windows",
    ]
    lines.append(_markdown_table(rollup[[column for column in columns if column in rollup.columns]]))
    lines.append("")
    return "\n".join(lines)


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

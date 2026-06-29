from __future__ import annotations

from pathlib import Path

import pandas as pd

from .config import DEFAULT_REPORTS_DIR
from .storage import ensure_dir


CANDIDATE_COLUMNS = [
    "coin",
    "side",
    "setup_score",
    "trigger",
    "stop",
    "target",
    "risk_reward",
    "liquidity_score",
    "regime",
    "funding",
    "invalidation_reason",
    "signal_time",
    "first_leg_start",
    "first_leg_end",
    "consolidation_start",
    "consolidation_end",
    "first_leg_return",
    "consolidation_bars",
    "level_touches",
    "occupancy",
    "adr_pct",
    "ret_7d",
    "ret_30d",
    "ret_90d",
    "market_cap",
    "market_cap_bucket",
    "coingecko_id",
]

LATE_BEAR_COLUMNS = [
    "coin",
    "status",
    "setup_score",
    "signal_time",
    "close",
    "planned_entry",
    "aggressive_trigger",
    "clean_trigger",
    "stop",
    "risk_pct",
    "target_2r",
    "target_3r",
    "adr_pct",
    "ret_30d",
    "ret_90d",
    "ret_180d",
    "ret_365d",
    "bounce_pct",
    "distance_to_aggressive_trigger_pct",
    "day_notional_volume",
    "open_interest_notional",
    "liquidity_score",
    "suggested_max_notional",
    "volume_cap_notional",
    "oi_cap_notional",
    "risk_cap_notional",
    "liquidity_warning",
    "invalidation_reason",
]


def write_backtest_reports(
    trades: pd.DataFrame,
    summary: pd.DataFrame,
    reports_dir: Path = DEFAULT_REPORTS_DIR,
) -> tuple[Path, Path]:
    ensure_dir(reports_dir)
    summary_path = reports_dir / "backtest_summary.csv"
    trades_path = reports_dir / "trades.csv"
    summary.to_csv(summary_path, index=False)
    trades.to_csv(trades_path, index=False)
    return summary_path, trades_path


def write_candidate_reports(
    rows: list[dict[str, object]],
    reports_dir: Path = DEFAULT_REPORTS_DIR,
) -> tuple[Path, Path]:
    ensure_dir(reports_dir)
    df = pd.DataFrame(rows)
    for column in CANDIDATE_COLUMNS:
        if column not in df.columns:
            df[column] = None
    df = df[CANDIDATE_COLUMNS]
    csv_path = reports_dir / "current_candidates.csv"
    md_path = reports_dir / "current_candidates.md"
    df.to_csv(csv_path, index=False)
    md_path.write_text(_candidates_markdown(df), encoding="utf-8")
    return csv_path, md_path


def write_late_bear_reports(
    rows: list[dict[str, object]],
    reports_dir: Path = DEFAULT_REPORTS_DIR,
) -> tuple[Path, Path]:
    ensure_dir(reports_dir)
    df = pd.DataFrame(rows)
    for column in LATE_BEAR_COLUMNS:
        if column not in df.columns:
            df[column] = None
    df = df[LATE_BEAR_COLUMNS]
    csv_path = reports_dir / "late_bear_candidates.csv"
    md_path = reports_dir / "late_bear_candidates.md"
    df.to_csv(csv_path, index=False)
    md_path.write_text(_late_bear_markdown(df), encoding="utf-8")
    return csv_path, md_path


def _candidates_markdown(df: pd.DataFrame) -> str:
    valid = df[df["invalidation_reason"].fillna("") == ""].copy()
    lines = ["# Current Candidates", ""]
    if valid.empty:
        lines.append("No valid candidates found.")
        return "\n".join(lines) + "\n"
    valid = valid.sort_values(["side", "setup_score"], ascending=[True, False])
    columns = [
        "coin",
        "side",
        "setup_score",
        "trigger",
        "stop",
        "target",
        "risk_reward",
        "adr_pct",
        "ret_30d",
        "market_cap_bucket",
        "regime",
        "liquidity_score",
    ]
    lines.append(_markdown_table(valid[columns]))
    lines.append("")
    return "\n".join(lines)


def _late_bear_markdown(df: pd.DataFrame) -> str:
    valid = df[df["invalidation_reason"].fillna("") == ""].copy()
    lines = ["# Late-Bear Short Candidates", ""]
    if valid.empty:
        lines.append("No valid late-bear candidates found.")
        return "\n".join(lines) + "\n"
    valid = valid.sort_values(["status", "setup_score"], ascending=[True, False])
    columns = [
        "coin",
        "status",
        "setup_score",
        "close",
        "planned_entry",
        "aggressive_trigger",
        "clean_trigger",
        "stop",
        "risk_pct",
        "ret_180d",
        "bounce_pct",
        "suggested_max_notional",
        "liquidity_warning",
    ]
    lines.append(_markdown_table(valid[columns]))
    lines.append("")
    return "\n".join(lines)


def _markdown_table(df: pd.DataFrame) -> str:
    headers = list(df.columns)
    rows = [[_format_cell(value) for value in row] for row in df.itertuples(index=False, name=None)]
    widths = [
        max(len(str(header)), *(len(row[index]) for row in rows)) if rows else len(str(header))
        for index, header in enumerate(headers)
    ]
    header_line = "| " + " | ".join(str(header).ljust(widths[index]) for index, header in enumerate(headers)) + " |"
    separator = "| " + " | ".join("-" * widths[index] for index in range(len(headers))) + " |"
    body = [
        "| " + " | ".join(row[index].ljust(widths[index]) for index in range(len(headers))) + " |"
        for row in rows
    ]
    return "\n".join([header_line, separator, *body])


def _format_cell(value: object) -> str:
    if pd.isna(value):
        return ""
    if isinstance(value, float):
        return f"{value:.6g}"
    return str(value)

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import pandas as pd

from .backtest import run_backtest_for_coin, summarize_trades, trades_to_frame
from .binance import BinanceClient, BinanceError
from .coingecko import CoinGeckoClient, CoinGeckoError, market_cap_bucket, match_market_caps, merge_market_caps
from .config import (
    DEFAULT_DATA_DIR,
    DEFAULT_REPORTS_DIR,
    HYPERLIQUID_CANDLE_LIMIT,
    INTERVAL_MS,
    BacktestConfig,
    LiquidityConfig,
    SignalConfig,
)
from .hyperliquid import HyperliquidClient
from .late_bear import (
    LateBearBacktestConfig,
    LateBearConfig,
    SizingConfig,
    detect_late_bear_short,
    invalid_late_bear_row,
    late_bear_trades_to_frame,
    run_late_bear_backtest,
    summarize_late_bear_trades,
)
from .kept_walk_forward import (
    KeptWalkForwardConfig,
    KeptWalkForwardPaths,
    run_kept_variants_walk_forward,
)
from .late_bear_optimize import (
    LateBearOptimizationConfig,
    add_market_context_features,
    build_late_bear_variants,
    run_late_bear_optimization,
    summarize_trade_frame,
)
from .liquidity import annotate_liquidity
from .loss_control import (
    BaselineSpec,
    LossControlCostConfig,
    default_baselines,
    default_loss_control_rules,
    run_loss_control_study,
)
from .regime import classify_regime, regime_at
from .reports import write_backtest_reports, write_candidate_reports, write_late_bear_reports
from .signals import detect_latest_setup, invalid_scan_row
from .storage import (
    available_coins,
    load_candles,
    load_funding,
    load_market_caps,
    load_universe,
    save_candles,
    save_funding,
    save_market_caps,
    save_universe,
)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except KeyboardInterrupt:
        print("Interrupted", file=sys.stderr)
        return 130


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="qualla", description="Hyperliquid Qullamaggie research harness")
    subparsers = parser.add_subparsers(dest="command", required=True)

    universe = subparsers.add_parser("universe", help="Print current Hyperliquid perp universe and liquidity stats")
    universe.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    universe.add_argument("--top", type=int, default=40)
    universe.set_defaults(func=cmd_universe)

    enrich = subparsers.add_parser("enrich-market-caps", help="Fetch CoinGecko market caps and match them to Hyperliquid coins")
    enrich.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    enrich.add_argument("--pages", type=int, default=8, help="CoinGecko market-cap pages to fetch, 250 coins per page")
    enrich.set_defaults(func=cmd_enrich_market_caps)

    collect = subparsers.add_parser("collect", help="Collect candles and market context")
    collect.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    collect.add_argument("--interval", default="1d", choices=sorted(list(INTERVAL_MS.keys()) + ["1M"]))
    collect.add_argument("--coins", default="all", help="all or comma-separated coin list")
    collect.add_argument("--days", type=int, default=None)
    collect.add_argument("--top", type=int, default=None, help="Limit all-coin collection to top N by notional volume")
    collect.add_argument("--with-funding", action="store_true", help="Also collect historical funding rates")
    collect.add_argument("--sleep", type=float, default=0.05, help="Seconds to sleep between API calls")
    collect.set_defaults(func=cmd_collect)

    binance_symbols = subparsers.add_parser("binance-symbols", help="Print tradable Binance spot/futures symbols")
    binance_symbols.add_argument("--market", default="futures", choices=["futures", "spot"])
    binance_symbols.add_argument("--quote", default="USDT")
    binance_symbols.add_argument("--top", type=int, default=40)
    binance_symbols.set_defaults(func=cmd_binance_symbols)

    collect_binance = subparsers.add_parser("collect-binance", help="Collect Binance candles into a separate research data directory")
    collect_binance.add_argument("--data-dir", type=Path, default=Path("data/binance_futures"))
    collect_binance.add_argument("--universe-data-dir", type=Path, default=DEFAULT_DATA_DIR, help="Where to read Hyperliquid universe/available coins from when --coins hyperliquid")
    collect_binance.add_argument("--market", default="futures", choices=["futures", "spot"])
    collect_binance.add_argument("--quote", default="USDT")
    collect_binance.add_argument("--interval", default="1d", choices=sorted(list(INTERVAL_MS.keys())))
    collect_binance.add_argument("--coins", default="hyperliquid", help="hyperliquid, all, available, or comma-separated coins")
    collect_binance.add_argument("--days", type=int, default=2500)
    collect_binance.add_argument("--top", type=int, default=None, help="Limit collected symbols after mapping")
    collect_binance.add_argument("--sleep", type=float, default=0.05)
    collect_binance.set_defaults(func=cmd_collect_binance)

    backtest = subparsers.add_parser("backtest", help="Run setup backtests")
    backtest.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    backtest.add_argument("--reports-dir", type=Path, default=DEFAULT_REPORTS_DIR)
    backtest.add_argument("--interval", default="1d", choices=sorted(list(INTERVAL_MS.keys()) + ["1M"]))
    backtest.add_argument("--coins", default="all", help="all or comma-separated coin list")
    backtest.add_argument("--side", default="both", choices=["long", "short", "both"])
    backtest.add_argument("--stop-model", default="consolidation", choices=["consolidation", "trigger_candle"])
    backtest.add_argument("--target-model", default="symmetry", choices=["symmetry", "r_multiple"])
    backtest.add_argument("--exit-model", default="fixed", choices=["fixed", "home_run"])
    backtest.add_argument("--r-multiple", type=float, default=3.0)
    backtest.add_argument("--partial-r", type=float, default=2.0)
    backtest.add_argument("--partial-fraction", type=float, default=0.5)
    backtest.add_argument("--trail-ma", type=int, default=10)
    backtest.add_argument("--max-hold-bars", type=int, default=20)
    backtest.add_argument("--trigger-expiration-bars", type=int, default=5)
    backtest.add_argument("--min-adr-pct", type=float, default=4.0)
    backtest.add_argument("--min-risk-reward", type=float, default=0.0)
    backtest.add_argument("--min-long-30d-return", type=float, default=0.0)
    backtest.add_argument("--max-short-30d-return", type=float, default=0.0)
    backtest.add_argument("--min-market-cap", type=float, default=None)
    backtest.add_argument("--max-market-cap", type=float, default=None)
    backtest.add_argument("--fee-bps", type=float, default=5.0)
    backtest.add_argument("--slippage-bps", type=float, default=5.0)
    backtest.add_argument("--no-regime-filter", action="store_true")
    backtest.set_defaults(func=cmd_backtest)

    scan = subparsers.add_parser("scan", help="Write current setup candidates")
    scan.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    scan.add_argument("--reports-dir", type=Path, default=DEFAULT_REPORTS_DIR)
    scan.add_argument("--interval", default="1d", choices=sorted(list(INTERVAL_MS.keys()) + ["1M"]))
    scan.add_argument("--coins", default="all", help="all or comma-separated coin list")
    scan.add_argument("--side", default="both", choices=["long", "short", "both"])
    scan.add_argument("--min-adr-pct", type=float, default=4.0)
    scan.add_argument("--min-risk-reward", type=float, default=0.0)
    scan.add_argument("--min-long-30d-return", type=float, default=0.0)
    scan.add_argument("--max-short-30d-return", type=float, default=0.0)
    scan.add_argument("--min-market-cap", type=float, default=None)
    scan.add_argument("--max-market-cap", type=float, default=None)
    scan.add_argument("--include-invalid", action="store_true")
    scan.add_argument("--refresh", action="store_true", help="Refresh universe and candles before scanning")
    scan.set_defaults(func=cmd_scan)

    late_bear = subparsers.add_parser("late-bear-scan", help="Find permanent-bear relief-rally failure shorts")
    late_bear.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    late_bear.add_argument("--reports-dir", type=Path, default=DEFAULT_REPORTS_DIR)
    late_bear.add_argument("--interval", default="1d", choices=sorted(list(INTERVAL_MS.keys()) + ["1M"]))
    late_bear.add_argument("--coins", default="all", help="all, available, or comma-separated coin list")
    late_bear.add_argument("--min-adr-pct", type=float, default=4.0)
    late_bear.add_argument("--max-ret-30d", type=float, default=0.0)
    late_bear.add_argument("--max-ret-90d", type=float, default=-10.0)
    late_bear.add_argument("--max-ret-180d", type=float, default=-20.0)
    late_bear.add_argument("--min-bounce-pct", type=float, default=10.0)
    late_bear.add_argument("--max-bounce-pct", type=float, default=35.0)
    late_bear.add_argument("--watch-distance-pct", type=float, default=3.0)
    late_bear.add_argument("--max-chase-pct", type=float, default=5.0)
    late_bear.add_argument("--account-equity", type=float, default=None)
    late_bear.add_argument("--risk-pct", type=float, default=0.5, help="Percent of account to risk per trade")
    late_bear.add_argument("--max-day-volume-pct", type=float, default=1.0, help="Max percent of daily notional volume to size")
    late_bear.add_argument("--max-open-interest-pct", type=float, default=2.0, help="Max percent of open-interest notional to size")
    late_bear.add_argument("--include-invalid", action="store_true")
    late_bear.set_defaults(func=cmd_late_bear_scan)

    late_bear_backtest = subparsers.add_parser("late-bear-backtest", help="Backtest permanent-bear relief-rally failure shorts")
    late_bear_backtest.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    late_bear_backtest.add_argument("--reports-dir", type=Path, default=DEFAULT_REPORTS_DIR)
    late_bear_backtest.add_argument("--interval", default="1d", choices=sorted(list(INTERVAL_MS.keys()) + ["1M"]))
    late_bear_backtest.add_argument("--coins", default="available", help="all, available, or comma-separated coin list")
    late_bear_backtest.add_argument("--min-adr-pct", type=float, default=4.0)
    late_bear_backtest.add_argument("--max-ret-30d", type=float, default=0.0)
    late_bear_backtest.add_argument("--max-ret-90d", type=float, default=-10.0)
    late_bear_backtest.add_argument("--max-ret-180d", type=float, default=-20.0)
    late_bear_backtest.add_argument("--min-bounce-pct", type=float, default=10.0)
    late_bear_backtest.add_argument("--max-bounce-pct", type=float, default=35.0)
    late_bear_backtest.add_argument("--watch-distance-pct", type=float, default=3.0)
    late_bear_backtest.add_argument("--max-chase-pct", type=float, default=5.0)
    late_bear_backtest.add_argument("--enter-on", default="aggressive", choices=["aggressive", "clean", "ma10_fail"])
    late_bear_backtest.add_argument("--stop-model", default="pullback_high", choices=["pullback_high", "ma20_reclaim"])
    late_bear_backtest.add_argument("--exit-model", default="fixed", choices=["fixed", "runner"])
    late_bear_backtest.add_argument("--target-r", type=float, default=2.0)
    late_bear_backtest.add_argument("--partial-r", type=float, default=2.0)
    late_bear_backtest.add_argument("--partial-fraction", type=float, default=0.5)
    late_bear_backtest.add_argument("--trail-ma", type=int, default=10)
    late_bear_backtest.add_argument("--max-hold-bars", type=int, default=60)
    late_bear_backtest.add_argument("--trigger-expiration-bars", type=int, default=5)
    late_bear_backtest.add_argument("--fee-bps", type=float, default=5.0)
    late_bear_backtest.add_argument("--slippage-bps", type=float, default=5.0)
    late_bear_backtest.set_defaults(func=cmd_late_bear_backtest)

    late_bear_optimize = subparsers.add_parser("late-bear-optimize", help="Optimize and walk-forward test MA10-failure bear shorts")
    late_bear_optimize.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    late_bear_optimize.add_argument("--reports-dir", type=Path, default=DEFAULT_REPORTS_DIR / "late_bear_optimization")
    late_bear_optimize.add_argument("--base-trades-path", type=Path, default=None, help="Reuse a previously generated optimization_base_trades.csv")
    late_bear_optimize.add_argument("--interval", default="1d", choices=sorted(list(INTERVAL_MS.keys()) + ["1M"]))
    late_bear_optimize.add_argument("--coins", default="available", help="all, available, or comma-separated coin list")
    late_bear_optimize.add_argument("--min-adr-pct", type=float, default=4.0)
    late_bear_optimize.add_argument("--max-ret-30d", type=float, default=0.0)
    late_bear_optimize.add_argument("--max-ret-90d", type=float, default=-10.0)
    late_bear_optimize.add_argument("--max-ret-180d", type=float, default=-20.0)
    late_bear_optimize.add_argument("--min-bounce-pct", type=float, default=10.0)
    late_bear_optimize.add_argument("--max-bounce-pct", type=float, default=35.0)
    late_bear_optimize.add_argument("--watch-distance-pct", type=float, default=3.0)
    late_bear_optimize.add_argument("--max-chase-pct", type=float, default=5.0)
    late_bear_optimize.add_argument("--trail-mas", default="10,20,50", help="Comma-separated MA trails to test")
    late_bear_optimize.add_argument("--market-filters", default="any,relative_weak_btc,btc_bull,btc_above_ma20", help="Comma-separated market filters: any, not_bull, bear, btc_below_ma20, btc_above_ma20, btc_ret20_le_0, btc_ret20_ge_0, btc_bear, btc_bull, btc_not_bear, relative_weak_btc, btc_and_eth_below_ma20, bear_or_btcweak")
    late_bear_optimize.add_argument("--max-risk-pcts", default="4,6,8,12", help="Comma-separated max initial risk percentages")
    late_bear_optimize.add_argument("--bounce-ranges", default="10-35,12-25,16-22,16-30", help="Comma-separated bounce percentage ranges")
    late_bear_optimize.add_argument("--min-ret-30d-grid", default="any,-50,-40", help="Comma-separated min 30d return filters; useful to avoid already-collapsed shorts")
    late_bear_optimize.add_argument("--max-ret-30d-grid", default="any,-20", help="Comma-separated max 30d return filters")
    late_bear_optimize.add_argument("--max-ret-90d-grid", default="any,-40,-50,-60", help="Comma-separated max 90d return filters")
    late_bear_optimize.add_argument("--max-ret-180d-grid", default="any,-50", help="Comma-separated max 180d return filters")
    late_bear_optimize.add_argument("--min-adr-pcts", default="4", help="Comma-separated min ADR percentages")
    late_bear_optimize.add_argument("--max-adr-pcts", default="any,10", help="Comma-separated max ADR percentages")
    late_bear_optimize.add_argument("--min-liquidity-scores", default="0,10,25", help="Comma-separated min liquidity scores")
    late_bear_optimize.add_argument("--train-fraction", type=float, default=0.60)
    late_bear_optimize.add_argument("--min-train-trades", type=int, default=25)
    late_bear_optimize.add_argument("--min-test-trades", type=int, default=15)
    late_bear_optimize.add_argument("--min-profit-factor", type=float, default=1.20)
    late_bear_optimize.add_argument("--max-largest-win-share", type=float, default=0.50)
    late_bear_optimize.add_argument("--walk-train-days", type=int, default=240)
    late_bear_optimize.add_argument("--walk-test-days", type=int, default=60)
    late_bear_optimize.add_argument("--max-hold-bars", type=int, default=180)
    late_bear_optimize.add_argument("--partial-r", type=float, default=2.0)
    late_bear_optimize.add_argument("--partial-fraction", type=float, default=0.5)
    late_bear_optimize.add_argument("--fee-bps", type=float, default=5.0)
    late_bear_optimize.add_argument("--slippage-bps", type=float, default=5.0)
    late_bear_optimize.set_defaults(func=cmd_late_bear_optimize)

    loss_control = subparsers.add_parser("loss-control-optimize", help="Test loss-control overlays against saved strategy trades")
    loss_control.add_argument("--reports-dir", type=Path, default=DEFAULT_REPORTS_DIR / "loss_control")
    loss_control.add_argument("--interval", default="1d", choices=sorted(list(INTERVAL_MS.keys()) + ["1M"]))
    loss_control.add_argument(
        "--baselines",
        default="all",
        help="all or comma-separated baseline ids: original_short_bear, home_run_short_weak_bear, raw_10ma_fail, strict_filtered_10ma_fail",
    )
    loss_control.add_argument("--original-trades", type=Path, default=Path("reports/trades.csv"))
    loss_control.add_argument("--home-run-trades", type=Path, default=Path("reports/home_run_short_weak/trades.csv"))
    loss_control.add_argument("--ten-ma-base-trades", type=Path, default=Path("reports/binance_futures_late_bear_optimize_10ma/optimization_base_trades.csv"))
    loss_control.add_argument("--original-data-dir", type=Path, default=DEFAULT_DATA_DIR)
    loss_control.add_argument("--home-run-data-dir", type=Path, default=DEFAULT_DATA_DIR)
    loss_control.add_argument("--ten-ma-data-dir", type=Path, default=Path("data/binance_futures"))
    loss_control.add_argument("--fee-bps", type=float, default=5.0)
    loss_control.add_argument("--slippage-bps", type=float, default=5.0)
    loss_control.set_defaults(func=cmd_loss_control_optimize)

    kept_walk = subparsers.add_parser("kept-walk-forward", help="Walk-forward test the currently kept short strategy variants")
    kept_walk.add_argument("--reports-dir", type=Path, default=DEFAULT_REPORTS_DIR / "kept_walk_forward")
    kept_walk.add_argument("--train-days", type=int, default=240)
    kept_walk.add_argument("--test-days", type=int, default=60)
    kept_walk.add_argument("--min-train-trades", type=int, default=10)
    kept_walk.add_argument("--min-profit-factor", type=float, default=1.20)
    kept_walk.add_argument("--max-largest-win-share", type=float, default=0.50)
    kept_walk.add_argument("--original-trades", type=Path, default=Path("reports/trades.csv"))
    kept_walk.add_argument("--home-run-trades", type=Path, default=Path("reports/home_run_short_weak/trades.csv"))
    kept_walk.add_argument("--ten-ma-base-trades", type=Path, default=Path("reports/binance_futures_late_bear_optimize_10ma/optimization_base_trades.csv"))
    kept_walk.add_argument("--loss-control-trades", type=Path, default=Path("reports/loss_control_entry_tests/loss_control_trades.csv"))
    kept_walk.set_defaults(func=cmd_kept_walk_forward)

    positioning_rank = subparsers.add_parser(
        "positioning-rank",
        help="Rank today's screener candidates with cohort/COT-style positioning intelligence",
    )
    positioning_rank.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    positioning_rank.add_argument("--reports-dir", type=Path, default=DEFAULT_REPORTS_DIR)
    positioning_rank.add_argument(
        "--candidates",
        type=Path,
        default=None,
        help="candidates.json (list of symbols or {coin, side, score} objects);"
        " defaults to reports/current_candidates.csv",
    )
    positioning_rank.add_argument("--output", type=Path, default=None, help="Override ranker_output.json path")
    positioning_rank.add_argument("--no-alerts", action="store_true", help="Skip webhook/Telegram alert hooks")
    positioning_rank.set_defaults(func=cmd_positioning_rank)

    positioning_backfill = subparsers.add_parser(
        "positioning-backfill",
        help="Fill realized 1/3/7-day forward returns into the positioning run log",
    )
    positioning_backfill.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    positioning_backfill.set_defaults(func=cmd_positioning_backfill)

    positioning_flow = subparsers.add_parser(
        "positioning-flow",
        help="Run the mechanical flow engine: liquidation cascade ladders, stop-sweep scenarios, cross-margin contagion",
    )
    positioning_flow.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    positioning_flow.add_argument(
        "--coins",
        default=None,
        help="Comma-separated coins; defaults to mapped coins from the last positioning-rank run",
    )
    positioning_flow.add_argument(
        "--no-contagion", action="store_true", help="Skip the cross-margin contagion stress matrix"
    )
    positioning_flow.set_defaults(func=cmd_positioning_flow)

    positioning_calibrate = subparsers.add_parser(
        "positioning-calibrate",
        help="Grade logged predictions: metric information, direction performance, impact-k suggestions",
    )
    positioning_calibrate.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    positioning_calibrate.set_defaults(func=cmd_positioning_calibrate)

    positioning_watch = subparsers.add_parser(
        "positioning-watch",
        help="Watch BTC and rerun the flow engine on large moves (and optionally on an interval)",
    )
    positioning_watch.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    positioning_watch.add_argument(
        "--interval-minutes",
        type=float,
        default=None,
        help="Also force a rerun every N minutes regardless of price",
    )
    positioning_watch.set_defaults(func=cmd_positioning_watch)

    positioning_map = subparsers.add_parser(
        "positioning-map",
        help="Build forward-looking Positioning Maps (fuel, walls, pain/defense lines) for coins",
    )
    positioning_map.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    positioning_map.add_argument("--coins", required=True, help="Comma-separated coin list, e.g. BTC,ETH")
    positioning_map.set_defaults(func=cmd_positioning_map)

    ui = subparsers.add_parser("ui", help="Run the local chart research UI")
    ui.add_argument("--host", default="127.0.0.1")
    ui.add_argument("--port", type=int, default=8765)
    ui.set_defaults(func=cmd_ui)

    # Evidence is an additive, optional subsystem. Register it only after the
    # legacy command tree is complete, so evidence imports cannot alter any
    # existing scanner/backtest command semantics.
    from .evidence.cli import register_evidence_commands

    register_evidence_commands(subparsers)

    return parser


def cmd_universe(args: argparse.Namespace) -> int:
    client = HyperliquidClient()
    universe = annotate_liquidity(client.meta_and_asset_contexts(), LiquidityConfig())
    universe = merge_market_caps(universe, load_market_caps(args.data_dir))
    save_universe(universe, args.data_dir)
    columns = [
        "name",
        "dayNtlVlm",
        "open_interest_notional",
        "market_cap",
        "market_cap_bucket",
        "funding",
        "impact_spread_bps",
        "liquidity_score",
        "passes_liquidity",
    ]
    columns = [column for column in columns if column in universe.columns]
    print(universe.sort_values("dayNtlVlm", ascending=False)[columns].head(args.top).to_string(index=False))
    print(f"\nSaved universe to {args.data_dir / 'raw' / 'universe_latest.csv'}")
    return 0


def cmd_enrich_market_caps(args: argparse.Namespace) -> int:
    universe = load_universe(args.data_dir)
    if universe.empty:
        universe = annotate_liquidity(HyperliquidClient().meta_and_asset_contexts(), LiquidityConfig())
        save_universe(universe, args.data_dir)
    try:
        markets = CoinGeckoClient().coins_markets(pages=args.pages)
    except CoinGeckoError as exc:
        print(f"CoinGecko unavailable or rate-limited: {exc}", file=sys.stderr)
        markets = pd.DataFrame()
    matched = match_market_caps(universe, markets)
    path = save_market_caps(matched, args.data_dir)
    matched_count = int(matched["market_cap"].notna().sum()) if "market_cap" in matched.columns else 0
    print(matched.sort_values("market_cap", ascending=False, na_position="last").head(40).to_string(index=False))
    print(f"\nMatched {matched_count}/{len(matched)} coins")
    print(f"Wrote {path}")
    return 0


def cmd_collect(args: argparse.Namespace) -> int:
    client = HyperliquidClient()
    universe = annotate_liquidity(client.meta_and_asset_contexts(), LiquidityConfig())
    save_universe(universe, args.data_dir)
    coins = _resolve_coins(args.coins, universe, args.interval, args.data_dir)
    if args.top is not None and args.coins == "all":
        coins = (
            universe.sort_values("dayNtlVlm", ascending=False)
            .head(args.top)["name"]
            .astype(str)
            .tolist()
        )
    days = args.days if args.days is not None else _default_days(args.interval)
    now_ms = int(time.time() * 1000)
    start_ms = now_ms - days * 24 * 60 * 60 * 1000
    max_window_days = _max_window_days(args.interval)
    if days > max_window_days:
        print(
            f"Warning: {args.interval} requests are capped to the most recent {HYPERLIQUID_CANDLE_LIMIT} candles "
            f"(about {max_window_days} days).",
            file=sys.stderr,
        )
    print(f"Collecting {args.interval} candles for {len(coins)} coins over {days} days")
    for index, coin in enumerate(coins, start=1):
        candles = client.candle_snapshot(coin, args.interval, start_ms, now_ms)
        save_candles(coin, args.interval, candles, args.data_dir)
        if args.with_funding:
            funding = client.funding_history(coin, start_ms, now_ms)
            save_funding(coin, funding, args.data_dir)
        print(f"[{index}/{len(coins)}] {coin}: {len(candles)} candles")
        if args.sleep:
            time.sleep(args.sleep)
    return 0


def cmd_binance_symbols(args: argparse.Namespace) -> int:
    client = BinanceClient(market=args.market)
    symbols = client.tradable_symbols(args.quote)
    if symbols.empty:
        print("No Binance symbols found")
        return 0
    columns = [column for column in ["symbol", "baseAsset", "quoteAsset", "contractType", "status"] if column in symbols.columns]
    print(symbols[columns].head(args.top).to_string(index=False))
    print(f"\nFound {len(symbols)} {args.market} {args.quote} symbols")
    return 0


def cmd_collect_binance(args: argparse.Namespace) -> int:
    client = BinanceClient(market=args.market)
    symbols = client.tradable_symbols(args.quote)
    if symbols.empty:
        print("No Binance symbols found")
        return 1
    coins = _resolve_binance_coins(args.coins, symbols, args.interval, args.data_dir, args.universe_data_dir)
    mapped: list[tuple[str, str]] = []
    for coin in coins:
        symbol = client.symbol_for_coin(coin, symbols, args.quote)
        if symbol is None:
            continue
        mapped.append((coin, symbol))
    if args.top is not None:
        mapped = mapped[: args.top]
    _save_binance_universe(mapped, symbols, args.data_dir)
    now_ms = int(time.time() * 1000)
    start_ms = now_ms - args.days * 24 * 60 * 60 * 1000
    print(f"Collecting Binance {args.market} {args.interval} candles for {len(mapped)}/{len(coins)} mapped coins over {args.days} days")
    missing = sorted(set(coins) - {coin for coin, _ in mapped})
    if missing:
        print(f"Skipping {len(missing)} unmapped coins: {', '.join(missing[:20])}{'...' if len(missing) > 20 else ''}")
    for index, (coin, symbol) in enumerate(mapped, start=1):
        try:
            candles = client.candles(coin, symbol, args.interval, start_ms, now_ms)
        except BinanceError as exc:
            print(f"[{index}/{len(mapped)}] {coin}/{symbol}: failed: {exc}", file=sys.stderr)
            continue
        save_candles(coin, args.interval, candles, args.data_dir)
        print(f"[{index}/{len(mapped)}] {coin}/{symbol}: {len(candles)} candles")
        if args.sleep:
            time.sleep(args.sleep)
    return 0


def cmd_backtest(args: argparse.Namespace) -> int:
    universe = annotate_liquidity(merge_market_caps(load_universe(args.data_dir), load_market_caps(args.data_dir)), LiquidityConfig())
    coins = _resolve_coins(args.coins, universe, args.interval, args.data_dir)
    regimes = _load_regimes(args.interval, args.data_dir)
    signal_config = _signal_config_from_args(args)
    backtest_config = BacktestConfig(
        fee_rate_bps=args.fee_bps,
        slippage_bps=args.slippage_bps,
        max_hold_bars=args.max_hold_bars,
        trigger_expiration_bars=args.trigger_expiration_bars,
        stop_model=args.stop_model,
        target_model=args.target_model,
        exit_model=args.exit_model,
        r_multiple=args.r_multiple,
        partial_r=args.partial_r,
        partial_fraction=args.partial_fraction,
        trail_ma=args.trail_ma,
        require_regime=not args.no_regime_filter,
    )
    all_trades = []
    for coin in coins:
        candles = load_candles(coin, args.interval, args.data_dir)
        if candles.empty:
            continue
        context = _context_row(universe, coin)
        if not _passes_market_cap_filter(context, args.min_market_cap, args.max_market_cap):
            continue
        trades = run_backtest_for_coin(
            coin=coin,
            candles=candles,
            side=args.side,
            signal_config=signal_config,
            backtest_config=backtest_config,
            regimes=regimes,
            liquidity_score=float(context.get("liquidity_score", 0.0) or 0.0),
            latest_funding_rate=float(context.get("funding", 0.0) or 0.0),
            funding_history=load_funding(coin, args.data_dir),
        )
        all_trades.extend(trades)
    trades_df = trades_to_frame(all_trades)
    summary_df = summarize_trades(all_trades)
    summary_path, trades_path = write_backtest_reports(trades_df, summary_df, args.reports_dir)
    print(summary_df.to_string(index=False))
    print(f"\nWrote {summary_path}")
    print(f"Wrote {trades_path}")
    return 0


def cmd_scan(args: argparse.Namespace) -> int:
    if args.refresh:
        refresh_args = argparse.Namespace(
            data_dir=args.data_dir,
            interval=args.interval,
            coins=args.coins,
            days=_default_days(args.interval),
            top=None,
            with_funding=False,
            sleep=0.05,
        )
        cmd_collect(refresh_args)
    universe = annotate_liquidity(merge_market_caps(load_universe(args.data_dir), load_market_caps(args.data_dir)), LiquidityConfig())
    coins = _resolve_coins(args.coins, universe, args.interval, args.data_dir)
    regimes = _load_regimes(args.interval, args.data_dir)
    signal_config = _signal_config_from_args(args)
    sides = ["long", "short"] if args.side == "both" else [args.side]
    rows: list[dict[str, object]] = []
    for coin in coins:
        candles = load_candles(coin, args.interval, args.data_dir)
        context = _context_row(universe, coin)
        liquidity_score = float(context.get("liquidity_score", 0.0) or 0.0)
        funding = float(context.get("funding", 0.0) or 0.0)
        cap_reason = _market_cap_filter_reason(context, args.min_market_cap, args.max_market_cap)
        if cap_reason:
            if args.include_invalid:
                for side in sides:
                    row = invalid_scan_row(coin, side, cap_reason, liquidity_score, "unknown", funding)
                    _add_context_fields(row, context)
                    rows.append(row)
            continue
        if candles.empty:
            if args.include_invalid:
                for side in sides:
                    row = invalid_scan_row(coin, side, "missing local candles", liquidity_score, "unknown", funding)
                    _add_context_fields(row, context)
                    rows.append(row)
            continue
        regime = regime_at(regimes, pd.Timestamp(candles.iloc[-1]["time"])) if not regimes.empty else "unknown"
        for side in sides:
            candidate = detect_latest_setup(
                candles,
                coin=coin,
                side=side,  # type: ignore[arg-type]
                config=signal_config,
                liquidity_score=liquidity_score,
                funding=funding,
                regime=regime,
            )
            if candidate is None:
                if args.include_invalid:
                    row = invalid_scan_row(
                            coin,
                            side,  # type: ignore[arg-type]
                            "no valid first-leg/consolidation structure at latest candle",
                            liquidity_score,
                            regime,
                            funding,
                        )
                    _add_context_fields(row, context)
                    rows.append(row)
                continue
            if not _passes_scan_filters(candidate.to_dict(), context, signal_config):
                if args.include_invalid:
                    row = candidate.to_dict()
                    row["invalidation_reason"] = _scan_filter_reason(candidate.to_dict(), context, signal_config)
                    _add_context_fields(row, context)
                    rows.append(row)
                continue
            row = candidate.to_dict()
            _add_context_fields(row, context)
            rows.append(row)
    csv_path, md_path = write_candidate_reports(rows, args.reports_dir)
    valid_count = sum(1 for row in rows if not row.get("invalidation_reason"))
    print(f"Found {valid_count} valid candidates")
    print(f"Wrote {csv_path}")
    print(f"Wrote {md_path}")
    return 0


def cmd_late_bear_scan(args: argparse.Namespace) -> int:
    universe = annotate_liquidity(merge_market_caps(load_universe(args.data_dir), load_market_caps(args.data_dir)), LiquidityConfig())
    coins = _resolve_late_bear_coins(args.coins, universe, args.interval, args.data_dir)
    config = LateBearConfig(
        min_adr_pct=args.min_adr_pct / 100.0,
        max_ret_30d=args.max_ret_30d / 100.0,
        max_ret_90d=args.max_ret_90d / 100.0,
        max_ret_180d=args.max_ret_180d / 100.0,
        min_bounce_pct=args.min_bounce_pct / 100.0,
        max_bounce_pct=args.max_bounce_pct / 100.0,
        watch_distance_pct=args.watch_distance_pct / 100.0,
        max_chase_pct=args.max_chase_pct / 100.0,
    )
    sizing = SizingConfig(
        account_equity=args.account_equity,
        risk_pct=args.risk_pct / 100.0,
        max_day_volume_pct=args.max_day_volume_pct / 100.0,
        max_open_interest_pct=args.max_open_interest_pct / 100.0,
    )
    rows: list[dict[str, object]] = []
    for coin in coins:
        candles = load_candles(coin, args.interval, args.data_dir)
        if candles.empty:
            if args.include_invalid:
                rows.append(invalid_late_bear_row(coin, "missing local candles"))
            continue
        candidate = detect_late_bear_short(
            candles,
            coin=coin,
            context=_context_row(universe, coin),
            config=config,
            sizing=sizing,
        )
        if candidate is None:
            if args.include_invalid:
                rows.append(invalid_late_bear_row(coin, "no valid late-bear relief-rally failure setup"))
            continue
        rows.append(candidate.to_dict())
    csv_path, md_path = write_late_bear_reports(rows, args.reports_dir)
    valid_count = sum(1 for row in rows if not row.get("invalidation_reason"))
    print(f"Found {valid_count} late-bear candidates")
    print(f"Wrote {csv_path}")
    print(f"Wrote {md_path}")
    return 0


def cmd_late_bear_backtest(args: argparse.Namespace) -> int:
    universe = annotate_liquidity(merge_market_caps(load_universe(args.data_dir), load_market_caps(args.data_dir)), LiquidityConfig())
    coins = _resolve_late_bear_coins(args.coins, universe, args.interval, args.data_dir)
    config = _late_bear_config_from_args(args)
    backtest = LateBearBacktestConfig(
        fee_rate_bps=args.fee_bps,
        slippage_bps=args.slippage_bps,
        max_hold_bars=args.max_hold_bars,
        trigger_expiration_bars=args.trigger_expiration_bars,
        target_r=args.target_r,
        enter_on=args.enter_on,
        stop_model=args.stop_model,
        exit_model=args.exit_model,
        partial_r=args.partial_r,
        partial_fraction=args.partial_fraction,
        trail_ma=args.trail_ma,
    )
    all_trades = []
    for coin in coins:
        candles = load_candles(coin, args.interval, args.data_dir)
        if candles.empty:
            continue
        all_trades.extend(
            run_late_bear_backtest(
                candles,
                coin=coin,
                context=_context_row(universe, coin),
                config=config,
                sizing=SizingConfig(),
                backtest=backtest,
            )
        )
    trades_df = late_bear_trades_to_frame(all_trades)
    summary_df = summarize_late_bear_trades(all_trades)
    summary_path, trades_path = write_backtest_reports(trades_df, summary_df, args.reports_dir)
    print(summary_df.to_string(index=False))
    print(f"\nWrote {summary_path}")
    print(f"Wrote {trades_path}")
    return 0


def cmd_late_bear_optimize(args: argparse.Namespace) -> int:
    universe = annotate_liquidity(merge_market_caps(load_universe(args.data_dir), load_market_caps(args.data_dir)), LiquidityConfig())
    coins = _resolve_late_bear_coins(args.coins, universe, args.interval, args.data_dir)
    config = _late_bear_config_from_args(args)
    trail_mas = _parse_int_list(args.trail_mas)
    stop_models = ["ma20_reclaim"]
    trade_frames: list[pd.DataFrame] = []
    if args.base_trades_path is not None:
        base_trades = pd.read_csv(args.base_trades_path)
        print(f"Loaded {len(base_trades)} base trades from {args.base_trades_path}", flush=True)
    else:
        for trail_ma in trail_mas:
            backtest = LateBearBacktestConfig(
                fee_rate_bps=args.fee_bps,
                slippage_bps=args.slippage_bps,
                max_hold_bars=args.max_hold_bars,
                enter_on="ma10_fail",
                stop_model="ma20_reclaim",
                exit_model="runner",
                partial_r=args.partial_r,
                partial_fraction=args.partial_fraction,
                trail_ma=trail_ma,
            )
            all_trades = []
            for coin in coins:
                candles = load_candles(coin, args.interval, args.data_dir)
                if candles.empty:
                    continue
                all_trades.extend(
                    run_late_bear_backtest(
                        candles,
                        coin=coin,
                        context=_context_row(universe, coin),
                        config=config,
                        sizing=SizingConfig(),
                        backtest=backtest,
                    )
                )
            frame = late_bear_trades_to_frame(all_trades)
            if not frame.empty:
                frame["stop_model"] = "ma20_reclaim"
                frame["trail_ma"] = trail_ma
                frame["engine_variant"] = f"ma10_fail_ma20_reclaim_runner_{trail_ma}ma"
                trade_frames.append(frame)
            print(f"Generated {len(frame)} base trades for trail {trail_ma}MA", flush=True)
        base_trades = pd.concat(trade_frames, ignore_index=True) if trade_frames else pd.DataFrame()
    base_trades = add_market_context_features(
        base_trades,
        load_candles("BTC", args.interval, args.data_dir),
        load_candles("ETH", args.interval, args.data_dir),
    )
    variants = build_late_bear_variants(
        stop_models=stop_models,
        trail_mas=trail_mas,
        market_filters=_parse_optional_string_list(args.market_filters),
        max_risk_pcts=_parse_optional_pct_list(args.max_risk_pcts),
        bounce_ranges=_parse_pct_ranges(args.bounce_ranges),
        min_ret_30ds=_parse_optional_pct_list(args.min_ret_30d_grid),
        max_ret_30ds=_parse_optional_pct_list(args.max_ret_30d_grid),
        max_ret_90ds=_parse_optional_pct_list(args.max_ret_90d_grid),
        max_ret_180ds=_parse_optional_pct_list(args.max_ret_180d_grid),
        min_adr_pcts=_parse_optional_pct_list(args.min_adr_pcts),
        max_adr_pcts=_parse_optional_pct_list(args.max_adr_pcts),
        min_liquidity_scores=_parse_optional_float_list(args.min_liquidity_scores),
    )
    print(f"Testing {len(variants)} filter variants", flush=True)
    optimization_config = LateBearOptimizationConfig(
        train_fraction=args.train_fraction,
        min_train_trades=args.min_train_trades,
        min_test_trades=args.min_test_trades,
        min_profit_factor=args.min_profit_factor,
        max_largest_win_share=args.max_largest_win_share,
        walk_train_days=args.walk_train_days,
        walk_test_days=args.walk_test_days,
    )
    summary, walk_forward, walk_trades = run_late_bear_optimization(base_trades, variants, optimization_config)
    args.reports_dir.mkdir(parents=True, exist_ok=True)
    base_path = args.reports_dir / "optimization_base_trades.csv"
    summary_path = args.reports_dir / "optimization_summary.csv"
    walk_path = args.reports_dir / "walk_forward_summary.csv"
    walk_trades_path = args.reports_dir / "walk_forward_trades.csv"
    base_trades.to_csv(base_path, index=False)
    summary.to_csv(summary_path, index=False)
    walk_forward.to_csv(walk_path, index=False)
    walk_trades.to_csv(walk_trades_path, index=False)

    columns = [
        "variant_id",
        "test_trades",
        "test_expectancy_r",
        "test_profit_factor",
        "test_win_rate",
        "test_max_r",
        "test_wins_ge_3r",
        "test_largest_win_share",
        "train_trades",
        "train_expectancy_r",
        "passes_acceptance",
    ]
    top = summary[[column for column in columns if column in summary.columns]].head(10) if not summary.empty else summary
    print(top.to_string(index=False))
    walk_metrics = summarize_trade_frame(walk_trades) if not walk_trades.empty else summarize_trade_frame(pd.DataFrame())
    print("\nWalk-forward selected-trade metrics:")
    print(pd.DataFrame([walk_metrics]).to_string(index=False))
    print(f"\nWrote {base_path}")
    print(f"Wrote {summary_path}")
    print(f"Wrote {walk_path}")
    print(f"Wrote {walk_trades_path}")
    return 0


def cmd_loss_control_optimize(args: argparse.Namespace) -> int:
    requested = _parse_optional_string_list(args.baselines)
    path_overrides = {
        "original_short_bear": (args.original_trades, args.original_data_dir),
        "home_run_short_weak_bear": (args.home_run_trades, args.home_run_data_dir),
        "raw_10ma_fail": (args.ten_ma_base_trades, args.ten_ma_data_dir),
        "strict_filtered_10ma_fail": (args.ten_ma_base_trades, args.ten_ma_data_dir),
    }
    baselines = [
        BaselineSpec(
            baseline_id=baseline.baseline_id,
            trades_path=path_overrides.get(baseline.baseline_id, (baseline.trades_path, baseline.data_dir))[0],
            data_dir=path_overrides.get(baseline.baseline_id, (baseline.trades_path, baseline.data_dir))[1],
            filter_id=baseline.filter_id,
            description=baseline.description,
        )
        for baseline in default_baselines()
    ]
    if requested != [None] and "all" not in {str(value) for value in requested if value is not None}:
        wanted = {str(value) for value in requested if value is not None}
        baselines = [baseline for baseline in baselines if baseline.baseline_id in wanted]
    if not baselines:
        print("No matching baselines selected", file=sys.stderr)
        return 1
    summary, _ = run_loss_control_study(
        baselines=baselines,
        rules=default_loss_control_rules(),
        reports_dir=args.reports_dir,
        interval=args.interval,
        costs=LossControlCostConfig(fee_rate_bps=args.fee_bps, slippage_bps=args.slippage_bps),
    )
    if summary.empty:
        print("No loss-control results produced", file=sys.stderr)
        return 1
    display_columns = [
        "baseline_id",
        "rule_id",
        "trades",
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
    ]
    ranked = (
        summary[summary["rule_id"] != "baseline"]
        .sort_values(["baseline_id", "expectancy_r", "profit_factor"], ascending=[True, False, False])
        .groupby("baseline_id", as_index=False, sort=False)
        .head(5)
    )
    print(ranked[[column for column in display_columns if column in ranked.columns]].to_string(index=False))
    print(f"\nWrote {args.reports_dir / 'loss_control_summary.csv'}")
    print(f"Wrote {args.reports_dir / 'loss_control_trades.csv'}")
    print(f"Wrote {args.reports_dir / 'loss_control_summary.md'}")
    return 0


def cmd_kept_walk_forward(args: argparse.Namespace) -> int:
    rollup, windows, trades = run_kept_variants_walk_forward(
        reports_dir=args.reports_dir,
        paths=KeptWalkForwardPaths(
            original_trades=args.original_trades,
            home_run_trades=args.home_run_trades,
            ten_ma_base_trades=args.ten_ma_base_trades,
            loss_control_trades=args.loss_control_trades,
        ),
        config=KeptWalkForwardConfig(
            train_days=args.train_days,
            test_days=args.test_days,
            min_train_trades=args.min_train_trades,
            min_profit_factor=args.min_profit_factor,
            max_largest_win_share=args.max_largest_win_share,
        ),
    )
    if rollup.empty:
        print("No kept walk-forward results produced", file=sys.stderr)
        return 1
    display_columns = [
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
    print(rollup[[column for column in display_columns if column in rollup.columns]].to_string(index=False))
    print(f"\nWrote {args.reports_dir / 'kept_walk_forward_rollup.csv'}")
    print(f"Wrote {args.reports_dir / 'kept_walk_forward_windows.csv'}")
    print(f"Wrote {args.reports_dir / 'kept_walk_forward_trades.csv'}")
    print(f"Wrote {args.reports_dir / 'kept_walk_forward_summary.md'}")
    print(f"Selected walk-forward trades: {len(trades)} across {len(windows)} windows")
    return 0


def cmd_ui(args: argparse.Namespace) -> int:
    from .ui_server import serve

    return serve(host=args.host, port=args.port)


def cmd_positioning_rank(args: argparse.Namespace) -> int:
    from .positioning import load_config, run_daily

    output = run_daily(
        candidates_path=args.candidates,
        config=load_config(),
        data_dir=args.data_dir,
        reports_dir=args.reports_dir,
        output_path=args.output,
        send_alert_hooks=not args.no_alerts,
    )
    print(f"Run {output['run_id']}: ranked {len(output['rankings'])} candidates")
    for row in output["rankings"]:
        print(
            f"  {row['coin']:<10} {row['direction']:<7} conviction {row['conviction']:>5.1f}"
            f"  coverage {row['coverage']:.0%}"
        )
        for factor in row["top_factors"]:
            print(f"    - {factor}")
    budget = output.get("call_budget") or {}
    for provider, usage in budget.items():
        limit = usage.get("limit")
        print(f"  budget {provider}: {usage.get('used')}/{limit if limit is not None else 'unlimited'}")
    if output.get("shared_errors"):
        print(f"  shared errors: {output['shared_errors']}")
    target = args.output or (args.data_dir / "positioning" / "ranker_output.json")
    print(f"Wrote {target}")
    return 0


def cmd_positioning_backfill(args: argparse.Namespace) -> int:
    from .positioning import load_config
    from .positioning.backfill import backfill_flow_realizations, backfill_forward_returns
    from .positioning.store import PositioningStore

    config = load_config()
    store = PositioningStore(args.data_dir / "positioning" / "positioning.db")
    filled = backfill_forward_returns(store, config=config, data_dir=args.data_dir)
    print(f"Backfilled forward returns: {filled}")
    graded = backfill_flow_realizations(store, config=config, data_dir=args.data_dir)
    print(f"Graded flow scenarios: {graded}")
    return 0


def cmd_positioning_calibrate(args: argparse.Namespace) -> int:
    from .positioning import load_config
    from .positioning.calibrate import run_calibration_report

    report = run_calibration_report(config=load_config(), data_dir=args.data_dir)
    sample = report["sample"]
    print(
        f"Sample: {sample['coin_runs_with_returns']} graded coin-runs over"
        f" {sample['distinct_run_days']} days; {sample['realized_flow_scenarios']}"
        f" realized flow scenarios"
    )
    for direction, horizons in (report.get("direction_performance") or {}).items():
        for horizon, stats in horizons.items():
            print(
                f"  {direction:<8} {horizon}: mean {stats['mean_return']:+.4f}"
                f" hit {stats['hit_rate']:.0%} (n={stats['count']})"
            )
    for metric, horizons in (report.get("metric_information") or {}).items():
        ic = (horizons.get("3d") or {}).get("mean_rank_ic")
        if ic is not None:
            print(f"  IC(3d) {metric}: {ic:+.3f} over {horizons['3d']['runs']} runs")
    if report.get("suggested_weights"):
        print(f"  suggested weights: {report['suggested_weights']}")
    if report.get("suggested_impact_k_per_coin"):
        print(f"  suggested impact k: {report['suggested_impact_k_per_coin']}")
    print(f"  {report['note']}")
    print(f"Wrote {args.data_dir / 'positioning' / 'calibration_report.json'}")
    return 0


def cmd_positioning_watch(args: argparse.Namespace) -> int:
    from .positioning import load_config
    from .positioning.watch import watch_btc_and_rerun

    config = load_config()
    print(
        f"Watching BTC: rerun on {config.flow_rerun_btc_move_pct:.1%} move"
        + (f" or every {args.interval_minutes:g} min" if args.interval_minutes else "")
        + f", polling every {config.watch_poll_seconds:g}s. Ctrl-C to stop."
    )
    watch_btc_and_rerun(
        config=config,
        data_dir=args.data_dir,
        interval_minutes=args.interval_minutes,
    )
    return 0


def cmd_positioning_flow(args: argparse.Namespace) -> int:
    from .positioning import load_config
    from .positioning.flow_engine import run_flow_engine

    coins = (
        [coin.strip() for coin in str(args.coins).split(",") if coin.strip()]
        if args.coins
        else None
    )
    output = run_flow_engine(
        coins,
        config=load_config(),
        data_dir=args.data_dir,
        include_contagion=not args.no_contagion,
    )
    for coin, ladder in output["cascade_ladders"].items():
        for direction in ("down", "up"):
            cascades = ladder[direction]["cascades"]
            total = ladder[direction]["total_triggered_usd"]
            arrow = "v" if direction == "down" else "^"
            if cascades:
                first = cascades[0]
                terminal = first.get("terminal_price") or "beyond range"
                print(
                    f"  {coin} {arrow} cascade from {first['start_price']} -> {terminal}"
                    f" (${first['forced_usd']:,.0f} forced; ${total:,.0f} total fuel)"
                )
            else:
                print(f"  {coin} {arrow} no self-sustaining cascade (${total:,.0f} fuel in range)")
        if ladder.get("adl_risk"):
            print(f"  {coin} !! ADL risk: cascade fuel exceeds {int(100 * 0.15)}% of OI")
    for coin, scenarios in output["sweep_scenarios"].items():
        for scenario in scenarios[:2]:
            print(
                f"  {coin} sweep @{scenario['trigger_price']}: ${scenario['stop_flow_usd']:,.0f}"
                f" stops -> {scenario['classification']}"
            )
    contagion = output.get("contagion")
    if contagion:
        print(
            f"  contagion: {contagion['accounts_stressed']} accounts,"
            f" ${contagion['total_notional_covered_usd']:,.0f} notional covered"
        )
        for scenario in contagion["scenarios"]:
            flows = scenario["forced_flows"][:3]
            summary = ", ".join(
                f"{f['coin']} {f['direction']} ${abs(f['forced_flow_usd']):,.0f}" for f in flows
            )
            print(
                f"    BTC {scenario['shock']:+.0%}: {scenario['breaching_accounts']} breach"
                f" -> {summary or 'no forced flow'}"
            )
    if output["errors"]:
        print(f"  errors: {list(output['errors'])[:6]}")
    print(f"Wrote {args.data_dir / 'positioning' / 'flow_output.json'}")
    return 0


def cmd_positioning_map(args: argparse.Namespace) -> int:
    from .positioning import load_config
    from .positioning.map import map_is_stale
    from .positioning.pipeline import build_maps

    coins = [coin.strip() for coin in str(args.coins).split(",") if coin.strip()]
    results = build_maps(coins, config=load_config(), data_dir=args.data_dir)
    for coin, payload in results.items():
        if payload is None:
            print(f"  {coin}: no map (missing HT data or mark price)")
            continue
        readouts = payload.get("readouts") or {}
        sweep = readouts.get("sweep_asymmetry") or {}
        stale = " [STALE]" if map_is_stale(payload) else ""
        print(f"  {coin}: snapshot {payload.get('snapshot_at')}{stale}")
        print(
            f"    sweep -{sweep.get('band_pct')}: below ${sweep.get('harvestable_below_usd'):,}"
            f" vs above ${sweep.get('harvestable_above_usd'):,} -> {sweep.get('verdict')}"
        )
        print(f"    wrote {args.data_dir / 'positioning' / 'maps' / (coin + '.json')}")
    return 0


def _resolve_coins(coins_arg: str, universe: pd.DataFrame, interval: str, data_dir: Path) -> list[str]:
    if coins_arg != "all":
        return [coin.strip() for coin in coins_arg.split(",") if coin.strip()]
    if not universe.empty and "name" in universe.columns:
        return universe["name"].astype(str).tolist()
    return available_coins(interval, data_dir)


def _resolve_late_bear_coins(coins_arg: str, universe: pd.DataFrame, interval: str, data_dir: Path) -> list[str]:
    if coins_arg == "available":
        return available_coins(interval, data_dir)
    return _resolve_coins(coins_arg, universe, interval, data_dir)


def _resolve_binance_coins(
    coins_arg: str,
    symbols: pd.DataFrame,
    interval: str,
    data_dir: Path,
    universe_data_dir: Path,
) -> list[str]:
    if coins_arg == "all":
        bases = symbols["baseAsset"].astype(str).tolist()
        return sorted(dict.fromkeys(bases))
    if coins_arg == "available":
        return available_coins(interval, data_dir)
    if coins_arg == "hyperliquid":
        universe = load_universe(universe_data_dir)
        if not universe.empty and "name" in universe.columns:
            return universe["name"].astype(str).tolist()
        return available_coins(interval, universe_data_dir)
    return [coin.strip() for coin in coins_arg.split(",") if coin.strip()]


def _save_binance_universe(mapped: list[tuple[str, str]], symbols: pd.DataFrame, data_dir: Path) -> None:
    if not mapped:
        save_universe(pd.DataFrame(columns=["name", "source_symbol", "source", "baseAsset", "quoteAsset", "status", "contractType"]), data_dir)
        return
    rows = []
    indexed = symbols.set_index(symbols["symbol"].astype(str))
    for coin, symbol in mapped:
        row = {"name": coin, "source_symbol": symbol, "source": "binance"}
        if symbol in indexed.index:
            match = indexed.loc[symbol]
            if isinstance(match, pd.DataFrame):
                match = match.iloc[0]
            for column in ["baseAsset", "quoteAsset", "status", "contractType"]:
                row[column] = match.get(column, "")
        rows.append(row)
    save_universe(pd.DataFrame(rows), data_dir)


def _context_row(universe: pd.DataFrame, coin: str) -> pd.Series:
    if universe.empty or "name" not in universe.columns:
        return pd.Series(dtype=object)
    match = universe[universe["name"].astype(str) == coin]
    if match.empty:
        return pd.Series(dtype=object)
    return match.iloc[0]


def _signal_config_from_args(args: argparse.Namespace) -> SignalConfig:
    return SignalConfig(
        min_adr_pct=float(getattr(args, "min_adr_pct", 4.0)) / 100.0,
        min_risk_reward=float(getattr(args, "min_risk_reward", 0.0)),
        min_long_30d_return=float(getattr(args, "min_long_30d_return", 0.0)) / 100.0,
        max_short_30d_return=float(getattr(args, "max_short_30d_return", 0.0)) / 100.0,
    )


def _late_bear_config_from_args(args: argparse.Namespace) -> LateBearConfig:
    return LateBearConfig(
        min_adr_pct=args.min_adr_pct / 100.0,
        max_ret_30d=args.max_ret_30d / 100.0,
        max_ret_90d=args.max_ret_90d / 100.0,
        max_ret_180d=args.max_ret_180d / 100.0,
        min_bounce_pct=args.min_bounce_pct / 100.0,
        max_bounce_pct=args.max_bounce_pct / 100.0,
        watch_distance_pct=args.watch_distance_pct / 100.0,
        max_chase_pct=args.max_chase_pct / 100.0,
    )


def _passes_market_cap_filter(context: pd.Series, min_cap: float | None, max_cap: float | None) -> bool:
    return not _market_cap_filter_reason(context, min_cap, max_cap)


def _market_cap_filter_reason(context: pd.Series, min_cap: float | None, max_cap: float | None) -> str:
    if min_cap is None and max_cap is None:
        return ""
    cap = context.get("market_cap")
    if pd.isna(cap):
        return "missing market cap"
    cap_float = float(cap)
    if min_cap is not None and cap_float < min_cap:
        return f"market cap below {min_cap:g}"
    if max_cap is not None and cap_float > max_cap:
        return f"market cap above {max_cap:g}"
    return ""


def _add_context_fields(row: dict[str, object], context: pd.Series) -> None:
    market_cap = context.get("market_cap")
    row["market_cap"] = None if pd.isna(market_cap) else float(market_cap)
    row["market_cap_bucket"] = context.get("market_cap_bucket") or market_cap_bucket(market_cap)
    row["coingecko_id"] = context.get("coingecko_id")


def _default_days(interval: str) -> int:
    if interval == "1d":
        return 730
    if interval in {"12h", "8h", "4h", "2h", "1h"}:
        return 180
    return 45


def _max_window_days(interval: str) -> int:
    if interval not in INTERVAL_MS:
        return 5000 * 30
    return int((HYPERLIQUID_CANDLE_LIMIT * INTERVAL_MS[interval]) / (24 * 60 * 60 * 1000))


def _load_regimes(interval: str, data_dir: Path) -> pd.DataFrame:
    btc = load_candles("BTC", interval, data_dir)
    eth = load_candles("ETH", interval, data_dir)
    return classify_regime(btc, eth)


def _passes_scan_filters(row: dict[str, object], context: pd.Series, config: SignalConfig) -> bool:
    if not bool(context.get("passes_liquidity", True)):
        return False
    side = str(row.get("side"))
    regime = str(row.get("regime"))
    if side == "long":
        return regime in config.long_allowed_regimes
    return regime in config.short_allowed_regimes


def _scan_filter_reason(row: dict[str, object], context: pd.Series, config: SignalConfig) -> str:
    if not bool(context.get("passes_liquidity", True)):
        return "failed liquidity filter"
    side = str(row.get("side"))
    regime = str(row.get("regime"))
    allowed = config.long_allowed_regimes if side == "long" else config.short_allowed_regimes
    if regime not in allowed:
        return f"regime {regime} not allowed for {side}"
    return ""


def _parse_int_list(value: str) -> list[int]:
    parsed = [int(part.strip()) for part in value.split(",") if part.strip()]
    if not parsed:
        raise ValueError("expected at least one integer")
    return parsed


def _parse_optional_float_list(value: str) -> list[float | None]:
    parsed: list[float | None] = []
    for part in value.split(","):
        token = part.strip().lower()
        if not token:
            continue
        if token in {"any", "none", "null", "*"}:
            parsed.append(None)
        else:
            parsed.append(float(token))
    if not parsed:
        raise ValueError("expected at least one value")
    return parsed


def _parse_optional_string_list(value: str) -> list[str | None]:
    parsed: list[str | None] = []
    for part in value.split(","):
        token = part.strip().lower()
        if not token:
            continue
        if token in {"any", "none", "null", "*"}:
            parsed.append(None)
        else:
            parsed.append(token)
    if not parsed:
        raise ValueError("expected at least one value")
    return parsed


def _parse_optional_pct_list(value: str) -> list[float | None]:
    parsed: list[float | None] = []
    for item in _parse_optional_float_list(value):
        parsed.append(None if item is None else item / 100.0)
    return parsed


def _parse_pct_ranges(value: str) -> list[tuple[float | None, float | None]]:
    ranges: list[tuple[float | None, float | None]] = []
    for part in value.split(","):
        token = part.strip().lower()
        if not token:
            continue
        if token in {"any", "none", "null", "*"}:
            ranges.append((None, None))
            continue
        if "-" not in token:
            point = float(token) / 100.0
            ranges.append((point, point))
            continue
        left, right = token.split("-", 1)
        minimum = None if left.strip() in {"any", "none", "null", "*"} else float(left) / 100.0
        maximum = None if right.strip() in {"any", "none", "null", "*"} else float(right) / 100.0
        ranges.append((minimum, maximum))
    if not ranges:
        raise ValueError("expected at least one percentage range")
    return ranges


if __name__ == "__main__":
    raise SystemExit(main())

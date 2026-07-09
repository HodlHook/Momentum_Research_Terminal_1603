from __future__ import annotations

import argparse
import sys
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable

from .api import EvidenceReadError, EvidenceReadService
from .storage import DEFAULT_EVIDENCE_DB, canonical_json


CommandService = Callable[[argparse.Namespace], Any]


@dataclass(frozen=True)
class EvidenceCliServices:
    rate: CommandService | None = None
    snapshot: CommandService | None = None
    calibrate: CommandService | None = None
    publish_calibration: CommandService | None = None
    rollback_calibration: CommandService | None = None
    audit_gaps: CommandService | None = None
    collect_hl_contexts: CommandService | None = None
    collect_hl_funding: CommandService | None = None
    collect_hl_books: CommandService | None = None
    collect_hl_trades: CommandService | None = None


def register_evidence_commands(
    subparsers: Any,
    *,
    services: EvidenceCliServices | None = None,
) -> argparse.ArgumentParser:
    """Register the lazy nested namespace without importing evaluators or collectors."""
    services = services or EvidenceCliServices()
    evidence = subparsers.add_parser(
        "evidence",
        help="Read or operate on persisted evidence-engine data",
    )
    commands = evidence.add_subparsers(dest="evidence_command", required=True)

    show = commands.add_parser("show", help="Show the latest persisted rating")
    _database_argument(show)
    show.add_argument("--setup-id", required=True)
    show.set_defaults(func=cmd_show)

    rate = commands.add_parser("rate", help="Rate one already-persisted setup context")
    _database_argument(rate)
    rate.add_argument("--setup-id", required=True)
    rate.add_argument("--persist", action="store_true")
    rate.add_argument("--research", action="store_true")
    rate.set_defaults(func=_service_handler("rate", services.rate))

    snapshot = commands.add_parser(
        "snapshot",
        help="Build immutable historical feature snapshots",
    )
    _database_argument(snapshot)
    snapshot.add_argument("--module", required=True)
    snapshot.add_argument("--start", required=True)
    snapshot.add_argument("--end", required=True)
    snapshot.set_defaults(func=_service_handler("snapshot", services.snapshot))

    calibrate = commands.add_parser(
        "calibrate",
        help="Write a candidate calibration artifact and report",
    )
    _database_argument(calibrate)
    calibrate.add_argument("--dataset", required=True, type=Path)
    calibrate.add_argument("--module", required=True)
    calibrate.add_argument("--as-of", required=True, type=_utc_datetime)
    calibrate.add_argument("--artifact-id")
    calibrate.add_argument("--strategy", required=True)
    calibrate.add_argument("--strategy-version", required=True)
    calibrate.add_argument("--side", required=True, choices=("long", "short"))
    calibrate.add_argument("--outcome-version", required=True)
    calibrate.add_argument(
        "--data-mode",
        default="reconciled_research",
        choices=("live_as_known", "reconciled_research"),
    )
    calibrate.add_argument("--analysis-interval")
    calibrate.add_argument("--market-regime")
    calibrate.add_argument("--module-version")
    calibrate.add_argument("--feature-version")
    calibrate.add_argument("--feature-mask")
    calibrate.add_argument("--score-column")
    calibrate.add_argument("--folds", type=int, default=5)
    calibrate.add_argument("--embargo-days", type=int, default=1)
    calibrate.add_argument("--bucket-count", type=int, default=4)
    calibrate.add_argument("--minimum-samples", type=int, default=250)
    calibrate.add_argument("--minimum-effective-samples", type=float, default=250.0)
    calibrate.add_argument("--minimum-folds", type=int, default=3)
    calibrate.set_defaults(
        func=_service_or_default_handler(
            "calibrate",
            services.calibrate,
            cmd_calibrate,
        )
    )

    publish = commands.add_parser(
        "publish-calibration",
        help="Explicitly publish a calibration artifact",
    )
    _database_argument(publish)
    publish.add_argument("--artifact", required=True)
    publish.add_argument("--approver", required=True)
    publish.set_defaults(
        func=_service_or_default_handler(
            "publish-calibration",
            services.publish_calibration,
            cmd_publish_calibration,
        )
    )

    rollback = commands.add_parser(
        "rollback-calibration",
        help="Explicitly roll back an active calibration pointer",
    )
    _database_argument(rollback)
    rollback.add_argument("--module", required=True)
    rollback.add_argument("--to", required=True, dest="artifact_id")
    rollback.add_argument("--approver", required=True)
    rollback.set_defaults(
        func=_service_or_default_handler(
            "rollback-calibration",
            services.rollback_calibration,
            cmd_rollback_calibration,
        )
    )

    status = commands.add_parser(
        "calibration-status",
        help="Show active releases and candidate production gate failures",
    )
    _database_argument(status)
    status.set_defaults(func=cmd_calibration_status)

    health = commands.add_parser("health", help="Show persisted collector health")
    _database_argument(health)
    health.add_argument("--source")
    health.set_defaults(func=cmd_health)

    audit = commands.add_parser("audit-gaps", help="Read persisted gap diagnostics")
    _database_argument(audit)
    audit.add_argument("--source")
    audit.add_argument("--symbol")
    audit.set_defaults(
        func=_service_or_default_handler(
            "audit-gaps",
            services.audit_gaps,
            cmd_audit_gaps,
        )
    )

    outcomes = commands.add_parser(
        "build-outcomes",
        help="Build a leakage-safe target-before-stop calibration dataset",
    )
    outcomes.add_argument("--trades", required=True, type=Path)
    outcomes.add_argument("--output", required=True, type=Path)
    outcomes.add_argument("--side", required=True, choices=("long", "short"))
    outcomes.add_argument("--market-regime")
    outcomes.add_argument("--outcome-version", required=True)
    outcomes.add_argument("--interval", default="1d")
    outcomes.add_argument("--maximum-horizon-bars", type=int, default=20)
    outcomes.set_defaults(func=cmd_build_outcomes)

    bootstrap_ui = commands.add_parser(
        "bootstrap-ui",
        help="Populate research evidence ratings for the local UI from existing strategy data",
    )
    _database_argument(bootstrap_ui)
    bootstrap_ui.add_argument(
        "--strategy",
        action="append",
        dest="strategies",
        help="Strategy id to bootstrap; repeat to include multiple. Defaults to all UI strategies.",
    )
    bootstrap_ui.add_argument(
        "--max-per-strategy",
        type=int,
        default=None,
        help="Optional cap on latest coin ratings per strategy.",
    )
    bootstrap_ui.set_defaults(func=cmd_bootstrap_ui)

    refresh_ui = commands.add_parser(
        "refresh-ui",
        help="Collect fresh bounded Hyperliquid evidence for the UI and rebuild live ratings",
    )
    _database_argument(refresh_ui)
    refresh_ui.add_argument(
        "--strategy",
        action="append",
        dest="strategies",
        help="Strategy id to refresh. Defaults to live_scan; repeat to include multiple.",
    )
    refresh_ui.add_argument(
        "--max-symbols",
        type=int,
        default=30,
        help="Maximum unique symbols to collect fresh evidence for. Use 0 for all local Hyperliquid symbols.",
    )
    refresh_ui.add_argument(
        "--max-per-strategy",
        type=int,
        default=None,
        help="Optional cap on candidate rows considered per strategy.",
    )
    refresh_ui.add_argument(
        "--funding-days",
        type=int,
        default=14,
        help="Funding-history lookback to collect per symbol.",
    )
    refresh_ui.add_argument(
        "--no-books",
        action="store_true",
        help="Skip L2 order-book snapshots.",
    )
    refresh_ui.add_argument(
        "--no-recent-trades",
        action="store_true",
        help="Skip public recent-trades collection.",
    )
    refresh_ui.set_defaults(func=cmd_refresh_ui)

    refresh_loop = commands.add_parser(
        "refresh-loop",
        help="Run recurring Hyperliquid evidence collection until stopped",
    )
    _database_argument(refresh_loop)
    refresh_loop.add_argument(
        "--strategy",
        action="append",
        dest="strategies",
        help="Strategy id to refresh. Defaults to live_scan; repeat to include multiple.",
    )
    refresh_loop.add_argument(
        "--max-symbols",
        type=int,
        default=0,
        help="Maximum unique symbols to collect each cycle. Default 0 records all local Hyperliquid symbols.",
    )
    refresh_loop.add_argument(
        "--max-per-strategy",
        type=int,
        default=None,
        help="Optional cap on candidate rows considered per strategy.",
    )
    refresh_loop.add_argument(
        "--funding-days",
        type=int,
        default=14,
        help="Funding-history lookback to collect per symbol.",
    )
    refresh_loop.add_argument(
        "--interval-seconds",
        type=int,
        default=1800,
        help="Seconds to sleep between collection cycles.",
    )
    refresh_loop.add_argument(
        "--no-books",
        action="store_true",
        help="Skip L2 order-book snapshots.",
    )
    refresh_loop.add_argument(
        "--no-recent-trades",
        action="store_true",
        help="Skip public recent-trades collection.",
    )
    refresh_loop.set_defaults(func=cmd_refresh_loop)

    candle_backtest = commands.add_parser(
        "backtest-candles",
        help="Run the research-only candle evidence walk-forward backtest",
    )
    candle_backtest.add_argument(
        "--data-dir",
        type=Path,
        default=Path("data/binance_futures"),
    )
    candle_backtest.add_argument(
        "--trades-path",
        type=Path,
        default=Path("reports/massive_binance/home_run_short_weak/trades.csv"),
    )
    candle_backtest.add_argument(
        "--loss-control-path",
        type=Path,
        default=Path("reports/massive_binance/loss_control/loss_control_trades.csv"),
    )
    candle_backtest.add_argument(
        "--reports-dir",
        type=Path,
        default=Path("reports/evidence_candle_backtest"),
    )
    candle_backtest.add_argument("--folds", type=int, default=5)
    candle_backtest.add_argument("--inner-folds", type=int, default=3)
    candle_backtest.add_argument("--bucket-count", type=int, default=4)
    candle_backtest.add_argument("--minimum-calibration-rows", type=int, default=25)
    candle_backtest.add_argument("--selection-fraction", type=float, default=0.20)
    candle_backtest.add_argument("--embargo-days", type=int, default=1)
    candle_backtest.add_argument(
        "--reuse-dataset",
        action="store_true",
        help="Reuse an existing candle_evidence_dataset.csv instead of rebuilding features",
    )
    candle_backtest.set_defaults(func=cmd_backtest_candles)

    contexts = commands.add_parser(
        "collect-hl-contexts",
        aliases=("collect-contexts",),
        help="Synchronously persist one Hyperliquid asset-context checkpoint",
    )
    _database_argument(contexts)
    _collector_scope_arguments(contexts)
    contexts.set_defaults(
        func=_collector_handler(
            services.collect_hl_contexts,
            _cmd_collect_hl_contexts,
        )
    )

    funding = commands.add_parser(
        "collect-hl-funding",
        aliases=("collect-funding",),
        help="Synchronously backfill finalized Hyperliquid funding history",
    )
    _database_argument(funding)
    _collector_scope_arguments(funding)
    funding.add_argument("--symbol", required=True)
    funding.add_argument("--start", required=True, type=_utc_datetime)
    funding.add_argument("--end", required=True, type=_utc_datetime)
    funding.add_argument("--max-pages", type=int, default=10_000)
    funding.set_defaults(
        func=_collector_handler(
            services.collect_hl_funding,
            _cmd_collect_hl_funding,
        )
    )

    books = commands.add_parser(
        "collect-hl-books",
        aliases=("collect-books",),
        help="Synchronously persist one Hyperliquid L2 book snapshot",
    )
    _database_argument(books)
    _collector_scope_arguments(books)
    books.add_argument("--symbol", required=True)
    books.add_argument("--n-sig-figs", type=int, choices=(2, 3, 4, 5))
    books.add_argument("--mantissa", type=int, choices=(1, 2, 5))
    books.set_defaults(
        func=_collector_handler(
            services.collect_hl_books,
            _cmd_collect_hl_books,
        )
    )

    trades = commands.add_parser(
        "collect-hl-trades",
        aliases=("collect-trades",),
        help="Start optional Hyperliquid WebSocket trade collection",
    )
    _database_argument(trades)
    _collector_scope_arguments(trades)
    trades.add_argument("--symbol", action="append", required=True)
    trades.add_argument("--url", default="wss://api.hyperliquid.xyz/ws")
    trades.add_argument("--max-messages", type=int)
    trades.add_argument("--open-timeout", type=float, default=10.0)
    trades.set_defaults(
        func=_collector_handler(
            services.collect_hl_trades,
            _cmd_collect_hl_trades,
        )
    )
    return evidence


register = register_evidence_commands
register_parser = register_evidence_commands
add_evidence_subparser = register_evidence_commands


def cmd_show(args: argparse.Namespace) -> int:
    return _read_command(
        lambda service: service.rating(args.setup_id),
        database=args.database,
    )


def cmd_health(args: argparse.Namespace) -> int:
    return _read_command(
        lambda service: service.health(args.source),
        database=args.database,
    )


def cmd_bootstrap_ui(args: argparse.Namespace) -> int:
    from .bootstrap import bootstrap_ui_evidence, result_to_payload

    result = bootstrap_ui_evidence(
        database=args.database,
        strategy_ids=args.strategies,
        max_per_strategy=args.max_per_strategy,
    )
    print(canonical_json(result_to_payload(result)))
    return 0


def cmd_refresh_ui(args: argparse.Namespace) -> int:
    from .bootstrap import refresh_result_to_payload, refresh_ui_evidence

    result = refresh_ui_evidence(
        database=args.database,
        strategy_ids=args.strategies,
        max_symbols=args.max_symbols,
        max_per_strategy=args.max_per_strategy,
        funding_days=args.funding_days,
        collect_books=not args.no_books,
        collect_recent_trades=not args.no_recent_trades,
    )
    print(canonical_json(refresh_result_to_payload(result)))
    return 0


def cmd_refresh_loop(args: argparse.Namespace) -> int:
    from .bootstrap import refresh_result_to_payload, refresh_ui_evidence

    interval = max(60, int(args.interval_seconds))
    while True:
        result = refresh_ui_evidence(
            database=args.database,
            strategy_ids=args.strategies,
            max_symbols=args.max_symbols,
            max_per_strategy=args.max_per_strategy,
            funding_days=args.funding_days,
            collect_books=not args.no_books,
            collect_recent_trades=not args.no_recent_trades,
        )
        print(canonical_json(refresh_result_to_payload(result)), flush=True)
        time.sleep(interval)


def cmd_backtest_candles(args: argparse.Namespace) -> int:
    from .candle_backtest import run_candle_evidence_backtest

    result = run_candle_evidence_backtest(
        data_dir=args.data_dir,
        trades_path=args.trades_path,
        loss_control_path=args.loss_control_path,
        reports_dir=args.reports_dir,
        folds=args.folds,
        inner_folds=args.inner_folds,
        bucket_count=args.bucket_count,
        minimum_calibration_rows=args.minimum_calibration_rows,
        selection_fraction=args.selection_fraction,
        embargo_days=args.embargo_days,
        rebuild_dataset=not args.reuse_dataset,
    )
    print(canonical_json(result.to_payload()))
    return 0


def cmd_calibrate(args: argparse.Namespace) -> int:
    from .operations import build_candidate_calibration

    artifact_id = args.artifact_id or (
        f"{args.strategy}:{args.module}:"
        f"{args.as_of.strftime('%Y%m%dT%H%M%SZ')}"
    )
    result = build_candidate_calibration(
        args.database,
        dataset=args.dataset,
        module_id=args.module,
        calibration_as_of=args.as_of,
        calibration_version=artifact_id,
        strategy_id=args.strategy,
        strategy_version=args.strategy_version,
        setup_side=args.side,
        outcome_version=args.outcome_version,
        data_mode=args.data_mode,
        analysis_interval=args.analysis_interval,
        market_regime=args.market_regime,
        module_version=args.module_version,
        feature_version=args.feature_version,
        feature_mask=args.feature_mask,
        score_column=args.score_column,
        folds=args.folds,
        embargo_days=args.embargo_days,
        bucket_count=args.bucket_count,
        minimum_samples=args.minimum_samples,
        minimum_effective_samples=args.minimum_effective_samples,
        minimum_folds=args.minimum_folds,
    )
    print(canonical_json(result))
    return 0


def cmd_publish_calibration(args: argparse.Namespace) -> int:
    from .operations import publish_candidate

    print(
        canonical_json(
            publish_candidate(
                args.database,
                artifact_id=args.artifact,
                approver=args.approver,
            )
        )
    )
    return 0


def cmd_rollback_calibration(args: argparse.Namespace) -> int:
    from .operations import rollback_release

    print(
        canonical_json(
            rollback_release(
                args.database,
                module_id=args.module,
                artifact_id=args.artifact_id,
                approver=args.approver,
            )
        )
    )
    return 0


def cmd_calibration_status(args: argparse.Namespace) -> int:
    from .operations import calibration_status

    print(canonical_json(calibration_status(args.database)))
    return 0


def cmd_audit_gaps(args: argparse.Namespace) -> int:
    from .operations import audit_collection_gaps

    print(
        canonical_json(
            audit_collection_gaps(
                args.database,
                source_id=args.source,
                symbol=args.symbol,
            )
        )
    )
    return 0


def cmd_build_outcomes(args: argparse.Namespace) -> int:
    from .operations import build_target_before_stop_dataset

    print(
        canonical_json(
            build_target_before_stop_dataset(
                args.trades,
                args.output,
                setup_side=args.side,
                market_regime=args.market_regime,
                outcome_version=args.outcome_version,
                interval=args.interval,
                maximum_horizon_bars=args.maximum_horizon_bars,
            )
        )
    )
    return 0


def _read_command(operation: Callable[[EvidenceReadService], Any], *, database: Path) -> int:
    try:
        payload = operation(EvidenceReadService(database))
    except EvidenceReadError as exc:
        print(str(exc), file=sys.stderr)
        return 1 if exc.status_code == 404 else 2
    print(canonical_json(payload))
    return 0


def _service_handler(name: str, service: CommandService | None) -> CommandService:
    def handler(args: argparse.Namespace) -> int:
        if service is None:
            print(
                f"evidence {name} is unavailable until its application service is configured",
                file=sys.stderr,
            )
            return 2
        result = service(args)
        if result is None:
            return 0
        if isinstance(result, int):
            return result
        print(canonical_json(result))
        return 0

    return handler


def _service_or_default_handler(
    name: str,
    service: CommandService | None,
    default: CommandService,
) -> CommandService:
    if service is not None:
        return _service_handler(name, service)
    return default


def _collector_handler(
    configured_service: CommandService | None,
    default_service: CommandService,
) -> CommandService:
    """Use an injected service when present; otherwise lazily run a collector."""

    def handler(args: argparse.Namespace) -> int:
        result = (configured_service or default_service)(args)
        if result is None:
            return 0
        if isinstance(result, int):
            return result
        print(canonical_json(result))
        return 0

    return handler


def _cmd_collect_hl_contexts(args: argparse.Namespace) -> dict[str, Any]:
    # Collector imports live in the invocation path so parser construction and
    # all evaluation/read commands remain independent from collection code.
    from qualla.hl_collectors.asset_contexts import AssetContextCollector

    result = AssetContextCollector(
        args.database,
        environment=args.environment,
    ).collect(dex=args.dex)
    return result.to_dict()


def _cmd_collect_hl_funding(args: argparse.Namespace) -> dict[str, Any]:
    from qualla.hl_collectors.funding import FundingCollector

    result = FundingCollector(
        args.database,
        environment=args.environment,
    ).collect(
        args.symbol,
        start_at=args.start,
        end_at=args.end,
        dex=args.dex,
        max_pages=args.max_pages,
    )
    return result.to_dict()


def _cmd_collect_hl_books(args: argparse.Namespace) -> dict[str, Any]:
    from qualla.hl_collectors.books import BookSnapshotCollector

    result = BookSnapshotCollector(
        args.database,
        environment=args.environment,
    ).collect(
        args.symbol,
        dex=args.dex,
        n_sig_figs=args.n_sig_figs,
        mantissa=args.mantissa,
    )
    return result.to_dict()


def _cmd_collect_hl_trades(args: argparse.Namespace) -> dict[str, Any]:
    import asyncio

    from qualla.hl_collectors.trades_ws import TradesWebSocketCollector

    collector = TradesWebSocketCollector(
        args.database,
        dex=args.dex,
        environment=args.environment,
    )
    results = asyncio.run(
        collector.stream(
            args.symbol,
            url=args.url,
            max_messages=args.max_messages,
            open_timeout=args.open_timeout,
        )
    )
    return {
        "session_id": collector.session_id,
        "messages": len(results),
        "trades_saved": sum(result.trades_saved for result in results),
        "duplicate_trades": sum(result.duplicate_trades for result in results),
        "conflict_trades": sum(result.conflict_trades for result in results),
    }


def _database_argument(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--database",
        type=Path,
        default=DEFAULT_EVIDENCE_DB,
        help="Path to evidence.sqlite3",
    )


def _collector_scope_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--dex",
        default="hyperliquid",
        help="Evidence dex key; 'hyperliquid' maps to the primary perp dex",
    )
    parser.add_argument("--environment", default="mainnet")


def _utc_datetime(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise argparse.ArgumentTypeError("must include a UTC offset")
    if parsed.utcoffset() != UTC.utcoffset(parsed):
        raise argparse.ArgumentTypeError("must be UTC")
    return parsed.astimezone(UTC)


def build_parser(
    *,
    services: EvidenceCliServices | None = None,
) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="qualla evidence")
    subparsers = parser.add_subparsers(dest="command", required=True)
    register_evidence_commands(subparsers, services=services)
    return parser


def main(
    argv: list[str] | None = None,
    *,
    services: EvidenceCliServices | None = None,
) -> int:
    parser = build_parser(services=services)
    arguments = ["evidence", *(argv or sys.argv[1:])]
    args = parser.parse_args(arguments)
    return int(args.func(args))

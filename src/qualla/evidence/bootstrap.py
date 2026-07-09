from __future__ import annotations

"""Research bootstrap for populating the read-only Evidence tab.

This is deliberately not the production calibration pipeline.  It creates
persisted, clearly-labeled research ratings from the existing local UI strategy
trades and candle CSVs so the app can show module diagnostics before the full
collector/calibration stack is running.
"""

import hashlib
import json
import math
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any, Iterable, Mapping

import pandas as pd

from .contracts import (
    DataMode,
    EVIDENCE_CONTEXT_SCHEMA_VERSION,
    EvidenceContext,
    OutcomeDefinition,
)
from .rating import BaseRateInput, rate_evidence
from .registry import default_registry
from .repositories import (
    CompositeMarketDataRepository,
    EmptyCalibrationRepository,
    EmptyInstrumentRepository,
    LegacyCandleRepository,
    SQLiteInstrumentRepository,
    SQLiteMarketDataRepository,
)
from .queries import AssetContextQuery, FundingQuery, TradeQuery
from .queries import BaseRateQuery
from .serialization import to_jsonable
from .storage import DEFAULT_EVIDENCE_DB, EvidenceStore, ImmutableEnvelopeConflict


BOOTSTRAP_VERSION = "ui-research-bootstrap/v1"
BOOTSTRAP_BASE_VERSION = "ui-research-base-rate/v1"
BOOTSTRAP_OUTCOME_VERSION = "bounce-failure-target-before-stop-20d/v1"
BOOTSTRAP_ENABLED_MODULES = (
    "nansen.smart_money_perp_flow.v1",
    "hyperliquid.relative_strength.v1",
    "hyperliquid.trade_flow_cvd.v1",
    "hyperliquid.positioning.v1",
    "hyperliquid.spot_perp_leadership.v1",
    "hyperliquid.bounce_quality.v1",
    "hyperliquid.overhead_supply.v1",
    "hyperliquid.sector_breadth.v1",
    "hyperliquid.orderbook_liquidity.v1",
)


@dataclass(frozen=True)
class BootstrapResult:
    database: str
    strategies_seen: int
    ratings_written: int
    contexts_written: int
    findings_written: int
    skipped: tuple[Mapping[str, Any], ...]


@dataclass(frozen=True)
class EvidenceRefreshResult:
    database: str
    collected: Mapping[str, Any]
    bootstrap: BootstrapResult
    errors: tuple[Mapping[str, Any], ...]


def bootstrap_ui_evidence(
    *,
    database: str | Path = DEFAULT_EVIDENCE_DB,
    strategy_ids: Iterable[str] | None = None,
    max_per_strategy: int | None = None,
    refresh_revision: datetime | str | None = None,
    calibration: str = "production",
    calibrations_repo: Any | None = None,
    calibration_source: str | Path | None = None,
) -> BootstrapResult:
    """Populate the evidence DB from existing local UI strategy data.

    ``calibration="production"`` (default) resolves only explicitly released,
    compatible artifacts from SQLite. ``calibration="provisional"`` exposes
    candidate research fits for diagnostics, but they remain neutral and cannot
    change displayed probability. ``calibration="none"`` disables calibration.
    """
    from qualla.storage import load_candles
    from qualla.ui_server import STRATEGIES, load_strategy_trades

    selected_ids = tuple(strategy_ids or STRATEGIES.keys())
    unknown = tuple(strategy_id for strategy_id in selected_ids if strategy_id not in STRATEGIES)
    if unknown:
        raise ValueError(f"unknown strategy id(s): {', '.join(unknown)}")

    refresh_at = _utc(refresh_revision, "refresh_revision") if refresh_revision else None
    store = EvidenceStore(database)
    calibrations: Any = EmptyCalibrationRepository()
    if calibrations_repo is not None:
        calibrations = calibrations_repo
    elif calibration == "production":
        from .repositories import SQLiteCalibrationRepository

        calibrations = SQLiteCalibrationRepository(store)
    elif calibration == "provisional":
        from .provisional_calibration import build_provisional_calibration

        calibrations = build_provisional_calibration(calibration_source or database)
    elif calibration != "none":
        raise ValueError("calibration must be 'production', 'provisional', or 'none'")
    registry = default_registry()
    skipped: list[Mapping[str, Any]] = []
    ratings_written = 0
    contexts_written = 0
    findings_written = 0

    for strategy_id in selected_ids:
        spec = STRATEGIES[strategy_id]
        trades = load_strategy_trades(spec)
        if trades.empty:
            skipped.append({"strategy_id": strategy_id, "reason": "trades_missing"})
            continue
        if "coin" not in trades.columns or "signal_time" not in trades.columns:
            skipped.append({"strategy_id": strategy_id, "reason": "required_trade_columns_missing"})
            continue

        research_base_rate = _strategy_base_rate(trades)
        rows = _latest_trade_per_coin(trades)
        if max_per_strategy is not None:
            rows = rows.head(max(0, int(max_per_strategy)))
        market_data = CompositeMarketDataRepository(
            SQLiteMarketDataRepository(store),
            LegacyCandleRepository(spec.data_dir),
        )
        instruments = SQLiteInstrumentRepository(store)
        btc_available = not load_candles("BTC", "1d", spec.data_dir).empty

        for _, row in rows.iterrows():
            coin = str(row.get("coin", "")).strip()
            if not coin:
                skipped.append({"strategy_id": strategy_id, "reason": "coin_missing"})
                continue
            candles = load_candles(coin, "1d", spec.data_dir)
            if candles.empty:
                skipped.append({"strategy_id": strategy_id, "coin": coin, "reason": "candles_missing"})
                continue
            if not btc_available:
                skipped.append({"strategy_id": strategy_id, "coin": coin, "reason": "btc_candles_missing"})
                continue

            try:
                context = _context_from_trade_row(
                    row,
                    strategy_id=strategy_id,
                    strategy_version=spec.source,
                    data_dir=spec.data_dir,
                    market_data=market_data,
                    instruments=instruments,
                    collector_store=store,
                    base_rate=research_base_rate,
                    refresh_revision=refresh_at,
                    calibrations=calibrations,
                )
                findings = registry.execute(
                    context,
                    enabled=BOOTSTRAP_ENABLED_MODULES,
                ).findings
                base_rate = _released_base_rate(context) or research_base_rate
                rating = rate_evidence(
                    context,
                    findings,
                    base_rate=base_rate,
                    registry_version=registry.version,
                    module_caps=registry.module_caps,
                    summary=(
                        "Evidence checks were built automatically from the saved "
                        "setup record and local market data."
                    ),
                    missing=("research_bootstrap",),
                )
                store.put_context(context)
                contexts_written += 1
                store.put_rating(rating)
                ratings_written += 1
                findings_written += len(findings)
            except ImmutableEnvelopeConflict as exc:
                skipped.append(
                    {
                        "strategy_id": strategy_id,
                        "coin": coin,
                        "reason": "immutable_existing_rating",
                        "detail": str(exc),
                    }
                )
            except Exception as exc:  # pragma: no cover - defensive per-row isolation
                skipped.append(
                    {
                        "strategy_id": strategy_id,
                        "coin": coin,
                        "reason": type(exc).__name__,
                        "detail": str(exc),
                    }
                )

    return BootstrapResult(
        database=str(Path(database)),
        strategies_seen=len(selected_ids),
        ratings_written=ratings_written,
        contexts_written=contexts_written,
        findings_written=findings_written,
        skipped=tuple(skipped),
    )


def _latest_trade_per_coin(trades: pd.DataFrame) -> pd.DataFrame:
    data = trades.copy()
    data["_signal_time"] = pd.to_datetime(data["signal_time"], utc=True, errors="coerce")
    data = data.loc[data["_signal_time"].notna()].sort_values(["coin", "_signal_time"], kind="mergesort")
    return data.groupby(data["coin"].astype(str), as_index=False, sort=True).tail(1).sort_values("_signal_time", ascending=False)


def _strategy_base_rate(trades: pd.DataFrame) -> BaseRateInput:
    if "net_r" in trades.columns:
        net_r = pd.to_numeric(trades["net_r"], errors="coerce").dropna()
    else:
        net_r = pd.Series(dtype="float64")
    if net_r.empty:
        probability = 0.5
        sample_size = 0
    else:
        sample_size = int(len(net_r))
        wins = int((net_r > 0).sum())
        probability = (wins + 1.0) / (sample_size + 2.0)
    reliability = max(0.05, min(0.75, math.sqrt(sample_size / 250.0) * 0.50)) if sample_size else 0.05
    return BaseRateInput(
        failure_probability=float(probability),
        calibration_version=f"{BOOTSTRAP_BASE_VERSION}:{sample_size}",
        reliability=reliability,
        production=False,
        released=False,
    )


def _released_base_rate(context: EvidenceContext) -> BaseRateInput | None:
    repository = getattr(context, "calibrations", None)
    if repository is None or not hasattr(repository, "base_rate"):
        return None
    try:
        artifact = repository.base_rate(
            BaseRateQuery(
                strategy_id=context.strategy_id,
                strategy_version=context.strategy_version,
                setup_side=context.setup_side,
                outcome_version=context.outcome_version,
                data_mode=context.data_mode,
                calibration_as_of=context.calibration_as_of,
                market_regime=context.market_regime,
                analysis_interval=context.analysis_interval,
            )
        )
    except Exception:
        return None
    if artifact is None:
        return None

    def value(name: str, default: Any = None) -> Any:
        if isinstance(artifact, Mapping):
            return artifact.get(name, default)
        return getattr(artifact, name, default)

    probability = value(
        "failure_probability",
        value("base_failure_probability"),
    )
    version = value("calibration_version", value("version"))
    if probability is None or not version:
        return None
    return BaseRateInput(
        failure_probability=float(probability),
        calibration_version=str(version),
        reliability=float(value("reliability", 0.0)),
        production=True,
        released=True,
    )


def _context_from_trade_row(
    row: pd.Series,
    *,
    strategy_id: str,
    strategy_version: str,
    data_dir: Path,
    market_data: Any,
    instruments: Any,
    collector_store: EvidenceStore | None,
    base_rate: BaseRateInput,
    refresh_revision: datetime | None = None,
    calibrations: Any = None,
) -> EvidenceContext:
    from qualla.storage import load_candles

    coin = str(row.get("coin"))
    signal_at = _utc(row.get("signal_time"), "signal_time")
    evaluation_at = (
        refresh_revision
        if strategy_id == "live_scan" and refresh_revision is not None
        else signal_at
    )
    candles = load_candles(coin, "1d", data_dir)
    window = _pre_signal_window(candles, evaluation_at, days=21)
    bounce_start_at, bounce_anchor_price = _bounce_anchor(window, evaluation_at)
    decline_start_at = _decline_start(candles, evaluation_at, bounce_start_at)
    setup_score = _float(row.get("setup_score"))
    if setup_score is None:
        setup_score = 0.0
    break_level = _decimal(_first_present(row, "entry", "trigger", "planned_entry"))
    stop = _decimal(_first_present(row, "stop"))
    metadata = {
        "adapter_version": BOOTSTRAP_VERSION,
        "source": "ui_strategy_trade",
        "data_dir": str(data_dir),
        "signal_time": _iso_utc(signal_at),
        "refresh_revision": _iso_utc(refresh_revision) if refresh_revision is not None else None,
        "entry": _json_decimal(break_level),
        "stop": _json_decimal(stop),
        "base_failure_probability": base_rate.failure_probability,
        "base_calibration_version": base_rate.calibration_version,
    }
    local_metadata, local_capabilities = _local_module_metadata(
        coin=coin,
        candles=candles,
        data_dir=data_dir,
        evaluation_at=evaluation_at,
        row=row,
    )
    metadata.update(local_metadata)
    collector_metadata, collector_capabilities = _collector_metadata(
        collector_store,
        coin=coin,
        evaluation_at=evaluation_at,
        feature_freeze_at=evaluation_at,
        decline_start_at=decline_start_at,
        bounce_start_at=bounce_start_at,
        row=row,
    )
    metadata.update(collector_metadata)
    if "hyperliquid_trades" in metadata and "hyperliquid_perp_trades" not in metadata:
        metadata["hyperliquid_perp_trades"] = metadata["hyperliquid_trades"]
    capabilities = {
        "hyperliquid_finalized_candles",
        "setup_bounce_anchor",
        "setup_evaluation_context",
    }
    capabilities.update(local_capabilities)
    capabilities.update(collector_capabilities)
    smart_money_metadata = _smart_money_metadata(coin, evaluation_at=evaluation_at)
    if smart_money_metadata is not None:
        metadata["nansen_smart_money"] = smart_money_metadata
        capabilities.add("nansen_smart_money_perp_trades")
    setup_id = _setup_id(
        strategy_id=strategy_id,
        strategy_version=strategy_version,
        coin=coin,
        evaluation_at=evaluation_at,
        row=row,
        refresh_revision=refresh_revision,
    )
    return EvidenceContext(
        schema_version=EVIDENCE_CONTEXT_SCHEMA_VERSION,
        setup_id=setup_id,
        strategy_id=strategy_id,
        strategy_version=strategy_version,
        setup_side=str(row.get("side") or "short"),
        setup_score=float(setup_score),
        symbol=coin,
        underlying_id=coin.lower(),
        venue="hyperliquid",
        dex="hyperliquid",
        setup_interval="1d",
        analysis_interval="1d",
        market_regime=str(row.get("regime") or "unknown"),
        evaluation_at=evaluation_at,
        feature_freeze_at=evaluation_at,
        calibration_as_of=evaluation_at,
        data_mode=DataMode.LIVE_AS_KNOWN,
        decline_start_at=decline_start_at,
        bounce_start_at=bounce_start_at,
        bounce_anchor_price=_decimal(bounce_anchor_price),
        bounce_anchor_kind="bootstrap_local_low",
        break_level=break_level,
        break_level_known_at=evaluation_at if break_level is not None else None,
        structure_anchors=(),
        outcome_version=BOOTSTRAP_OUTCOME_VERSION,
        outcome_definition=OutcomeDefinition(outcome_version=BOOTSTRAP_OUTCOME_VERSION),
        capabilities=frozenset(capabilities),
        market_data=market_data,
        instruments=instruments,
        taxonomy=None,
        calibrations=calibrations if calibrations is not None else EmptyCalibrationRepository(),
        collector_health=None,
        metadata=metadata,
    )


def refresh_ui_evidence(
    *,
    database: str | Path = DEFAULT_EVIDENCE_DB,
    strategy_ids: Iterable[str] | None = None,
    max_symbols: int | None = 30,
    max_per_strategy: int | None = None,
    funding_days: int = 14,
    collect_books: bool = True,
    collect_recent_trades: bool = True,
) -> EvidenceRefreshResult:
    """Collect the latest bounded Hyperliquid evidence, then rebuild UI ratings.

    This is the app-open / manual-refresh path.  It intentionally keeps network
    collection out of the read-only HTTP ledger endpoints; the refresh writes
    immutable source rows first, then bootstraps a new live-scan rating revision.
    """

    from qualla.hl_collectors.asset_contexts import AssetContextCollector
    from qualla.hl_collectors.books import BookSnapshotCollector
    from qualla.hl_collectors.funding import FundingCollector
    from qualla.hl_collectors.trades_ws import TradesWebSocketCollector
    from qualla.hyperliquid import HyperliquidClient

    started_at = datetime.now(timezone.utc)
    selected_ids = tuple(strategy_ids or ("live_scan",))
    symbols = _refresh_symbols(
        selected_ids,
        max_symbols=max_symbols,
        max_per_strategy=max_per_strategy,
    )
    symbol_scope = (
        "all_local_hyperliquid_symbols"
        if max_symbols is None or int(max_symbols) <= 0
        else "ranked_strategy_candidates"
    )
    store = EvidenceStore(database)
    client = HyperliquidClient(timeout=10.0, retries=2, retry_sleep=0.25)
    errors: list[Mapping[str, Any]] = []
    collected: dict[str, Any] = {
        "started_at": started_at,
        "strategy_ids": selected_ids,
        "symbol_scope": symbol_scope,
        "max_symbols": max_symbols,
        "max_per_strategy": max_per_strategy,
        "symbols": symbols,
        "asset_contexts": None,
        "funding": [],
        "books": [],
        "trades": [],
    }

    try:
        result = AssetContextCollector(store, client=client).collect()
        collected["asset_contexts"] = result.to_dict()
    except Exception as exc:  # network/exchange failure should not block the UI
        errors.append(_refresh_error("asset_contexts", exc))

    funding_start = started_at - timedelta(days=max(1, int(funding_days)))
    funding_collector = FundingCollector(store, client=client)
    book_collector = BookSnapshotCollector(store, client=client)
    trade_collector = TradesWebSocketCollector(store)
    for symbol in symbols:
        try:
            result = funding_collector.collect(
                symbol,
                start_at=funding_start,
                end_at=datetime.now(timezone.utc),
                max_pages=10,
            )
            collected["funding"].append(result.to_dict())
        except Exception as exc:
            errors.append(_refresh_error("funding", exc, symbol=symbol))

        if collect_books:
            try:
                result = book_collector.collect(symbol)
                collected["books"].append(result.to_dict())
            except Exception as exc:
                errors.append(_refresh_error("l2_book", exc, symbol=symbol))

        if collect_recent_trades:
            try:
                raw = client.post_info({"type": "recentTrades", "coin": symbol})
                if not isinstance(raw, list):
                    raise ValueError("recentTrades response was not a list")
                message = {
                    "channel": "trades",
                    "data": [
                        {
                            **item,
                            "coin": item.get("coin") or symbol,
                        }
                        for item in raw
                        if isinstance(item, Mapping)
                    ],
                }
                result = trade_collector.record_message(
                    message,
                    subscribed_symbol=symbol,
                    received_at=datetime.now(timezone.utc),
                )
                collected["trades"].append({"symbol": symbol, **result.to_dict()})
            except Exception as exc:
                errors.append(_refresh_error("recent_trades", exc, symbol=symbol))

    finished_at = datetime.now(timezone.utc)
    collected["finished_at"] = finished_at
    trade_errors = sum(
        1 for item in errors if item.get("scope") == "recent_trades"
    )
    try:
        store.put_source_health(
            {
                "source_id": "hyperliquid.ws.mainnet",
                "observed_at": finished_at,
                "status": "degraded" if trade_errors else "healthy",
                "capabilities": ("trades",),
                "metrics": {
                    "collection_mode": "recent_trades_seed",
                    "symbols_requested": len(symbols),
                    "symbols_recorded": len(collected["trades"]),
                    "messages": len(collected["trades"]),
                    "trades_saved": sum(
                        int(item.get("trades_saved") or 0)
                        for item in collected["trades"]
                    ),
                    "collection_issues": trade_errors,
                },
            }
        )
    except ImmutableEnvelopeConflict:
        pass
    bootstrap = bootstrap_ui_evidence(
        database=database,
        strategy_ids=selected_ids,
        max_per_strategy=max_per_strategy,
        refresh_revision=finished_at,
    )
    _record_refresh_health(
        store,
        observed_at=finished_at,
        status="degraded" if errors else "healthy",
        metrics={
            "strategy_ids": selected_ids,
            "symbol_scope": symbol_scope,
            "symbols_requested": len(symbols),
            "funding_results": len(collected["funding"]),
            "book_results": len(collected["books"]),
            "trade_results": len(collected["trades"]),
            "collection_issues": len(errors),
            "ratings_written": bootstrap.ratings_written,
            "findings_written": bootstrap.findings_written,
        },
    )
    return EvidenceRefreshResult(
        database=str(Path(database)),
        collected=collected,
        bootstrap=bootstrap,
        errors=tuple(errors),
    )


def _collector_metadata(
    store: EvidenceStore | None,
    *,
    coin: str,
    evaluation_at: datetime,
    feature_freeze_at: datetime,
    decline_start_at: datetime | None,
    bounce_start_at: datetime | None,
    row: pd.Series,
) -> tuple[dict[str, Any], set[str]]:
    if store is None:
        return {}, set()
    metadata: dict[str, Any] = {}
    capabilities: set[str] = set()
    repository = SQLiteMarketDataRepository(store)
    path_start = decline_start_at or (evaluation_at - timedelta(days=7))

    asset_contexts = repository.asset_contexts(
        AssetContextQuery(
            symbol=coin,
            evaluation_at=evaluation_at,
            feature_freeze_at=feature_freeze_at,
            start_at=path_start,
            end_at=evaluation_at,
        )
    )
    if asset_contexts.rows:
        rows = list(asset_contexts.rows)
        metadata["hyperliquid_asset_contexts"] = rows
        capabilities.update(
            {
                "hyperliquid_asset_contexts",
                "hyperliquid_asset_context_snapshots",
                "hyperliquid_instrument_snapshots",
            }
        )

    funding = repository.funding(
        FundingQuery(
            symbol=coin,
            evaluation_at=evaluation_at,
            feature_freeze_at=feature_freeze_at,
            start_at=evaluation_at - timedelta(days=14),
            end_at=evaluation_at,
            limit=500,
        )
    )
    if funding.rows:
        metadata["hyperliquid_funding"] = list(funding.rows)
        capabilities.add("hyperliquid_funding")

    trades = repository.trades(
        TradeQuery(
            symbol=coin,
            evaluation_at=evaluation_at,
            feature_freeze_at=feature_freeze_at,
            start_at=evaluation_at - timedelta(hours=8),
            end_at=evaluation_at,
            limit=5_000,
        )
    )
    if trades.rows:
        metadata["hyperliquid_trades"] = list(trades.rows)
        capabilities.add("hyperliquid_trades")

    l2_book = _latest_market_payload(
        store,
        dataset="l2_books",
        symbol=coin,
        evaluation_at=evaluation_at,
        feature_freeze_at=feature_freeze_at,
    )
    if l2_book is not None:
        order_notional = _decimal(_first_present(row, "suggested_max_notional", "volume_cap_notional"))
        metadata["hyperliquid_orderbook"] = {
            "snapshot": l2_book,
            "strategy_order_notional": _json_decimal(order_notional),
        }
        capabilities.update(
            {
                "hyperliquid_l2_snapshots",
                "hyperliquid_book_coverage",
                "point_in_time_instrument_metadata",
            }
        )
        if order_notional is not None:
            metadata["strategy_order_notional"] = _json_decimal(order_notional)
            capabilities.add("strategy_order_notional")

    return metadata, capabilities


def _local_module_metadata(
    *,
    coin: str,
    candles: pd.DataFrame,
    data_dir: Path,
    evaluation_at: datetime,
    row: pd.Series,
) -> tuple[dict[str, Any], set[str]]:
    metadata: dict[str, Any] = {}
    capabilities: set[str] = set()

    perp_prices = _price_buckets_from_candles(candles, evaluation_at=evaluation_at, days=220)
    if perp_prices:
        metadata["hyperliquid_perp_prices"] = perp_prices
        capabilities.add("hyperliquid_perp_prices")

    sector_payload = _heuristic_sector_payload(
        coin=coin,
        target_candles=candles,
        data_dir=data_dir,
        evaluation_at=evaluation_at,
        row=row,
    )
    if sector_payload is not None:
        metadata["hyperliquid_sector_breadth"] = sector_payload
        capabilities.update(
            {
                "hyperliquid_instrument_snapshots",
                "point_in_time_sector_taxonomy",
            }
        )

    return metadata, capabilities


def _smart_money_metadata(
    coin: str,
    *,
    evaluation_at: datetime,
) -> dict[str, Any] | None:
    from qualla.nansen import load_smart_money_snapshot

    snapshot = load_smart_money_snapshot(coin)
    if not isinstance(snapshot, Mapping):
        return None
    if str(snapshot.get("status") or "") not in {"available", "stale"}:
        return None
    fetched_at = snapshot.get("fetched_at")
    if not fetched_at:
        return None
    try:
        fetched = _utc(fetched_at, "smart_money.fetched_at")
    except (TypeError, ValueError):
        return None
    if fetched > evaluation_at:
        return None
    keys = (
        "schema_version",
        "symbol",
        "status",
        "fetched_at",
        "window_hours",
        "dominant",
        "buy_value_usd",
        "sell_value_usd",
        "gross_value_usd",
        "net_value_usd",
        "flow_imbalance",
        "buy_count",
        "sell_count",
        "unknown_count",
        "trade_count",
        "trader_count",
        "latest_trade_at",
    )
    return {key: snapshot.get(key) for key in keys}


def _price_buckets_from_candles(
    candles: pd.DataFrame,
    *,
    evaluation_at: datetime,
    days: int,
) -> list[dict[str, Any]]:
    records = _candle_records(candles, evaluation_at=evaluation_at, days=days)
    prices: list[dict[str, Any]] = []
    for record in records:
        close = _float(record.get("close"))
        if close is None or close <= 0:
            continue
        prices.append(
            {
                "close_time": record["time"],
                "available_at": record["available_at"],
                "price": close,
                "is_final": True,
            }
        )
    return prices


def _heuristic_sector_payload(
    *,
    coin: str,
    target_candles: pd.DataFrame,
    data_dir: Path,
    evaluation_at: datetime,
    row: pd.Series,
) -> dict[str, Any] | None:
    from qualla.storage import available_coins, load_candles

    market_caps = _market_cap_lookup()
    available = [symbol for symbol in available_coins("1d", data_dir) if symbol]
    if not available:
        return None

    target_bucket = str(_first_present(row, "market_cap_bucket") or "").strip()
    if not target_bucket:
        target_bucket = str((market_caps.get(coin.upper()) or {}).get("market_cap_bucket") or "").strip()

    same_bucket = [
        symbol
        for symbol in available
        if symbol.upper() not in {coin.upper(), "BTC", "ETH"}
        and target_bucket
        and str((market_caps.get(symbol.upper()) or {}).get("market_cap_bucket") or "") == target_bucket
    ]
    if len(same_bucket) >= 4:
        sector_id = f"market_cap:{target_bucket}"
        peer_candidates = same_bucket
        taxonomy_policy = "ui-market-cap-bucket-v1"
    else:
        sector_id = "hyperliquid:all-alt-universe"
        peer_candidates = [
            symbol
            for symbol in available
            if symbol.upper() not in {coin.upper(), "BTC", "ETH"}
        ]
        taxonomy_policy = "ui-all-alt-fallback-v1"

    peer_candidates = sorted(
        dict.fromkeys(peer_candidates),
        key=lambda symbol: (
            -float((market_caps.get(symbol.upper()) or {}).get("market_cap") or 0.0),
            symbol,
        ),
    )[:32]
    if len(peer_candidates) < 4:
        return None

    symbols = tuple(dict.fromkeys((coin, "BTC", "ETH", *peer_candidates)))
    candles_by_symbol: dict[str, list[dict[str, Any]]] = {}
    for symbol in symbols:
        source = target_candles if symbol.upper() == coin.upper() else load_candles(symbol, "1d", data_dir)
        records = _candle_records(source, evaluation_at=evaluation_at, days=220)
        if records:
            candles_by_symbol[symbol] = records
    if not {coin.upper(), "BTC", "ETH"}.issubset({symbol.upper() for symbol in candles_by_symbol}):
        return None

    universe: list[dict[str, Any]] = []
    for symbol in (coin, *peer_candidates):
        cap = market_caps.get(symbol.upper()) or {}
        universe.append(
            {
                "coin": symbol,
                "sector_id": sector_id,
                "taxonomy_policy": taxonomy_policy,
                "is_eligible": True,
                "lagged_notional": _float(cap.get("market_cap")) or 2_000_000.0,
            }
        )

    return {
        "candles_by_symbol": candles_by_symbol,
        "universe": universe,
        "taxonomy_policy": taxonomy_policy,
        "sector_id": sector_id,
        "source_mode": "heuristic_market_cap_bucket" if target_bucket else "heuristic_all_alt_universe",
    }


def _market_cap_lookup() -> dict[str, dict[str, Any]]:
    path = Path("data/raw/market_caps_latest.csv")
    if not path.exists():
        return {}
    try:
        frame = pd.read_csv(path)
    except Exception:
        return {}
    if frame.empty or "coin" not in frame.columns:
        return {}
    result: dict[str, dict[str, Any]] = {}
    for _, row in frame.iterrows():
        coin = str(row.get("coin") or "").upper().strip()
        if not coin:
            continue
        result[coin] = {
            "market_cap": _float(row.get("market_cap")),
            "market_cap_bucket": row.get("market_cap_bucket"),
        }
    return result


def _candle_records(
    candles: pd.DataFrame,
    *,
    evaluation_at: datetime,
    days: int,
) -> list[dict[str, Any]]:
    if candles.empty:
        return []
    window = _pre_signal_window(candles, evaluation_at, days=days)
    if window.empty:
        return []
    result: list[dict[str, Any]] = []
    for _, item in window.iterrows():
        timestamp = pd.Timestamp(item.get("time"))
        if timestamp.tzinfo is None:
            timestamp = timestamp.tz_localize("UTC")
        else:
            timestamp = timestamp.tz_convert("UTC")
        close = _float(item.get("close"))
        open_ = _float(item.get("open"))
        high = _float(item.get("high"))
        low = _float(item.get("low"))
        if close is None or open_ is None or high is None or low is None:
            continue
        volume = _float(item.get("volume"))
        stamp = timestamp.isoformat().replace("+00:00", "Z")
        result.append(
            {
                "time": stamp,
                "available_at": stamp,
                "open": open_,
                "high": high,
                "low": low,
                "close": close,
                "volume": volume,
                "is_final": True,
            }
        )
    return result


def _latest_market_payload(
    store: EvidenceStore,
    *,
    dataset: str,
    symbol: str,
    evaluation_at: datetime,
    feature_freeze_at: datetime,
) -> dict[str, Any] | None:
    with store.connection(read_only=True) as connection:
        row = connection.execute(
            """
            SELECT payload_json
            FROM evidence_market_rows
            WHERE dataset = ?
              AND venue = 'hyperliquid'
              AND dex = 'hyperliquid'
              AND symbol = ?
              AND event_at_ms <= ?
              AND available_at_ms <= ?
            ORDER BY event_at_ms DESC, available_at_ms DESC, row_key DESC
            LIMIT 1
            """,
            (
                dataset,
                symbol,
                _epoch_ms(evaluation_at),
                _epoch_ms(feature_freeze_at),
            ),
        ).fetchone()
    return None if row is None else json.loads(row["payload_json"])


def _refresh_symbols(
    strategy_ids: Iterable[str],
    *,
    max_symbols: int | None,
    max_per_strategy: int | None,
) -> tuple[str, ...]:
    from qualla.ui_server import STRATEGIES, load_strategy_trades
    from qualla.storage import available_coins

    selected: list[str] = []
    unlimited = max_symbols is None or int(max_symbols) <= 0
    for strategy_id in strategy_ids:
        spec = STRATEGIES.get(strategy_id)
        if spec is None:
            continue
        trades = load_strategy_trades(spec)
        if trades.empty or "coin" not in trades.columns:
            continue
        data = trades.copy()
        if "invalidation_reason" in data.columns:
            invalid = data["invalidation_reason"].fillna("").astype(str).str.strip()
            data = data.loc[invalid.eq("")]
        sort_columns: list[str] = []
        ascending: list[bool] = []
        if "setup_score" in data.columns:
            data["_setup_score"] = pd.to_numeric(data["setup_score"], errors="coerce")
            sort_columns.append("_setup_score")
            ascending.append(False)
        if "signal_time" in data.columns:
            data["_signal_time"] = pd.to_datetime(data["signal_time"], utc=True, errors="coerce")
            sort_columns.append("_signal_time")
            ascending.append(False)
        if sort_columns:
            data = data.sort_values(sort_columns, ascending=ascending, kind="mergesort")
        if max_per_strategy is not None:
            data = data.head(max(0, int(max_per_strategy)))
        for value in data["coin"]:
            symbol = str(value).strip()
            if symbol and symbol not in selected:
                selected.append(symbol)
            if not unlimited and len(selected) >= max(1, int(max_symbols)):
                return tuple(selected)
    if unlimited:
        live_spec = STRATEGIES.get("live_scan")
        live_data_dir = live_spec.data_dir if live_spec is not None else Path("data")
        for symbol in available_coins("1d", data_dir=live_data_dir):
            symbol = str(symbol).strip()
            if symbol and symbol not in selected:
                selected.append(symbol)
    return tuple(selected)


def _record_refresh_health(
    store: EvidenceStore,
    *,
    observed_at: datetime,
    status: str,
    metrics: Mapping[str, Any],
) -> None:
    try:
        store.put_source_health(
            {
                "source_id": "qualla.evidence.refresh_ui",
                "observed_at": observed_at,
                "status": status,
                "capabilities": (
                    "evidence_refresh",
                    "hyperliquid_latest_collection",
                ),
                "metrics": dict(metrics),
            }
        )
    except ImmutableEnvelopeConflict:
        return


def _refresh_error(scope: str, exc: Exception, *, symbol: str | None = None) -> Mapping[str, Any]:
    payload: dict[str, Any] = {
        "scope": scope,
        "error_type": type(exc).__name__,
        "detail": str(exc),
    }
    if symbol:
        payload["symbol"] = symbol
    return payload


def _pre_signal_window(candles: pd.DataFrame, evaluation_at: datetime, *, days: int) -> pd.DataFrame:
    if candles.empty:
        return candles
    data = candles.copy()
    data["_time"] = pd.to_datetime(data.get("time"), utc=True, errors="coerce")
    start = pd.Timestamp(evaluation_at) - pd.Timedelta(days=days)
    end = pd.Timestamp(evaluation_at)
    return data.loc[(data["_time"] <= end) & (data["_time"] >= start)].copy()


def _bounce_anchor(window: pd.DataFrame, evaluation_at: datetime) -> tuple[datetime, Decimal | None]:
    if window.empty or "low" not in window.columns:
        return evaluation_at - timedelta(days=7), None
    lows = pd.to_numeric(window["low"], errors="coerce")
    valid = window.loc[lows.notna()].copy()
    if valid.empty:
        return evaluation_at - timedelta(days=7), None
    valid["_low"] = pd.to_numeric(valid["low"], errors="coerce")
    row = valid.loc[valid["_low"].idxmin()]
    anchor_at = _utc(row.get("time"), "candle.time")
    return anchor_at, _decimal(row.get("low"))


def _decline_start(candles: pd.DataFrame, evaluation_at: datetime, bounce_start_at: datetime) -> datetime | None:
    if candles.empty or "high" not in candles.columns:
        return evaluation_at - timedelta(days=60)
    data = candles.copy()
    data["_time"] = pd.to_datetime(data.get("time"), utc=True, errors="coerce")
    start = pd.Timestamp(evaluation_at) - pd.Timedelta(days=120)
    end = pd.Timestamp(bounce_start_at)
    window = data.loc[(data["_time"] <= end) & (data["_time"] >= start)].copy()
    highs = pd.to_numeric(window.get("high"), errors="coerce")
    valid = window.loc[highs.notna()].copy()
    if valid.empty:
        return evaluation_at - timedelta(days=60)
    valid["_high"] = pd.to_numeric(valid["high"], errors="coerce")
    return _utc(valid.loc[valid["_high"].idxmax()].get("time"), "candle.time")


def _setup_id(
    *,
    strategy_id: str,
    strategy_version: str,
    coin: str,
    evaluation_at: datetime,
    row: pd.Series,
    refresh_revision: datetime | None = None,
) -> str:
    identity = {
        "bootstrap_version": BOOTSTRAP_VERSION,
        "strategy_id": strategy_id,
        "strategy_version": strategy_version,
        "coin": coin,
        "evaluation_at": evaluation_at.isoformat(),
        "refresh_revision": refresh_revision.isoformat() if refresh_revision is not None else "",
        "entry": to_jsonable(_first_present(row, "entry", "trigger")),
        "stop": to_jsonable(_first_present(row, "stop")),
    }
    digest = hashlib.sha256(repr(sorted(identity.items())).encode("utf-8")).hexdigest()[:20]
    return f"ui-evidence:{strategy_id}:{coin}:{digest}"


def _utc(value: Any, field_name: str) -> datetime:
    stamp = pd.Timestamp(value)
    if stamp.tzinfo is None:
        raise ValueError(f"{field_name} must be timezone-aware")
    return stamp.tz_convert("UTC").to_pydatetime()


def _epoch_ms(value: datetime) -> int:
    return int(round(value.astimezone(timezone.utc).timestamp() * 1000))


def _iso_utc(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _first_present(row: pd.Series, *names: str) -> Any | None:
    for name in names:
        if name in row.index:
            value = row.get(name)
            if value is not None and not pd.isna(value):
                return value
    return None


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _decimal(value: Any | None) -> Decimal | None:
    if value is None:
        return None
    try:
        return Decimal(str(value))
    except Exception:
        return None


def _json_decimal(value: Decimal | None) -> str | None:
    return None if value is None else str(value)


def result_to_payload(result: BootstrapResult) -> dict[str, Any]:
    return {
        "database": result.database,
        "strategies_seen": result.strategies_seen,
        "ratings_written": result.ratings_written,
        "contexts_written": result.contexts_written,
        "findings_written": result.findings_written,
        "skipped": list(result.skipped),
    }


def refresh_result_to_payload(result: EvidenceRefreshResult) -> dict[str, Any]:
    return {
        "database": result.database,
        "collected": to_jsonable(result.collected),
        "bootstrap": result_to_payload(result.bootstrap),
        "errors": list(result.errors),
    }


__all__ = [
    "BootstrapResult",
    "EvidenceRefreshResult",
    "bootstrap_ui_evidence",
    "refresh_ui_evidence",
    "result_to_payload",
    "refresh_result_to_payload",
]

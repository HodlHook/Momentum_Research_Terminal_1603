from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import mimetypes
import os
import re
import secrets
import subprocess
import sys
import threading
import time as _time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import pandas as pd

from .ev import empty_ev_breakdown, ev_breakdown
from .signals import prepare_ohlcv
from .storage import available_coins, load_candles


PROJECT_ROOT = Path(__file__).resolve().parents[2]
STATIC_DIR = Path(__file__).with_name("ui_static")
HL_SCREENER_OUT_DIR = PROJECT_ROOT / "hl-screener" / "hl_out"
LIVE_DATA_DIR = PROJECT_ROOT / "data"
LIVE_REPORTS_DIR = PROJECT_ROOT / "reports" / "ui_live"
ONCHAIN_TOKEN_REGISTRY_PATH = LIVE_DATA_DIR / "onchain" / "tokens.json"
ALL_ID = "ALL"


def _env_int(name: str, default: int, *, minimum: int | None = None) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = int(raw)
    except ValueError:
        return default
    return max(minimum, value) if minimum is not None else value


def _env_optional_int(name: str, default: int | None = None) -> int | None:
    raw = os.getenv(name)
    if raw is None:
        return default
    text = raw.strip().lower()
    if text in {"", "none", "all", "unlimited"}:
        return None
    try:
        return int(text)
    except ValueError:
        return default


def _env_bool(name: str, default: bool = True) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() not in {"0", "false", "no", "off"}


_AUTH_PASSWORD = os.getenv("QUALLA_AUTH_PASSWORD", "")
_SESSION_SECRET_ENV = os.getenv("QUALLA_SESSION_SECRET", "")
_SESSION_SECRET = (_SESSION_SECRET_ENV or secrets.token_urlsafe(32)).encode("utf-8")
_SESSION_TTL_SECONDS = _env_int("QUALLA_SESSION_TTL_HOURS", 12, minimum=1) * 3600
_SESSION_COOKIE = "qualla_session"
_SESSION_COOKIE_SECURE = _env_bool("QUALLA_COOKIE_SECURE", False)


def auth_enabled() -> bool:
    return bool(_AUTH_PASSWORD)


def _password_matches(candidate: str) -> bool:
    if not auth_enabled():
        return False
    return hmac.compare_digest(
        str(candidate).encode("utf-8"),
        _AUTH_PASSWORD.encode("utf-8"),
    )


def _issue_session_token(*, now: int | None = None, ttl_seconds: int | None = None) -> str:
    issued_at = int(_time.time() if now is None else now)
    expires_at = issued_at + int(ttl_seconds or _SESSION_TTL_SECONDS)
    nonce = secrets.token_urlsafe(18)
    payload = f"v1.{expires_at}.{nonce}"
    signature = hmac.new(_SESSION_SECRET, payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload}.{signature}"


def _valid_session_token(token: str, *, now: int | None = None) -> bool:
    try:
        version, expires_raw, nonce, supplied = str(token).split(".", 3)
        expires_at = int(expires_raw)
    except (TypeError, ValueError):
        return False
    if version != "v1" or not nonce:
        return False
    current = int(_time.time() if now is None else now)
    if expires_at <= current:
        return False
    payload = f"{version}.{expires_at}.{nonce}"
    expected = hmac.new(_SESSION_SECRET, payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return hmac.compare_digest(supplied, expected)


def _public_bind(host: str) -> bool:
    return host.strip().lower() not in {"127.0.0.1", "localhost", "::1"}


# Throttle: don't re-pull the universe more often than this (seconds) on passive loads.
_REFRESH_THROTTLE_S = 180
_LIVE_REFRESH_INTERVAL_S = _env_int(
    "QUALLA_LIVE_REFRESH_INTERVAL_S",
    3600,
    minimum=300,
)
_EVIDENCE_REFRESH_THROTTLE_S = 300
_EVIDENCE_COLLECTOR_INTERVAL_S = _env_int(
    "QUALLA_EVIDENCE_COLLECTOR_INTERVAL_S",
    1800,
    minimum=300,
)
_EVIDENCE_REFRESH_MAX_SYMBOLS = _env_int("QUALLA_EVIDENCE_MAX_SYMBOLS", 0)
_EVIDENCE_REFRESH_MAX_PER_STRATEGY = _env_optional_int("QUALLA_EVIDENCE_MAX_PER_STRATEGY")
_EVIDENCE_REFRESH_FUNDING_DAYS = _env_int(
    "QUALLA_EVIDENCE_FUNDING_DAYS",
    14,
    minimum=1,
)
_EVIDENCE_AUTO_REFRESH = _env_bool("QUALLA_EVIDENCE_AUTO_REFRESH", False)
_EVIDENCE_COLLECT_BOOKS = _env_bool("QUALLA_EVIDENCE_COLLECT_BOOKS", True)
_EVIDENCE_COLLECT_RECENT_TRADES = _env_bool("QUALLA_EVIDENCE_COLLECT_RECENT_TRADES", True)
_HL_SCREENER_REFRESH_DAYS = 120
_HL_SCREENER_CONSOLE_ROWS = 25
# Pull only a short recent window each load; save_candles merges it into full on-disk history,
# so indicators (MA50, ret_30d) stay intact while keeping the network pull fast.
_LIVE_PULL_DAYS = 10
_FULL_REFRESH_ENABLED = _env_bool("QUALLA_FULL_REFRESH_ENABLED", False)
_FULL_REFRESH_ON_BOOT = _env_bool("QUALLA_FULL_REFRESH_ON_BOOT", True)
_FULL_REFRESH_BOOT_DELAY_S = _env_int("QUALLA_FULL_REFRESH_BOOT_DELAY_S", 20, minimum=0)
_FULL_REFRESH_TIME_LOCAL = os.getenv("QUALLA_FULL_REFRESH_TIME", "00:05")
_FULL_REFRESH_TIMEZONE = os.getenv("QUALLA_FULL_REFRESH_TIMEZONE", "Europe/Zagreb")
_FULL_REFRESH_ONCHAIN = _env_bool("QUALLA_FULL_REFRESH_ONCHAIN", True)
_FULL_REFRESH_ONCHAIN_MAX_TOKENS = _env_int(
    "QUALLA_FULL_REFRESH_ONCHAIN_MAX_TOKENS",
    20,
    minimum=0,
)
_MANUAL_REFRESH_ENABLED = _env_bool("QUALLA_MANUAL_REFRESH_ENABLED", False)

_live_lock = threading.Lock()
_live_scheduler_lock = threading.Lock()
_live_scheduler_started = False
_live_state: dict[str, object] = {
    "candidates": [],
    "computed_at": None,
    "data_through": None,
    "refreshing": False,
    "pulled": False,
    "error": None,
    "_last_attempt": 0.0,
}

_evidence_refresh_lock = threading.Lock()
_screener_refresh_lock = threading.Lock()
_evidence_refresh_state: dict[str, object] = {
    "refreshing": False,
    "started_at": None,
    "computed_at": None,
    "error": None,
    "result": None,
    "_last_attempt": 0.0,
}
_evidence_collector_lock = threading.Lock()
_evidence_collector_state: dict[str, object] = {
    "running": False,
    "started_at": None,
    "last_tick_at": None,
    "next_tick_at": None,
    "interval_seconds": _EVIDENCE_COLLECTOR_INTERVAL_S,
}
_full_refresh_lock = threading.Lock()
_full_refresh_scheduler_lock = threading.Lock()
_full_refresh_scheduler_started = False
_full_refresh_state: dict[str, object] = {
    "running": False,
    "reason": None,
    "step": None,
    "started_at": None,
    "finished_at": None,
    "next_run_at": None,
    "ok": None,
    "error": None,
    "result": None,
}


@dataclass(frozen=True)
class StrategySpec:
    strategy_id: str
    label: str
    group: str
    description: str
    data_dir: Path
    trades_path: Path
    source: str


STRATEGIES: dict[str, StrategySpec] = {
    "live_scan": StrategySpec(
        strategy_id="live_scan",
        label="Current live scan",
        group="Live",
        description="Today’s freshly scanned long/short candidates from local Hyperliquid candles.",
        data_dir=LIVE_DATA_DIR,
        trades_path=LIVE_REPORTS_DIR / "current_candidates.csv",
        source="live_scan",
    ),
    "home_run_retest_05": StrategySpec(
        strategy_id="home_run_retest_05",
        label="Home-run weak bear, retest 0.5R",
        group="Survivors",
        description="Short weak bear setup only after a retest closer to invalidation.",
        data_dir=Path("data/binance_futures"),
        trades_path=Path("reports/massive_binance/loss_control/loss_control_trades.csv"),
        source="loss_control_home_retest_05",
    ),
    "home_run_adr10_ret30": StrategySpec(
        strategy_id="home_run_adr10_ret30",
        label="Home-run weak bear, ADR>10 ret30<=-20",
        group="Survivors",
        description="Short weak bear breakdown with volatility and recent weakness filters.",
        data_dir=Path("data/binance_futures"),
        trades_path=Path("reports/massive_binance/home_run_short_weak/trades.csv"),
        source="home_run_filtered",
    ),
    "strict_10ma_pilot": StrategySpec(
        strategy_id="strict_10ma_pilot",
        label="Strict 10MA fail, pilot 1R/3 bars",
        group="Research",
        description="Strict late-bear MA10 failure with half-size pilot unless it proves +1R quickly.",
        data_dir=Path("data/binance_futures"),
        trades_path=Path("reports/massive_binance/loss_control/loss_control_trades.csv"),
        source="loss_control_strict_10ma_pilot",
    ),
    "home_run_baseline": StrategySpec(
        strategy_id="home_run_baseline",
        label="Home-run weak bear baseline",
        group="Audit",
        description="Unfiltered home-run short weak-bear baseline.",
        data_dir=Path("data/binance_futures"),
        trades_path=Path("reports/massive_binance/home_run_short_weak/trades.csv"),
        source="home_run_baseline",
    ),
    "original_short_bear": StrategySpec(
        strategy_id="original_short_bear",
        label="Original short bear baseline",
        group="Audit",
        description="Original fixed-exit mirrored breakdown short in bear regime.",
        data_dir=Path("data/binance_futures"),
        trades_path=Path("reports/massive_binance/original_short/trades.csv"),
        source="original_short_bear",
    ),
}


# --------------------------------------------------------------------------- #
# Live "today" scan: pull fresh candles, recompute setups, enrich with HL read  #
# --------------------------------------------------------------------------- #


def _scan_columns(row: pd.Series) -> dict[str, object]:
    keys_str = ["coin", "side", "regime", "market_cap_bucket", "invalidation_reason"]
    keys_num = [
        "setup_score",
        "trigger",
        "stop",
        "target",
        "risk_reward",
        "liquidity_score",
        "funding",
        "first_leg_return",
        "consolidation_bars",
        "level_touches",
        "occupancy",
        "adr_pct",
        "ret_7d",
        "ret_30d",
        "ret_90d",
        "market_cap",
    ]
    record: dict[str, object] = {}
    for key in keys_str:
        if key in row.index:
            value = row.get(key)
            record[key] = "" if pd.isna(value) else str(value)
    for key in keys_num:
        if key in row.index:
            record[key] = _float(row.get(key))
    record["signal_time"] = _iso(row.get("signal_time")) if "signal_time" in row.index else ""
    return record


def _read_live_candidates() -> list[dict[str, object]]:
    path = LIVE_REPORTS_DIR / "current_candidates.csv"
    if not path.exists():
        return []
    data = pd.read_csv(path)
    if data.empty:
        return []
    if "invalidation_reason" in data.columns:
        data = data[data["invalidation_reason"].isna() | data["invalidation_reason"].astype(str).str.len().eq(0)]
    if "signal_time" in data.columns:
        data["signal_time"] = pd.to_datetime(data["signal_time"], utc=True, errors="coerce")
    if "setup_score" in data.columns:
        data = data.sort_values("setup_score", ascending=False)
    return [_scan_columns(row) for _, row in data.iterrows()]


def _hl_reads() -> dict[str, dict[str, object]]:
    """Classify every HL-screened coin into a plain-English read + dominant score."""
    path = _latest_hl_screener_csv()
    if path is None:
        return {}
    data = pd.read_csv(path)
    if data.empty or "coin" not in data.columns:
        return {}
    for column in ["StrengthScore", "BidInBear", "BrokenScore"]:
        if column not in data.columns:
            data[column] = 0.0
        data[f"{column}_pct"] = pd.to_numeric(data[column], errors="coerce").rank(pct=True)
    reads: dict[str, dict[str, object]] = {}
    for _, row in data.iterrows():
        reads[str(row.get("coin"))] = _classify_hl(row)
    return reads


def _classify_hl(row: pd.Series) -> dict[str, object]:
    strength = _float(row.get("StrengthScore_pct")) or 0.0
    bid = _float(row.get("BidInBear_pct")) or 0.0
    broken = _float(row.get("BrokenScore_pct")) or 0.0
    rs_slope = _float(row.get("rs_slope"))
    cur_dd = _float(row.get("cur_dd"))
    funding_now = _float(row.get("funding_now"))
    dd_txt = f" Drawdown {abs(cur_dd) * 100:.0f}% off highs." if cur_dd is not None else ""
    rs_txt = ""
    if rs_slope is not None:
        rs_txt = " Relative strength rising." if rs_slope > 0 else " Relative strength fading."
    fund_txt = ""
    if funding_now is not None and abs(funding_now) > 1e-5:
        fund_txt = f" Funding {'positive' if funding_now > 0 else 'negative'}."

    pcts = {"leader": strength, "bid": bid, "broken": broken}
    scores = {
        "leader": _float(row.get("StrengthScore")),
        "bid": _float(row.get("BidInBear")),
        "broken": _float(row.get("BrokenScore")),
    }
    pick = max(pcts, key=pcts.get)
    if pick == "broken":
        label = "Broken rally"
        text = "Lagging while BTC pushes higher — relative weakness." + dd_txt + rs_txt
    elif pick == "bid":
        label = "Bid-in-bear"
        text = "Holding up while BTC sells off — buyers absorbing weakness." + rs_txt + fund_txt
    else:
        label = "Leader"
        text = "Leading the tape — outperforming BTC." + rs_txt + dd_txt
    return {
        "label": label,
        "score": scores[pick],
        "pct": round(pcts[pick], 4),
        "text": text,
        # full profile so the UI can show all three axes (comparable percentiles) on hover
        "scores": {key: scores[key] for key in ("leader", "bid", "broken")},
        "pcts": {key: round(pcts[key], 4) for key in ("leader", "bid", "broken")},
    }


def _enrich_with_hl(candidates: list[dict[str, object]]) -> list[dict[str, object]]:
    reads = _hl_reads()
    for row in candidates:
        info = reads.get(str(row.get("coin")))
        row["hl"] = info  # None when the coin is not on the market screener
    return candidates


def _smart_money_payload(
    snapshot: dict[str, object] | None,
    *,
    include_markers: bool = False,
) -> dict[str, object] | None:
    if not snapshot:
        return None
    keys = (
        "schema_version",
        "symbol",
        "status",
        "fetched_at",
        "last_attempt_at",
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
        "error",
    )
    payload = {key: snapshot.get(key) for key in keys}
    payload["markers"] = list(snapshot.get("markers") or []) if include_markers else []
    return payload


def _approved_onchain_tokens() -> dict[str, dict[str, str]]:
    tokens: dict[str, dict[str, str]] = {}

    def add(symbol: object, chain: object, address: object) -> None:
        normalized = str(symbol or "").strip().upper()
        normalized_chain = str(chain or "").strip().lower()
        normalized_address = str(address or "").strip()
        if not re.fullmatch(r"[A-Z0-9][A-Z0-9._-]{0,19}", normalized):
            return
        if not re.fullmatch(r"[a-z][a-z0-9_-]{1,31}", normalized_chain):
            return
        if (
            not normalized_address
            or len(normalized_address) > 128
            or any(character.isspace() for character in normalized_address)
        ):
            return
        tokens[normalized] = {
            "chain": normalized_chain,
            "token_address": normalized_address,
        }

    # Auto-resolved tokens (from the daily scan) go in first so that any manual
    # env/tokens.json entry for the same symbol overrides them.
    try:
        from .onchain_registry import load_resolved_tokens

        for symbol, identity in load_resolved_tokens(ONCHAIN_TOKEN_REGISTRY_PATH.parent).items():
            add(symbol, identity.get("chain"), identity.get("token_address"))
    except Exception:  # pragma: no cover - defensive: auto-resolution is optional
        pass

    for item in os.getenv("QUALLA_ONCHAIN_TOKENS", "").split(","):
        parts = [part.strip() for part in item.split(":", 2)]
        if len(parts) == 3:
            add(parts[0], parts[1], parts[2])

    try:
        payload = json.loads(ONCHAIN_TOKEN_REGISTRY_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        payload = None
    if isinstance(payload, dict):
        source = payload.get("tokens", payload)
        if isinstance(source, dict):
            for symbol, value in source.items():
                if isinstance(value, dict):
                    add(
                        symbol,
                        value.get("chain"),
                        value.get("token_address") or value.get("address"),
                    )
        elif isinstance(source, list):
            for value in source:
                if isinstance(value, dict):
                    add(
                        value.get("symbol"),
                        value.get("chain"),
                        value.get("token_address") or value.get("address"),
                    )
    elif isinstance(payload, list):
        for value in payload:
            if isinstance(value, dict):
                add(
                    value.get("symbol"),
                    value.get("chain"),
                    value.get("token_address") or value.get("address"),
                )

    return tokens


_onchain_sync_lock = threading.Lock()
_onchain_sync_state: dict[str, object] = {"running": False, "last_attempt": 0.0}
_ONCHAIN_SYNC_THROTTLE_S = 900


def trigger_onchain_allowlist_sync(force: bool = False) -> None:
    """Resolve the current live-scan candidates to on-chain contracts.

    Runs in the background (CoinGecko lookups + disk cache), throttled so a busy
    Today view doesn't hammer the resolver. Never blocks the request path and
    never spends Nansen credits — it only grows the approved-token allowlist so
    resolvable candidates appear as cards; collection stays behind Refresh.
    """
    should_start = False
    with _onchain_sync_lock:
        now = _time.time()
        recent = now - float(_onchain_sync_state["last_attempt"]) < _ONCHAIN_SYNC_THROTTLE_S
        if not _onchain_sync_state["running"] and (force or not recent):
            _onchain_sync_state["running"] = True
            _onchain_sync_state["last_attempt"] = now
            should_start = True
    if not should_start:
        return

    def _worker() -> None:
        try:
            from .onchain_registry import sync_allowlist

            symbols = sorted(_live_candidate_subjects())
            if symbols:
                sync_allowlist(
                    symbols,
                    registry_dir=ONCHAIN_TOKEN_REGISTRY_PATH.parent,
                    force=force,
                )
        except Exception:  # pragma: no cover - defensive background isolation
            pass
        finally:
            with _onchain_sync_lock:
                _onchain_sync_state["running"] = False

    threading.Thread(target=_worker, daemon=True).start()


def api_onchain(
    symbol: str,
    *,
    refresh: bool = False,
    chain: str = "",
    token_address: str = "",
) -> dict[str, object]:
    """Return approved Nansen Token God Mode cards."""

    from .nansen import (
        NansenClient,
        analyze_token_dossier,
        collect_token_dossier,
        TOKEN_FLOW_LABELS,
        load_smart_money_store,
        load_token_store,
    )

    normalized = str(symbol or "").strip().upper()
    if normalized and not re.fullmatch(r"[A-Z0-9][A-Z0-9._-]{0,19}", normalized):
        raise ValueError("a valid token symbol is required")

    store = load_token_store()
    snapshots = {
        str(key).strip().upper(): dict(value)
        for key, value in (store.get("snapshots") or {}).items()
        if str(key).strip() and isinstance(value, dict)
    }
    for key, identity in _approved_onchain_tokens().items():
        snapshot = snapshots.setdefault(
            key,
            {
                "schema_version": "qualla-onchain-token.snapshot/v1",
                "symbol": key,
                "status": "not_collected",
                "fetched_at": None,
                "flows": {},
            },
        )
        snapshot.setdefault("chain", identity["chain"])
        snapshot.setdefault("token_address", identity["token_address"])
    targets = {
        key: value
        for key, value in snapshots.items()
        if not normalized or key == normalized
    }

    request_count = 0
    refreshed_symbols: list[str] = []
    if refresh:
        client = NansenClient(retries=1)
        for key in sorted(targets):
            current = targets[key]
            saved_chain = str(current.get("chain") or "").strip().lower()
            saved_address = str(current.get("token_address") or "").strip()
            if not saved_chain or not saved_address:
                continue
            refreshed = collect_token_dossier(
                key,
                chain=saved_chain,
                token_address=saved_address,
                client=client,
                force=True,
                min_refresh_seconds=0,
            )
            snapshots[key] = dict(refreshed)
            targets[key] = dict(refreshed)
            request_count += int(refreshed.get("request_count") or 0)
            refreshed_symbols.append(key)

    def card_payload(key: str, snapshot: dict[str, object]) -> dict[str, object]:
        token = analyze_token_dossier(snapshot)
        identity = token.get("identity") if isinstance(token.get("identity"), dict) else {}
        coverage = token.get("coverage") if isinstance(token.get("coverage"), dict) else {}
        return {
            "symbol": key,
            "status": token.get("status") or snapshot.get("status") or "unavailable",
            "token": token,
            "token_identity": {
                "chain": identity.get("chain") or snapshot.get("chain"),
                "token_address": identity.get("token_address")
                or snapshot.get("token_address"),
                "required": not bool(
                    (identity.get("chain") or snapshot.get("chain"))
                    and (
                        identity.get("token_address")
                        or snapshot.get("token_address")
                    )
                ),
            },
            "updated_at": coverage.get("fetched_at") or snapshot.get("fetched_at"),
        }

    cards = [
        card_payload(key, snapshots[key])
        for key in sorted(snapshots)
        if not normalized or key == normalized
    ]
    smart_money_store = load_smart_money_store()
    smart_money_snapshots = {
        str(key).strip().upper(): dict(value)
        for key, value in (smart_money_store.get("snapshots") or {}).items()
        if str(key).strip() and isinstance(value, dict)
    }
    live_symbols = {
        str(value or "").strip().upper()
        for value in _live_candidate_subjects()
        if str(value or "").strip()
    }
    if normalized:
        smart_money_symbols = [normalized] if normalized in smart_money_snapshots else []
    else:
        current_smart_money_symbols = sorted(live_symbols & set(smart_money_snapshots))
        smart_money_symbols = current_smart_money_symbols or sorted(smart_money_snapshots)
    perp_cards = [
        {
            "schema_version": "onchain-smart-money-perp-card/v1",
            "symbol": key,
            "status": smart_money_snapshots[key].get("status") or "unavailable",
            "source": "nansen_smart_money_perp_flow",
            "updated_at": smart_money_snapshots[key].get("fetched_at")
            or smart_money_snapshots[key].get("last_attempt_at"),
            "smart_money": _smart_money_payload(smart_money_snapshots[key]),
        }
        for key in smart_money_symbols
    ]
    selected_card = cards[0] if cards else None
    selected_perp_card = perp_cards[0] if perp_cards else None
    # Each flow label can span two pages now that history covers 180 days.
    per_token_pro_credits = 12 + 2 * len(TOKEN_FLOW_LABELS)
    return {
        "schema_version": "onchain-analysis/v1",
        "symbol": (
            selected_card.get("symbol")
            if selected_card
            else selected_perp_card.get("symbol") if selected_perp_card else normalized
        ),
        "status": (
            selected_card.get("status")
            if selected_card
            else selected_perp_card.get("status") if selected_perp_card else "not_collected"
        ),
        "cards": cards,
        "perp_cards": perp_cards,
        "token": selected_card.get("token") if selected_card else analyze_token_dossier(None),
        "token_identity": selected_card.get("token_identity") if selected_card else {
            "chain": None,
            "token_address": None,
            "required": True,
        },
        "available_symbols": sorted(snapshots),
        "available_perp_symbols": sorted(smart_money_snapshots),
        "request": {
            "source_request_count": request_count,
            "mode": "fresh" if refresh else "cached",
            "maximum_rows": 200,
            "refreshed_symbols": refreshed_symbols,
            "credit_estimate": {
                "per_token_pro": per_token_pro_credits,
                "per_token_free": per_token_pro_credits * 10,
                "pro": per_token_pro_credits * len(refreshed_symbols),
                "free": per_token_pro_credits * 10 * len(refreshed_symbols),
            },
        },
    }


def _sync_onchain_allowlist_sync(*, force: bool = True) -> dict[str, object]:
    from .onchain_registry import sync_allowlist

    symbols = sorted(_live_candidate_subjects())
    if not symbols:
        return {"resolved": 0, "skipped": 0, "changed": 0, "checked": 0, "symbols": []}
    result = sync_allowlist(
        symbols,
        registry_dir=ONCHAIN_TOKEN_REGISTRY_PATH.parent,
        force=force,
    )
    return {**result, "symbols": symbols}


def _refresh_onchain_approved_sync(max_tokens: int = 0) -> dict[str, object]:
    from .nansen import NansenClient, collect_token_dossier

    approved = _approved_onchain_tokens()
    if not approved:
        return {"attempted": 0, "refreshed": 0, "errors": [], "symbols": []}

    candidate_order = [
        symbol.upper()
        for symbol in sorted(_live_candidate_subjects())
        if symbol.upper() in approved
    ]
    fallback_order = [symbol for symbol in sorted(approved) if symbol not in candidate_order]
    symbols = candidate_order + fallback_order
    if max_tokens > 0:
        symbols = symbols[:max_tokens]

    client = NansenClient(retries=1)
    refreshed: list[str] = []
    errors: list[dict[str, str]] = []
    for symbol in symbols:
        identity = approved[symbol]
        try:
            collect_token_dossier(
                symbol,
                chain=identity["chain"],
                token_address=identity["token_address"],
                client=client,
                force=True,
                min_refresh_seconds=0,
            )
            refreshed.append(symbol)
        except Exception as exc:  # noqa: BLE001 - one bad token should not kill the run
            errors.append({"symbol": symbol, "error": str(exc)})
    return {
        "attempted": len(symbols),
        "refreshed": len(refreshed),
        "errors": errors,
        "symbols": refreshed,
    }


def _enrich_with_smart_money(
    candidates: list[dict[str, object]],
    *,
    refresh: bool,
    force: bool = False,
) -> list[dict[str, object]]:
    from .nansen import collect_smart_money, load_smart_money_snapshot

    symbols = [
        str(row.get("coin") or "").strip()
        for row in candidates
        if str(row.get("coin") or "").strip()
    ]
    if refresh:
        snapshots = collect_smart_money(symbols, force=force)
    else:
        snapshots = {
            symbol: snapshot
            for symbol in symbols
            for snapshot in [load_smart_money_snapshot(symbol)]
            if snapshot is not None
        }
    for row in candidates:
        symbol = str(row.get("coin") or "").strip().upper()
        row["smart_money"] = _smart_money_payload(snapshots.get(symbol))
    return candidates


def _live_snapshot() -> dict[str, object]:
    with _live_lock:
        return {
            "candidates": list(_live_state["candidates"]),
            "count": len(_live_state["candidates"]),
            "computed_at": _live_state["computed_at"],
            "data_through": _live_state["data_through"],
            "refreshing": bool(_live_state["refreshing"]),
            "refresh_interval_seconds": _LIVE_REFRESH_INTERVAL_S,
            "pulled": bool(_live_state["pulled"]),
            "error": _live_state["error"],
        }


def _live_worker(
    pull: bool,
    force_smart_money: bool = False,
    trigger_evidence_auto: bool = True,
) -> None:
    from . import cli

    error: str | None = None
    pulled = False
    try:
        if pull:
            try:
                cli.cmd_collect(
                    argparse.Namespace(
                        data_dir=LIVE_DATA_DIR,
                        interval="1d",
                        coins="all",
                        days=_LIVE_PULL_DAYS,
                        top=None,
                        with_funding=False,
                        sleep=0.02,
                    )
                )
                pulled = True
            except Exception as exc:  # network/exchange failure: fall back to on-disk candles
                error = f"candle pull failed ({exc}); scanned on-disk data"
        cli.cmd_scan(
            argparse.Namespace(
                data_dir=LIVE_DATA_DIR,
                reports_dir=LIVE_REPORTS_DIR,
                interval="1d",
                coins="all",
                side="both",
                min_adr_pct=4.0,
                min_risk_reward=0.0,
                min_long_30d_return=0.0,
                max_short_30d_return=0.0,
                min_market_cap=None,
                max_market_cap=None,
                include_invalid=False,
                refresh=False,
            )
        )
        candidates = _enrich_with_hl(_read_live_candidates())
        candidates = _enrich_with_smart_money(
            candidates,
            refresh=True,
            force=force_smart_money,
        )
        through = max((str(row.get("signal_time")) for row in candidates if row.get("signal_time")), default=None)
        with _live_lock:
            _live_state["candidates"] = candidates
            _live_state["computed_at"] = datetime.now(timezone.utc).isoformat()
            _live_state["data_through"] = through
            _live_state["pulled"] = pulled
            _live_state["error"] = error
        if trigger_evidence_auto and _EVIDENCE_AUTO_REFRESH:
            trigger_evidence_refresh(force=True)
    except Exception as exc:  # pragma: no cover - defensive
        with _live_lock:
            _live_state["error"] = f"scan failed: {exc}"
    finally:
        with _live_lock:
            _live_state["refreshing"] = False


def _run_live_refresh_sync(*, force_smart_money: bool = True) -> dict[str, object]:
    """Run the live scan in the current thread for ordered production refreshes."""
    with _live_lock:
        if _live_state["refreshing"]:
            raise RuntimeError("live scan is already running")
        _live_state["refreshing"] = True
        _live_state["_last_attempt"] = _time.time()
    _live_worker(
        True,
        force_smart_money=force_smart_money,
        trigger_evidence_auto=False,
    )
    snapshot = _live_snapshot()
    if snapshot.get("error") and not snapshot.get("candidates"):
        raise RuntimeError(str(snapshot["error"]))
    return snapshot


def trigger_live_refresh(
    force: bool = False,
    *,
    force_smart_money: bool = False,
) -> None:
    with _live_lock:
        if _live_state["refreshing"]:
            return
        now = _time.time()
        if (
            not force
            and _live_state["candidates"]
            and now - float(_live_state["_last_attempt"]) < _REFRESH_THROTTLE_S
        ):
            return
        _live_state["refreshing"] = True
        _live_state["_last_attempt"] = now
    threading.Thread(
        target=_live_worker,
        args=(True, force_smart_money),
        daemon=True,
    ).start()


def start_live_refresh_scheduler() -> None:
    """Refresh live candles and setups on a fixed production-safe cadence."""
    global _live_scheduler_started
    with _live_scheduler_lock:
        if _live_scheduler_started:
            return
        _live_scheduler_started = True
    threading.Thread(target=_live_refresh_scheduler_loop, daemon=True).start()


def _live_refresh_scheduler_loop() -> None:
    while True:
        _time.sleep(_LIVE_REFRESH_INTERVAL_S)
        trigger_live_refresh(force=True)


def _seed_live_from_disk() -> None:
    """On startup, surface the previous scan immediately (stale) while a fresh one runs."""
    try:
        candidates = _enrich_with_hl(_read_live_candidates())
        candidates = _enrich_with_smart_money(candidates, refresh=False)
    except Exception:
        candidates = []
    if candidates:
        with _live_lock:
            _live_state["candidates"] = candidates
            _live_state["data_through"] = max(
                (str(row.get("signal_time")) for row in candidates if row.get("signal_time")),
                default=None,
            )


def api_today() -> dict[str, object]:
    trigger_live_refresh(force=False)
    return _live_snapshot()


def api_today_refresh() -> dict[str, object]:
    if _FULL_REFRESH_ENABLED:
        trigger_full_refresh("manual")
    else:
        trigger_live_refresh(force=True, force_smart_money=True)
    return api_today_full(refresh=False)


def _candidate_spark(coin: str, bars: int = 30) -> list[float]:
    """Recent daily closes for a candidate, for the card's mini price line.

    Returns at most ``bars`` closing prices (oldest→newest). Never raises: a
    missing or unreadable candle file just yields an empty list so the card
    simply renders without a chart.
    """
    coin = (coin or "").strip()
    if not coin:
        return []
    try:
        candles = load_candles(coin, "1d", LIVE_DATA_DIR)
    except Exception:  # pragma: no cover - defensive: candles are optional here
        return []
    if candles is None or candles.empty or "close" not in candles.columns:
        return []
    closes = pd.to_numeric(candles["close"], errors="coerce").dropna()
    if closes.empty:
        return []
    return [round(float(value), 6) for value in closes.tail(bars).tolist()]


def api_today_full(*, refresh: bool = True) -> dict[str, object]:
    """Today snapshot with market screener read + Smart Money joined per row.

    This is the at-a-glance home view: every setup carries its detection data,
    the market screener read (already attached as ``hl``), a recent price
    sparkline, and the persisted Smart Money snapshot, so a trader can triage
    before drilling into Evidence/Screener/chart.
    """
    if refresh:
        trigger_live_refresh(force=False)
    # Keep the on-chain allowlist tracking today's resolvable candidates (free,
    # background, throttled — no Nansen credits spent here).
    trigger_onchain_allowlist_sync()
    snapshot = _live_snapshot()
    from .nansen import load_smart_money_store

    smart_money_snapshots = load_smart_money_store().get("snapshots") or {}
    enriched = []
    for row in snapshot.get("candidates", []):
        merged = dict(row)
        coin = str(merged.get("coin") or "").strip()
        persisted_smart_money = smart_money_snapshots.get(coin.upper())
        if isinstance(persisted_smart_money, dict):
            merged["smart_money"] = _smart_money_payload(persisted_smart_money)
        merged["spark"] = _candidate_spark(coin)
        enriched.append(merged)
    snapshot["candidates"] = enriched
    return snapshot


def _evidence_refresh_snapshot() -> dict[str, object]:
    with _evidence_refresh_lock:
        snapshot = {
            "schema_version": "evidence-refresh/v1",
            "refreshing": bool(_evidence_refresh_state["refreshing"]),
            "started_at": _evidence_refresh_state["started_at"],
            "computed_at": _evidence_refresh_state["computed_at"],
            "error": _evidence_refresh_state["error"],
            "result": _evidence_refresh_state["result"],
        }
    snapshot["collector"] = _evidence_collector_snapshot()
    snapshot["source_health"] = _evidence_source_health_snapshot()
    return snapshot


def _evidence_collector_snapshot() -> dict[str, object]:
    with _evidence_collector_lock:
        running = bool(_evidence_collector_state["running"])
        return {
            "schema_version": "evidence-collector/v1",
            "running": running,
            "started_at": _evidence_collector_state["started_at"],
            "last_tick_at": _evidence_collector_state["last_tick_at"],
            "next_tick_at": _evidence_collector_state["next_tick_at"],
            "interval_seconds": _evidence_collector_state["interval_seconds"],
            "scope": (
                "all local Hyperliquid symbols"
                if _EVIDENCE_REFRESH_MAX_SYMBOLS <= 0
                else f"top {_EVIDENCE_REFRESH_MAX_SYMBOLS} symbols"
            ),
            "max_symbols": _EVIDENCE_REFRESH_MAX_SYMBOLS,
            "max_per_strategy": _EVIDENCE_REFRESH_MAX_PER_STRATEGY,
            "funding_days": _EVIDENCE_REFRESH_FUNDING_DAYS,
            "collect_books": _EVIDENCE_COLLECT_BOOKS,
            "collect_recent_trades": _EVIDENCE_COLLECT_RECENT_TRADES,
            "note": (
                "Records fresh Hyperliquid evidence while the terminal server is open. "
                "Historical trade-flow and order-book state before the recorder was running cannot be recreated."
            ),
        }


def _evidence_source_health_snapshot() -> dict[str, object]:
    try:
        from .evidence.storage import DEFAULT_EVIDENCE_DB, EvidenceStore

        if not DEFAULT_EVIDENCE_DB.exists():
            return {
                "schema_version": "evidence-source-health-summary/v1",
                "status": "unavailable",
                "last_observed_at": None,
                "sources": [],
                "missing_collectors": _evidence_missing_collectors(set()),
            }
        sources = EvidenceStore(DEFAULT_EVIDENCE_DB).list_source_health()
        source_ids = {str(source.get("source_id") or "") for source in sources}
        statuses = [str(source.get("status") or "unknown") for source in sources]
        observed = sorted(
            str(source.get("observed_at") or "")
            for source in sources
            if source.get("observed_at")
        )
        missing = _evidence_missing_collectors(source_ids)
        if not statuses:
            status = "unavailable"
        elif missing:
            status = "degraded"
        elif all(value in {"healthy", "available"} for value in statuses):
            status = "healthy"
        else:
            status = "degraded"
        return {
            "schema_version": "evidence-source-health-summary/v1",
            "status": status,
            "last_observed_at": observed[-1] if observed else None,
            "sources": [_compact_source_health(source) for source in sources],
            "missing_collectors": missing,
            "known_not_wired": [
                "spot/perp price buckets need a dedicated collector before Spot-Perp Leadership can score.",
                "sector taxonomy needs a point-in-time mapping before Sector Breadth can score.",
            ],
        }
    except Exception as exc:  # pragma: no cover - status should never break the app
        return {
            "schema_version": "evidence-source-health-summary/v1",
            "status": "unavailable",
            "last_observed_at": None,
            "sources": [],
            "missing_collectors": _evidence_missing_collectors(set()),
            "message": str(exc),
        }


def _compact_source_health(source: dict[str, object]) -> dict[str, object]:
    metrics = source.get("metrics")
    if not isinstance(metrics, dict):
        metrics = {}
    interesting = {
        key: metrics[key]
        for key in (
            "symbols_requested",
            "contexts_saved",
            "funding_rows_saved",
            "books_saved",
            "trades_saved",
            "messages",
            "collection_issues",
            "ratings_written",
            "findings_written",
            "request_latency_ms",
        )
        if key in metrics
    }
    return {
        "source_id": source.get("source_id"),
        "status": source.get("status"),
        "observed_at": source.get("observed_at"),
        "capabilities": source.get("capabilities", []),
        "metrics": interesting,
    }


def _evidence_missing_collectors(source_ids: set[str]) -> list[str]:
    expected = {
        "asset contexts / OI": "hyperliquid.asset_contexts.mainnet",
        "funding history": "hyperliquid.funding_history.mainnet",
        "recent trades / CVD seed": "hyperliquid.ws.mainnet",
        "L2 order book snapshots": "hyperliquid.l2_book.mainnet",
        "refresh loop": "qualla.evidence.refresh_ui",
    }
    return [
        label
        for label, source_id in expected.items()
        if source_id not in source_ids
    ]


def _evidence_refresh_worker() -> None:
    try:
        from .evidence.bootstrap import refresh_result_to_payload, refresh_ui_evidence
        from .evidence.storage import DEFAULT_EVIDENCE_DB

        result = refresh_ui_evidence(
            database=DEFAULT_EVIDENCE_DB,
            strategy_ids=("live_scan",),
            max_symbols=_EVIDENCE_REFRESH_MAX_SYMBOLS,
            max_per_strategy=_EVIDENCE_REFRESH_MAX_PER_STRATEGY,
            funding_days=_EVIDENCE_REFRESH_FUNDING_DAYS,
            collect_books=_EVIDENCE_COLLECT_BOOKS,
            collect_recent_trades=_EVIDENCE_COLLECT_RECENT_TRADES,
        )
        payload = refresh_result_to_payload(result)
        error = None
        if result.errors:
            error = f"{len(result.errors)} collection issue(s); ratings rebuilt from available data"
        with _evidence_refresh_lock:
            _evidence_refresh_state["computed_at"] = datetime.now(timezone.utc).isoformat()
            _evidence_refresh_state["error"] = error
            _evidence_refresh_state["result"] = payload
    except Exception as exc:  # pragma: no cover - defensive background isolation
        with _evidence_refresh_lock:
            _evidence_refresh_state["computed_at"] = datetime.now(timezone.utc).isoformat()
            _evidence_refresh_state["error"] = f"evidence refresh failed: {exc}"
    finally:
        with _evidence_refresh_lock:
            _evidence_refresh_state["refreshing"] = False


def _run_evidence_refresh_sync() -> dict[str, object]:
    """Collect and rebuild evidence in the current thread."""
    with _evidence_refresh_lock:
        if _evidence_refresh_state["refreshing"]:
            raise RuntimeError("evidence refresh is already running")
        _evidence_refresh_state["refreshing"] = True
        _evidence_refresh_state["started_at"] = datetime.now(timezone.utc).isoformat()
        _evidence_refresh_state["_last_attempt"] = _time.time()
    _evidence_refresh_worker()
    return _evidence_refresh_snapshot()


def trigger_evidence_refresh(force: bool = False) -> dict[str, object]:
    should_start = False
    with _evidence_refresh_lock:
        if not _evidence_refresh_state["refreshing"]:
            now = _time.time()
            recently_refreshed = now - float(_evidence_refresh_state["_last_attempt"]) < _EVIDENCE_REFRESH_THROTTLE_S
            if force or not recently_refreshed:
                _evidence_refresh_state["refreshing"] = True
                _evidence_refresh_state["started_at"] = datetime.now(timezone.utc).isoformat()
                _evidence_refresh_state["_last_attempt"] = now
                should_start = True
    if should_start:
        threading.Thread(target=_evidence_refresh_worker, daemon=True).start()
    return _evidence_refresh_snapshot()


def start_evidence_collector() -> dict[str, object]:
    should_start = False
    with _evidence_collector_lock:
        if not _evidence_collector_state["running"]:
            now = datetime.now(timezone.utc)
            _evidence_collector_state["running"] = True
            _evidence_collector_state["started_at"] = now.isoformat()
            _evidence_collector_state["last_tick_at"] = None
            _evidence_collector_state["next_tick_at"] = now.isoformat()
            should_start = True
    if should_start:
        threading.Thread(target=_evidence_collector_loop, daemon=True).start()
    return _evidence_refresh_snapshot()


def _evidence_collector_loop() -> None:
    while True:
        now = datetime.now(timezone.utc)
        next_tick = now + timedelta(seconds=_EVIDENCE_COLLECTOR_INTERVAL_S)
        with _evidence_collector_lock:
            _evidence_collector_state["last_tick_at"] = now.isoformat()
            _evidence_collector_state["next_tick_at"] = next_tick.isoformat()
        trigger_evidence_refresh(force=True)
        _time.sleep(_EVIDENCE_COLLECTOR_INTERVAL_S)


def api_evidence_refresh(force: bool = False) -> dict[str, object]:
    return trigger_evidence_refresh(force=force)


def api_evidence_refresh_status() -> dict[str, object]:
    return _evidence_refresh_snapshot()


# ---------- Positioning intelligence (cohort/COT-style engine) ----------
# Read-only views over the artifacts the positioning engine writes to
# data/positioning/ (ranker_output.json, flow_output.json, maps/*.json,
# calibration_report.json), mirroring the HyperTUI panes.

_positioning_refresh_lock = threading.Lock()
_positioning_refresh_state: dict[str, object] = {
    "running": False,
    "kind": None,
    "started_at": None,
    "finished_at": None,
    "ok": None,
    "error": None,
}


def _positioning_dir() -> Path:
    return LIVE_DATA_DIR / "positioning"


def _read_positioning_json(path: Path) -> dict[str, object] | None:
    if not path.exists():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return payload if isinstance(payload, dict) else None


def _positioning_refresh_snapshot() -> dict[str, object]:
    with _positioning_refresh_lock:
        return {key: value for key, value in _positioning_refresh_state.items()}


def _positioning_mapped_coins() -> list[str]:
    maps_dir = _positioning_dir() / "maps"
    if not maps_dir.exists():
        return []
    return sorted(path.stem.upper() for path in maps_dir.glob("*.json"))


def api_positioning_rankings() -> dict[str, object]:
    output = _read_positioning_json(_positioning_dir() / "ranker_output.json")
    if not output:
        return {
            "available": False,
            "message": "No ranker output yet — run a positioning refresh (rank).",
            "refresh": _positioning_refresh_snapshot(),
        }
    rankings = []
    for row in output.get("rankings") or ():
        if not isinstance(row, dict) or not row.get("coin"):
            continue
        rankings.append(
            {
                "coin": row.get("coin"),
                "direction": row.get("direction"),
                "conviction": row.get("conviction"),
                "conviction_raw": row.get("conviction_raw"),
                "regime_capped": bool(row.get("regime_capped")),
                "coverage": row.get("coverage"),
                "top_factors": list(row.get("top_factors") or ()),
                "screener_hint": row.get("screener_hint") or {},
            }
        )
    return {
        "available": True,
        "generated_at": output.get("generated_at"),
        "rankings": rankings,
        "regime": output.get("regime") or {},
        "carry": output.get("carry") or {},
        "call_budget": output.get("call_budget") or {},
        "shared_errors": output.get("shared_errors") or [],
        "refresh": _positioning_refresh_snapshot(),
    }


def _positioning_candles(coin: str, days: int) -> list[dict[str, object]]:
    try:
        frame = load_candles(coin, "1d", LIVE_DATA_DIR)
    except Exception:
        return []
    if frame.empty or "time" not in frame.columns:
        return []
    frame = frame.copy()
    frame["time"] = pd.to_datetime(frame["time"], utc=True)
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    frame = frame[frame["time"] >= pd.Timestamp(cutoff)]
    return [
        {
            "time": row["time"].strftime("%Y-%m-%d"),
            "open": float(row["open"]),
            "high": float(row["high"]),
            "low": float(row["low"]),
            "close": float(row["close"]),
        }
        for row in frame.to_dict("records")
    ]


def api_positioning_map(coin: str = "", days: int = 30) -> dict[str, object]:
    coins = _positioning_mapped_coins()
    selected = coin.strip().upper() or (coins[0] if coins else "")
    if not selected or selected not in coins:
        return {
            "available": False,
            "coins": coins,
            "coin": selected,
            "message": "No positioning map for this coin — run a positioning refresh (rank).",
        }
    payload = _read_positioning_json(_positioning_dir() / "maps" / f"{selected}.json")
    if payload is None:
        return {
            "available": False,
            "coins": coins,
            "coin": selected,
            "message": "Map file unreadable — rerun the positioning refresh (rank).",
        }
    from .positioning.map import map_is_stale

    return {
        "available": True,
        "coins": coins,
        "coin": selected,
        "stale": bool(map_is_stale(payload)),
        "map": payload,
        "candles": _positioning_candles(selected, max(5, min(days, 120))),
    }


def api_positioning_flow(coin: str = "") -> dict[str, object]:
    output = _read_positioning_json(_positioning_dir() / "flow_output.json")
    if not output:
        return {
            "available": False,
            "coins": [],
            "message": "No flow output yet — run a positioning refresh (flow).",
        }
    ladders = output.get("cascade_ladders") or {}
    coins = sorted(str(key).upper() for key in ladders)
    selected = coin.strip().upper() or (coins[0] if coins else "")
    return {
        "available": True,
        "generated_at": output.get("generated_at"),
        "coins": coins,
        "coin": selected,
        "ladder": ladders.get(selected) or {},
        "sweep_scenarios": (output.get("sweep_scenarios") or {}).get(selected) or [],
        "contagion": output.get("contagion") or {},
        "errors": output.get("errors") or [],
    }


def api_positioning_calibration() -> dict[str, object]:
    report = _read_positioning_json(_positioning_dir() / "calibration_report.json")
    if not report:
        return {
            "available": False,
            "message": "No calibration report — run `qualla positioning-calibrate`.",
        }
    return {"available": True, "report": report}


def _positioning_reports_dir() -> Path:
    """Candidate source for rank runs: the live Setups scan when it exists.

    The pipeline collects the BTC/ETH regime coins first (they own their slice
    of the free daily call budget), then spends the remainder on these
    candidates — so a rank run checks exactly today's potential trades.
    """
    if (LIVE_REPORTS_DIR / "current_candidates.csv").exists():
        return LIVE_REPORTS_DIR
    return PROJECT_ROOT / "reports"


def _positioning_refresh_worker(kind: str) -> None:
    error: str | None = None
    try:
        if kind == "rank":
            from .positioning.pipeline import run_daily

            run_daily(data_dir=LIVE_DATA_DIR, reports_dir=_positioning_reports_dir())
        else:
            from .positioning.flow_engine import run_flow_engine

            run_flow_engine(data_dir=LIVE_DATA_DIR)
    except Exception as exc:  # noqa: BLE001 - surfaced to the UI status chip
        error = str(exc)
    with _positioning_refresh_lock:
        _positioning_refresh_state["running"] = False
        _positioning_refresh_state["finished_at"] = datetime.now(timezone.utc).isoformat()
        _positioning_refresh_state["ok"] = error is None
        _positioning_refresh_state["error"] = error


def _run_positioning_refresh_sync(kind: str) -> dict[str, object]:
    """Run rank/flow in the current thread and update the UI refresh state."""
    kind = kind.strip().lower()
    if kind not in {"rank", "flow"}:
        raise ValueError("kind must be 'rank' or 'flow'")
    with _positioning_refresh_lock:
        if _positioning_refresh_state["running"]:
            raise RuntimeError("positioning refresh is already running")
        _positioning_refresh_state["running"] = True
        _positioning_refresh_state["kind"] = kind
        _positioning_refresh_state["started_at"] = datetime.now(timezone.utc).isoformat()
        _positioning_refresh_state["finished_at"] = None
        _positioning_refresh_state["ok"] = None
        _positioning_refresh_state["error"] = None
    _positioning_refresh_worker(kind)
    snapshot = _positioning_refresh_snapshot()
    if snapshot.get("error"):
        raise RuntimeError(str(snapshot["error"]))
    return snapshot


def _run_positioning_backfill_sync() -> dict[str, int]:
    from .positioning import load_config
    from .positioning.backfill import backfill_flow_realizations, backfill_forward_returns
    from .positioning.store import PositioningStore

    config = load_config()
    store = PositioningStore(_positioning_dir() / "positioning.db")
    forward_returns = backfill_forward_returns(store, config=config, data_dir=LIVE_DATA_DIR)
    flow_realizations = backfill_flow_realizations(store, config=config, data_dir=LIVE_DATA_DIR)
    return {
        "forward_returns": int(forward_returns),
        "flow_realizations": int(flow_realizations),
    }


def _run_positioning_calibration_sync() -> dict[str, object]:
    from .positioning import load_config
    from .positioning.calibrate import run_calibration_report

    return run_calibration_report(config=load_config(), data_dir=LIVE_DATA_DIR)


def api_positioning_refresh(kind: str = "rank") -> dict[str, object]:
    kind = kind.strip().lower()
    if kind not in {"rank", "flow"}:
        raise ValueError("kind must be 'rank' or 'flow'")
    should_start = False
    with _positioning_refresh_lock:
        if not _positioning_refresh_state["running"]:
            _positioning_refresh_state["running"] = True
            _positioning_refresh_state["kind"] = kind
            _positioning_refresh_state["started_at"] = datetime.now(timezone.utc).isoformat()
            _positioning_refresh_state["finished_at"] = None
            _positioning_refresh_state["ok"] = None
            _positioning_refresh_state["error"] = None
            should_start = True
    if should_start:
        threading.Thread(
            target=_positioning_refresh_worker, args=(kind,), daemon=True
        ).start()
    return _positioning_refresh_snapshot()


def api_positioning_refresh_status() -> dict[str, object]:
    return _positioning_refresh_snapshot()


def _full_refresh_snapshot() -> dict[str, object]:
    with _full_refresh_lock:
        return {key: value for key, value in _full_refresh_state.items()}


def _set_full_refresh_step(step: str) -> None:
    with _full_refresh_lock:
        _full_refresh_state["step"] = step


def _run_full_refresh_worker(reason: str, delay_seconds: int = 0) -> None:
    if delay_seconds > 0:
        _time.sleep(delay_seconds)

    result: dict[str, object] = {}
    error: str | None = None
    with _full_refresh_lock:
        _full_refresh_state["started_at"] = datetime.now(timezone.utc).isoformat()
        _full_refresh_state["step"] = "live scan"

    try:
        result["live_scan"] = _run_live_refresh_sync(force_smart_money=True)

        _set_full_refresh_step("evidence")
        result["evidence"] = _run_evidence_refresh_sync()

        _set_full_refresh_step("positioning backfill")
        result["positioning_backfill"] = _run_positioning_backfill_sync()

        _set_full_refresh_step("positioning rank")
        result["positioning_rank"] = _run_positioning_refresh_sync("rank")

        _set_full_refresh_step("positioning flow")
        result["positioning_flow"] = _run_positioning_refresh_sync("flow")

        _set_full_refresh_step("positioning calibration")
        calibration = _run_positioning_calibration_sync()
        sample = calibration.get("sample") if isinstance(calibration, dict) else {}
        result["positioning_calibration"] = {
            "generated_at": calibration.get("generated_at") if isinstance(calibration, dict) else None,
            "sample": sample if isinstance(sample, dict) else {},
            "note": calibration.get("note") if isinstance(calibration, dict) else None,
        }

        if _FULL_REFRESH_ONCHAIN:
            try:
                _set_full_refresh_step("on-chain allowlist")
                result["onchain_allowlist"] = _sync_onchain_allowlist_sync(force=True)
                _set_full_refresh_step("on-chain collection")
                result["onchain"] = _refresh_onchain_approved_sync(
                    max_tokens=_FULL_REFRESH_ONCHAIN_MAX_TOKENS
                )
            except Exception as exc:  # noqa: BLE001 - do not block positioning output
                result["onchain"] = {"error": str(exc)}
    except Exception as exc:  # noqa: BLE001 - surfaced through status and logs
        error = f"{_full_refresh_state.get('step') or 'refresh'} failed: {exc}"
    finally:
        finished_at = datetime.now(timezone.utc).isoformat()
        with _full_refresh_lock:
            _full_refresh_state["running"] = False
            _full_refresh_state["finished_at"] = finished_at
            _full_refresh_state["ok"] = error is None
            _full_refresh_state["error"] = error
            _full_refresh_state["result"] = result
            _full_refresh_state["step"] = "complete" if error is None else "failed"
        if error:
            print(f"Full production refresh failed: {error}", flush=True)
        else:
            print(f"Full production refresh finished ({reason})", flush=True)


def trigger_full_refresh(reason: str = "manual", *, delay_seconds: int = 0) -> dict[str, object]:
    should_start = False
    with _full_refresh_lock:
        if not _full_refresh_state["running"]:
            _full_refresh_state["running"] = True
            _full_refresh_state["reason"] = reason
            _full_refresh_state["step"] = "queued"
            _full_refresh_state["started_at"] = None
            _full_refresh_state["finished_at"] = None
            _full_refresh_state["ok"] = None
            _full_refresh_state["error"] = None
            _full_refresh_state["result"] = None
            should_start = True
    if should_start:
        threading.Thread(
            target=_run_full_refresh_worker,
            args=(reason, max(0, int(delay_seconds))),
            daemon=True,
        ).start()
    return _full_refresh_snapshot()


def _full_refresh_zone() -> timezone | ZoneInfo:
    try:
        return ZoneInfo(_FULL_REFRESH_TIMEZONE)
    except ZoneInfoNotFoundError:
        return timezone.utc


def _full_refresh_hour_minute() -> tuple[int, int]:
    match = re.fullmatch(r"\s*(\d{1,2})(?::(\d{1,2}))?\s*", _FULL_REFRESH_TIME_LOCAL)
    if not match:
        return 0, 5
    hour = max(0, min(23, int(match.group(1))))
    minute = max(0, min(59, int(match.group(2) or 0)))
    return hour, minute


def _next_full_refresh_at(now: datetime | None = None) -> datetime:
    zone = _full_refresh_zone()
    current = now or datetime.now(timezone.utc)
    local = current.astimezone(zone)
    hour, minute = _full_refresh_hour_minute()
    target = local.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if target <= local:
        target += timedelta(days=1)
    return target.astimezone(timezone.utc)


def start_full_refresh_scheduler() -> None:
    global _full_refresh_scheduler_started
    with _full_refresh_scheduler_lock:
        if _full_refresh_scheduler_started:
            return
        _full_refresh_scheduler_started = True
    threading.Thread(target=_full_refresh_scheduler_loop, daemon=True).start()


def _full_refresh_scheduler_loop() -> None:
    while True:
        next_at = _next_full_refresh_at()
        with _full_refresh_lock:
            _full_refresh_state["next_run_at"] = next_at.isoformat()
        while True:
            seconds = (next_at - datetime.now(timezone.utc)).total_seconds()
            if seconds <= 0:
                break
            _time.sleep(min(seconds, 300))
        trigger_full_refresh("scheduled")
        _time.sleep(60)


def api_full_refresh_status() -> dict[str, object]:
    return {
        **_full_refresh_snapshot(),
        "enabled": _FULL_REFRESH_ENABLED,
        "time_local": _FULL_REFRESH_TIME_LOCAL,
        "timezone": _FULL_REFRESH_TIMEZONE,
        "on_boot": _FULL_REFRESH_ON_BOOT,
        "onchain": _FULL_REFRESH_ONCHAIN,
        "onchain_max_tokens": _FULL_REFRESH_ONCHAIN_MAX_TOKENS,
        "manual_refresh_enabled": _MANUAL_REFRESH_ENABLED,
    }


def serve(host: str = "127.0.0.1", port: int = 8765) -> int:
    if _public_bind(host) and not auth_enabled():
        raise RuntimeError(
            "QUALLA_AUTH_PASSWORD is required when the UI binds beyond localhost."
        )
    if _public_bind(host) and not _SESSION_SECRET_ENV:
        raise RuntimeError(
            "QUALLA_SESSION_SECRET is required when the UI binds beyond localhost."
        )
    _seed_live_from_disk()
    if _FULL_REFRESH_ENABLED:
        start_full_refresh_scheduler()
        if _FULL_REFRESH_ON_BOOT:
            trigger_full_refresh("boot", delay_seconds=_FULL_REFRESH_BOOT_DELAY_S)
    else:
        trigger_live_refresh(force=True)
        start_live_refresh_scheduler()
        if _EVIDENCE_AUTO_REFRESH:
            start_evidence_collector()
    server = ThreadingHTTPServer((host, port), QuallaUiHandler)
    print(f"Momentum Research Terminal running at http://{host}:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopping Momentum Research Terminal", flush=True)
    finally:
        server.server_close()
    return 0


class QuallaUiHandler(BaseHTTPRequestHandler):
    server_version = "QuallaUi/0.1"

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        try:
            if path == "/healthz":
                self._json({"status": "ok"})
                return
            if path == "/login":
                if self._authenticated():
                    self._redirect("/")
                else:
                    self._serve_static("login.html")
                return
            if path in {"/login.css", "/login.js"}:
                self._serve_static(path.lstrip("/"))
                return
            if path == "/auth/status":
                self._json(
                    {
                        "enabled": auth_enabled(),
                        "authenticated": self._authenticated(),
                    }
                )
                return
            if not self._authenticated():
                if path.startswith("/api/"):
                    self._json({"error": "authentication required"}, status=401)
                else:
                    next_path = self.path if self.path.startswith("/") else "/"
                    self._redirect(f"/login?next={quote(next_path, safe='/')}")
                return
            if path == "/":
                self._serve_static("index.html")
            elif path.startswith("/api/"):
                self._serve_api(path, query)
            else:
                self._serve_static(path.lstrip("/"))
        except FileNotFoundError:
            self._json({"error": "not found"}, status=404)
        except ValueError as exc:
            self._json({"error": str(exc)}, status=400)
        except Exception as exc:  # pragma: no cover - defensive server boundary
            self._json({"error": f"server error: {exc}"}, status=500)

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        try:
            if path == "/auth/login":
                payload = self._request_payload()
                if not auth_enabled():
                    self._json({"ok": True, "auth_disabled": True})
                    return
                if not _password_matches(str(payload.get("password") or "")):
                    self._json({"error": "Incorrect firm password."}, status=401)
                    return
                token = _issue_session_token()
                body = json.dumps({"ok": True}, separators=(",", ":")).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Set-Cookie", self._session_cookie(token))
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if path == "/auth/logout":
                body = json.dumps({"ok": True}, separators=(",", ":")).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header(
                    "Set-Cookie",
                    f"{_SESSION_COOKIE}=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0",
                )
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if not self._authenticated():
                self._json({"error": "authentication required"}, status=401)
                return
            if path == "/api/chat":
                from .chat_service import ChatUnavailable, chat_reply

                payload = self._request_payload(max_bytes=96_000)
                try:
                    self._json(chat_reply(payload.get("messages")))
                except ChatUnavailable as exc:
                    self._json({"error": str(exc)}, status=503)
                return
            raise FileNotFoundError(path)
        except FileNotFoundError:
            self._json({"error": "not found"}, status=404)
        except ValueError as exc:
            self._json({"error": str(exc)}, status=400)
        except Exception as exc:  # pragma: no cover - defensive server boundary
            self._json({"error": f"server error: {exc}"}, status=500)

    def log_message(self, format: str, *args: object) -> None:
        return

    def _authenticated(self) -> bool:
        if not auth_enabled():
            return True
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get("Cookie", ""))
        except Exception:
            return False
        morsel = cookie.get(_SESSION_COOKIE)
        return bool(morsel and _valid_session_token(morsel.value))

    def _request_payload(self, *, max_bytes: int = 8192) -> dict[str, object]:
        raw_length = self.headers.get("Content-Length", "0")
        try:
            length = int(raw_length)
        except ValueError as exc:
            raise ValueError("invalid content length") from exc
        if length < 0 or length > max_bytes:
            raise ValueError("request body is too large")
        raw = self.rfile.read(length) if length else b""
        content_type = self.headers.get("Content-Type", "")
        if "application/json" in content_type:
            payload = json.loads(raw.decode("utf-8") or "{}")
            if not isinstance(payload, dict):
                raise ValueError("JSON body must be an object")
            return payload
        fields = parse_qs(raw.decode("utf-8"), keep_blank_values=True)
        return {key: values[-1] if values else "" for key, values in fields.items()}

    def _session_cookie(self, token: str) -> str:
        parts = [
            f"{_SESSION_COOKIE}={token}",
            "Path=/",
            "HttpOnly",
            "SameSite=Strict",
            f"Max-Age={_SESSION_TTL_SECONDS}",
        ]
        if _SESSION_COOKIE_SECURE:
            parts.append("Secure")
        return "; ".join(parts)

    def _redirect(self, location: str, status: int = 303) -> None:
        self.send_response(status)
        self.send_header("Location", location)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _serve_static(self, relative: str) -> None:
        if not relative or relative.endswith("/"):
            relative = "index.html"
        path = (STATIC_DIR / relative).resolve()
        if not str(path).startswith(str(STATIC_DIR.resolve())) or not path.exists():
            raise FileNotFoundError(relative)
        body = path.read_bytes()
        content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _serve_api(self, path: str, query: dict[str, list[str]]) -> None:
        def manual_refresh_blocked() -> bool:
            if _MANUAL_REFRESH_ENABLED:
                return False
            self._json(
                {
                    "error": (
                        "Manual refresh is disabled. The production refresh "
                        "runs automatically on the configured schedule."
                    )
                },
                status=403,
            )
            return True

        if path == "/api/chat/status":
            from .chat_service import chat_status

            self._json(chat_status())
            return
        if path == "/api/state":
            self._json(api_state())
            return
        if path == "/api/today":
            self._json(api_today())
            return
        if path == "/api/today/refresh":
            if manual_refresh_blocked():
                return
            self._json(api_today_refresh())
            return
        if path == "/api/today/full":
            self._json(api_today_full())
            return
        if path == "/api/production-refresh/status":
            self._json(api_full_refresh_status())
            return
        if path == "/api/production-refresh/refresh":
            if manual_refresh_blocked():
                return
            self._json(trigger_full_refresh("manual"))
            return
        if path == "/api/coins":
            self._json(api_coins(_query_value(query, "strategy", "home_run_retest_05")))
            return
        if path == "/api/days":
            self._json(api_days(_query_value(query, "strategy", "home_run_retest_05")))
            return
        if path == "/api/day":
            self._json(
                api_day(
                    strategy_id=_query_value(query, "strategy", "home_run_retest_05"),
                    date=_query_value(query, "date", ""),
                )
            )
            return
        if path == "/api/chart":
            self._json(
                api_chart(
                    strategy_id=_query_value(query, "strategy", "home_run_retest_05"),
                    coin=_query_value(query, "coin", ""),
                    trade_id=_query_value(query, "trade_id", ""),
                    bars=int(_query_value(query, "bars", "420")),
                )
            )
            return
        if path == "/api/screener/refresh":
            if manual_refresh_blocked():
                return
            self._json(
                api_screener_refresh(
                    venue=_query_value(query, "venue", "hyperliquid"),
                    lookback=int(_query_value(query, "lookback", "30")),
                    min_btc_move=float(_query_value(query, "min_btc_move", "0.005")),
                    top=int(_query_value(query, "top", "40")),
                )
            )
            return
        if path == "/api/screener":
            self._json(
                api_screener(
                    venue=_query_value(query, "venue", "hyperliquid"),
                    lookback=int(_query_value(query, "lookback", "30")),
                    min_btc_move=float(_query_value(query, "min_btc_move", "0.005")),
                    top=int(_query_value(query, "top", "40")),
                )
            )
            return
        if path == "/api/onchain":
            if _query_bool(query, "refresh", default=False) and manual_refresh_blocked():
                return
            self._json(
                api_onchain(
                    _query_value(query, "coin", ""),
                    refresh=_query_bool(query, "refresh", default=False),
                    chain=_query_value(query, "chain", ""),
                    token_address=_query_value(query, "address", ""),
                )
            )
            return
        if path == "/api/evidence":
            self._json(
                api_evidence(
                    strategy_id=_query_value(query, "strategy", ""),
                    coin=_query_value(query, "coin", ""),
                    setup_id=_query_value(query, "setup_id", ""),
                )
            )
            return
        if path == "/api/evidence/leaderboard":
            self._json(
                api_evidence_leaderboard(
                    strategy_id=_query_value(query, "strategy", ""),
                    limit=int(_query_value(query, "limit", "25")),
                )
            )
            return
        if path == "/api/evidence/refresh":
            if manual_refresh_blocked():
                return
            self._json(api_evidence_refresh(force=_query_bool(query, "force", default=False)))
            return
        if path == "/api/evidence/refresh/status":
            self._json(api_evidence_refresh_status())
            return
        if path == "/api/positioning/rankings":
            self._json(api_positioning_rankings())
            return
        if path == "/api/positioning/map":
            self._json(
                api_positioning_map(
                    coin=_query_value(query, "coin", ""),
                    days=int(_query_value(query, "days", "30")),
                )
            )
            return
        if path == "/api/positioning/flow":
            self._json(api_positioning_flow(coin=_query_value(query, "coin", "")))
            return
        if path == "/api/positioning/calibration":
            self._json(api_positioning_calibration())
            return
        if path == "/api/positioning/refresh":
            if manual_refresh_blocked():
                return
            self._json(api_positioning_refresh(kind=_query_value(query, "kind", "rank")))
            return
        if path == "/api/positioning/refresh/status":
            self._json(api_positioning_refresh_status())
            return
        raise FileNotFoundError(path)

    def _json(self, payload: object, status: int = 200) -> None:
        body = json.dumps(_json_clean(payload), separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def api_state() -> dict[str, object]:
    strategies = []
    for spec in STRATEGIES.values():
        available = spec.trades_path.exists()
        summary = _summary(load_strategy_trades(spec)) if available else _summary(pd.DataFrame())
        strategies.append(
            {
                "id": spec.strategy_id,
                "label": spec.label,
                "group": spec.group,
                "description": spec.description,
                "trades_path": str(spec.trades_path),
                "data_dir": str(spec.data_dir),
                "available": available,
                "summary": summary,
            }
        )
    strategies.append(
        {
            "id": ALL_ID,
            "label": "All strategies",
            "group": "Portfolio",
            "description": "Combined trades across every strategy.",
            "available": True,
            "summary": _summary(_combined_trades(ALL_ID)),
        }
    )
    return {
        "strategies": strategies,
        "default_strategy": "live_scan",
    }


def api_evidence(
    strategy_id: str = "",
    coin: str = "",
    setup_id: str = "",
) -> dict[str, object]:
    """Read the newest persisted evidence ledger for a terminal selection.

    Evidence remains optional: absent storage or a missing rating returns a
    stable unavailable payload rather than changing chart/scanner behavior.
    """
    try:
        from .evidence.api import EvidenceNotFound, EvidenceReadService, EvidenceServiceUnavailable
        from .evidence.storage import DEFAULT_EVIDENCE_DB

        if not DEFAULT_EVIDENCE_DB.exists():
            return _evidence_unavailable("Evidence storage has not been created yet.")
        if strategy_id == "live_scan" and not setup_id:
            current_subjects = _live_candidate_subjects()
            if not current_subjects:
                return _evidence_unavailable(
                    "No current live-scan candidates were found. The daily "
                    "production refresh will publish live evidence when setups appear."
                )
            if coin and coin != ALL_ID and coin not in current_subjects:
                return _evidence_unavailable(
                    f"{coin} is not in the current live-scan candidate set. "
                    "The daily production refresh publishes fresh live ratings."
                )
        service = EvidenceReadService(DEFAULT_EVIDENCE_DB)
        if setup_id:
            rating = service.rating(setup_id)
        else:
            selection_strategy = None if strategy_id == ALL_ID else strategy_id or None
            rating = service.latest_for_selection(
                strategy_id=selection_strategy,
                subject=coin or None,
            )
        # No staleness gate: the Evidence view is descriptive-only context (no
        # scan-bound probability), so persisted module reads are shown regardless
        # of exact alignment with the latest scan write. Freshness is conveyed by
        # the evaluated-at timestamp in the view, not by hiding the reads — the
        # old gate hid real findings behind a perpetual "refresh needed" nag
        # because the scan CSV is rewritten far more often than evidence is
        # collected.
        rating = _fail_closed_research_rating(rating)
        return {"schema_version": "evidence-selection/v1", "rating": rating}
    except EvidenceNotFound as exc:
        return _evidence_unavailable(str(exc))
    except EvidenceServiceUnavailable as exc:
        return {
            "schema_version": "evidence-selection/v1",
            "rating": {
                "schema_version": "evidence-rating/v1",
                "status": "error",
                "summary": str(exc),
                "findings": [],
            },
        }


def api_evidence_leaderboard(
    strategy_id: str = "",
    limit: int = 25,
) -> dict[str, object]:
    """Read ranked persisted evidence rows for the board view."""
    try:
        from .evidence.api import EvidenceReadService, EvidenceServiceUnavailable
        from .evidence.storage import DEFAULT_EVIDENCE_DB

        if not DEFAULT_EVIDENCE_DB.exists():
            return _evidence_leaderboard_unavailable("Evidence storage has not been created yet.")
        service = EvidenceReadService(DEFAULT_EVIDENCE_DB)
        selection_strategy = None if strategy_id in {"", ALL_ID} else strategy_id
        payload = service.leaderboard(strategy_id=selection_strategy, limit=limit)
        if strategy_id == "live_scan":
            current_subjects = _live_candidate_subjects()
            if not current_subjects:
                return {
                    **payload,
                    "explanation": (
                        "No current live-scan candidates were found. "
                        "The daily production refresh will publish live evidence when setups appear."
                    ),
                    "fail": [],
                    "run": [],
                    "count": 0,
                }
            fail = [
                row
                for row in payload.get("fail", [])
                if row.get("subject") in current_subjects
                and _live_evidence_is_current(row)
            ]
            run = [
                row
                for row in payload.get("run", [])
                if row.get("subject") in current_subjects
                and _live_evidence_is_current(row)
            ]
            return {**payload, "fail": fail, "run": run, "count": len(fail) + len(run)}
        return payload
    except EvidenceServiceUnavailable as exc:
        return _evidence_leaderboard_unavailable(str(exc))


def _evidence_leaderboard_unavailable(message: str) -> dict[str, object]:
    return {
        "schema_version": "evidence-leaderboard/v1",
        "status": "unavailable",
        "strategy_id": "ALL",
        "ranking_mode": "research_failure_score",
        "explanation": message,
        "fail": [],
        "run": [],
        "count": 0,
    }


def _evidence_unavailable(message: str) -> dict[str, object]:
    return {
        "schema_version": "evidence-selection/v1",
        "rating": {
            "schema_version": "evidence-rating/v1",
            "status": "unavailable",
            "probability_mode": "not_available",
            "summary": message,
            "findings": [],
        },
    }


def _fail_closed_research_rating(
    rating: dict[str, object],
) -> dict[str, object]:
    base_version = str(rating.get("base_calibration_version") or "")
    missing = {
        str(value)
        for value in (rating.get("missing") or [])
    }
    research_bootstrap = (
        base_version.startswith("ui-research-base-rate/")
        or "research_bootstrap" in missing
    )
    if not research_bootstrap:
        return rating
    findings: list[dict[str, object]] = []
    for raw in rating.get("findings") or []:
        if not isinstance(raw, dict):
            continue
        findings.append(
            {
                **raw,
                "calibration_status": (
                    "provisional"
                    if raw.get("status") in {"available", "partial"}
                    else raw.get("calibration_status")
                ),
                "log_likelihood_ratio": 0.0,
                "odds_multiplier": 1.0,
            }
        )
    return {
        **rating,
        "status": "unavailable",
        "probability_mode": "provisional",
        "verdict": "insufficient_evidence",
        "failure_probability": None,
        "base_log_odds": None,
        "evidence_log_likelihood_ratio": 0.0,
        "final_log_odds": None,
        "confidence": 0,
        "checks_calibrated": 0,
        "checks_contributing": 0,
        "group_adjustments": {},
        "findings": findings,
        "summary": (
            "Research evidence is available, but no compatible released "
            "production calibration exists for this setup."
        ),
    }


def _live_evidence_is_current(payload: dict[str, object]) -> bool:
    evaluated = pd.to_datetime(
        payload.get("evaluated_at"),
        utc=True,
        errors="coerce",
    )
    if pd.isna(evaluated):
        return False
    candidates_path = LIVE_REPORTS_DIR / "current_candidates.csv"
    if candidates_path.exists():
        scan_updated = datetime.fromtimestamp(
            candidates_path.stat().st_mtime,
            tz=timezone.utc,
        )
        # The live scan CSV can be rewritten shortly after evidence refresh
        # finishes without materially changing the candidate row. Keep a small
        # grace window so a report-write race does not hide fresh module reads.
        if evaluated.to_pydatetime() + timedelta(minutes=10) < scan_updated:
            return False
    maximum_age = timedelta(
        seconds=max(7_200, _EVIDENCE_COLLECTOR_INTERVAL_S * 3)
    )
    return datetime.now(timezone.utc) - evaluated.to_pydatetime() <= maximum_age


def _live_candidate_subjects() -> set[str]:
    trades = load_strategy_trades(STRATEGIES["live_scan"])
    if trades.empty or "coin" not in trades.columns:
        return set()
    if "invalidation_reason" in trades.columns:
        invalid = trades["invalidation_reason"].fillna("").astype(str).str.strip()
        trades = trades.loc[invalid.eq("")]
    return {str(value).strip() for value in trades["coin"] if str(value).strip()}


def _strategy_specs_for(strategy_id: str) -> list[StrategySpec]:
    if strategy_id == ALL_ID:
        return list(STRATEGIES.values())
    return [_strategy(strategy_id)]


def _combined_trades(strategy_id: str) -> pd.DataFrame:
    frames = []
    for spec in _strategy_specs_for(strategy_id):
        trades = load_strategy_trades(spec)
        if trades.empty:
            continue
        trades = trades.copy()
        trades["strategy_id"] = spec.strategy_id
        trades["strategy_label"] = spec.label
        frames.append(trades)
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


def _equity_curve(trades: pd.DataFrame) -> list[dict[str, object]]:
    if trades.empty or "net_r" not in trades.columns:
        return []
    data = trades.copy()
    sort_time = pd.to_datetime(data.get("exit_time"), utc=True, errors="coerce")
    sort_time = sort_time.fillna(pd.to_datetime(data.get("entry_time"), utc=True, errors="coerce"))
    data["_sort_time"] = sort_time
    data = data.sort_values("_sort_time")
    net = pd.to_numeric(data["net_r"], errors="coerce").fillna(0.0)
    cumulative = net.cumsum()
    points = []
    for (_, row), cum_value, net_value in zip(data.iterrows(), cumulative, net):
        points.append(
            {
                "time": _iso(row.get("_sort_time")),
                "cum_r": round(float(cum_value), 4),
                "net_r": round(float(net_value), 4),
                "coin": str(row.get("coin", "")),
                "strategy": str(row.get("strategy_label", "")),
            }
        )
    return points


def _breakdown(trades: pd.DataFrame, by: str) -> list[dict[str, object]]:
    column = "strategy_label" if by == "strategy" else "coin"
    if trades.empty or column not in trades.columns:
        return []
    rows = []
    for key, group in trades.groupby(column):
        summary = _summary(group)
        summary["name"] = str(key)
        rows.append(summary)
    rows.sort(key=lambda row: row.get("total_r", 0.0), reverse=True)
    return rows


def _api_chart_aggregate(strategy_id: str, coin: str) -> dict[str, object]:
    trades = _combined_trades(strategy_id)
    if coin and coin != ALL_ID and not trades.empty and "coin" in trades.columns:
        trades = trades[trades["coin"].astype(str).eq(coin)]
    by = "strategy" if strategy_id == ALL_ID else "coin"
    if strategy_id == ALL_ID:
        label, group = "All strategies", "Portfolio"
    else:
        spec = _strategy(strategy_id)
        label, group = spec.label, spec.group
    return {
        "mode": "aggregate",
        "strategy": {"id": strategy_id, "label": label, "group": group, "description": ""},
        "coin": coin or ALL_ID,
        "summary": _summary(trades),
        "equity": _equity_curve(trades),
        "breakdown": _breakdown(trades, by),
        "breakdown_by": by,
        "candles": [],
        "trades": [],
        "selected_trade": None,
        "smart_money": None,
    }


def api_coins(strategy_id: str) -> dict[str, object]:
    if strategy_id == ALL_ID:
        trades = _combined_trades(ALL_ID)
        trade_counts = trades["coin"].astype(str).value_counts() if not trades.empty and "coin" in trades.columns else pd.Series(dtype=int)
        candle_coins: set[str] = set()
    else:
        spec = _strategy(strategy_id)
        trades = load_strategy_trades(spec)
        trade_counts = trades["coin"].astype(str).value_counts() if not trades.empty and "coin" in trades.columns else pd.Series(dtype=int)
        candle_coins = set(available_coins("1d", spec.data_dir))
    rows = []
    for coin in sorted(candle_coins | set(trade_counts.index)):
        rows.append({"coin": coin, "trades": int(trade_counts.get(coin, 0))})
    rows.sort(key=lambda row: (-int(row["trades"]), str(row["coin"])))
    total = int(trade_counts.sum()) if not trade_counts.empty else 0
    rows.insert(0, {"coin": ALL_ID, "trades": total})
    return {"coins": rows, "default_coin": rows[1]["coin"] if len(rows) > 1 else ALL_ID}


def api_days(strategy_id: str) -> dict[str, object]:
    trades = _combined_trades(ALL_ID) if strategy_id == ALL_ID else load_strategy_trades(_strategy(strategy_id))
    if trades.empty or "signal_time" not in trades.columns:
        return {"days": [], "latest": ""}
    days = (
        pd.to_datetime(trades["signal_time"], utc=True, errors="coerce")
        .dropna()
        .dt.strftime("%Y-%m-%d")
        .drop_duplicates()
        .sort_values()
        .tolist()
    )
    return {"days": days, "latest": days[-1] if days else ""}


def api_day(strategy_id: str, date: str) -> dict[str, object]:
    trades = _combined_trades(ALL_ID) if strategy_id == ALL_ID else load_strategy_trades(_strategy(strategy_id))
    if trades.empty or "signal_time" not in trades.columns:
        return {"date": date, "setups": []}
    data = trades.copy()
    data["signal_day"] = pd.to_datetime(data["signal_time"], utc=True, errors="coerce").dt.strftime("%Y-%m-%d")
    if not date:
        date = str(data["signal_day"].dropna().max() or "")
    sort_columns = ["coin"] + (["entry_time"] if "entry_time" in data.columns else ["signal_time"])
    rows = data[data["signal_day"].eq(date)].sort_values(sort_columns)
    return {
        "date": date,
        "setups": [_trade_record(row) for _, row in rows.iterrows()],
    }


def api_chart(strategy_id: str, coin: str, trade_id: str = "", bars: int = 420) -> dict[str, object]:
    if strategy_id == ALL_ID or coin == ALL_ID:
        return _api_chart_aggregate(strategy_id, coin)
    spec = _strategy(strategy_id)
    trades = load_strategy_trades(spec)
    if not coin:
        coin = _default_coin(spec, trades)
    candles = _with_chart_indicators(load_candles(coin, "1d", spec.data_dir))
    coin_trades = _coin_trades(trades, coin)
    selected = _selected_trade(coin_trades, trade_id)
    candles = _chart_window(candles, selected, bars)
    candles = _attach_btc_close(candles, spec.data_dir)
    smart_money = None
    if strategy_id == "live_scan":
        from .nansen import load_smart_money_snapshot

        smart_money = _smart_money_payload(
            load_smart_money_snapshot(coin),
            include_markers=True,
        )
    return {
        "mode": "single",
        "strategy": {
            "id": spec.strategy_id,
            "label": spec.label,
            "description": spec.description,
            "group": spec.group,
        },
        "coin": coin,
        "summary": _summary(coin_trades),
        "candles": [_candle_record(row) for _, row in candles.iterrows()],
        "trades": [_trade_record(row) for _, row in coin_trades.iterrows()],
        "selected_trade": _trade_record(selected) if selected is not None else None,
        "smart_money": smart_money,
    }


def api_screener(
    venue: str = "hyperliquid",
    lookback: int = 30,
    min_btc_move: float = 0.005,
    top: int = 40,
) -> dict[str, object]:
    lookback, min_btc_move, top = _normalize_screener_inputs(lookback, min_btc_move, top)
    latest = _latest_hl_screener_csv()
    if latest is not None and venue.lower() in {"hyperliquid", "hl"}:
        return _api_screener_from_csv(latest, venue, lookback, min_btc_move, top)

    return _api_screener_from_candles(venue, lookback, min_btc_move, top)


def api_screener_refresh(
    venue: str = "hyperliquid",
    lookback: int = 30,
    min_btc_move: float = 0.005,
    top: int = 40,
) -> dict[str, object]:
    lookback, min_btc_move, top = _normalize_screener_inputs(lookback, min_btc_move, top)
    normalized = venue.lower().strip()
    if normalized not in {"hyperliquid", "hl"}:
        payload = _api_screener_from_candles(venue, lookback, min_btc_move, top)
        payload["refreshed"] = False
        payload["refresh_message"] = "Fresh CSV collection is only wired for Hyperliquid."
        return payload

    start = _time.time()
    with _screener_refresh_lock:
        _collect_hl_screener_candles(days=_LIVE_PULL_DAYS)
        path = _run_hl_strength_refresh(
            days=_HL_SCREENER_REFRESH_DAYS,
            console_rows=_HL_SCREENER_CONSOLE_ROWS,
        )
    payload = _api_screener_from_csv(path, venue, lookback, min_btc_move, top)
    payload["refreshed"] = True
    payload["collection_days"] = _HL_SCREENER_REFRESH_DAYS
    payload["refresh_duration_s"] = round(_time.time() - start, 2)
    payload["refresh_message"] = "Collected latest Hyperliquid data into the hl-screener CSV."
    return payload


def _normalize_screener_inputs(
    lookback: int,
    min_btc_move: float,
    top: int,
) -> tuple[int, float, int]:
    return (
        max(10, min(int(lookback), 120)),
        max(0.0, min(float(min_btc_move), 0.10)),
        max(5, min(int(top), 120)),
    )


def _run_hl_strength_refresh(days: int, console_rows: int) -> Path:
    script = PROJECT_ROOT / "hl-screener" / "hl_strength.py"
    if not script.exists():
        raise FileNotFoundError(str(script))

    before = _latest_hl_screener_csv()
    before_mtime = before.stat().st_mtime if before is not None else 0.0
    command = [
        sys.executable,
        script.name,
        "--source",
        "hyperliquid",
        "--interval",
        "1d",
        "--days",
        str(days),
        "--top",
        str(console_rows),
    ]
    completed = subprocess.run(
        command,
        cwd=script.parent,
        capture_output=True,
        text=True,
        timeout=15 * 60,
        check=False,
    )
    if completed.returncode != 0:
        detail = _tail_text("\n".join(part for part in [completed.stdout, completed.stderr] if part))
        raise RuntimeError(f"Hyperliquid screener refresh failed: {detail or completed.returncode}")

    latest = _latest_hl_screener_csv()
    if latest is None:
        raise RuntimeError("Hyperliquid screener refresh did not create a CSV.")
    if before is not None and latest == before and latest.stat().st_mtime <= before_mtime:
        raise RuntimeError("Hyperliquid screener refresh finished, but no newer CSV was produced.")
    return latest


def _collect_hl_screener_candles(days: int = _LIVE_PULL_DAYS) -> None:
    """Refresh the local Hyperliquid candle base used by the pressure map.

    The hl_strength CSV is a derived snapshot and may intentionally filter the
    universe. The map should cover the broader local HL candle universe, so the
    refresh button updates that raw base as well.
    """
    from . import cli

    args = argparse.Namespace(
        data_dir=LIVE_DATA_DIR,
        interval="1d",
        coins="all",
        days=max(1, int(days)),
        top=None,
        with_funding=False,
        sleep=0.02,
    )
    cli.cmd_collect(args)


def _tail_text(text: str, max_chars: int = 4000) -> str:
    clean = text.strip()
    if len(clean) <= max_chars:
        return clean
    return f"…{clean[-max_chars:]}"


def _api_screener_from_csv(
    path: Path,
    venue: str,
    lookback: int,
    min_btc_move: float,
    top: int,
) -> dict[str, object]:
    data = pd.read_csv(path)
    source_mtime = pd.Timestamp.fromtimestamp(path.stat().st_mtime, tz="UTC").isoformat()
    csv_all_rows = _screener_csv_records(data.sort_values("StrengthScore", ascending=False), len(data))
    all_rows = _map_rows_from_local_candles(venue, lookback, min_btc_move, csv_all_rows) or csv_all_rows
    leaders = _screener_csv_records(data.sort_values("StrengthScore", ascending=False), top)
    bid_in_bear = _screener_csv_records(data.sort_values("BidInBear", ascending=False), top)
    broken = _screener_csv_records(data.sort_values("BrokenScore", ascending=False), top)
    return {
        "source": "hl-screener",
        "source_path": str(path),
        "source_mtime": source_mtime,
        "venue": venue,
        "data_dir": str(path.parent),
        "lookback": lookback,
        "min_btc_move": min_btc_move,
        "as_of": source_mtime,
        "btc_down_days": None,
        "btc_up_days": None,
        "all": all_rows,
        "all_source": "local-candles" if len(all_rows) > len(csv_all_rows) else "hl-screener",
        "csv_count": len(csv_all_rows),
        "leaders": leaders,
        "bid_in_bear": bid_in_bear,
        "buy_pressure": bid_in_bear,
        "broken": broken,
        "weak_while_btc_up": broken,
    }


def _map_rows_from_local_candles(
    venue: str,
    lookback: int,
    min_btc_move: float,
    csv_rows: list[dict[str, object]],
) -> list[dict[str, object]]:
    """Build a broader map universe from local candles and enrich with CSV context.

    The CSV collector can be intentionally narrow because it requires liquidity
    and long overlapping history. The pressure map is more useful as a broad
    relative-pressure field, so it uses every locally available HL candle row
    that can be rated for the selected lookback.
    """
    if venue.lower().strip() not in {"hyperliquid", "hl"}:
        return []
    try:
        local = _api_screener_from_candles(venue, lookback, min_btc_move, top=5).get("all", [])
    except Exception:
        return []
    if not isinstance(local, list) or len(local) <= len(csv_rows):
        return []
    csv_by_coin = {str(row.get("coin", "")): row for row in csv_rows if row.get("coin")}
    enrich_keys = ["funding_mean", "funding_now", "oi_usd", "day_vol_usd", "oi_to_vol"]
    enriched: list[dict[str, object]] = []
    for row in local:
        coin = str(row.get("coin", ""))
        merged = dict(row)
        csv = csv_by_coin.get(coin)
        if csv:
            for key in enrich_keys:
                value = csv.get(key)
                if value is not None:
                    merged[key] = value
        enriched.append(merged)
    return enriched


def _api_screener_from_candles(
    venue: str,
    lookback: int,
    min_btc_move: float,
    top: int,
) -> dict[str, object]:
    data_dir = _screener_data_dir(venue)
    btc = _screener_base_frame(load_candles("BTC", "1d", data_dir), "BTC")
    if btc.empty:
        return {
            "source": "local-candles",
            "source_path": "",
            "source_mtime": "",
            "venue": venue,
            "data_dir": str(data_dir),
            "lookback": lookback,
            "min_btc_move": min_btc_move,
            "as_of": "",
            "btc_down_days": 0,
            "btc_up_days": 0,
            "all": [],
            "leaders": [],
            "bid_in_bear": [],
            "buy_pressure": [],
            "broken": [],
            "weak_while_btc_up": [],
        }

    rows = []
    for coin in available_coins("1d", data_dir):
        if coin == "BTC":
            continue
        frame = _screener_coin_frame(coin, data_dir, btc, lookback)
        if frame.empty:
            continue
        row = _screener_row(coin, frame, lookback, min_btc_move)
        if row:
            rows.append(row)

    leaders = sorted(rows, key=lambda row: row["StrengthScore"], reverse=True)[:top]
    bid_in_bear = sorted(rows, key=lambda row: row["BidInBear"], reverse=True)[:top]
    broken = sorted(rows, key=lambda row: row["BrokenScore"], reverse=True)[:top]
    all_rows = sorted(rows, key=lambda row: row["StrengthScore"], reverse=True)
    tail = btc.tail(lookback)
    return {
        "source": "local-candles",
        "source_path": "",
        "source_mtime": "",
        "venue": venue,
        "data_dir": str(data_dir),
        "lookback": lookback,
        "min_btc_move": min_btc_move,
        "as_of": _iso(btc.iloc[-1]["time"]),
        "btc_down_days": int((pd.to_numeric(tail["btc_ret"], errors="coerce") <= -min_btc_move).sum()),
        "btc_up_days": int((pd.to_numeric(tail["btc_ret"], errors="coerce") >= min_btc_move).sum()),
        "all": all_rows,
        "leaders": leaders,
        "bid_in_bear": bid_in_bear,
        "buy_pressure": bid_in_bear,
        "broken": broken,
        "weak_while_btc_up": broken,
    }


def _latest_hl_screener_csv() -> Path | None:
    if not HL_SCREENER_OUT_DIR.exists():
        return None
    paths = sorted(HL_SCREENER_OUT_DIR.glob("hl_strength_*.csv"), key=lambda path: path.stat().st_mtime)
    return paths[-1] if paths else None


def _screener_csv_records(data: pd.DataFrame, top: int) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for _, row in data.head(top).iterrows():
        rows.append(_screener_csv_record(row))
    return rows


def _screener_csv_record(row: pd.Series) -> dict[str, object]:
    record: dict[str, object] = {
        "rank": int(row.get("rank")) if not pd.isna(row.get("rank")) else None,
        "coin": "" if pd.isna(row.get("coin")) else str(row.get("coin")),
    }
    numeric_keys = [
        "up_cap",
        "dn_cap",
        "capture_spread",
        "up_beta",
        "dn_beta",
        "beta_asym",
        "rs_slope",
        "rs_change",
        "recov_part",
        "resilience",
        "corr_btc",
        "cur_dd",
        "vol_trend",
        "funding_mean",
        "funding_now",
        "oi_usd",
        "day_vol_usd",
        "oi_to_vol",
        "StrengthScore",
        "BidInBear",
        "BrokenScore",
    ]
    for key in numeric_keys:
        record[key] = _float(row.get(key))
    return record


def _screener_data_dir(venue: str) -> Path:
    normalized = venue.lower().strip()
    if normalized in {"hyperliquid", "hl"}:
        return PROJECT_ROOT / "data"
    if normalized in {"binance", "binance_futures", "futures"}:
        return PROJECT_ROOT / "data" / "binance_futures"
    raise ValueError(f"unknown screener venue: {venue}")


def _screener_base_frame(candles: pd.DataFrame, coin: str) -> pd.DataFrame:
    if candles.empty:
        return pd.DataFrame()
    data = prepare_ohlcv(candles)
    close = pd.to_numeric(data["close"], errors="coerce")
    return pd.DataFrame(
        {
            "time": pd.to_datetime(data["time"], utc=True, errors="coerce"),
            f"{coin.lower()}_close": close,
            f"{coin.lower()}_ret": close.pct_change(),
        }
    ).dropna(subset=["time", f"{coin.lower()}_close"])


def _screener_coin_frame(coin: str, data_dir: Path, btc: pd.DataFrame, lookback: int) -> pd.DataFrame:
    candles = load_candles(coin, "1d", data_dir)
    if candles.empty:
        return pd.DataFrame()
    data = prepare_ohlcv(candles)
    close = pd.to_numeric(data["close"], errors="coerce")
    frame = pd.DataFrame(
        {
            "time": pd.to_datetime(data["time"], utc=True, errors="coerce"),
            "close": close,
            "coin_ret": close.pct_change(),
            "volume": pd.to_numeric(data.get("volume", 0.0), errors="coerce"),
            "ma10": close.rolling(10).mean(),
            "ma20": close.rolling(20).mean(),
            "ret_7d": close.pct_change(7),
            "ret_30d": close.pct_change(30),
        }
    ).dropna(subset=["time", "close"])
    merged = pd.merge(btc, frame, on="time", how="inner").sort_values("time")
    return merged.tail(max(lookback + 35, lookback)).reset_index(drop=True)


def _screener_row(coin: str, frame: pd.DataFrame, lookback: int, min_btc_move: float) -> dict[str, object]:
    window = frame.tail(lookback).copy()
    if len(window) < 10:
        return {}
    btc_ret = pd.to_numeric(window["btc_ret"], errors="coerce")
    coin_ret = pd.to_numeric(window["coin_ret"], errors="coerce")
    down = window[btc_ret <= -min_btc_move]
    up = window[btc_ret >= min_btc_move]
    if len(down) < 2 and len(up) < 2:
        return {}
    latest = frame.iloc[-1]
    close = _float(latest.get("close")) or 0.0
    ma10 = _float(latest.get("ma10")) or close
    ma20 = _float(latest.get("ma20")) or close
    ret_7d = _float(latest.get("ret_7d")) or 0.0
    ret_30d = _float(latest.get("ret_30d")) or 0.0
    rs_slope = _simple_slope((frame.tail(lookback)["close"] / frame.tail(lookback)["btc_close"]).dropna())
    down_coin = _compound_return(down.get("coin_ret", pd.Series(dtype=float)))
    down_btc = _compound_return(down.get("btc_ret", pd.Series(dtype=float)))
    up_coin = _compound_return(up.get("coin_ret", pd.Series(dtype=float)))
    up_btc = _compound_return(up.get("btc_ret", pd.Series(dtype=float)))
    down_rel = down_coin - down_btc
    up_rel = up_coin - up_btc
    green_rate = float((pd.to_numeric(down.get("coin_ret", pd.Series(dtype=float)), errors="coerce") > 0).mean()) if len(down) else 0.0
    red_rate = float((pd.to_numeric(up.get("coin_ret", pd.Series(dtype=float)), errors="coerce") < 0).mean()) if len(up) else 0.0
    bid_score = (
        max(down_rel, 0.0) * 4.0
        + max(down_coin, 0.0) * 2.0
        + green_rate
        + max(ret_7d, 0.0)
        + max(close / ma10 - 1.0, 0.0)
    )
    broken_score = (
        max(-up_rel, 0.0) * 4.0
        + max(-up_coin, 0.0) * 2.0
        + red_rate
        + max(-ret_7d, 0.0)
        + max(ma10 / close - 1.0, 0.0)
    )
    strength_score = bid_score + max(up_rel, 0.0) * 1.5 + max(ret_30d, 0.0)
    return {
        "rank": None,
        "coin": coin,
        "up_cap": up_coin / up_btc if up_btc else None,
        "dn_cap": down_coin / down_btc if down_btc else None,
        "capture_spread": up_rel - down_rel,
        "rs_slope": rs_slope,
        "rs_change": _float((frame["close"] / frame["btc_close"]).iloc[-1] / (frame["close"] / frame["btc_close"]).iloc[0] - 1.0),
        "recov_part": up_coin / up_btc if up_btc else None,
        "resilience": down_coin,
        "cur_dd": close / pd.to_numeric(frame["close"], errors="coerce").max() - 1.0,
        "vol_trend": _volume_trend(frame.tail(lookback)),
        "funding_mean": None,
        "funding_now": None,
        "oi_usd": None,
        "day_vol_usd": None,
        "oi_to_vol": None,
        "StrengthScore": round(float(strength_score), 6),
        "BidInBear": round(float(bid_score), 6),
        "BrokenScore": round(float(broken_score), 6),
    }


def _compound_return(values: pd.Series) -> float:
    clean = pd.to_numeric(values, errors="coerce").dropna()
    if clean.empty:
        return 0.0
    return float((1.0 + clean).prod() - 1.0)


def _simple_slope(values: pd.Series) -> float | None:
    clean = pd.to_numeric(values, errors="coerce").dropna()
    if len(clean) < 5:
        return None
    normalized = clean / clean.iloc[0]
    x = pd.Series(range(len(normalized)), dtype=float)
    return _float(((x - x.mean()) * (normalized.reset_index(drop=True) - normalized.mean())).sum() / ((x - x.mean()) ** 2).sum())


def _volume_trend(frame: pd.DataFrame) -> float | None:
    volume = pd.to_numeric(frame.get("volume", pd.Series(dtype=float)), errors="coerce").dropna()
    if len(volume) < 8:
        return None
    half = len(volume) // 2
    early = volume.iloc[:half].mean()
    late = volume.iloc[half:].mean()
    if not early:
        return None
    return _float(late / early - 1.0)


def load_strategy_trades(spec: StrategySpec) -> pd.DataFrame:
    if not spec.trades_path.exists():
        return pd.DataFrame()
    trades = pd.read_csv(spec.trades_path)
    if trades.empty:
        return trades
    if "side" not in trades.columns:
        trades["side"] = "short"
    for column in ["signal_time", "entry_time", "exit_time", "partial_exit_time"]:
        if column in trades.columns:
            trades[column] = pd.to_datetime(trades[column], utc=True, errors="coerce")
    filtered = _filter_strategy_frame(trades, spec.source).copy()
    if "entry_time" in filtered.columns:
        filtered = filtered.sort_values("entry_time")
    filtered = filtered.reset_index(drop=True)
    filtered["trade_id"] = filtered.index.astype(str)
    return filtered


def _filter_strategy_frame(trades: pd.DataFrame, source: str) -> pd.DataFrame:
    if source == "home_run_filtered":
        return trades[
            trades["side"].astype(str).eq("short")
            & trades.get("regime", pd.Series("", index=trades.index)).astype(str).eq("bear")
            & (pd.to_numeric(trades.get("adr_pct", 0.0), errors="coerce") > 0.10)
            & (pd.to_numeric(trades.get("ret_30d", 0.0), errors="coerce") <= -0.20)
        ]
    if source == "home_run_baseline":
        return trades[
            trades["side"].astype(str).eq("short")
            & trades.get("regime", pd.Series("", index=trades.index)).astype(str).eq("bear")
        ]
    if source == "original_short_bear":
        return trades[
            trades["side"].astype(str).eq("short")
            & trades.get("regime", pd.Series("", index=trades.index)).astype(str).eq("bear")
        ]
    if source == "loss_control_home_retest_05":
        return _loss_control_filter(trades, "home_run_short_weak_bear", "retest_entry_0.5r_within_3b")
    if source == "loss_control_strict_10ma_pilot":
        return _loss_control_filter(trades, "strict_filtered_10ma_fail", "pilot_half_confirm_1r_by_3b")
    if source == "live_scan":
        if "invalidation_reason" in trades.columns:
            trades = trades[
                trades["invalidation_reason"].isna()
                | trades["invalidation_reason"].astype(str).str.len().eq(0)
            ]
        return trades
    return trades


def _loss_control_filter(trades: pd.DataFrame, baseline_id: str, rule_id: str) -> pd.DataFrame:
    mask = trades.get("baseline_id", pd.Series("", index=trades.index)).astype(str).eq(baseline_id)
    mask &= trades.get("rule_id", pd.Series("", index=trades.index)).astype(str).eq(rule_id)
    if "count_trade" in trades.columns:
        mask &= trades["count_trade"].astype(str).str.lower().isin({"true", "1"})
    return trades[mask]


def _with_chart_indicators(candles: pd.DataFrame) -> pd.DataFrame:
    if candles.empty:
        return candles
    data = prepare_ohlcv(candles)
    close = pd.to_numeric(data["close"], errors="coerce")
    for window in [10, 20, 50]:
        data[f"ma{window}"] = close.rolling(window).mean()
    return data


def _attach_btc_close(candles: pd.DataFrame, data_dir: Path) -> pd.DataFrame:
    """Align BTC daily closes onto each coin candle by calendar day.

    The frontend renders this as a normalized reference line (not price-scaled)
    so BTC's up/down moves can be read against the coin's own candles.
    """
    if candles.empty:
        return candles
    candles = candles.copy()
    btc = load_candles("BTC", "1d", data_dir)
    if btc.empty:
        candles["btc_close"] = None
        candles["btc_ma50"] = None
        return candles
    btc = prepare_ohlcv(btc)
    btc_close = pd.to_numeric(btc["close"], errors="coerce")
    btc["btc_ma50"] = btc_close.rolling(50).mean()
    btc_days = pd.to_datetime(btc["time"], utc=True, errors="coerce").dt.strftime("%Y-%m-%d")
    btc_map = (
        btc_close
        .groupby(btc_days)
        .last()
    )
    btc_ma50_map = btc["btc_ma50"].groupby(btc_days).last()
    coin_days = pd.to_datetime(candles["time"], utc=True, errors="coerce").dt.strftime("%Y-%m-%d")
    candles["btc_close"] = coin_days.map(btc_map).to_numpy()
    candles["btc_ma50"] = coin_days.map(btc_ma50_map).to_numpy()
    return candles


def _chart_window(candles: pd.DataFrame, selected: pd.Series | None, bars: int) -> pd.DataFrame:
    if candles.empty:
        return candles
    bars = max(80, min(bars, 2500))
    center_time = selected.get("entry_time") if selected is not None and "entry_time" in selected.index else None
    if center_time is None or pd.isna(center_time):
        center_time = selected.get("signal_time") if selected is not None and "signal_time" in selected.index else None
    if selected is None or center_time is None or pd.isna(center_time):
        return candles.tail(bars).reset_index(drop=True)
    times = pd.to_datetime(candles["time"], utc=True, errors="coerce")
    entry = pd.Timestamp(center_time)
    matches = times[times >= entry]
    if matches.empty:
        return candles.tail(bars).reset_index(drop=True)
    center = int(matches.index[0])
    start = max(0, center - int(bars * 0.42))
    end = min(len(candles), start + bars)
    start = max(0, end - bars)
    return candles.iloc[start:end].reset_index(drop=True)


def _coin_trades(trades: pd.DataFrame, coin: str) -> pd.DataFrame:
    if trades.empty or "coin" not in trades.columns:
        return pd.DataFrame()
    rows = trades[trades["coin"].astype(str).eq(coin)].copy()
    sort_column = "entry_time" if "entry_time" in rows.columns else "signal_time" if "signal_time" in rows.columns else None
    if sort_column:
        rows = rows.sort_values(sort_column)
    return rows.reset_index(drop=True)


def _selected_trade(trades: pd.DataFrame, trade_id: str) -> pd.Series | None:
    if trades.empty:
        return None
    if trade_id:
        match = trades[trades.get("trade_id", pd.Series("", index=trades.index)).astype(str).eq(str(trade_id))]
        if not match.empty:
            return match.iloc[0]
    return trades.iloc[-1]


def _default_coin(spec: StrategySpec, trades: pd.DataFrame) -> str:
    if not trades.empty and "coin" in trades.columns:
        counts = trades["coin"].astype(str).value_counts()
        if not counts.empty:
            return str(counts.index[0])
    coins = available_coins("1d", spec.data_dir)
    return coins[0] if coins else ""


def _summary(trades: pd.DataFrame) -> dict[str, object]:
    if trades.empty or "net_r" not in trades.columns:
        return {
            "trades": 0,
            "win_rate": 0.0,
            "total_r": 0.0,
            "expectancy_r": 0.0,
            "profit_factor": 0.0,
            "max_drawdown_r": 0.0,
            **empty_ev_breakdown(),
        }
    net = pd.to_numeric(trades["net_r"], errors="coerce").fillna(0.0)
    wins = net[net > 0]
    losses = net[net < 0]
    gross_profit = float(wins.sum())
    gross_loss = abs(float(losses.sum()))
    cumulative = net.cumsum()
    drawdown = cumulative - cumulative.cummax()
    return {
        "trades": int(len(trades)),
        "win_rate": round(float((net > 0).mean()), 4),
        "total_r": round(float(net.sum()), 4),
        "expectancy_r": round(float(net.mean()), 4),
        "median_r": round(float(net.median()), 4),
        "avg_win_r": round(float(wins.mean()), 4) if not wins.empty else 0.0,
        "avg_loss_r": round(float(losses.mean()), 4) if not losses.empty else 0.0,
        "profit_factor": round(gross_profit / gross_loss, 4) if gross_loss > 0 else 0.0,
        "max_drawdown_r": round(abs(float(drawdown.min())), 4),
        **ev_breakdown(net),
    }


def _candle_record(row: pd.Series) -> dict[str, object]:
    return {
        "time": _iso(row.get("time")),
        "open": _float(row.get("open")),
        "high": _float(row.get("high")),
        "low": _float(row.get("low")),
        "close": _float(row.get("close")),
        "volume": _float(row.get("volume")),
        "ma10": _float(row.get("ma10")),
        "ma20": _float(row.get("ma20")),
        "ma50": _float(row.get("ma50")),
        "btc_close": _float(row.get("btc_close")),
        "btc_ma50": _float(row.get("btc_ma50")),
    }


def _trade_record(row: pd.Series | None) -> dict[str, object]:
    if row is None:
        return {}
    keys = [
        "trade_id",
        "coin",
        "side",
        "signal_time",
        "entry_time",
        "exit_time",
        "entry",
        "trigger",
        "stop",
        "target",
        "risk_reward",
        "exit",
        "exit_reason",
        "net_r",
        "gross_r",
        "risk_pct",
        "setup_score",
        "liquidity_score",
        "funding",
        "adr_pct",
        "ret_7d",
        "ret_30d",
        "ret_90d",
        "regime",
        "invalidation_reason",
        "rule_id",
        "baseline_id",
        "partial_exit_time",
        "partial_exit",
        "partial_fraction",
        "mfe_r",
        "mae_r",
    ]
    record: dict[str, object] = {}
    for key in keys:
        if key in row.index:
            value = row.get(key)
            if key.endswith("_time"):
                record[key] = _iso(value)
            elif key in {"coin", "side", "exit_reason", "regime", "rule_id", "baseline_id", "trade_id", "invalidation_reason"}:
                record[key] = "" if pd.isna(value) else str(value)
            else:
                record[key] = _float(value)
    return record


def _strategy(strategy_id: str) -> StrategySpec:
    if strategy_id not in STRATEGIES:
        raise ValueError(f"unknown strategy: {strategy_id}")
    return STRATEGIES[strategy_id]


def _query_value(query: dict[str, list[str]], key: str, default: str) -> str:
    values = query.get(key)
    return values[0] if values else default


def _query_bool(query: dict[str, list[str]], key: str, default: bool = False) -> bool:
    value = _query_value(query, key, "1" if default else "0").strip().lower()
    return value in {"1", "true", "yes", "y", "on"}


def _iso(value: object) -> str:
    if value is None or pd.isna(value):
        return ""
    return pd.Timestamp(value).isoformat()


def _float(value: object) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if pd.isna(number):
        return None
    return number


def _json_clean(value: object) -> object:
    if isinstance(value, dict):
        return {str(key): _json_clean(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_clean(item) for item in value]
    if isinstance(value, tuple):
        return [_json_clean(item) for item in value]
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if pd.isna(value) if not isinstance(value, (dict, list, tuple, str)) else False:
        return None
    return value

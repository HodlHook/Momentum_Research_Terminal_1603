"""Resolve scanner symbols to on-chain token contracts for the Nansen panel.

The on-chain page is allowlist-gated: it only analyzes tokens we can point at a
real `(chain, contract address)`. Most Hyperliquid perps are native Layer-1
coins (BTC, DOT, ADA, XLM, ZEC, …) that have no token contract to analyze, so a
blind "every scan symbol" approach would either miss them or — worse — resolve
them to a thin bridged wrapper and show meaningless holder data.

This module turns the daily scan set into a clean allowlist using CoinGecko as
the reference:

1. Pick the canonical CoinGecko id per symbol by market-cap rank (avoids the
   scam token that squats a ticker).
2. Drop anything that is the *native coin of a chain* (`/asset_platforms`
   `native_coin_id`) — that is a base asset, not a token.
3. From the coin's `platforms` map, take the first contract on a Nansen-
   supported chain, in a fixed preference order.

Everything is cached to disk and fail-open: if CoinGecko is unreachable we keep
the last known resolution and the manual `tokens.json` allowlist is untouched.
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

# CoinGecko platform key -> the chain string Nansen Token God Mode expects.
# Only chains we are confident Nansen indexes; unmapped platforms are ignored so
# we never hand Nansen a chain it cannot resolve. Order is the preference used
# when a token is deployed on several chains (deepest liquidity first).
_CHAIN_PREFERENCE: tuple[tuple[str, str], ...] = (
    ("ethereum", "ethereum"),
    ("solana", "solana"),
    ("base", "base"),
    ("arbitrum-one", "arbitrum"),
    ("optimistic-ethereum", "optimism"),
    ("polygon-pos", "polygon"),
    ("binance-smart-chain", "bnb"),
    ("avalanche", "avalanche"),
)

_CG_BASE = "https://api.coingecko.com/api/v3"
_REFERENCE_TTL_SECONDS = 24 * 60 * 60
_RESOLVE_TTL_SECONDS = 7 * 24 * 60 * 60


def _now() -> float:
    return time.time()


def _iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read_json(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return payload if isinstance(payload, dict) else {}


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    tmp.replace(path)


def _cg_get(endpoint: str, params: dict[str, Any] | None = None) -> Any:
    """GET a CoinGecko endpoint, backing off through the free tier's 429s."""
    last_error: Exception | None = None
    for attempt in range(5):
        try:
            response = requests.get(f"{_CG_BASE}{endpoint}", params=params or {}, timeout=30)
            if response.status_code == 429:
                retry_after = response.headers.get("Retry-After")
                wait = float(retry_after) if retry_after and retry_after.isdigit() else 8.0 * (attempt + 1)
                time.sleep(min(wait, 30.0))
                last_error = RuntimeError("coingecko 429")
                continue
            response.raise_for_status()
            return response.json()
        except requests.RequestException as exc:
            last_error = exc
            time.sleep(3.0 * (attempt + 1))
    raise RuntimeError(f"coingecko request failed: {endpoint}: {last_error}")


def _fetch_reference() -> dict[str, Any]:
    """Fetch the three CoinGecko datasets the resolver needs.

    Raises on network/parse failure so the caller can fall back to cache.
    """
    natives: set[str] = set()
    for platform in _cg_get("/asset_platforms"):
        if isinstance(platform, dict) and platform.get("native_coin_id"):
            natives.add(str(platform["native_coin_id"]))

    # Canonical id per symbol: first seen in market-cap-descending order wins.
    # Top 500 covers the large-cap perps a momentum scanner surfaces.
    canonical: dict[str, str] = {}
    for page in (1, 2):
        rows = _cg_get(
            "/coins/markets",
            {"vs_currency": "usd", "order": "market_cap_desc", "per_page": 250, "page": page},
        )
        if not isinstance(rows, list) or not rows:
            break
        for row in rows:
            if not isinstance(row, dict):
                continue
            symbol = str(row.get("symbol") or "").strip().upper()
            coin_id = str(row.get("id") or "").strip()
            if symbol and coin_id and symbol not in canonical:
                canonical[symbol] = coin_id
        time.sleep(2.0)

    platforms: dict[str, dict[str, str]] = {}
    for coin in _cg_get("/coins/list", {"include_platform": "true"}):
        if not isinstance(coin, dict):
            continue
        coin_id = str(coin.get("id") or "").strip()
        plats = coin.get("platforms")
        if coin_id and isinstance(plats, dict):
            platforms[coin_id] = {
                str(k): str(v) for k, v in plats.items() if k and v
            }

    return {
        "fetched_at": _iso(),
        "fetched_at_ts": _now(),
        "native_coin_ids": sorted(natives),
        "canonical_ids": canonical,
        "platforms": platforms,
    }


def _load_reference(cache_path: Path, *, force: bool = False) -> dict[str, Any] | None:
    cached = _read_json(cache_path)
    fresh = (
        not force
        and cached
        and (_now() - float(cached.get("fetched_at_ts") or 0)) < _REFERENCE_TTL_SECONDS
    )
    if fresh:
        return cached
    try:
        reference = _fetch_reference()
    except Exception:  # network/parse failure — fall back to whatever we cached
        return cached or None
    _write_json(cache_path, reference)
    return reference


def resolve_symbol(symbol: str, reference: dict[str, Any]) -> dict[str, Any] | None:
    """Resolve one ticker to `{chain, token_address, coingecko_id}` or None.

    Returns None (with no side effects) when the symbol is a native base asset
    or has no contract on a Nansen-supported chain.
    """
    sym = str(symbol or "").strip().upper()
    if not sym:
        return None
    coin_id = (reference.get("canonical_ids") or {}).get(sym)
    if not coin_id:
        return None
    if coin_id in set(reference.get("native_coin_ids") or []):
        return None  # base asset (owns a chain) — nothing to analyze on-chain
    plats = (reference.get("platforms") or {}).get(coin_id) or {}
    for cg_key, nansen_chain in _CHAIN_PREFERENCE:
        address = plats.get(cg_key)
        if address:
            return {
                "chain": nansen_chain,
                "token_address": address,
                "coingecko_id": coin_id,
            }
    return None


def sync_allowlist(
    symbols: list[str],
    *,
    registry_dir: Path,
    force: bool = False,
) -> dict[str, Any]:
    """Resolve `symbols` and persist results to `resolved.json`.

    Only symbols not already resolved/skipped (or past the resolve TTL, or when
    ``force``) trigger work. Never raises: on any failure it leaves the existing
    resolved store in place.
    """
    resolved_path = registry_dir / "resolved.json"
    store = _read_json(resolved_path)
    resolved: dict[str, Any] = dict(store.get("resolved") or {})
    skipped: dict[str, Any] = dict(store.get("skipped") or {})

    wanted = {str(s).strip().upper() for s in symbols if str(s).strip()}
    if not force:
        def _fresh(entry: Any) -> bool:
            return (
                isinstance(entry, dict)
                and (_now() - float(entry.get("resolved_at_ts") or 0)) < _RESOLVE_TTL_SECONDS
            )

        pending = {s for s in wanted if not (_fresh(resolved.get(s)) or _fresh(skipped.get(s)))}
    else:
        pending = set(wanted)

    if not pending:
        return {"resolved": len(resolved), "skipped": len(skipped), "changed": 0, "checked": 0}

    reference = _load_reference(registry_dir / "_cg_reference.json", force=force)
    if not reference:
        return {"resolved": len(resolved), "skipped": len(skipped), "changed": 0, "checked": 0, "error": "coingecko_unavailable"}

    changed = 0
    for sym in sorted(pending):
        hit = resolve_symbol(sym, reference)
        stamp = {"resolved_at": _iso(), "resolved_at_ts": _now()}
        if hit:
            resolved[sym] = {**hit, **stamp}
            skipped.pop(sym, None)
        else:
            skipped[sym] = {"reason": "no on-chain contract on a supported chain", **stamp}
            resolved.pop(sym, None)
        changed += 1

    _write_json(
        resolved_path,
        {
            "schema_version": "qualla-onchain-resolved/v1",
            "updated_at": _iso(),
            "resolved": resolved,
            "skipped": skipped,
        },
    )
    return {"resolved": len(resolved), "skipped": len(skipped), "changed": changed, "checked": len(pending)}


def load_resolved_tokens(registry_dir: Path) -> dict[str, dict[str, str]]:
    """Return `{SYMBOL: {chain, token_address}}` for auto-resolved tokens."""
    store = _read_json(registry_dir / "resolved.json")
    out: dict[str, dict[str, str]] = {}
    for symbol, entry in (store.get("resolved") or {}).items():
        if isinstance(entry, dict) and entry.get("chain") and entry.get("token_address"):
            out[str(symbol).strip().upper()] = {
                "chain": str(entry["chain"]),
                "token_address": str(entry["token_address"]),
            }
    return out

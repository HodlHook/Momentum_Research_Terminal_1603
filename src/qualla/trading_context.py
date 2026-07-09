from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from . import ui_server


SCHEMA_PREFIX = "qualla-context"
STRATEGY_MARKDOWN = ui_server.STATIC_DIR / "strategy.md"
_SNAPSHOT_SEEDED = False


def _ensure_disk_snapshot() -> None:
    global _SNAPSHOT_SEEDED
    if _SNAPSHOT_SEEDED:
        return
    ui_server._seed_live_from_disk()
    _SNAPSHOT_SEEDED = True


def _generated_at() -> str:
    return datetime.now(timezone.utc).isoformat()


def _find_coin(rows: Iterable[dict[str, Any]], coin: str) -> dict[str, Any] | None:
    wanted = str(coin or "").strip().casefold()
    if not wanted:
        return None
    return next(
        (row for row in rows if str(row.get("coin") or "").strip().casefold() == wanted),
        None,
    )


def _compact_hl(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        return None
    return {
        "label": value.get("label"),
        "score": value.get("score"),
        "percentile": value.get("pct"),
        "summary": value.get("text"),
        "scores": value.get("scores") or {},
        "percentiles": value.get("pcts") or {},
    }


def _compact_evidence(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        return None
    return {
        "setup_id": value.get("setup_id"),
        "reading": value.get("reading"),
        "research_score": value.get("research_score"),
        "certainty": value.get("certainty"),
        "summary": value.get("summary"),
        "drivers": list(value.get("drivers") or [])[:3],
        "contradictions": list(value.get("contradictions") or [])[:3],
    }


def _compact_smart_money(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        return None
    return {
        "status": value.get("status"),
        "fetched_at": value.get("fetched_at"),
        "window_hours": value.get("window_hours"),
        "dominant": value.get("dominant"),
        "buy_value_usd": value.get("buy_value_usd"),
        "sell_value_usd": value.get("sell_value_usd"),
        "gross_value_usd": value.get("gross_value_usd"),
        "net_value_usd": value.get("net_value_usd"),
        "trade_count": value.get("trade_count"),
        "trader_count": value.get("trader_count"),
        "exact_trades": list(value.get("markers") or [])[:12],
    }


def _compact_candidate(row: dict[str, Any]) -> dict[str, Any]:
    fields = [
        "coin",
        "side",
        "signal_time",
        "regime",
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
        "market_cap_bucket",
    ]
    compact = {key: row.get(key) for key in fields}
    compact["hl_screener"] = _compact_hl(row.get("hl"))
    compact["smart_money"] = _compact_smart_money(row.get("smart_money"))
    compact["evidence"] = _compact_evidence(row.get("evidence"))
    return compact


def today_context(limit: int = 25) -> dict[str, Any]:
    bounded_limit = max(1, min(int(limit), 100))
    _ensure_disk_snapshot()
    payload = ui_server.api_today_full(refresh=False)
    candidates = [_compact_candidate(row) for row in payload.get("candidates", [])]
    return {
        "schema_version": f"{SCHEMA_PREFIX}.today/v1",
        "generated_at": _generated_at(),
        "status": "refreshing" if payload.get("refreshing") else "ready",
        "data_through": payload.get("data_through"),
        "scanned_at": payload.get("computed_at"),
        "source": "hyperliquid-local-candles+persisted-smart-money",
        "error": payload.get("error"),
        "total_count": len(candidates),
        "returned_count": min(len(candidates), bounded_limit),
        "setups": candidates[:bounded_limit],
        "interpretation": (
            "Setup score describes pattern quality. Relative pressure, Smart Money "
            "flow, and evidence are separate reads; none is permission to trade."
        ),
    }


def chart_levels_context(coin: str, strategy_id: str = "live_scan") -> dict[str, Any]:
    available = ui_server.api_coins(strategy_id).get("coins", [])
    match = _find_coin(available, coin)
    if match is None:
        return {
            "schema_version": f"{SCHEMA_PREFIX}.chart-levels/v1",
            "generated_at": _generated_at(),
            "status": "not_found",
            "strategy_id": strategy_id,
            "coin": coin,
            "message": "No local candle or setup record is available for this selection.",
        }
    canonical_coin = str(match.get("coin"))
    payload = ui_server.api_chart(strategy_id, canonical_coin, bars=420)
    selected = payload.get("selected_trade") or {}
    candles = payload.get("candles") or []
    return {
        "schema_version": f"{SCHEMA_PREFIX}.chart-levels/v1",
        "generated_at": _generated_at(),
        "status": "available" if candles else "no_candles",
        "strategy_id": strategy_id,
        "strategy_label": (payload.get("strategy") or {}).get("label"),
        "coin": canonical_coin,
        "side": selected.get("side"),
        "signal_time": selected.get("signal_time"),
        "levels": {
            "trigger": selected.get("trigger") or selected.get("entry"),
            "stop": selected.get("stop"),
            "target": selected.get("target"),
            "risk_reward": selected.get("risk_reward"),
        },
        "setup": {
            "setup_score": selected.get("setup_score"),
            "liquidity_score": selected.get("liquidity_score"),
            "regime": selected.get("regime"),
        },
        "candles": {
            "count": len(candles),
            "from": candles[0].get("time") if candles else None,
            "through": candles[-1].get("time") if candles else None,
        },
        "smart_money": _compact_smart_money(payload.get("smart_money")),
    }


def screener_context(coin: str, lookback: int = 30) -> dict[str, Any]:
    bounded_lookback = max(10, min(int(lookback), 120))
    payload = ui_server.api_screener(
        venue="hyperliquid",
        lookback=bounded_lookback,
        top=250,
    )
    row = _find_coin(payload.get("all", []), coin)
    reads = ui_server._hl_reads()
    read = next(
        (
            value
            for key, value in reads.items()
            if str(key).strip().casefold() == str(coin).strip().casefold()
        ),
        None,
    )
    if row is None:
        return {
            "schema_version": f"{SCHEMA_PREFIX}.screener/v1",
            "generated_at": _generated_at(),
            "status": "not_found",
            "coin": coin,
            "lookback": bounded_lookback,
            "as_of": payload.get("as_of"),
            "message": "Coin is not present in the current Hyperliquid screener universe.",
        }
    metric_keys = [
        "rank",
        "StrengthScore",
        "BidInBear",
        "BrokenScore",
        "up_cap",
        "dn_cap",
        "capture_spread",
        "recov_part",
        "resilience",
        "rs_slope",
        "cur_dd",
        "vol_trend",
        "funding_mean",
        "funding_now",
        "oi_usd",
        "day_vol_usd",
        "oi_to_vol",
    ]
    return {
        "schema_version": f"{SCHEMA_PREFIX}.screener/v1",
        "generated_at": _generated_at(),
        "status": "available",
        "coin": row.get("coin"),
        "venue": payload.get("venue"),
        "source": payload.get("source"),
        "as_of": payload.get("as_of"),
        "lookback": bounded_lookback,
        "read": _compact_hl(read),
        "metrics": {key: row.get(key) for key in metric_keys},
    }


def evidence_context(coin: str, strategy_id: str = "live_scan") -> dict[str, Any]:
    payload = ui_server.api_evidence(strategy_id=strategy_id, coin=coin)
    rating = payload.get("rating") or {}
    findings = sorted(
        list(rating.get("findings") or []),
        key=lambda row: abs(float(row.get("log_likelihood_ratio") or 0.0)),
        reverse=True,
    )
    modules = []
    for finding in findings:
        modules.append(
            {
                "module_id": finding.get("module_id"),
                "module_name": finding.get("module_name"),
                "status": finding.get("status"),
                "verdict": finding.get("verdict"),
                "summary": finding.get("summary"),
                "log_likelihood_ratio": finding.get("log_likelihood_ratio"),
                "confidence": finding.get("confidence"),
                "data_quality": (finding.get("data_quality") or {}).get("score")
                if isinstance(finding.get("data_quality"), dict)
                else finding.get("data_quality"),
                "drivers": list(finding.get("drivers") or [])[:3],
                "contradictions": list(finding.get("contradictions") or [])[:3],
                "missing": list(finding.get("missing") or [])[:3],
            }
        )
    return {
        "schema_version": f"{SCHEMA_PREFIX}.evidence/v1",
        "generated_at": _generated_at(),
        "status": rating.get("status", "unavailable"),
        "strategy_id": strategy_id,
        "coin": rating.get("subject") or coin,
        "setup_id": rating.get("setup_id"),
        "evaluated_at": rating.get("evaluated_at"),
        "verdict": rating.get("verdict"),
        "summary": rating.get("summary"),
        "probability": {
            "mode": rating.get("probability_mode"),
            "failure": rating.get("failure_probability"),
            "base_failure": rating.get("base_failure_probability"),
            "three_r": rating.get("probability_3r"),
            "stop_first": rating.get("stop_first_probability"),
        },
        "confidence": rating.get("confidence"),
        "expected_r": rating.get("expected_r"),
        "checks": {
            "eligible": rating.get("checks_eligible"),
            "available": rating.get("checks_available"),
            "calibrated": rating.get("checks_calibrated"),
            "contributing": rating.get("checks_contributing"),
        },
        "modules": modules,
    }


def coin_context(coin: str) -> dict[str, Any]:
    today = today_context(limit=100)
    setup = _find_coin(today.get("setups", []), coin)
    canonical_coin = str(setup.get("coin")) if setup else str(coin)
    return {
        "schema_version": f"{SCHEMA_PREFIX}.coin/v1",
        "generated_at": _generated_at(),
        "status": "current_setup" if setup else "not_in_today_scan",
        "coin": canonical_coin,
        "setup": setup,
        "chart": chart_levels_context(canonical_coin),
        "screener": screener_context(canonical_coin),
        "evidence": evidence_context(canonical_coin),
        "decision_order": [
            "Confirm trigger, stop, target, and liquidity.",
            "Read relative pressure versus BTC.",
            "Check whether labeled Smart Money flow confirms or contradicts the setup.",
            "Challenge the setup with evidence drivers and contradictions.",
            "Inspect the chart before sizing.",
        ],
    }


def strategy_context() -> dict[str, Any]:
    state = ui_server.api_state()
    strategies = []
    for row in state.get("strategies", []):
        summary = row.get("summary") or {}
        strategies.append(
            {
                "id": row.get("id"),
                "label": row.get("label"),
                "group": row.get("group"),
                "description": row.get("description"),
                "available": row.get("available"),
                "performance": {
                    "trades": summary.get("trades"),
                    "win_rate": summary.get("win_rate"),
                    "total_r": summary.get("total_r"),
                    "profit_factor": summary.get("profit_factor"),
                    "adjusted_ev_r": summary.get("adjusted_ev_r"),
                    "ev_verdict": summary.get("ev_verdict"),
                },
            }
        )
    return {
        "schema_version": f"{SCHEMA_PREFIX}.strategy/v1",
        "generated_at": _generated_at(),
        "default_strategy": state.get("default_strategy"),
        "strategies": strategies,
        "narrative_markdown": read_strategy_markdown(),
    }


def read_strategy_markdown(path: Path = STRATEGY_MARKDOWN) -> str:
    return path.read_text(encoding="utf-8")

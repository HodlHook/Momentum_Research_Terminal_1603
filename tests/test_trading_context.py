from __future__ import annotations

import asyncio

from qualla import trading_context
from qualla.mcp_server import mcp


def test_today_context_has_versioned_compact_shape(monkeypatch) -> None:
    monkeypatch.setattr(trading_context, "_ensure_disk_snapshot", lambda: None)
    monkeypatch.setattr(
        trading_context.ui_server,
        "api_today_full",
        lambda *, refresh: {
            "candidates": [
                {
                    "coin": "SOL",
                    "side": "long",
                    "setup_score": 72.5,
                    "trigger": 150.0,
                    "stop": 140.0,
                    "target": 180.0,
                    "hl": {"label": "Leader", "pct": 0.95},
                    "smart_money": {
                        "status": "available",
                        "dominant": "buying",
                        "net_value_usd": 125000,
                        "trade_count": 4,
                        "trader_count": 2,
                    },
                    "evidence": {
                        "reading": "hold_or_pump",
                        "certainty": 0.78,
                        "drivers": ["Relative strength is rising."],
                    },
                },
                {"coin": "DOGE", "side": "short", "hl": None, "evidence": None},
            ],
            "refreshing": False,
            "data_through": "2026-06-29T00:00:00+00:00",
            "computed_at": "2026-06-29T12:00:00+00:00",
            "error": None,
        },
    )

    payload = trading_context.today_context(limit=1)

    assert payload["schema_version"] == "qualla-context.today/v1"
    assert payload["total_count"] == 2
    assert payload["returned_count"] == 1
    assert payload["setups"][0]["coin"] == "SOL"
    assert payload["setups"][0]["hl_screener"]["label"] == "Leader"
    assert payload["setups"][0]["smart_money"]["dominant"] == "buying"
    assert payload["setups"][0]["evidence"]["reading"] == "hold_or_pump"


def test_evidence_context_ranks_modules_by_material_impact(monkeypatch) -> None:
    monkeypatch.setattr(
        trading_context.ui_server,
        "api_evidence",
        lambda strategy_id, coin: {
            "rating": {
                "status": "available",
                "subject": coin,
                "failure_probability": 0.42,
                "confidence": 61,
                "findings": [
                    {
                        "module_id": "small",
                        "log_likelihood_ratio": 0.02,
                        "drivers": [],
                    },
                    {
                        "module_id": "large",
                        "log_likelihood_ratio": -0.31,
                        "drivers": ["Strong relative hold."],
                    },
                ],
            }
        },
    )

    payload = trading_context.evidence_context("SOL")

    assert payload["schema_version"] == "qualla-context.evidence/v1"
    assert payload["probability"]["failure"] == 0.42
    assert payload["modules"][0]["module_id"] == "large"


def test_mcp_server_exposes_predetermined_read_only_tools() -> None:
    tools = asyncio.run(mcp.list_tools())
    resources = asyncio.run(mcp.list_resources())

    assert [tool.name for tool in tools] == [
        "get_todays_setups",
        "get_coin_context",
        "get_screener_read",
        "get_evidence_rating",
        "get_chart_levels",
        "get_strategy_overview",
    ]
    assert [str(resource.uri) for resource in resources] == ["qualla://strategy"]

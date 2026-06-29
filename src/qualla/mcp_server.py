from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from .trading_context import (
    chart_levels_context,
    coin_context,
    evidence_context,
    read_strategy_markdown,
    screener_context,
    strategy_context,
    today_context,
)


mcp = FastMCP(
    "Qualla Trading Edge",
    instructions=(
        "Read-only research tools for Qualla setups. Treat setup scores, screener "
        "reads, and evidence ratings as distinct inputs. Never describe provisional "
        "research scores as guaranteed outcomes or autonomous trade instructions."
    ),
)


@mcp.tool()
def get_todays_setups(limit: int = 25) -> dict[str, Any]:
    """Return the current live scan joined with HL screener and evidence summaries."""
    return today_context(limit=limit)


@mcp.tool()
def get_coin_context(coin: str) -> dict[str, Any]:
    """Return one coin's setup, chart levels, screener read, and evidence rating."""
    return coin_context(coin)


@mcp.tool()
def get_screener_read(coin: str, lookback: int = 30) -> dict[str, Any]:
    """Return Hyperliquid relative-pressure classification and raw metrics for a coin."""
    return screener_context(coin, lookback=lookback)


@mcp.tool()
def get_evidence_rating(coin: str, strategy_id: str = "live_scan") -> dict[str, Any]:
    """Return compact persisted evidence, probability mode, confidence, and modules."""
    return evidence_context(coin, strategy_id=strategy_id)


@mcp.tool()
def get_chart_levels(coin: str, strategy_id: str = "live_scan") -> dict[str, Any]:
    """Return signal time, trigger, stop, target, and local candle coverage."""
    return chart_levels_context(coin, strategy_id=strategy_id)


@mcp.tool()
def get_strategy_overview() -> dict[str, Any]:
    """Return the strategy narrative plus current per-strategy performance summaries."""
    return strategy_context()


@mcp.resource("qualla://strategy")
def strategy_resource() -> str:
    """Curated Qualla strategy narrative in Markdown."""
    return read_strategy_markdown()


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()

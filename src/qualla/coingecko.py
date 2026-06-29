from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Any

import pandas as pd
import requests


API_URL = "https://api.coingecko.com/api/v3"

ID_OVERRIDES = {
    "BTC": "bitcoin",
    "ETH": "ethereum",
    "HYPE": "hyperliquid",
    "SOL": "solana",
    "BNB": "binancecoin",
    "XRP": "ripple",
    "DOGE": "dogecoin",
    "ADA": "cardano",
    "BCH": "bitcoin-cash",
    "LINK": "chainlink",
    "LTC": "litecoin",
    "AVAX": "avalanche-2",
    "TRX": "tron",
    "XLM": "stellar",
    "XMR": "monero",
    "NEAR": "near",
    "UNI": "uniswap",
    "AAVE": "aave",
    "CRV": "curve-dao-token",
    "LDO": "lido-dao",
    "ARB": "arbitrum",
    "OP": "optimism",
    "SUI": "sui",
    "INJ": "injective-protocol",
    "TAO": "bittensor",
    "PENDLE": "pendle",
    "ONDO": "ondo-finance",
    "TIA": "celestia",
    "ZRO": "layerzero",
    "WLD": "worldcoin-wld",
    "ENA": "ethena",
    "PENGU": "pudgy-penguins",
    "FARTCOIN": "fartcoin",
    "kPEPE": "pepe",
    "PAXG": "pax-gold",
}


class CoinGeckoError(RuntimeError):
    pass


@dataclass
class CoinGeckoClient:
    api_url: str | None = None
    api_key: str | None = None
    timeout: float = 30.0
    retries: int = 3
    retry_sleep: float = 1.0

    def __post_init__(self) -> None:
        key = self.api_key or os.getenv("COINGECKO_API_KEY")
        if self.api_url is None:
            self.api_url = "https://pro-api.coingecko.com/api/v3" if key else API_URL
        self.api_key = key

    def coins_markets(self, pages: int = 8, per_page: int = 250) -> pd.DataFrame:
        rows: list[dict[str, Any]] = []
        for page in range(1, pages + 1):
            payload = {
                "vs_currency": "usd",
                "order": "market_cap_desc",
                "per_page": per_page,
                "page": page,
                "sparkline": "false",
                "price_change_percentage": "24h,7d,30d",
            }
            try:
                rows.extend(self._get("/coins/markets", payload))
            except CoinGeckoError:
                if rows:
                    break
                raise
            time.sleep(1.2)
        df = pd.DataFrame(rows)
        if df.empty:
            return df
        wanted = [
            "id",
            "symbol",
            "name",
            "current_price",
            "market_cap",
            "market_cap_rank",
            "total_volume",
            "price_change_percentage_24h",
            "price_change_percentage_7d_in_currency",
            "price_change_percentage_30d_in_currency",
        ]
        for column in wanted:
            if column not in df.columns:
                df[column] = None
        return df[wanted].copy()

    def _get(self, endpoint: str, params: dict[str, Any]) -> list[dict[str, Any]]:
        last_error: Exception | None = None
        for attempt in range(self.retries):
            try:
                headers = {"x-cg-pro-api-key": self.api_key} if self.api_key else None
                response = requests.get(f"{self.api_url}{endpoint}", params=params, headers=headers, timeout=self.timeout)
                response.raise_for_status()
                raw = response.json()
                if not isinstance(raw, list):
                    raise CoinGeckoError(f"Unexpected CoinGecko response for {endpoint}")
                return raw
            except (requests.RequestException, ValueError, CoinGeckoError) as exc:
                last_error = exc
                if attempt < self.retries - 1:
                    time.sleep(self.retry_sleep * (attempt + 1))
        raise CoinGeckoError(f"CoinGecko request failed: {last_error}") from last_error


def match_market_caps(universe: pd.DataFrame, markets: pd.DataFrame) -> pd.DataFrame:
    if universe.empty:
        return pd.DataFrame()
    if markets.empty:
        return pd.DataFrame(
            [
                {
                    "coin": coin,
                    "coingecko_id": None,
                    "market_cap": None,
                    "market_cap_rank": None,
                    "market_cap_bucket": "unknown",
                }
                for coin in universe["name"].astype(str)
            ]
        )

    market_by_id = {str(row["id"]): row for _, row in markets.iterrows()}
    markets_sorted = markets.sort_values("market_cap", ascending=False, na_position="last")
    market_by_symbol: dict[str, pd.Series] = {}
    for _, row in markets_sorted.iterrows():
        symbol = str(row["symbol"]).upper()
        market_by_symbol.setdefault(symbol, row)

    rows = []
    for coin in universe["name"].astype(str):
        row = _match_coin(coin, market_by_id, market_by_symbol)
        if row is None:
            rows.append({"coin": coin, "coingecko_id": None, "market_cap": None, "market_cap_rank": None})
            continue
        rows.append(
            {
                "coin": coin,
                "coingecko_id": row.get("id"),
                "coingecko_symbol": str(row.get("symbol", "")).upper(),
                "coingecko_name": row.get("name"),
                "current_price": row.get("current_price"),
                "market_cap": row.get("market_cap"),
                "market_cap_rank": row.get("market_cap_rank"),
                "total_volume": row.get("total_volume"),
                "cg_change_24h": row.get("price_change_percentage_24h"),
                "cg_change_7d": row.get("price_change_percentage_7d_in_currency"),
                "cg_change_30d": row.get("price_change_percentage_30d_in_currency"),
                "market_cap_bucket": market_cap_bucket(row.get("market_cap")),
            }
        )
    return pd.DataFrame(rows)


def merge_market_caps(universe: pd.DataFrame, market_caps: pd.DataFrame) -> pd.DataFrame:
    if universe.empty or market_caps.empty or "coin" not in market_caps.columns:
        return universe
    return universe.merge(market_caps, how="left", left_on="name", right_on="coin")


def market_cap_bucket(value: object) -> str:
    try:
        cap = float(value)
    except (TypeError, ValueError):
        return "unknown"
    if cap < 300_000_000:
        return "micro_lt_300m"
    if cap < 1_000_000_000:
        return "small_300m_1b"
    if cap <= 10_000_000_000:
        return "qualla_1b_10b"
    return "large_gt_10b"


def _match_coin(
    coin: str,
    market_by_id: dict[str, pd.Series],
    market_by_symbol: dict[str, pd.Series],
) -> pd.Series | None:
    override = ID_OVERRIDES.get(coin)
    if override and override in market_by_id:
        return market_by_id[override]
    candidates = [coin.upper()]
    if coin.startswith("k") and len(coin) > 1:
        candidates.append(coin[1:].upper())
    for symbol in candidates:
        if symbol in market_by_symbol:
            return market_by_symbol[symbol]
    return None

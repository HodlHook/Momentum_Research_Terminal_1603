from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Literal

import pandas as pd
import requests

from .config import INTERVAL_MS


BINANCE_FUTURES_URL = "https://fapi.binance.com"
BINANCE_SPOT_URL = "https://api.binance.com"


class BinanceError(RuntimeError):
    pass


@dataclass
class BinanceClient:
    market: Literal["futures", "spot"] = "futures"
    timeout: float = 30.0
    retries: int = 3
    retry_sleep: float = 0.5

    @property
    def base_url(self) -> str:
        return BINANCE_FUTURES_URL if self.market == "futures" else BINANCE_SPOT_URL

    def get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        last_error: Exception | None = None
        for attempt in range(self.retries):
            try:
                response = requests.get(f"{self.base_url}{path}", params=params or {}, timeout=self.timeout)
                response.raise_for_status()
                return response.json()
            except (requests.RequestException, ValueError) as exc:
                last_error = exc
                if attempt < self.retries - 1:
                    time.sleep(self.retry_sleep * (attempt + 1))
        raise BinanceError(f"Binance request failed: {last_error}") from last_error

    def exchange_info(self) -> pd.DataFrame:
        path = "/fapi/v1/exchangeInfo" if self.market == "futures" else "/api/v3/exchangeInfo"
        raw = self.get(path)
        symbols = raw.get("symbols", []) if isinstance(raw, dict) else []
        if not symbols:
            return pd.DataFrame()
        df = pd.DataFrame(symbols)
        for column in ["symbol", "baseAsset", "quoteAsset", "status", "contractType"]:
            if column not in df.columns:
                df[column] = ""
        return df

    def tradable_symbols(self, quote: str = "USDT") -> pd.DataFrame:
        df = self.exchange_info()
        if df.empty:
            return df
        result = df[df["quoteAsset"].astype(str).eq(quote)].copy()
        if self.market == "futures":
            result = result[result["contractType"].astype(str).eq("PERPETUAL")]
            result = result[result["status"].astype(str).eq("TRADING")]
        else:
            result = result[result["status"].astype(str).eq("TRADING")]
        return result.sort_values("symbol").reset_index(drop=True)

    def symbol_for_coin(self, coin: str, symbols: pd.DataFrame, quote: str = "USDT") -> str | None:
        if symbols.empty:
            return None
        normalized = normalize_coin_for_binance(coin)
        direct = symbols[symbols["baseAsset"].astype(str).str.upper().eq(normalized)]
        if not direct.empty:
            return str(direct.iloc[0]["symbol"])
        symbol = f"{normalized}{quote}"
        exact = symbols[symbols["symbol"].astype(str).str.upper().eq(symbol)]
        if not exact.empty:
            return str(exact.iloc[0]["symbol"])
        for multiplier in ["1000", "1000000"]:
            leveraged_base = f"{multiplier}{normalized}"
            match = symbols[symbols["baseAsset"].astype(str).str.upper().eq(leveraged_base)]
            if not match.empty:
                return str(match.iloc[0]["symbol"])
        return None

    def candles(
        self,
        coin: str,
        symbol: str,
        interval: str,
        start_time_ms: int,
        end_time_ms: int,
        limit: int = 1500,
    ) -> pd.DataFrame:
        if interval not in INTERVAL_MS:
            raise ValueError(f"Unsupported Binance interval: {interval}")
        path = "/fapi/v1/klines" if self.market == "futures" else "/api/v3/klines"
        rows: list[list[Any]] = []
        cursor = int(start_time_ms)
        limit = max(1, min(int(limit), 1500))
        interval_ms = INTERVAL_MS[interval]
        while cursor < end_time_ms:
            raw = self.get(
                path,
                {
                    "symbol": symbol,
                    "interval": interval,
                    "startTime": cursor,
                    "endTime": int(end_time_ms),
                    "limit": limit,
                },
            )
            if not isinstance(raw, list) or not raw:
                break
            rows.extend(raw)
            last_open = int(raw[-1][0])
            next_cursor = last_open + interval_ms
            if next_cursor <= cursor:
                break
            cursor = next_cursor
            if len(raw) < limit:
                break
            time.sleep(0.02)
        return normalize_klines(rows, coin=coin, source_symbol=symbol)


def normalize_klines(raw: list[list[Any]], coin: str, source_symbol: str | None = None) -> pd.DataFrame:
    if not raw:
        return pd.DataFrame(columns=["coin", "time", "open", "high", "low", "close", "volume"])
    columns = [
        "open_time",
        "open",
        "high",
        "low",
        "close",
        "volume",
        "close_time",
        "quote_volume",
        "trades",
        "taker_buy_base_volume",
        "taker_buy_quote_volume",
        "ignore",
    ]
    df = pd.DataFrame(raw, columns=columns[: len(raw[0])])
    df["coin"] = coin
    df["source_symbol"] = source_symbol or ""
    df["time"] = pd.to_datetime(df["open_time"], unit="ms", utc=True)
    df["end_time"] = pd.to_datetime(df["close_time"], unit="ms", utc=True)
    for column in [
        "open",
        "high",
        "low",
        "close",
        "volume",
        "quote_volume",
        "trades",
        "taker_buy_base_volume",
        "taker_buy_quote_volume",
    ]:
        if column in df.columns:
            df[column] = pd.to_numeric(df[column], errors="coerce")
    keep = ["coin", "time", "open", "high", "low", "close", "volume", "end_time", "source_symbol"]
    if "quote_volume" in df.columns:
        keep.append("quote_volume")
    if "trades" in df.columns:
        keep.append("trades")
    if "taker_buy_base_volume" in df.columns:
        keep.append("taker_buy_base_volume")
    if "taker_buy_quote_volume" in df.columns:
        keep.append("taker_buy_quote_volume")
    return df[keep].dropna(subset=["time", "open", "high", "low", "close"]).sort_values("time")


def normalize_coin_for_binance(coin: str) -> str:
    normalized = coin.upper().strip()
    if normalized.startswith("K") and len(normalized) > 1:
        # Hyperliquid uses k-prefixes for some 1000-token contracts, while Binance usually uses 1000BASE.
        return normalized[1:]
    return normalized

from __future__ import annotations

import pandas as pd

from qualla.binance import BinanceClient, normalize_coin_for_binance, normalize_klines


def test_normalize_binance_klines_to_ohlcv() -> None:
    raw = [
        [
            1_700_000_000_000,
            "1.0",
            "1.2",
            "0.9",
            "1.1",
            "100",
            1_700_086_399_999,
            "110",
            12,
            "40",
            "44",
            "0",
        ]
    ]
    candles = normalize_klines(raw, coin="TEST", source_symbol="TESTUSDT")
    assert candles.iloc[0]["coin"] == "TEST"
    assert candles.iloc[0]["source_symbol"] == "TESTUSDT"
    assert candles.iloc[0]["close"] == 1.1
    assert candles.iloc[0]["quote_volume"] == 110
    assert candles.iloc[0]["taker_buy_base_volume"] == 40
    assert candles.iloc[0]["taker_buy_quote_volume"] == 44


def test_binance_symbol_mapping_handles_direct_and_k_prefix() -> None:
    symbols = pd.DataFrame(
        [
            {"symbol": "BTCUSDT", "baseAsset": "BTC", "quoteAsset": "USDT", "status": "TRADING", "contractType": "PERPETUAL"},
            {"symbol": "1000PEPEUSDT", "baseAsset": "1000PEPE", "quoteAsset": "USDT", "status": "TRADING", "contractType": "PERPETUAL"},
        ]
    )
    client = BinanceClient()
    assert client.symbol_for_coin("BTC", symbols) == "BTCUSDT"
    assert client.symbol_for_coin("kPEPE", symbols) == "1000PEPEUSDT"
    assert client.symbol_for_coin("MISSING", symbols) is None
    assert normalize_coin_for_binance("kPEPE") == "PEPE"

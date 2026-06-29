from decimal import Decimal

import pandas as pd
import pytest

from qualla.hyperliquid import HyperliquidClient, HyperliquidError


def test_l2_book_normalizes_exact_levels(monkeypatch):
    client = HyperliquidClient()
    calls = []

    def fake_post(payload):
        calls.append(payload)
        return {
            "coin": "BTC",
            "time": 1_700_000_000_000,
            "levels": [
                [{"px": "100.1", "sz": "2.5", "n": 3}],
                [{"px": "100.2", "sz": "1.25", "n": 2}],
            ],
        }

    monkeypatch.setattr(client, "post_info", fake_post)
    frame = client.l2_book("BTC", n_sig_figs=5, mantissa=2)

    assert calls == [{"type": "l2Book", "coin": "BTC", "nSigFigs": 5, "mantissa": 2}]
    assert frame["side"].tolist() == ["bid", "ask"]
    assert frame.loc[0, "price"] == Decimal("100.1")
    assert frame.loc[0, "notional"] == Decimal("250.25")
    assert str(frame.loc[0, "time"].tz) == "UTC"


def test_l2_book_rejects_invalid_aggregation():
    client = HyperliquidClient()
    with pytest.raises(ValueError):
        client.l2_book("BTC", n_sig_figs=4, mantissa=1)


def test_recent_trades_normalizes_side_and_time(monkeypatch):
    client = HyperliquidClient()
    monkeypatch.setattr(
        client,
        "post_info",
        lambda payload: [
            {
                "coin": "BTC",
                "side": "A",
                "px": "100",
                "sz": "2",
                "time": 1_700_000_000_001,
                "hash": "0x1",
                "tid": 7,
                "users": ["maker", "taker"],
            }
        ],
    )

    frame = client.recent_trades("BTC")
    assert frame.loc[0, "aggressor_side"] == "sell"
    assert frame.loc[0, "notional"] == 200.0
    assert frame.loc[0, "users"] == ("maker", "taker")


def test_spot_meta_and_contexts_join_by_position(monkeypatch):
    client = HyperliquidClient()
    monkeypatch.setattr(
        client,
        "post_info",
        lambda payload: [
            {
                "tokens": [
                    {"name": "USDC", "index": 0, "szDecimals": 8, "weiDecimals": 8},
                    {"name": "PURR", "index": 1, "szDecimals": 0, "weiDecimals": 5},
                ],
                "universe": [
                    {"name": "PURR/USDC", "tokens": [1, 0], "index": 0, "isCanonical": True}
                ],
            },
            [{"markPx": "0.14", "dayNtlVlm": "1000"}],
        ],
    )

    frame = client.spot_meta_and_asset_contexts()
    assert frame.loc[0, "base_token"] == "PURR"
    assert frame.loc[0, "quote_token"] == "USDC"
    assert frame.loc[0, "markPx"] == pytest.approx(0.14)


def test_cap_and_predicted_funding_shapes(monkeypatch):
    client = HyperliquidClient()
    responses = iter(
        [
            ["ABC", "XYZ", "ABC"],
            [
                [
                    "BTC",
                    [
                        [
                            "HlPerp",
                            {
                                "fundingRate": "0.0001",
                                "nextFundingTime": 1_700_000_000_000,
                                "fundingIntervalHours": 1,
                            },
                        ],
                        ["BybitPerp", None],
                    ],
                ]
            ],
        ]
    )
    monkeypatch.setattr(client, "post_info", lambda payload: next(responses))

    assert client.perps_at_open_interest_cap() == ("ABC", "XYZ")
    predicted = client.predicted_fundings()
    hl = predicted.loc[predicted["venue"] == "HlPerp"].iloc[0]
    bybit = predicted.loc[predicted["venue"] == "BybitPerp"].iloc[0]
    assert hl["coin"] == "BTC"
    assert hl["funding_rate"] == pytest.approx(0.0001)
    assert pd.isna(bybit["funding_rate"])


def test_spot_context_count_cannot_exceed_universe(monkeypatch):
    client = HyperliquidClient()
    monkeypatch.setattr(
        client,
        "post_info",
        lambda payload: [
            {
                "tokens": [
                    {"name": "USDC", "index": 0},
                    {"name": "TEST", "index": 1},
                ],
                "universe": [{"name": "TEST/USDC", "tokens": [1, 0], "index": 0}],
            },
            [{}, {}],
        ],
    )
    with pytest.raises(HyperliquidError):
        client.spot_meta_and_asset_contexts()

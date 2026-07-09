from __future__ import annotations

from datetime import datetime, timedelta, timezone

from qualla import nansen


UTC = timezone.utc
NOW = datetime(2026, 7, 1, 12, 0, tzinfo=UTC)


def _trade(
    *,
    side: str,
    action: str,
    value: float,
    price: float | None,
    timestamp: str | None,
    address: str,
) -> dict[str, object]:
    return {
        "trader_address_label": "Smart Trader",
        "trader_address": address,
        "token_symbol": "SOL",
        "side": side,
        "action": action,
        "token_amount": 2,
        "price_usd": price,
        "value_usd": value,
        "type": "Market",
        "block_timestamp": timestamp,
        "transaction_hash": f"tx-{side}-{action}",
    }


def test_smart_money_snapshot_classifies_long_and_short_actions() -> None:
    snapshot = nansen.build_snapshot(
        "SOL",
        [
            _trade(
                side="Long",
                action="Add",
                value=80_000,
                price=150,
                timestamp="2026-07-01T11:00:00Z",
                address="0x1",
            ),
            _trade(
                side="Long",
                action="Reduce",
                value=10_000,
                price=151,
                timestamp="2026-07-01T10:00:00Z",
                address="0x1",
            ),
            _trade(
                side="Short",
                action="Add",
                value=20_000,
                price=149,
                timestamp="2026-07-01T09:00:00Z",
                address="0x2",
            ),
            _trade(
                side="Short",
                action="Reduce",
                value=5_000,
                price=None,
                timestamp=None,
                address="0x2",
            ),
        ],
        fetched_at=NOW,
    )

    assert snapshot["buy_value_usd"] == 85_000
    assert snapshot["sell_value_usd"] == 30_000
    assert snapshot["net_value_usd"] == 55_000
    assert snapshot["dominant"] == "buying"
    assert snapshot["trade_count"] == 4
    assert snapshot["trader_count"] == 2
    assert len(snapshot["markers"]) == 3
    assert all(marker["price_usd"] for marker in snapshot["markers"])


def test_smart_money_accepts_naive_and_epoch_provider_timestamps() -> None:
    snapshot = nansen.build_snapshot(
        "SOL",
        [
            _trade(
                side="Long",
                action="Add",
                value=1_000,
                price=150,
                timestamp="2026-07-01 11:00:00",
                address="0x1",
            ),
            {
                **_trade(
                    side="Short",
                    action="Add",
                    value=2_000,
                    price=149,
                    timestamp=None,
                    address="0x2",
                ),
                "block_timestamp": 1782900000000,
            },
        ],
        fetched_at=NOW,
    )

    assert len(snapshot["markers"]) == 2
    assert all(str(marker["time"]).endswith("Z") for marker in snapshot["markers"])


def test_one_call_analysis_uses_every_trade_field_for_charts_and_ledgers() -> None:
    snapshot = nansen.build_snapshot(
        "SOL",
        [
            _trade(
                side="Long",
                action="Add",
                value=80_000,
                price=150,
                timestamp="2026-07-01T10:15:00Z",
                address="0x1",
            ),
            _trade(
                side="Short",
                action="Add",
                value=30_000,
                price=149,
                timestamp="2026-07-01T11:20:00Z",
                address="0x2",
            ),
        ],
        fetched_at=NOW,
        pagination={"page": 1, "per_page": 100, "is_last_page": True},
    )

    analysis = nansen.analyze_snapshot(snapshot)

    assert analysis["coverage"]["complete"] is True
    assert analysis["coverage"]["rows_returned"] == 2
    assert analysis["timeline"][-1]["cumulative_net_value_usd"] == 50_000
    assert analysis["wallets"][0]["address"] == "0x1"
    assert analysis["wallets"][0]["gross_value_usd"] == 80_000
    assert analysis["execution"]["buy_vwap"] == 40_000
    assert analysis["execution"]["largest_trade"]["transaction_hash"]
    assert {row["label"] for row in analysis["breakdowns"]["side"]} == {
        "Long",
        "Short",
    }


def test_one_call_analysis_keeps_sequence_charts_when_cached_times_are_missing() -> None:
    snapshot = nansen.build_snapshot(
        "SOL",
        [
            _trade(
                side="Long",
                action="Add",
                value=10_000,
                price=150,
                timestamp=None,
                address="0x1",
            ),
            _trade(
                side="Short",
                action="Add",
                value=4_000,
                price=149,
                timestamp=None,
                address="0x2",
            ),
        ],
        fetched_at=NOW,
    )

    analysis = nansen.analyze_snapshot(snapshot)

    assert analysis["coverage"]["ordering"] == "response_sequence"
    assert len(analysis["timeline"]) == 2
    assert analysis["timeline"][-1]["cumulative_net_value_usd"] == 6_000


def test_nansen_client_sends_symbol_filter_and_api_key(monkeypatch) -> None:
    captured: dict[str, object] = {}

    class Response:
        status_code = 200

        def raise_for_status(self) -> None:
            return None

        def json(self):
            return {
                "data": [
                    _trade(
                        side="Long",
                        action="Add",
                        value=1_000,
                        price=150,
                        timestamp="2026-07-01T11:00:00Z",
                        address="0x1",
                    )
                ],
                "pagination": {
                    "page": 1,
                    "per_page": 100,
                    "is_last_page": False,
                },
            }

    def fake_post(url, *, headers, json, timeout):
        captured.update(url=url, headers=headers, payload=json, timeout=timeout)
        return Response()

    monkeypatch.setattr(nansen.requests, "post", fake_post)
    client = nansen.NansenClient(api_key="secret", retries=1)

    rows = client.smart_money_perp_trades("sol")

    assert rows[0]["direction"] == "buy"
    assert captured["headers"]["apikey"] == "secret"
    assert captured["payload"]["filters"]["token_symbol"] == "SOL"
    assert captured["payload"]["order_by"][0]["field"] == "block_timestamp"
    assert client.last_pagination["is_last_page"] is False


def test_api_key_prefers_environment_and_parses_local_file(monkeypatch, tmp_path) -> None:
    key_file = tmp_path / "nansenAPIkey.md"
    key_file.write_text("Nansen API key: file-key\n", encoding="utf-8")
    monkeypatch.delenv("NANSEN_API_KEY", raising=False)

    assert nansen.load_api_key(key_file) == "file-key"

    monkeypatch.setenv("NANSEN_API_KEY", "env-key")
    assert nansen.load_api_key(key_file) == "env-key"


def test_collection_keeps_last_good_snapshot_as_stale_on_failure(tmp_path) -> None:
    store = tmp_path / "smart-money.json"

    class WorkingClient:
        configured = True

        def smart_money_perp_trades(self, symbol):
            return [
                _trade(
                    side="Short",
                    action="Add",
                    value=12_000,
                    price=150,
                    timestamp="2026-07-01T11:00:00Z",
                    address="0x1",
                )
            ]

    class FailingClient:
        configured = True

        def smart_money_perp_trades(self, symbol):
            raise nansen.NansenError("temporary failure")

    nansen.collect_smart_money(["SOL"], client=WorkingClient(), store_path=store, fetched_at=NOW)
    refreshed = nansen.collect_smart_money(
        ["SOL"],
        client=FailingClient(),
        store_path=store,
        fetched_at=datetime(2026, 7, 1, 13, 0, tzinfo=UTC),
        force=True,
    )

    assert refreshed["SOL"]["status"] == "stale"
    assert refreshed["SOL"]["sell_value_usd"] == 12_000
    assert refreshed["SOL"]["fetched_at"] == "2026-07-01T12:00:00Z"


def test_collection_reuses_recent_snapshot_without_spending_another_request(tmp_path) -> None:
    store = tmp_path / "smart-money.json"

    class CountingClient:
        configured = True

        def __init__(self):
            self.calls = 0

        def smart_money_perp_trades(self, symbol):
            self.calls += 1
            return []

    client = CountingClient()
    nansen.collect_smart_money(
        ["SOL"],
        client=client,
        store_path=store,
        fetched_at=NOW,
        min_refresh_seconds=14_400,
    )
    nansen.collect_smart_money(
        ["SOL"],
        client=client,
        store_path=store,
        fetched_at=datetime(2026, 7, 1, 13, 0, tzinfo=UTC),
        min_refresh_seconds=14_400,
    )

    assert client.calls == 1


def test_token_dossier_collects_market_holders_flows_and_indicators(tmp_path) -> None:
    store = tmp_path / "onchain.json"

    class DossierClient:
        configured = True

        def token_information(self, chain, address, *, timeframe):
            assert (chain, address, timeframe) == ("ethereum", "0xtoken", "1d")
            return {
                "name": "World",
                "symbol": "WORLD",
                "contract_address": address,
                "logo": "https://example.com/world.png",
                "token_details": {
                    "token_deployment_date": "2026-06-18T00:00:00Z",
                    "website": "https://world.xyz",
                    "market_cap_usd": 5_800_000,
                    "fdv_usd": 6_000_000,
                    "circulating_supply": 900,
                    "total_supply": 1_000,
                },
                "spot_metrics": {
                    "volume_total_usd": 9_800_000,
                    "liquidity_usd": 205_807,
                    "total_holders": 6_333,
                },
            }

        def token_indicators(self, chain, address):
            return {
                "risk_indicators": [
                    {
                        "indicator_type": "concentration-risk",
                        "score": "medium",
                        "signal": 0.25,
                        "signal_percentile": 62,
                    }
                ],
                "reward_indicators": [
                    {
                        "indicator_type": "price-momentum",
                        "score": "bullish",
                        "signal": 0.8,
                        "signal_percentile": 90,
                    }
                ],
            }

        def token_flow_intelligence(self, chain, address, *, timeframe):
            return [
                {
                    "smart_trader_net_flow_usd": 1_500_000,
                    "smart_trader_avg_flow_usd": 75_000,
                    "smart_trader_wallet_count": 20,
                    "fresh_wallets_net_flow_usd": 500_000,
                    "fresh_wallets_avg_flow_usd": 25_000,
                    "fresh_wallets_wallet_count": 100,
                }
            ]

        def token_holders(self, chain, address, *, per_page):
            return [
                {
                    "address": "0xholder",
                    "address_label": "Smart Money",
                    "token_amount": 100,
                    "value_usd": 200,
                    "balance_change_24h": 5,
                    "ownership_percentage": 10,
                }
            ]

        def token_flows(
            self,
            chain,
            address,
            *,
            label,
            start_at,
            end_at,
            per_page,
        ):
            assert start_at == NOW - timedelta(days=180)
            assert end_at == NOW
            assert per_page == 100
            amount = {
                "top_100_holders": 250,
                "fresh_wallets": 210,
                "smart_money": 40,
                "public_figure": 7,
                "whale": 6,
                "exchange": 34,
            }[label]
            return [
                {
                    "date": "2026-06-30T00:00:00Z",
                    "price_usd": 1,
                    "token_amount": amount - 1,
                    "value_usd": (amount - 1) * 1,
                    "holders_count": 2,
                    "total_inflows_count": 1,
                    "total_outflows_count": 0,
                },
                {
                    "date": "2026-07-01T00:00:00Z",
                    "price_usd": 2,
                    "token_amount": amount,
                    "value_usd": amount * 2,
                    "holders_count": 3,
                    "total_inflows_count": 2,
                    "total_outflows_count": 1,
                },
            ]

    snapshot = nansen.collect_token_dossier(
        "WORLD",
        chain="ethereum",
        token_address="0xtoken",
        client=DossierClient(),
        store_path=store,
        fetched_at=NOW,
        force=True,
    )
    analysis = nansen.analyze_token_dossier(snapshot)

    assert snapshot["request_count"] == 10
    assert snapshot["status"] == "available"
    assert analysis["identity"]["name"] == "World"
    assert analysis["market"]["market_cap_usd"] == 5_800_000
    assert analysis["market"]["price_change"] == 1.0
    assert analysis["distribution"]["score"] == 75
    assert analysis["distribution"]["top_100_supply_percentage"] == 25
    assert analysis["distribution"]["fresh_wallet_supply_percentage"] == 21
    assert analysis["holder_behavior"][0]["label"] == "Smart Money"
    assert analysis["holder_behavior"][0]["wallet_count"] == 20
    assert len(analysis["timeline"]) == 2
    assert analysis["coverage"]["sections_available"] == (
        "market",
        "holder_history",
        "top_holders",
        "holder_behavior",
        "risk_indicators",
    )

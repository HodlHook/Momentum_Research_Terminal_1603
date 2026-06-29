from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from qualla.evidence.cli import EvidenceCliServices, build_parser
from qualla.evidence.queries import AssetContextQuery, FundingQuery, InstrumentQuery, TradeQuery
from qualla.evidence.repositories import (
    SQLiteInstrumentRepository,
    SQLiteMarketDataRepository,
)
from qualla.evidence.storage import EvidenceStore
from qualla.hl_collectors.asset_contexts import AssetContextCollector
from qualla.hl_collectors.books import BookSnapshotCollector
from qualla.hl_collectors.funding import FundingCollector
from qualla.hl_collectors.trades_ws import (
    TradesWebSocketCollector,
    WebSocketUnavailableError,
)


AT = datetime(2025, 1, 1, tzinfo=UTC)
FUNDING_START_MS = int(AT.timestamp() * 1_000)


class StaticInfoClient:
    def __init__(self, *responses: object) -> None:
        self.responses = list(responses)
        self.payloads: list[dict[str, object]] = []

    def post_info(self, payload: dict[str, object]) -> object:
        self.payloads.append(payload)
        return self.responses.pop(0)


def test_asset_context_checkpoint_preserves_positional_decimal_data(tmp_path: Path) -> None:
    raw = [
        {
            "universe": [
                {"name": "SOL", "szDecimals": 2, "maxLeverage": "20"},
                {"name": "xyz:XYZ100", "szDecimals": 0, "maxLeverage": "3"},
            ]
        },
        [
            {
                "openInterest": "100.25",
                "funding": "0.0001",
                "premium": None,
                "markPx": "120.5",
                "oraclePx": "120.25",
                "midPx": "120.4",
                "dayNtlVlm": "123456.789",
            }
        ],
    ]
    client = StaticInfoClient(raw)
    store = EvidenceStore(tmp_path / "evidence.sqlite3")

    result = AssetContextCollector(store, client=client, clock=lambda: AT).collect()

    assert client.payloads == [{"type": "metaAndAssetCtxs", "dex": ""}]
    assert result.contexts_saved == 2
    repository = SQLiteMarketDataRepository(store)
    contexts = repository.asset_contexts(
        AssetContextQuery(
            symbol="SOL",
            evaluation_at=AT,
            feature_freeze_at=AT,
        )
    )
    assert contexts.rows[0]["open_interest_size"] == "100.25"
    assert contexts.rows[0]["premium_current"] is None
    assert contexts.rows[0]["open_interest_mark_notional"] == "12080.125"
    assert SQLiteInstrumentRepository(store).resolve(
        InstrumentQuery(symbol="xyz:XYZ100", at=AT)
    ) is not None


def test_funding_collection_paginates_and_reconciliation_is_idempotent(tmp_path: Path) -> None:
    pages = (
        [
            {"coin": "SOL", "time": FUNDING_START_MS, "fundingRate": "0.0001", "premium": "0.01"},
            {"coin": "SOL", "time": FUNDING_START_MS + 3_600_000, "fundingRate": "-0.0002"},
        ],
        [
            {"coin": "SOL", "time": FUNDING_START_MS + 7_200_000, "fundingRate": "0.0003", "premium": None}
        ],
    )
    store = EvidenceStore(tmp_path / "evidence.sqlite3")
    first_client = StaticInfoClient(*pages)
    collector = FundingCollector(store, client=first_client, clock=lambda: AT)
    result = collector.collect(
        "SOL",
        start_at=FUNDING_START_MS,
        end_at=FUNDING_START_MS + 7_200_000,
    )

    assert result.pages == 2
    assert result.rows_saved == 3
    assert first_client.payloads[1]["startTime"] == FUNDING_START_MS + 3_600_001
    rows = SQLiteMarketDataRepository(store).funding(
        FundingQuery(
            symbol="SOL",
            evaluation_at=AT + timedelta(hours=3),
            feature_freeze_at=AT + timedelta(hours=3),
        )
    )
    assert [row["funding_rate"] for row in rows.rows] == ["0.0001", "-0.0002", "0.0003"]

    repeat = FundingCollector(
        store,
        client=StaticInfoClient(*pages),
        clock=lambda: AT,
    ).collect(
        "SOL",
        start_at=FUNDING_START_MS,
        end_at=FUNDING_START_MS + 7_200_000,
    )
    assert repeat.rows_saved == 0
    assert repeat.duplicate_rows == 3
    assert repeat.conflict_rows == 0


def test_book_snapshot_is_normalized_and_repeat_safe(tmp_path: Path) -> None:
    raw = {
        "coin": "SOL",
        "time": FUNDING_START_MS,
        "levels": [
            [{"px": "100.1", "sz": "2.5", "n": 3}],
            [{"px": "100.2", "sz": "1.25", "n": 2}],
        ],
    }
    store = EvidenceStore(tmp_path / "evidence.sqlite3")
    first = BookSnapshotCollector(
        store,
        client=StaticInfoClient(raw),
        clock=lambda: AT,
    ).collect("SOL")
    assert first.bid_levels == 1

    second = BookSnapshotCollector(
        store,
        client=StaticInfoClient(raw),
        clock=lambda: AT + timedelta(seconds=1),
    ).collect("SOL")
    assert second.raw_payload_hash == first.raw_payload_hash
    with store.connection(read_only=True) as connection:
        rows = connection.execute(
            "SELECT payload_json FROM evidence_market_rows WHERE dataset = 'l2_books'"
        ).fetchall()
    assert len(rows) == 1
    payload = json.loads(rows[0]["payload_json"])
    assert payload["levels"][0][0]["notional"] == "250.25"
    assert payload["levels"][1][0]["side"] == "ask"


def test_trade_recorder_is_idempotent_and_websocket_import_is_lazy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    store = EvidenceStore(tmp_path / "evidence.sqlite3")
    recorder = TradesWebSocketCollector(store, clock=lambda: AT, session_id="session-1")
    message = {
        "channel": "trades",
        "data": [
            {
                "coin": "SOL",
                "time": FUNDING_START_MS,
                "tid": 7,
                "side": "B",
                "px": "100.25",
                "sz": "3",
                "hash": "0xabc",
                "users": ["buyer", "seller"],
            }
        ],
    }
    first = recorder.record_message(message, subscribed_symbol="SOL", received_at=AT)
    replay = recorder.record_message(
        json.dumps(message),
        subscribed_symbol="SOL",
        received_at=AT + timedelta(seconds=1),
    )
    assert first.trades_saved == 1
    assert replay.duplicate_trades == 1
    rows = SQLiteMarketDataRepository(store).trades(
        TradeQuery(
            symbol="SOL",
            evaluation_at=AT,
            feature_freeze_at=AT,
        )
    )
    assert rows.rows[0]["aggressor_side"] == "buy"
    assert rows.rows[0]["notional"] == "300.75"

    import qualla.hl_collectors.trades_ws as trades_ws

    def missing_websockets(name: str) -> object:
        assert name == "websockets"
        raise ModuleNotFoundError(name)

    monkeypatch.setattr(trades_ws.importlib, "import_module", missing_websockets)
    with pytest.raises(WebSocketUnavailableError):
        asyncio.run(recorder.stream(["SOL"], max_messages=1))


def test_evidence_cli_registers_injectable_collector_commands(capsys: pytest.CaptureFixture[str]) -> None:
    calls: list[str] = []
    parser = build_parser(
        services=EvidenceCliServices(
            collect_hl_contexts=lambda args: calls.append(args.dex) or {"ok": True}
        )
    )
    args = parser.parse_args(["evidence", "collect-hl-contexts", "--dex", "xyz"])

    assert args.func(args) == 0
    assert calls == ["xyz"]
    assert json.loads(capsys.readouterr().out) == {"ok": True}

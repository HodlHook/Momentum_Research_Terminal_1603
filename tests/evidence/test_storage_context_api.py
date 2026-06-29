from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

from qualla.evidence.api import EvidenceNotFound, EvidenceReadService
from qualla.evidence.context import LateBearContextAdapter
from qualla.evidence.contracts import DataMode, OutcomeDefinition
from qualla.evidence.queries import CandleQuery
from qualla.evidence.repositories import (
    EmptyCalibrationRepository,
    EmptyInstrumentRepository,
    InMemoryMarketDataRepository,
    LegacyCandleRepository,
)
from qualla.evidence.storage import EvidenceStore, ImmutableEnvelopeConflict


UTC = timezone.utc
EVALUATION_AT = datetime(2025, 1, 10, tzinfo=UTC)


def test_sqlite_migrations_and_immutable_rating_envelopes(tmp_path: Path) -> None:
    store = EvidenceStore(tmp_path / "evidence.sqlite3")
    assert store.schema_versions() == (1,)

    rating = _rating_payload()
    first_hash = store.put_rating(rating)
    assert store.put_rating(dict(rating)) == first_hash
    assert store.get_rating("setup-1") == rating

    changed = dict(rating)
    changed["summary"] = "A correction cannot overwrite a published decision."
    with pytest.raises(ImmutableEnvelopeConflict):
        store.put_rating(changed)

    with store.connection(read_only=True) as connection:
        assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert connection.execute("PRAGMA query_only").fetchone()[0] == 1


def test_in_memory_and_legacy_candles_enforce_both_cutoffs(tmp_path: Path) -> None:
    rows = pd.DataFrame(
        [
            _candle("2025-01-08T00:00:00Z", "2025-01-08T00:01:00Z", 10),
            _candle("2025-01-09T00:00:00Z", "2025-01-11T00:00:00Z", 11),
            _candle("2025-01-11T00:00:00Z", "2025-01-11T00:01:00Z", 12),
        ]
    )
    query = CandleQuery(
        evaluation_at=EVALUATION_AT,
        feature_freeze_at=EVALUATION_AT,
        data_mode=DataMode.LIVE_AS_KNOWN,
        start_at=EVALUATION_AT - timedelta(days=10),
        symbol="SOL",
        interval="1d",
    )
    memory = InMemoryMarketDataRepository(candles={("SOL", "1d"): rows})
    result = memory.candles(query)
    assert [row["close"] for row in result.rows] == [10]
    assert result.event_time_cutoff == EVALUATION_AT
    assert result.availability_time_cutoff == EVALUATION_AT

    legacy_rows = rows.drop(columns=["available_at"])
    path = tmp_path / "candles" / "1d" / "SOL.csv"
    path.parent.mkdir(parents=True)
    legacy_rows.to_csv(path, index=False)
    legacy = LegacyCandleRepository(tmp_path).candles(query)
    assert [row["close"] for row in legacy.rows] == [10, 11]
    assert legacy.source["availability_assumption"] == "event_time"


def test_late_bear_adapter_maps_candidate_without_modifying_detector() -> None:
    candidate = SimpleNamespace(
        coin="SOL",
        status="watch",
        setup_score=0.72,
        signal_time=pd.Timestamp(EVALUATION_AT),
        local_low_time=pd.Timestamp(EVALUATION_AT - timedelta(days=3)),
        local_low=Decimal("100.25"),
        clean_trigger=Decimal("99.50"),
        pullback_high=Decimal("118.75"),
        pullback_high_time=pd.Timestamp(EVALUATION_AT - timedelta(days=1)),
        aggressive_trigger=Decimal("104"),
        planned_entry=Decimal("103"),
        stop=Decimal("119"),
    )
    market_data = InMemoryMarketDataRepository()
    adapter = LateBearContextAdapter(
        market_data=market_data,
        instruments=EmptyInstrumentRepository(),
        calibrations=EmptyCalibrationRepository(),
        setup_interval="1d",
    )
    outcome = OutcomeDefinition(outcome_version="late-bear-outcome/v1")
    context = adapter.adapt(
        candidate,
        setup_id="setup-1",
        outcome_definition=outcome,
        market_regime="bear",
        capabilities={"candles"},
    )

    assert context.schema_version == "evidence-context/v1"
    assert context.setup_side == "short"
    assert context.symbol == "SOL"
    assert context.evaluation_at == EVALUATION_AT
    assert context.bounce_start_at == EVALUATION_AT - timedelta(days=3)
    assert context.bounce_anchor_price == Decimal("100.25")
    assert context.bounce_anchor_kind == "setup_low"
    assert context.break_level == Decimal("99.50")
    assert context.break_level_known_at == EVALUATION_AT
    assert context.market_data is market_data
    assert context.metadata["adapter_version"] == "late-bear-evidence-adapter/v1"

    naive_candidate = SimpleNamespace(**vars(candidate))
    naive_candidate.signal_time = pd.Timestamp("2025-01-10")
    with pytest.raises(ValueError, match="timezone-aware"):
        adapter.adapt(
            naive_candidate,
            outcome_definition=outcome,
        )


def test_context_persistence_excludes_live_repository_objects(tmp_path: Path) -> None:
    candidate = SimpleNamespace(
        coin="SOL",
        status="watch",
        setup_score=0.72,
        signal_time=pd.Timestamp(EVALUATION_AT),
        local_low_time=pd.Timestamp(EVALUATION_AT - timedelta(days=3)),
        local_low=100.25,
        clean_trigger=99.5,
        pullback_high=118.75,
        pullback_high_time=pd.Timestamp(EVALUATION_AT - timedelta(days=1)),
        aggressive_trigger=104.0,
        planned_entry=103.0,
        stop=119.0,
    )
    adapter = LateBearContextAdapter(
        market_data=InMemoryMarketDataRepository(),
        instruments=EmptyInstrumentRepository(),
        calibrations=EmptyCalibrationRepository(),
    )
    context = adapter.adapt(
        candidate,
        setup_id="setup-1",
        outcome_definition=OutcomeDefinition(outcome_version="outcome/v1"),
    )
    store = EvidenceStore(tmp_path / "evidence.sqlite3")
    store.put_context(context)
    payload = store.get_context("setup-1")

    assert payload is not None
    assert payload["bounce_anchor_price"] == "100.25"
    assert "market_data" not in payload
    assert "instruments" not in payload
    assert "calibrations" not in payload


def test_read_service_uses_only_persisted_rating_snapshot_and_health(tmp_path: Path) -> None:
    store = EvidenceStore(tmp_path / "evidence.sqlite3")
    store.put_rating(_rating_payload())
    store.put_feature_snapshot(
        {
            "setup_id": "setup-1",
            "module_id": "module.one.v1",
            "module_version": "1.0.0",
            "feature_version": "feature/v1",
            "feature_mask": "full",
            "evaluation_at": EVALUATION_AT,
            "data_mode": "live_as_known",
            "revision": 0,
            "snapshot_id": "snapshot-1",
            "input_hash": "abc",
            "chart": [
                {"time": "2025-01-09T00:00:00Z", "value": 1},
                {"time": "2025-01-11T00:00:00Z", "value": 2},
            ],
            "peers": [{"symbol": "BTC", "observed_at": "2025-01-09T00:00:00Z"}],
        }
    )
    store.put_source_health(
        {
            "source_id": "hl-candles",
            "observed_at": EVALUATION_AT,
            "status": "healthy",
            "capabilities": ["candles"],
            "metrics": {"lag_seconds": 2, "api_token": "must-not-leak"},
        }
    )
    service = EvidenceReadService(store)

    assert service.rating("setup-1")["rating_id"] == "rating-1"
    chart = service.chart("setup-1", "module.one.v1")
    assert chart["chart"] == [{"time": "2025-01-09T00:00:00Z", "value": 1}]
    assert service.peers("setup-1", "module.one.v1")["peers"][0]["symbol"] == "BTC"
    health = service.health("hl-candles")
    assert health["source"]["metrics"] == {"lag_seconds": 2}

    with pytest.raises(EvidenceNotFound):
        service.rating("unknown")


def _candle(close_time: str, available_at: str, close: int) -> dict[str, object]:
    return {
        "coin": "SOL",
        "time": close_time,
        "end_time": close_time,
        "available_at": available_at,
        "open": close - 1,
        "high": close + 1,
        "low": close - 2,
        "close": close,
        "volume": 100,
        "is_final": True,
    }


def _rating_payload() -> dict[str, object]:
    return {
        "schema_version": "evidence-rating/v1",
        "rating_id": "rating-1",
        "setup_id": "setup-1",
        "strategy_id": "late_bear",
        "strategy_version": "late-bear/v1",
        "subject": "SOL",
        "evaluated_at": "2025-01-10T00:00:00Z",
        "status": "available",
        "probability_mode": "base_only",
        "verdict": "neutral",
        "base_failure_probability": 0.5,
        "failure_probability": 0.5,
        "base_log_odds": 0.0,
        "evidence_log_likelihood_ratio": 0.0,
        "final_log_odds": 0.0,
        "confidence": 80,
        "checks_eligible": 0,
        "checks_available": 0,
        "checks_calibrated": 0,
        "checks_contributing": 0,
        "group_adjustments": {},
        "findings": [],
        "expected_r": None,
        "probability_3r": None,
        "stop_first_probability": None,
        "base_calibration_version": "base/v1",
        "base_calibration_reliability": 0.8,
        "rating_policy_version": "rating-policy-v1",
        "registry_version": "registry-v1",
        "outcome_version": "outcome/v1",
        "summary": "Base rate only.",
        "missing": [],
        "created_at": "2025-01-10T00:00:01Z",
    }

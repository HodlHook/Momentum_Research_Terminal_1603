from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from qualla.evidence.contracts import (
    EVIDENCE_CONTEXT_SCHEMA_VERSION,
    CalibrationStatus,
    DataMode,
    EvidenceContext,
    FindingStatus,
    OutcomeDefinition,
)
from qualla.evidence.features.anchored_vwap import compute_candle_avwap
from qualla.evidence.features.bounce_quality import (
    compute_path_efficiency,
    resolve_bounce_window,
)
from qualla.evidence.features.participation import compute_activity_concentration
from qualla.evidence.features.relative_strength import (
    RelativeStrengthConfig,
    compute_relative_strength_features,
)
from qualla.evidence.modules.hyperliquid_bounce_quality import (
    HyperliquidBounceQualityModule,
)
from qualla.evidence.modules.hyperliquid_overhead_supply import (
    HyperliquidOverheadSupplyModule,
)
from qualla.evidence.modules.hyperliquid_participation_health import (
    HyperliquidParticipationHealthModule,
)
from qualla.evidence.modules.hyperliquid_relative_strength import (
    HyperliquidRelativeStrengthModule,
)
from qualla.evidence.registry import default_registry


UTC = timezone.utc


class NoNetworkRepository:
    def __getattr__(self, name):
        def fail(*args, **kwargs):
            raise AssertionError(f"repository method {name} must not be called")

        return fail


def test_relative_strength_is_cutoff_bounded_and_future_append_invariant() -> None:
    target, btc, eth = _frames()
    evaluation_at = target["end_time"].iloc[-1].to_pydatetime()
    bounce_start = target["time"].iloc[-18].to_pydatetime()
    config = RelativeStrengthConfig(interval="4h")
    before = compute_relative_strength_features(
        target,
        btc,
        eth,
        evaluation_at=evaluation_at,
        bounce_start_at=bounce_start,
        config=config,
    )

    future_time = target["time"].iloc[-1] + pd.Timedelta(hours=4)
    appended_target = pd.concat(
        [target, _one_bar("SOL", future_time, close=1_000_000.0)],
        ignore_index=True,
    )
    appended_btc = pd.concat(
        [btc, _one_bar("BTC", future_time, close=0.01)],
        ignore_index=True,
    )
    appended_eth = pd.concat(
        [eth, _one_bar("ETH", future_time, close=10_000_000.0)],
        ignore_index=True,
    )
    after = compute_relative_strength_features(
        appended_target,
        appended_btc,
        appended_eth,
        evaluation_at=evaluation_at,
        bounce_start_at=bounce_start,
        config=config,
    )

    assert before.failure_score == pytest.approx(after.failure_score)
    assert before.metrics["residual_3d"] == pytest.approx(after.metrics["residual_3d"])
    assert before.last_complete_close_time == after.last_complete_close_time


def test_bounce_window_excludes_anchor_candle_and_path_formula_is_deterministic() -> None:
    target, _, _ = _frames(count=80)
    anchor_row = target.iloc[-8]
    window = resolve_bounce_window(
        target,
        evaluation_at=target["end_time"].iloc[-1],
        bounce_start_at=anchor_row["time"],
        bounce_anchor_price=float(anchor_row["low"]),
        interval="4h",
    )

    assert window.measurement["time"].iloc[0] == target.iloc[-7]["time"]
    path = compute_path_efficiency(
        window.measurement,
        anchor_price=window.anchor_price,
    )
    assert 0.0 <= path["path_efficiency_close"] <= 1.0
    assert -1.0 <= path["signed_path_efficiency"] <= 1.0


def test_candle_avwap_excludes_partial_anchor_bucket() -> None:
    times = pd.date_range("2026-06-24T00:00:00Z", periods=3, freq="1h")
    candles = pd.DataFrame(
        [
            _bar("SOL", times[0], 10.0, volume=100.0),
            _bar("SOL", times[1], 20.0, volume=2.0),
            _bar("SOL", times[2], 30.0, volume=1.0),
        ]
    )
    result = compute_candle_avwap(
        candles,
        anchor_at=times[0] + pd.Timedelta(minutes=30),
        evaluation_at=times[-1] + pd.Timedelta(hours=1),
        interval="1h",
    )

    assert result.effective_anchor_at == times[1]
    assert result.observation_count == 2
    assert result.avwap == pytest.approx((20.0 * 2.0 + 30.0) / 3.0)


def test_participation_concentration_matches_hhi_definitions() -> None:
    even = compute_activity_concentration(pd.Series([1.0, 1.0, 1.0, 1.0]), None)
    burst = compute_activity_concentration(pd.Series([97.0, 1.0, 1.0, 1.0]), None)

    assert even.values["quote_hhi_normalized"] == pytest.approx(0.0)
    assert even.values["effective_quote_bucket_ratio"] == pytest.approx(1.0)
    assert burst.values["top_bucket_quote_share"] == pytest.approx(0.97)
    assert burst.values["quote_hhi_normalized"] > 0.90


def test_candle_modules_emit_directional_provisional_findings_with_neutral_odds() -> None:
    context = _context()
    modules = (
        HyperliquidRelativeStrengthModule(),
        HyperliquidBounceQualityModule(),
        HyperliquidOverheadSupplyModule(),
        HyperliquidParticipationHealthModule(),
    )

    findings = tuple(module.evaluate(context) for module in modules)

    assert all(
        finding.status in {FindingStatus.AVAILABLE, FindingStatus.PARTIAL}
        for finding in findings
    )
    assert all(
        finding.calibration_status == CalibrationStatus.PROVISIONAL
        for finding in findings
    )
    assert all(finding.log_likelihood_ratio == 0.0 for finding in findings)
    assert all(finding.odds_multiplier == 1.0 for finding in findings)
    assert any(abs(finding.failure_score) >= 0.20 for finding in findings)


def test_direct_dataframe_metadata_adapter_avoids_repository_access() -> None:
    target, btc, eth = _frames()
    context = _namespace_context(
        {
            "target_candles": target,
            "btc_candles": btc,
            "eth_candles": eth,
        }
    )

    finding = HyperliquidRelativeStrengthModule().evaluate(context)

    assert finding.status in {FindingStatus.AVAILABLE, FindingStatus.PARTIAL}
    assert finding.source["inputs"]["target"]["adapter"] == "context.metadata"
    assert finding.log_likelihood_ratio == 0.0


def test_missing_candles_return_visible_unavailable_neutral_findings() -> None:
    context = _context(metadata={"candles": {}})
    findings = (
        HyperliquidRelativeStrengthModule().evaluate(context),
        HyperliquidBounceQualityModule().evaluate(context),
        HyperliquidOverheadSupplyModule().evaluate(context),
        HyperliquidParticipationHealthModule().evaluate(context),
    )

    assert all(finding.status == FindingStatus.UNAVAILABLE for finding in findings)
    assert all(finding.failure_score == 0.0 for finding in findings)
    assert all(finding.odds_multiplier == 1.0 for finding in findings)


def test_registry_imports_and_runs_all_candle_modules_without_network() -> None:
    context = _context(
        capabilities={
            "hyperliquid_finalized_candles",
            "setup_bounce_anchor",
            "setup_evaluation_context",
        }
    )
    module_ids = (
        "hyperliquid.relative_strength.v1",
        "hyperliquid.bounce_quality.v1",
        "hyperliquid.overhead_supply.v1",
        "hyperliquid.participation_health.v1",
    )
    execution = default_registry().execute(context, enabled=module_ids)

    assert tuple(finding.module_id for finding in execution) == module_ids
    assert all(finding.status != FindingStatus.ERROR for finding in execution)
    assert all(finding.log_likelihood_ratio == 0.0 for finding in execution)


def _context(metadata=None, *, capabilities=()) -> EvidenceContext:
    target, btc, eth = _frames()
    evaluation_at = target["end_time"].iloc[-1].to_pydatetime()
    bounce_row = target.iloc[-12]
    repository = NoNetworkRepository()
    if metadata is None:
        metadata = {
            "candles": {
                "SOL": _records(target),
                "BTC": _records(btc),
                "ETH": _records(eth),
            }
        }
    return EvidenceContext(
        schema_version=EVIDENCE_CONTEXT_SCHEMA_VERSION,
        setup_id="setup-candles",
        strategy_id="late-bear",
        strategy_version="1",
        setup_side="short",
        setup_score=70.0,
        symbol="SOL",
        underlying_id=None,
        venue="hyperliquid",
        dex="",
        setup_interval="4h",
        analysis_interval="4h",
        market_regime="test",
        evaluation_at=evaluation_at,
        feature_freeze_at=evaluation_at,
        calibration_as_of=evaluation_at,
        data_mode=DataMode.EVENT_TIME_COMPLETE,
        decline_start_at=target["time"].iloc[-80].to_pydatetime(),
        bounce_start_at=bounce_row["time"].to_pydatetime(),
        bounce_anchor_price=Decimal(str(bounce_row["low"])),
        bounce_anchor_kind="setup_low",
        break_level=None,
        break_level_known_at=None,
        structure_anchors=(),
        outcome_version="outcome-v1",
        outcome_definition=OutcomeDefinition(outcome_version="outcome-v1"),
        capabilities=frozenset(capabilities),
        market_data=repository,
        instruments=repository,
        taxonomy=None,
        calibrations=repository,
        collector_health=None,
        metadata=metadata,
    )


def _namespace_context(metadata):
    target = metadata["target_candles"]
    evaluation_at = target["end_time"].iloc[-1].to_pydatetime()
    bounce_row = target.iloc[-12]
    repository = NoNetworkRepository()
    return SimpleNamespace(
        setup_id="setup-dataframe",
        strategy_id="late-bear",
        strategy_version="1",
        setup_side="short",
        symbol="SOL",
        venue="hyperliquid",
        dex="",
        setup_interval="4h",
        analysis_interval="4h",
        market_regime="test",
        evaluation_at=evaluation_at,
        feature_freeze_at=evaluation_at,
        calibration_as_of=evaluation_at,
        data_mode=DataMode.EVENT_TIME_COMPLETE,
        decline_start_at=target["time"].iloc[-80].to_pydatetime(),
        bounce_start_at=bounce_row["time"].to_pydatetime(),
        bounce_anchor_price=Decimal(str(bounce_row["low"])),
        bounce_anchor_kind="setup_low",
        structure_anchors=(),
        outcome_version="outcome-v1",
        market_data=repository,
        calibrations=repository,
        metadata=metadata,
    )


def _frames(count=180):
    times = pd.date_range("2026-01-01", periods=count, freq="4h", tz="UTC")
    index = np.arange(count, dtype=float)
    btc_close = 100.0 * np.exp(index * 0.0008 + np.sin(index / 8.0) * 0.01)
    eth_close = 90.0 * np.exp(index * 0.0007 + np.sin(index / 9.0) * 0.012)
    sol_close = 80.0 * np.exp(index * 0.0005 + np.sin(index / 7.0) * 0.014)
    sol_close[-30:] *= np.exp(np.linspace(0.0, -0.06, 30))
    return (
        _frame("SOL", times, sol_close),
        _frame("BTC", times, btc_close),
        _frame("ETH", times, eth_close),
    )


def _frame(coin, times, close):
    volume = np.linspace(1_000.0, 2_000.0, len(times))
    volume[-12:] = np.linspace(2_000.0, 1_000.0, 12)
    return pd.DataFrame(
        {
            "coin": coin,
            "time": times,
            "end_time": times + pd.Timedelta(hours=4),
            "open": close * 0.998,
            "high": close * 1.01,
            "low": close * 0.99,
            "close": close,
            "volume": volume,
            "trades": np.arange(len(times)) + 100,
            "is_final": True,
        }
    )


def _one_bar(coin, time, close):
    return pd.DataFrame([_bar(coin, time, close, volume=1_000.0)])


def _bar(coin, time, close, *, volume):
    return {
        "coin": coin,
        "time": time,
        "end_time": time + pd.Timedelta(hours=1),
        "open": close,
        "high": close,
        "low": close,
        "close": close,
        "volume": volume,
        "trades": 10,
        "is_final": True,
    }


def _records(frame):
    records = []
    for row in frame.to_dict(orient="records"):
        records.append(
            {
                key: (
                    value.isoformat()
                    if isinstance(value, pd.Timestamp)
                    else value.item()
                    if isinstance(value, np.generic)
                    else value
                )
                for key, value in row.items()
            }
        )
    return tuple(records)

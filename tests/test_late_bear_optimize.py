from __future__ import annotations

import pandas as pd

from qualla.late_bear_optimize import (
    LateBearOptimizationConfig,
    LateBearOptimizationVariant,
    add_market_context_features,
    apply_late_bear_variant,
    run_late_bear_optimization,
    summarize_trade_frame,
    walk_forward_select,
)


def test_late_bear_optimizer_variant_filters_features() -> None:
    trades = _optimizer_trades()
    variant = LateBearOptimizationVariant(
        variant_id="tight",
        stop_model="ma20_reclaim",
        trail_ma=10,
        market_filter="not_bull",
        max_risk_pct=0.04,
        min_bounce_pct=0.16,
        max_bounce_pct=0.22,
        max_ret_90d=-0.40,
        max_adr_pct=0.10,
        min_liquidity_score=10.0,
    )
    filtered = apply_late_bear_variant(trades, variant)
    assert filtered["coin"].tolist() == ["A", "D", "F"]
    assert summarize_trade_frame(filtered)["expectancy_r"] > 0


def test_late_bear_optimizer_reports_train_test_and_walk_forward() -> None:
    trades = _optimizer_trades()
    variants = [
        LateBearOptimizationVariant(
            variant_id="tight",
            stop_model="ma20_reclaim",
            trail_ma=10,
            market_filter=None,
            max_risk_pct=0.04,
            min_bounce_pct=0.16,
            max_bounce_pct=0.22,
            max_ret_90d=-0.40,
            max_adr_pct=0.10,
            min_liquidity_score=10.0,
        ),
        LateBearOptimizationVariant(
            variant_id="loose",
            stop_model="ma20_reclaim",
            trail_ma=10,
            market_filter=None,
            max_risk_pct=0.20,
            min_bounce_pct=0.10,
            max_bounce_pct=0.35,
        ),
    ]
    config = LateBearOptimizationConfig(
        train_fraction=0.50,
        min_train_trades=2,
        min_test_trades=1,
        min_profit_factor=1.0,
        max_largest_win_share=1.0,
        walk_train_days=90,
        walk_test_days=45,
    )
    summary, walk_forward, walk_trades = run_late_bear_optimization(trades, variants, config)
    assert {"train_expectancy_r", "test_expectancy_r", "passes_acceptance"}.issubset(summary.columns)
    assert set(summary["variant_id"]) == {"tight", "loose"}
    assert not walk_forward.empty
    assert "variant_id" in walk_forward.columns
    assert "selected_variant_id" in walk_trades.columns


def test_walk_forward_returns_empty_when_no_variant_qualifies() -> None:
    trades = _optimizer_trades()
    variants = [
        LateBearOptimizationVariant(
            variant_id="impossible",
            stop_model="ma20_reclaim",
            trail_ma=10,
            market_filter=None,
            max_risk_pct=0.001,
        )
    ]
    walk_forward, walk_trades = walk_forward_select(
        trades,
        variants,
        LateBearOptimizationConfig(min_train_trades=2, walk_train_days=90, walk_test_days=45),
    )
    assert walk_forward.empty
    assert walk_trades.empty


def test_market_context_features_can_filter_bull_market_trades() -> None:
    trades = _optimizer_trades()
    btc = _market_frame(
        [
            100,
            99,
            98,
            97,
            96,
            95,
            94,
            93,
            92,
            91,
            90,
            89,
            88,
            87,
            86,
            85,
            84,
            83,
            82,
            81,
            80,
            79,
            78,
            77,
            76,
            75,
            76,
            77,
            78,
            79,
            80,
            81,
            82,
            83,
            84,
            85,
            86,
            87,
            88,
            89,
            90,
            91,
            92,
            93,
            94,
            95,
            96,
            97,
            98,
            99,
            100,
            101,
            102,
            103,
            104,
            105,
            106,
            107,
            108,
            109,
            110,
            111,
            112,
            113,
            114,
            115,
            116,
            117,
            118,
            119,
        ],
        start="2024-12-01",
    )
    enriched = add_market_context_features(trades, btc, btc)
    assert {"market_regime", "btc_below_ma20", "btc_ret_20d"}.issubset(enriched.columns)

    not_bull = apply_late_bear_variant(
        enriched,
        LateBearOptimizationVariant(
            variant_id="not_bull",
            stop_model="ma20_reclaim",
            trail_ma=10,
            market_filter="not_bull",
        ),
    )
    bull = apply_late_bear_variant(
        enriched,
        LateBearOptimizationVariant(
            variant_id="bull",
            stop_model="ma20_reclaim",
            trail_ma=10,
            market_filter="bull",
        ),
    )
    assert len(not_bull) < len(enriched)
    assert len(bull) > 0


def _optimizer_trades() -> pd.DataFrame:
    rows = [
        _trade("A", "2025-01-01", 2.4, 0.03, 0.18, -0.50, 0.07, 20),
        _trade("B", "2025-01-15", -1.0, 0.08, 0.30, -0.30, 0.11, 20),
        _trade("C", "2025-02-01", -0.8, 0.05, 0.14, -0.55, 0.08, 5),
        _trade("D", "2025-04-15", 3.2, 0.025, 0.19, -0.60, 0.06, 25),
        _trade("E", "2025-05-01", -0.9, 0.11, 0.28, -0.45, 0.09, 25),
        _trade("F", "2025-06-01", 1.8, 0.035, 0.20, -0.48, 0.07, 18),
    ]
    return pd.DataFrame(rows)


def _market_frame(closes: list[float], start: str) -> pd.DataFrame:
    times = pd.date_range(start, periods=len(closes), freq="D", tz="UTC")
    return pd.DataFrame(
        {
            "coin": "BTC",
            "time": times,
            "open": closes,
            "high": [value * 1.01 for value in closes],
            "low": [value * 0.99 for value in closes],
            "close": closes,
            "volume": 1_000_000,
        }
    )


def _trade(
    coin: str,
    date: str,
    net_r: float,
    risk_pct: float,
    bounce_pct: float,
    ret_90d: float,
    adr_pct: float,
    liquidity_score: float,
) -> dict[str, object]:
    entry_time = pd.Timestamp(date, tz="UTC")
    return {
        "coin": coin,
        "signal_time": entry_time - pd.Timedelta(days=1),
        "entry_time": entry_time,
        "exit_time": entry_time + pd.Timedelta(days=10),
        "status_at_signal": "ma10_fail",
        "exit_model": "runner",
        "entry": 1.0,
        "stop": 1.05,
        "target": 0.90,
        "exit": 0.90,
        "exit_reason": "trail_10ma" if net_r > 0 else "ma20_reclaim",
        "partial_exit_time": entry_time + pd.Timedelta(days=2) if net_r > 0 else None,
        "partial_exit": 0.90 if net_r > 0 else 0.0,
        "partial_fraction": 0.5 if net_r > 0 else 0.0,
        "trail_ma": 10,
        "stop_model": "ma20_reclaim",
        "gross_pct": net_r * risk_pct,
        "net_pct": net_r * risk_pct,
        "risk_pct": risk_pct,
        "gross_r": net_r,
        "net_r": net_r,
        "mfe_r": max(net_r + 1.0, 0.1),
        "mae_r": 0.2 if net_r > 0 else 1.1,
        "holding_bars": 10,
        "setup_score": 75.0,
        "adr_pct": adr_pct,
        "ret_30d": -0.25,
        "ret_90d": ret_90d,
        "ret_180d": -0.55,
        "bounce_pct": bounce_pct,
        "liquidity_score": liquidity_score,
    }

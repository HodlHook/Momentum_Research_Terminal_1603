# Candle Evidence Backtest Runbook

## Purpose

This is the first executable evidence test. It measures whether the three
historically reconstructable candle modules distinguish profitable short
setups from unprofitable ones:

- Relative strength versus BTC/ETH.
- Bounce quality.
- Candle-derived anchored VWAP and overhead supply.

It does not test trade flow, positioning, spot/perp leadership, sector
taxonomy, participation, token supply, or order-book evidence.

## Command

From the repository root:

```bash
qualla evidence backtest-candles
```

To rerun only calibration and reporting from an existing materialized dataset:

```bash
qualla evidence backtest-candles --reuse-dataset
```

Default outputs are written under:

```text
reports/evidence_candle_backtest/
```

## Historical decision contract

One observation is one saved baseline strategy trade.

- `signal_time` identifies the daily signal candle.
- `evaluation_at` is the end of that completed signal candle.
- The signal candle is therefore available to evidence, but later candles are
  not.
- The bounce anchor is the detector's first-leg-end candle low. It is not
  moved to a later low after observing the completed setup.
- The research outcome is `net_r > 0` from the saved strategy trade.
- `outcome_at` is the end of the recorded exit candle.

The outcome is deliberately labeled research-only. Production calibration
still requires the central target-before-stop outcome contract.

## Cohorts

The command evaluates:

1. `home_run_baseline` — every saved weak-bear home-run short.
2. `home_run_adr10_ret30` — baseline rows with ADR above 10% and 30-day return
   at or below -20%.
3. `home_run_retest_05` — the saved 0.5R retest-entry outcomes joined to the
   same signal-time evidence.

## Walk-forward protocol

- Observations are ordered chronologically.
- The initial chronological block is training-only.
- Each later block is predicted once by an outer walk-forward fold.
- Training observations whose outcomes were unresolved at the test boundary
  are purged.
- An additional one-day embargo is applied by default.
- Score buckets and thresholds are fitted on training data only.
- Inner walk-forward predictions determine a conservative reliability
  discount.
- Feature masks require at least 25 training observations by default.
- The selection threshold is learned from the top 20% tail of each outer
  training fold.

Random train/test splits are not used.

## Compared models

- Strategy base rate.
- Existing setup score.
- Each candle evidence module independently.
- Combined candle evidence with price-structure correlation caps.
- Setup score plus combined candle evidence as an incremental diagnostic.

## Outputs

- `candle_evidence_dataset.csv` — point-in-time materialized module scores.
- `dataset_issues.csv` — missing detector matches, candles, or evaluation
  errors.
- `oos_predictions.csv` — one prediction per outer-fold test row.
- `model_summary.csv` — probability and selected-trade performance.
- `coverage.csv` — module availability and quality by cohort.
- `walk_forward_folds.csv` — fold boundaries, purging, thresholds, and mapping
  support.
- `sensitivity.csv` — robustness across alternative fold counts, bucket counts,
  minimum support, and embargo lengths.
- `evidence_candle_backtest.md` — compact human-readable report.

## Interpretation gates

Lower Brier score and log loss are better. A module is not considered useful
merely because its selected trades made money. It should:

- improve probability metrics versus the strategy base rate;
- remain stable across chronological folds;
- show incremental value beyond the existing setup score;
- retain adequate feature coverage;
- improve expectancy or drawdown under a threshold learned without test
  outcomes.

No artifact is published by this command. A positive result authorizes further
research, not live probability display.

# Loss-Control And Short Strategy Testing Plan

Date: 2026-06-19

## Goal

Test only strategy changes that can improve trade quality with hard data.

Primary question:

```text
Can we improve win rate and/or reduce average loss without killing average win, median win, and expectancy?
```

Every optimization must be backtested and compared against its own baseline.

## Current Buckets

### 1. Original Short Bear

Current baseline:

```text
Trades: 185
Win rate: 55.1%
Expectancy: +0.183R
Average win: +0.888R
Median win: +0.880R
Average loss: -0.684R
Median loss: -0.808R
Profit factor: 1.60
```

Interpretation:

This is a higher-win-rate, smaller-win strategy. It is closer to a tactical/fixed-target short than a Qullamaggie home-run short.

Current decision:

```text
Keep baseline.
Do not add aggressive loss-control overlays yet.
```

Loss-control overlays tested so far did not improve expectancy.

Next tests:

```text
- Score filters: setup_score >= 50, >= 60, >= 70
- Regime refinements inside bear market
- Fixed target variants: 1R, 1.5R, 2R, 2.5R
- Stop model variants
- Time stop variants
```

Acceptance:

```text
Keep only if win rate stays high and expectancy improves.
```

## 2. Home-Run Short Weak Bear

Current baseline:

```text
Trades: 116
Win rate: 40.5%
Expectancy: +0.704R
Average win: +2.869R
Median win: +3.205R
Average loss: -0.771R
Median loss: -0.815R
Profit factor: 2.54
```

Interpretation:

This is the closest current bucket to a Qullamaggie-style short. Lower win rate is acceptable because median winner is large.

Current decision:

```text
Keep runner exit.
Do not use aggressive breakeven or failed-breakdown exits by default.
```

Loss-control finding:

```text
Soft -0.25R stop after +1R:
Expectancy drops from +0.704R to +0.674R.

Breakeven after +1R:
Expectancy drops from +0.704R to +0.504R.
Average win drops from +2.869R to +1.875R.
```

So loss-control improved some losses but damaged home-run winners.

Promising filters to test deeper:

```text
ADR > 10%:
Win rate: 54.0%
Expectancy: +1.342R
Average loss stays about the same.

ret_30d <= -20%:
Win rate: 48.3%
Expectancy: +1.073R
Average loss stays about the same.
```

Next tests:

```text
- ADR > 8%, > 10%, > 12%
- ret_30d <= -10%, <= -20%, <= -30%
- combine ADR + ret_30d filters
- partial at 1.5R, 2R, 2.5R
- trail MA: 10, 20, 50
- soft stop after +1R: -0.25R, -0.5R
- no breakeven unless walk-forward proves it
```

Acceptance:

```text
Keep if expectancy improves without median win collapsing below 2.5R.
```

## 3. Strict Filtered 10MA Fail

Current baseline:

```text
Trades: 67
Win rate: 53.7%
Expectancy: +1.164R
Average win: +2.947R
Median win: +2.558R
Average loss: -0.907R
Median loss: -1.037R
Profit factor: 3.77
```

Current strict filter:

```text
BTC 20d return >= 0
Coin ret_90d <= -40%
Bounce 12-25%
Risk <= 8%
10MA fail
```

Interpretation:

This is the best current relative-weakness short bucket. It works when BTC is stable/bouncing but the coin still fails.

Kept overlays:

```text
No +0.5R by 2 bars:
Expectancy improves from +1.164R to +1.188R.
Average win unchanged.
Median win unchanged.
Average loss improves from -0.907R to -0.855R.

No +1R by 3 bars:
Win rate improves from 53.7% to 58.2%.
Expectancy improves to +1.189R.
Average/median win slightly lower.
Average loss basically unchanged.
```

Promising filters to test deeper:

```text
ret_30d between -50% and -20%:
Win rate: 71.4%
Expectancy: +1.877R

ret_30d <= -20%:
Win rate: 69.8%
Expectancy: +1.818R
```

Next tests:

```text
- ret_30d <= -10%, <= -20%, <= -30%
- ret_30d between -50% and -20%
- risk <= 4%, <= 6%, <= 8%
- bounce 10-20%, 12-22%, 12-25%, 16-25%
- ADR 4-8%, 4-10%, >10%
- no +0.5R by 1/2/3 bars
- no +1R by 3/5/7 bars
- pilot entry on 10MA fail, add on support break
```

Acceptance:

```text
Keep if expectancy improves and sample remains large enough.
Do not keep tiny one-period winners without walk-forward proof.
```

## 4. Raw 10MA Fail

Current baseline:

```text
Trades: 970
Win rate: 27.7%
Expectancy: -0.092R
Average win: +1.778R
Median win: +1.507R
Average loss: -0.809R
Median loss: -0.876R
Profit factor: 0.84
```

Interpretation:

Raw 10MA fail is not tradable as-is.

Best overlay so far:

```text
No +0.5R by 2 bars:
Expectancy improves from -0.092R to -0.071R.
Still negative.
```

Current decision:

```text
Do not trade raw 10MA fail.
Use it only as a control group.
```

Next tests:

```text
- Use raw only to prove that filters are adding edge.
- Do not optimize raw into production unless it turns positive in walk-forward.
```

## Loss-Control Rules Tested So Far

```text
- Close above 10MA before +1R
- Close beyond entry after 1/2/3 bars
- Failed breakdown close after 1/2/3 bars
- No +0.5R by 1/2/3 bars
- No +1R by 3/5/7 bars
- Breakeven after +1R
- Soft breakeven: stop to -0.25R after +1R
- No +0.5R by 2 bars plus breakeven after +1R
- 10MA reclaim plus breakeven after +1R
```

## Entry-Quality Tests Added

Report:

```text
reports/loss_control_entry_tests/loss_control_summary.csv
reports/loss_control_entry_tests/loss_control_trades.csv
reports/loss_control_entry_tests/loss_control_summary.md
```

Added tests:

```text
- Retest entry 0.25R closer to invalidation within 3 bars
- Retest entry 0.5R closer to invalidation within 3 bars
- Retest entry 0.25R closer to invalidation within 5 bars
- Half-size pilot unless +0.5R confirmation by 2 bars
- Half-size pilot unless +1R confirmation by 3 bars
```

Important note:

```text
Retest-entry variants can skip many trades, so use opportunity_expectancy_r
as the fair comparison against baseline.
```

### Entry-Quality Results

Original short bear:

```text
Baseline:
Win rate: 55.1%
Expectancy: +0.183R

Best retest entry:
Retest 0.5R within 3 bars
Executed trades: 44 / 185
Per-executed expectancy: +0.374R
Opportunity expectancy: +0.089R

Decision:
Do not keep retest entry for this bucket. It improves taken trades but skips
too many opportunities and lowers opportunity expectancy.
```

Home-run short weak bear:

```text
Baseline:
Win rate: 40.5%
Expectancy: +0.704R

Pilot half unless +0.5R by 2 bars:
Expectancy: +0.456R
Average loss improves, but average win collapses.

Decision:
Do not use pilot sizing on home-run runner bucket yet. It cuts the right tail.
```

Raw 10MA fail:

```text
Baseline:
Win rate: 27.7%
Expectancy: -0.092R

Pilot half unless +1R by 3 bars:
Expectancy: +0.079R
Average loss improves from -0.809R to -0.498R.

Retest 0.5R within 3 bars:
Executed trades: 232 / 970
Per-executed expectancy: +0.147R
Opportunity expectancy: +0.035R

Decision:
Raw 10MA fail is still not promoted to trading, but pilot sizing and deep
retest entry both turn it positive in this sample. These are research-only
until walk-forward tested.
```

Strict filtered 10MA fail:

```text
Baseline:
Win rate: 53.7%
Expectancy: +1.164R
Average win: +2.947R
Median win: +2.558R
Average loss: -0.907R
Median loss: -1.037R

Pilot half unless +1R by 3 bars:
Win rate: 53.7%
Expectancy: +1.265R
Average win: +2.904R
Median win: +2.558R
Average loss: -0.637R
Median loss: -0.525R
Profit factor: 5.29

Pilot half unless +0.5R by 2 bars:
Win rate: 53.7%
Expectancy: +1.245R
Average win: +2.947R
Median win: +2.558R
Average loss: -0.732R
Median loss: -0.560R
Profit factor: 4.67

Decision:
Promote both pilot-sizing variants to walk-forward testing. This is the best
new loss-reduction idea because it improves loss profile without killing
median winner.
```

## What We Learned

### Loss Control Helps Only If It Does Not Kill The Winner

Aggressive cuts reduce average loss, but often destroy average win and expectancy.

For Qullamaggie-style runners:

```text
Do not choke the home run.
Use filters and better entries before tight exits.
```

### Wider Stops Are Not Real R Improvement By Themselves

Wider stops make losses smaller in R, but also shrink winners in R.

Example:

```text
Strict filtered 10MA fail baseline:
Expectancy: +1.164R
Average win: +2.947R
Average loss: -0.907R

If R denominator is 1.5x wider:
Expectancy: +0.776R
Average win: +1.965R
Average loss: -0.605R
```

So wider stop only helps if it also increases win rate or keeps more large winners alive.

## Metrics Required For Every Test

Every report must include:

```text
trades
win rate
expectancy R
average win R
median win R
average loss R
median loss R
p75 win R
p90 win R
profit factor
max drawdown R
MFE >= 1R / 2R / 3R
walk-forward result
```

## Testing Order

### Phase 1: Kept Variants Only

Test:

```text
1. Home-run short weak bear baseline
2. Home-run short weak bear with ADR and ret_30d filters
3. Strict filtered 10MA fail baseline
4. Strict filtered 10MA fail with no-follow-through overlays
5. Original short bear fixed-target variants
6. Raw 10MA fail as control only
```

### Phase 2: Combine Filters

Only combine filters that individually improved expectancy or win rate without killing average/median win.

Candidate combinations:

```text
Home-run short weak bear:
- ADR > 10%
- ret_30d <= -20%
- ADR > 10% AND ret_30d <= -20%

Strict filtered 10MA fail:
- ret_30d <= -20%
- ret_30d between -50% and -20%
- no +0.5R by 2 bars
- no +1R by 3 bars
- pilot half unless +0.5R by 2 bars
- pilot half unless +1R by 3 bars
```

### Phase 3: Walk-Forward

For any promising variant:

```text
Train window
Test window
Rolling walk-forward
Reject if edge disappears out of sample
Reject if only one period creates the edge
Reject if largest winner explains too much of total profit
```

## Production Rule

Nothing becomes a scanner rule until it passes:

```text
1. Baseline improvement
2. Enough trades
3. Walk-forward proof
4. No excessive largest-winner dependence
5. Clear daily execution rule
```

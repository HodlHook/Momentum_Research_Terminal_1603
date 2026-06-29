# Massive Binance Futures Strategy Test

Data source: local `data/binance_futures` daily candles, 191 assets, 200,817 bars, date span 2019-09-08 to 2026-06-19. Funding/open-interest history is not broad enough yet, so these are price-action plus fee/slippage tests, not complete venue-cost tests.

## Baseline Results

| Bucket | Trades | Win Rate | Expectancy R | Profit Factor | Max DD R | Read |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Original short bear | 1186 | 52.45% | 0.004 | 1.010 | 38.379 | Flat after expansion |
| Home-run short weak bear | 888 | 43.58% | 0.127 | 1.227 | 28.370 | Positive but weaker |
| Raw 10MA fail | 970 | 27.73% | -0.092 | 0.843 | 130.209 | Reject as standalone |
| Strict filtered 10MA fail | 67 | 53.73% | 1.164 | 3.775 | 7.916 | Positive but sparse |

## Kept Variant Walk-Forward

| family | variant_id | all_trades | all_expectancy_r | walk_trades | walk_win_rate | walk_expectancy_r | walk_profit_factor | walk_max_drawdown_r | selected_windows | total_windows |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| strict_filtered_10ma_fail | strict_10ma_ret30_m50_to_m20 | 42 | 1.8767 | 12 | 0.5000 | 1.2116 | 3.9149 | 1.8431 | 2 | 19 |
| strict_filtered_10ma_fail | strict_10ma_ret30_le_m20_no_0p5r_by_2b | 43 | 1.8547 | 13 | 0.4615 | 1.1900 | 4.8139 | 1.6895 | 2 | 19 |
| strict_filtered_10ma_fail | strict_10ma_pilot_1r_by_3b | 67 | 1.2654 | 29 | 0.3103 | 0.4659 | 2.2274 | 3.2529 | 3 | 20 |
| strict_filtered_10ma_fail | strict_10ma_pilot_0p5r_by_2b | 67 | 1.2448 | 29 | 0.3103 | 0.3772 | 1.8052 | 4.5389 | 3 | 20 |
| home_run_short_weak_bear | home_run_short_weak_bear_adr_gt_10_ret30_le_m20 | 279 | 0.2239 | 122 | 0.5410 | 0.3571 | 1.7867 | 22.7665 | 10 | 35 |
| strict_filtered_10ma_fail | strict_10ma_baseline | 67 | 1.1641 | 29 | 0.3103 | 0.2634 | 1.4526 | 6.4428 | 3 | 20 |
| home_run_short_weak_bear | home_run_short_weak_bear_adr_gt_10 | 407 | 0.1293 | 198 | 0.4697 | 0.1414 | 1.2673 | 47.5100 | 12 | 35 |
| home_run_short_weak_bear | home_run_short_weak_bear_baseline | 888 | 0.1270 | 373 | 0.3968 | 0.0253 | 1.0425 | 117.5602 | 14 | 35 |
| original_short_bear | original_short_bear_score_ge_50 | 920 | -0.0006 | 194 | 0.4948 | -0.0799 | 0.7633 | 38.8291 | 7 | 35 |
| original_short_bear | original_short_bear_baseline | 1186 | 0.0038 | 155 | 0.2774 | -0.3881 | 0.2772 | 70.5747 | 8 | 35 |


## All Loss-Control Walk-Forward, Top By Bucket

### original_short_bear

| family | rule_id | all_trades | all_expectancy_r | walk_trades | walk_win_rate | walk_expectancy_r | walk_profit_factor | walk_max_drawdown_r | selected_windows | total_windows |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| original_short_bear | retest_entry_0.25r_within_5b | 694 | 0.0378 | 170 | 0.6176 | 0.2235 | 1.6888 | 22.2588 | 7 | 35 |
| original_short_bear | retest_entry_0.25r_within_3b | 622 | 0.0256 | 149 | 0.5705 | 0.1482 | 1.4036 | 24.3025 | 8 | 35 |
| original_short_bear | retest_entry_0.5r_within_3b | 313 | 0.2210 | 89 | 0.3820 | 0.1221 | 1.1948 | 29.1155 | 12 | 33 |
| original_short_bear | no_0.5r_followthrough_by_1b | 1186 | 0.0102 | 450 | 0.4756 | -0.0384 | 0.6456 | 22.8440 | 13 | 35 |
| original_short_bear | pilot_half_confirm_1r_by_3b | 1186 | 0.0311 | 515 | 0.4563 | -0.0416 | 0.8062 | 62.7715 | 15 | 35 |


### home_run_short_weak_bear

| family | rule_id | all_trades | all_expectancy_r | walk_trades | walk_win_rate | walk_expectancy_r | walk_profit_factor | walk_max_drawdown_r | selected_windows | total_windows |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| home_run_short_weak_bear | retest_entry_0.5r_within_3b | 247 | 0.4823 | 107 | 0.2897 | 0.4776 | 1.6583 | 22.4512 | 14 | 33 |
| home_run_short_weak_bear | retest_entry_0.25r_within_5b | 550 | 0.2898 | 312 | 0.4135 | 0.3952 | 1.6652 | 69.6802 | 15 | 35 |
| home_run_short_weak_bear | retest_entry_0.25r_within_3b | 490 | 0.2814 | 284 | 0.3873 | 0.3306 | 1.5325 | 72.9991 | 16 | 35 |
| home_run_short_weak_bear | breakeven_after_1r | 888 | 0.1071 | 333 | 0.3634 | 0.0828 | 1.1729 | 85.2028 | 13 | 35 |
| home_run_short_weak_bear | soft_be_minus_0.25r_after_1r | 888 | 0.1238 | 333 | 0.3814 | 0.0792 | 1.1547 | 85.2681 | 13 | 35 |


### raw_10ma_fail

| family | rule_id | all_trades | all_expectancy_r | walk_trades | walk_win_rate | walk_expectancy_r | walk_profit_factor | walk_max_drawdown_r | selected_windows | total_windows |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| raw_10ma_fail | pilot_half_confirm_1r_by_3b | 970 | 0.0790 | 616 | 0.2305 | -0.0776 | 0.7865 | 73.5382 | 11 | 31 |
| raw_10ma_fail | pilot_half_confirm_0.5r_by_2b | 970 | 0.0418 | 649 | 0.2373 | -0.1104 | 0.7381 | 106.0582 | 12 | 31 |
| raw_10ma_fail | retest_entry_0.5r_within_3b | 232 | 0.1466 | 65 | 0.2769 | -0.1179 | 0.7070 | 19.1179 | 10 | 30 |
| raw_10ma_fail | retest_entry_0.25r_within_5b | 379 | -0.0507 | 116 | 0.1552 | -0.1592 | 0.6418 | 33.9631 | 11 | 30 |
| raw_10ma_fail | retest_entry_0.25r_within_3b | 347 | -0.0499 | 102 | 0.1373 | -0.1658 | 0.6596 | 32.3071 | 11 | 30 |


### strict_filtered_10ma_fail

| family | rule_id | all_trades | all_expectancy_r | walk_trades | walk_win_rate | walk_expectancy_r | walk_profit_factor | walk_max_drawdown_r | selected_windows | total_windows |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| strict_filtered_10ma_fail | pilot_half_confirm_1r_by_3b | 67 | 1.2654 | 29 | 0.3103 | 0.4659 | 2.2274 | 3.2529 | 3 | 20 |
| strict_filtered_10ma_fail | pilot_half_confirm_0.5r_by_2b | 67 | 1.2448 | 29 | 0.3103 | 0.3772 | 1.8052 | 4.5389 | 3 | 20 |
| strict_filtered_10ma_fail | no_1r_followthrough_by_3b | 67 | 1.1895 | 29 | 0.3793 | 0.3462 | 1.6719 | 5.1449 | 3 | 20 |
| strict_filtered_10ma_fail | no_0.5r_followthrough_by_2b | 67 | 1.1879 | 29 | 0.3103 | 0.3186 | 1.6047 | 5.7768 | 3 | 20 |
| strict_filtered_10ma_fail | no_0.5r_followthrough_by_3b | 67 | 1.1793 | 29 | 0.3103 | 0.2987 | 1.5461 | 5.9141 | 3 | 20 |


## Interpretation

- The small-sample champion, `home_run_short_weak_bear_adr_gt_10`, weakens materially on the expanded Binance sample.
- The better expanded-sample home-run variant is stricter: `ADR > 10% and ret_30d <= -20%`, with walk-forward expectancy around +0.357R.
- Raw 10MA fail is rejected: its best overlays are positive full-sample but negative walk-forward.
- Strict filtered 10MA remains promising but sparse: 67 total trades, 29 walk-forward trades, selected in only 3/20 windows.
- The strongest broad subversion is home-run short with retest entry, especially `retest_entry_0.5r_within_3b`, but this changes the entry model and must be studied as its own strategy.

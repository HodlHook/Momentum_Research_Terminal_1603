# Module 01: Hyperliquid Relative Strength

## Status

- Module ID: `hyperliquid.relative_strength.v1`
- Module type: optional evidence provider
- Primary venue: Hyperliquid
- Primary interval: `4h`
- Correlation group: `market-relative`
- Required inputs: target, `BTC`, and `ETH` completed candles
- Optional input: point-in-time Hyperliquid universe snapshots
- Output: one standardized `EvidenceFinding`
- Trading authority: none

This module is an independent Lego piece. It may be disabled, unavailable,
stale, partially populated, or fail during evaluation without preventing setup
detection, backtesting, scanning, or rating with the remaining evidence
modules. When it cannot produce calibrated evidence, it contributes neutral
odds.

Normative terms in this document use the following meanings:

- **Must** is required for correctness, point-in-time safety, or interoperability.
- **Should** is the recommended initial implementation and may be changed only
  through versioned configuration.
- **May** is optional and must not become an undeclared dependency.

The production evaluator must be pure with respect to external systems: it
reads already-collected, point-in-time data and calibration artifacts, and it
does not make Hyperliquid network requests while rating a setup.

## Purpose

The module answers:

> Is this coin behaving weaker or stronger than expected relative to BTC and
> ETH during the decline, bounce, and current market regime?

The trading hypothesis is:

- A coin that falls harder than BTC and ETH, recovers less during market
  bounces, and repeatedly underperforms after adjusting for its normal beta is
  more likely to fail after a bounce.
- A coin that resists BTC and ETH weakness, retains gains during pullbacks, and
  outperforms when the benchmark recovers is more likely to hold and later
  pump.

The module supplies evidence, not a trade decision. It must not place orders,
reject setups, alter stops, or independently decide whether a setup is valid.

## Scope

### Included

- Relative returns against a BTC/ETH benchmark
- Beta-adjusted performance
- Performance during benchmark up and down periods
- Drawdown resilience
- Participation in the current bounce
- Relative-price trend
- Optional cross-sectional rank within the Hyperliquid perpetual universe

### Excluded

- Sector-relative strength and sector breadth
- Funding and open interest
- Spot-versus-perpetual divergence
- Taker flow and CVD
- Order-book liquidity and imbalance
- Volume-quality analysis
- Token unlock and supply information

Those are separate evidence modules. Keeping the boundaries explicit prevents
the rating engine from counting correlated observations as independent proof.

## Hyperliquid data sources

### Candle history and initialization

Use the Hyperliquid Info endpoint:

```http
POST https://api.hyperliquid.xyz/info
Content-Type: application/json

{
  "type": "candleSnapshot",
  "req": {
    "coin": "SOL",
    "interval": "4h",
    "startTime": 1710000000000,
    "endTime": 1715000000000
  }
}
```

Request matching candles for:

- The target coin
- `BTC`
- `ETH`
- Eligible universe coins when cross-sectional ranking is enabled

Hyperliquid limits candle responses to the most recent 5,000 candles. The
collector therefore needs to persist candles locally and continue recording
them. API retrieval alone is not sufficient for long historical calibration.

### Instrument discovery

Use:

```http
POST https://api.hyperliquid.xyz/info
Content-Type: application/json

{"type": "metaAndAssetCtxs"}
```

For the first perpetual dex, omit `dex` or use the empty string. If HIP-3
markets are enabled, first enumerate perpetual dexs:

```http
POST https://api.hyperliquid.xyz/info
Content-Type: application/json

{"type": "perpDexs"}
```

Then request `metaAndAssetCtxs` separately for each configured dex. The module
must not silently mix the primary dex universe with a HIP-3 universe.

This response is useful for:

- Discovering the current perpetual universe
- Identifying delisted instruments
- Obtaining instrument metadata
- Recording current mark, mid, previous-day price, and daily notional volume
- Building point-in-time eligibility snapshots for later ranking

The metadata universe and asset-context arrays are positionally aligned.
Current metadata must never be treated as proof that an instrument existed or
was eligible at an earlier backtest timestamp.

### Live updates

Subscribe to candle updates over WebSocket and finalize rows locally:

```json
{
  "method": "subscribe",
  "subscription": {
    "type": "candle",
    "coin": "SOL",
    "interval": "4h"
  }
}
```

An `allMids` subscription may support a provisional live display:

```json
{
  "method": "subscribe",
  "subscription": {
    "type": "allMids"
  }
}
```

Calibrated findings must use completed candles. Mid prices and unfinished
candles may be displayed as provisional information but must not silently
replace finalized feature inputs.

HIP-3 instruments must retain their canonical dex-prefixed Hyperliquid names,
for example `xyz:XYZ100`.

### Historical archive limitation

Hyperliquid's public historical archive may provide asset contexts and other
advanced market data, but it does not provide historical candles. Candle
history needed beyond the API's recent-candle window must therefore come from
this project's own continuous recorder or another explicitly versioned,
validated source. A secondary candle source must not be silently mixed into a
calibration fitted on Hyperliquid-native candles.

### Source field mapping and collection rules

Hyperliquid candle payloads use compact fields. The collector must preserve
their meaning before normalizing them:

| API field | Normalized field | Meaning |
| --- | --- | --- |
| `t` | `open_time` | Candle open in epoch milliseconds |
| `T` | `close_time` | Candle close in epoch milliseconds |
| `s` | `coin` | Canonical Hyperliquid coin |
| `i` | `interval` | Hyperliquid interval |
| `o` | `open` | Open price |
| `h` | `high` | High price |
| `l` | `low` | Low price |
| `c` | `close` | Close price |
| `v` | `base_volume` | Base-unit volume |
| `n` | `trade_count` | Number of trades |

Numeric strings must be parsed with decimal-safe semantics at ingestion.
Feature computation may use `float64`, but raw values should remain
reconstructable. A candle is final only when:

```text
close_time <= collector_clock - finalization_grace
```

The initial `finalization_grace` should be 5 seconds. A later WebSocket update
for the same `(dex, coin, interval, open_time)` replaces the provisional row;
finalized rows may be corrected only by an audited idempotent upsert. Collector
reconnects must request the missing candle range and deduplicate it before
resuming streaming.

`metaAndAssetCtxs` returns metadata and context arrays that are positionally
aligned for a given response and `dex`. The collector must zip them within that
single response, persist `observed_at`, and never join an old metadata array to
a newer context array.

## Stored data

The names below are recommendations. They may be adapted to an existing market
data abstraction, provided the same information and point-in-time guarantees
are preserved.

### `hl_market_candles`

| Field | Type | Description |
| --- | --- | --- |
| `source` | string | Always `hyperliquid` |
| `dex` | string | Empty for the primary perpetual dex |
| `coin` | string | Canonical Hyperliquid instrument name |
| `interval` | string | For example `1h`, `4h`, or `1d` |
| `open_time` | timestamp | Candle opening time |
| `close_time` | timestamp | Candle closing time |
| `open` | decimal | Open price |
| `high` | decimal | High price |
| `low` | decimal | Low price |
| `close` | decimal | Close price |
| `base_volume` | decimal | Hyperliquid candle volume |
| `trade_count` | integer | Candle trade count, when available |
| `is_final` | boolean | Whether the candle is complete |
| `ingested_at` | timestamp | Collection audit timestamp |

Recommended unique key:

```text
(source, dex, coin, interval, open_time)
```

### `hl_instrument_snapshots`

| Field | Type | Description |
| --- | --- | --- |
| `observed_at` | timestamp | Snapshot timestamp |
| `dex` | string | Perpetual dex identifier |
| `coin` | string | Canonical instrument name |
| `is_listed` | boolean | Listed at this timestamp |
| `is_delisted` | boolean | Delisted at this timestamp |
| `day_notional_volume` | decimal | Current daily notional volume |
| `mark_price` | decimal | Current mark price |
| `metadata_version` | string | Parser/schema version |
| `raw_payload_hash` | string | Audit and deduplication field |

### `relative_strength_snapshots`

| Field | Type | Description |
| --- | --- | --- |
| `setup_id` | string | Setup being evaluated |
| `module_version` | string | Module implementation version |
| `coin` | string | Target instrument |
| `evaluation_at` | timestamp | Exact evidence cutoff |
| `interval` | string | Primary feature interval |
| `benchmark_version` | string | Benchmark weights/configuration |
| `feature_version` | string | Feature definition version |
| `feature_values_json` | JSON | Immutable input feature values |
| `feature_mask` | string | Stable ID for available score inputs |
| `raw_score` | decimal | Pre-calibration module score |
| `data_quality` | decimal | Coverage/quality value |
| `finding_json` | JSON | Exact standardized finding emitted at evaluation |
| `input_hash` | string | Hash of ordered source keys, values, and configuration |
| `created_at` | timestamp | Snapshot creation time |

Feature snapshots used for decisions or backtests are immutable. Recalculation
with a new feature definition must create a new version, not overwrite history.

Recommended unique key:

```text
(setup_id, module_version, feature_version, evaluation_at)
```

### `relative_strength_calibrations`

| Field | Type | Description |
| --- | --- | --- |
| `calibration_version` | string | Immutable artifact ID |
| `module_version` | string | Module implementation used to create the artifact |
| `feature_version` | string | Exact feature definitions |
| `feature_mask` | string | Feature set supported by this calibration |
| `benchmark_version` | string | Benchmark composition and fallback mode |
| `outcome_version` | string | Central strategy outcome definition |
| `strategy_id` | string | Setup family to which the artifact applies |
| `regime_scope` | string | Global or explicitly supported regime |
| `train_start` | timestamp | First training setup cutoff |
| `train_end` | timestamp | Last training setup cutoff |
| `sample_size` | integer | Number of labeled training setups |
| `base_failure_rate` | decimal | Training base rate after shrinkage |
| `normalizer_json` | JSON | Medians, MADs, clips, and feature order |
| `mapping_json` | JSON | Score-to-probability or score-to-LLR mapping |
| `metrics_json` | JSON | Out-of-sample quality metrics |
| `artifact_hash` | string | Reproducibility and integrity hash |
| `created_at` | timestamp | Publication timestamp |

An evaluator must reject a calibration artifact when its module, feature,
benchmark, feature-mask, strategy, or outcome versions do not match the
finding context.

## Benchmark construction

The default benchmark is:

```text
benchmark_return = 0.70 * BTC_return + 0.30 * ETH_return
```

Weights must be configurable and included in `benchmark_version`:

```yaml
benchmark:
  BTC: 0.70
  ETH: 0.30
```

Use log returns:

```text
r(asset, t) = ln(close[t] / close[t - 1])
r_benchmark,t = w_BTC * r_BTC,t + w_ETH * r_ETH,t
```

Target and benchmark candles must be aligned by interval and close timestamp.
Do not forward-fill a missing benchmark candle across more than one expected
interval. A larger gap makes affected features unavailable.

For features that require a benchmark price or wealth path, construct a
dimensionless benchmark wealth index rather than averaging BTC and ETH prices:

```text
B_0 = 1
B_t = B_(t-1) * exp(r_benchmark,t)
```

The weights must sum to `1.0` within numerical tolerance, and each weight must
be non-negative. Rebalancing occurs at every aligned bar because the benchmark
is defined as a fixed-weight return series. Any change to weights, interval,
alignment policy, fallback composition, or rebalance rule creates a new
`benchmark_version`.

### Time alignment and cutoff

All feature input rows must satisfy:

```text
is_final = true
close_time <= evaluation_at
```

The aligned frame is an inner join on exact `close_time` for the target, BTC,
and ETH. Duplicate timestamps are an ingestion error, not a feature-level
choice. The evaluator records:

```text
expected_bars
aligned_bars
target_missing_bars
btc_missing_bars
eth_missing_bars
last_complete_close_time
```

Initial alignment quality:

```text
alignment_quality =
    clamp(aligned_bars / expected_bars, 0, 1)
```

`expected_bars` covers the longest lookback required by the enabled feature
set. A gap that intersects a measured horizon invalidates that feature even if
aggregate alignment quality remains above the minimum.

The default freshness limit is one primary interval plus a 5-minute grace. For
`4h`, the latest complete aligned close may therefore be at most 4 hours and
5 minutes older than `evaluation_at`. This threshold is versioned.

## Feature definitions

The recommended primary interval is `4h`. Supporting `1h` and `1d` views may be
calculated, but the calibrated module must have one declared primary interval
per version.

### Raw relative return

For horizon `h`:

```text
RR_h = coin_return_h - benchmark_return_h
```

Recommended horizons:

```text
4h, 12h, 1d, 3d, 7d
```

A negative value means the coin underperformed the BTC/ETH benchmark.

### Beta-adjusted residual strength

Estimate the target coin's trailing beta:

```text
coin_return_t = alpha + beta * benchmark_return_t + error_t

beta_raw =
    sum((r_benchmark,t - mean(r_benchmark))
        * (r_coin,t - mean(r_coin)))
    / sum((r_benchmark,t - mean(r_benchmark))^2)

beta = clamp(beta_raw, beta_min, beta_max)
```

Default settings:

```text
window: 60 completed 4h bars
minimum: 30 completed 4h bars
beta bounds: 0.25 to 3.50
```

For horizon `h`:

```text
residual_h = coin_return_h - beta * benchmark_return_h
```

This prevents an ordinarily high-beta coin from being labelled weak merely
because it moved farther than BTC.

Use one beta per finding. Its cutoff is the earliest start among all enabled
beta-adjusted feature windows:

```text
beta_cutoff =
    min(
        start_of_longest_residual_horizon,
        start_of_capture_window,
        bounce_anchor_time when bounce_residual is enabled,
        start_of_relative_trend_window
    )
```

The beta fitting window contains only bars with `close_time < beta_cutoff`.
For example, `residual_3d` at a `4h` interval uses 18 return bars and excludes
those 18 bars from beta fitting. This embargo avoids explaining the measured
move with a beta estimated from that same move. Record `beta_cutoff`,
`beta_bars`, `beta_raw`, `beta`, and benchmark variance. If benchmark variance
is below a versioned epsilon, beta is unavailable.

For a multi-bar horizon:

```text
coin_return_h = sum(r_coin,t over h)
benchmark_return_h = sum(r_benchmark,t over h)
residual_h = coin_return_h - beta * benchmark_return_h
```

The intercept is useful as a diagnostic but is not multiplied by the horizon
in the initial residual definition. If a future model includes expected alpha,
that is a new feature version.

### Up/down capture

Capture ratios provide an intuitive description of how much of benchmark
movement the coin experienced. Over a trailing, beta-fitting-independent
capture window `W`:

```text
U = {t in W where r_benchmark,t > up_threshold}
D = {t in W where r_benchmark,t < down_threshold}

up_capture =
    sum(r_coin,t for t in U)
    / sum(r_benchmark,t for t in U)

down_capture =
    sum(r_coin,t for t in D)
    / sum(r_benchmark,t for t in D)
```

Initial thresholds:

```text
up_threshold = 0
down_threshold = trailing 20th percentile of benchmark returns
capture_window = 60 completed 4h bars
minimum_up_bars = 8
minimum_down_bars = 8
```

Both numerator and denominator are negative in a conventional down move, so:

- `up_capture > beta` means stronger-than-expected rally participation.
- `up_capture < beta` means weak participation.
- `down_capture > beta` means the coin lost more than beta predicts.
- `down_capture < beta` means downside resilience.
- Negative `down_capture` means the coin rose while the benchmark fell.

Capture is unstable when the denominator is near zero. The feature is
unavailable when the absolute denominator is below a versioned epsilon or the
minimum directional bar count is not met.

The score should use robust residual summaries rather than raw capture ratios:

```text
up_residual =
    median(r_coin,t - beta * r_benchmark,t for t in U)

down_residual =
    median(r_coin,t - beta * r_benchmark,t for t in D)
```

`up_capture` and `down_capture` remain first-class metrics for explanation,
diagnostics, and later calibration candidates.

### Down-market resilience

Using only prior data, identify bars where the benchmark return is below its
trailing 20th percentile:

```text
down_residual =
    median(r_coin,t - beta * r_benchmark,t for t in D)
```

Interpretation:

- Negative: the coin sells off more than expected during market weakness.
- Positive: the coin absorbs market weakness unusually well.

The percentile threshold at an evaluation timestamp must be calculated from
data available before that timestamp.

### Up-market participation

For benchmark-positive bars:

```text
up_residual =
    median(r_coin,t - beta * r_benchmark,t for t in U)
```

A weak or dead coin often fails to participate even when BTC and ETH rise.

### Relative asymmetry

```text
asymmetry =
    normalized_up_residual + normalized_down_residual
```

Healthy relative behavior means the coin holds better during down periods and
participates or leads during up periods. Weak behavior means it falls harder
during down periods and recovers less during up periods.

### Drawdown resilience

```text
coin_drawdown =
    coin_close / rolling_coin_peak - 1

expected_drawdown =
    beta * benchmark_drawdown

drawdown_resilience =
    coin_drawdown - expected_drawdown
```

More-negative values indicate structural weakness beyond the coin's normal
market sensitivity.

The rolling peak window is a versioned configuration value and must use only
prices available by `evaluation_at`.

### Bounce participation

The setup engine supplies an immutable `bounce_start_at` timestamp:

```text
anchor_close_time =
    max(close_time where close_time <= bounce_start_at)

coin_bounce =
    ln(coin_close_now / coin_close_at_anchor)

benchmark_bounce =
    ln(benchmark_wealth_now / benchmark_wealth_at_anchor)

bounce_residual =
    coin_bounce - beta * benchmark_bounce
```

This measures whether the coin participated in the specific market recovery
that produced the candidate setup.

The evidence module must not discover or retrospectively optimize the bounce
start. It consumes the timestamp defined by the setup engine.

For UI explanation only, expose:

```text
bounce_capture =
    coin_bounce / (beta * benchmark_bounce)
```

`bounce_capture` is unavailable when the expected benchmark move is zero or
negative. `bounce_residual` remains valid whenever both anchor and current
aligned closes exist. If `bounce_start_at` predates the available target or
benchmark history, only bounce-dependent features are missing.

### Relative trend

Create a beta-adjusted cumulative relative-wealth series. Let `P_0` and `B_0`
be the target and benchmark values at the start of the trend window:

```text
log_relative_wealth_t =
    ln(P_t / P_0) - beta * ln(B_t / B_0)

relative_wealth_t = exp(log_relative_wealth_t)
```

Then calculate:

```text
relative_trend =
    exp(EMA(log_relative_wealth, 6)
        - EMA(log_relative_wealth, 18)) - 1

relative_slope =
    OLS_slope(log_relative_wealth over the last 18 bars)
```

A falling relative trend indicates persistent underperformance rather than one
isolated weak candle. The initial score uses `relative_trend`;
`relative_slope` is exposed as a diagnostic and may enter a later calibrated
feature version.

### Optional cross-sectional rank

Among active and sufficiently liquid Hyperliquid perpetuals:

```text
rs_rank_1d = percentile_rank(residual_1d)
rs_rank_3d = percentile_rank(residual_3d)
```

Eligibility must be determined from point-in-time instrument snapshots and a
versioned liquidity rule. If historical universe coverage is unavailable, omit
these features and continue calculating the rest of the module.

The initial eligibility rule should require:

```text
is_listed = true
is_delisted = false
day_notional_volume >= 2_000_000 USD
minimum aligned history satisfied
```

The volume threshold and snapshot lookback are versioned. Use the latest
instrument snapshot with `observed_at <= evaluation_at`; never use today's
volume to decide historical eligibility. Stablecoins, index-like products, and
non-crypto HIP-3 products may be excluded only through a versioned universe
policy.

For `N >= 20` eligible instruments:

```text
rs_rank_h =
    (average_rank_ascending(residual_h) - 1) / (N - 1)
```

This yields `0` for the weakest and `1` for the strongest, with average ranks
for ties. Record `rank_universe_size`, `rank_eligible_count`,
`rank_snapshot_at`, and `universe_policy_version`. If fewer than 20
instruments qualify, ranks are unavailable but benchmark-relative features
remain usable.

## Raw module score

Normalize each included feature using training-period distributions only:

```text
MAD_i = median(abs(x_i - training_median_i))

z_i =
    (x_i - training_median_i)
    / max(1.4826 * MAD_i, normalization_epsilon)

z_i = clamp(z_i, -3, 3)
```

Use the training median and median absolute deviation, then clip normalized
values to `[-3, 3]`. A feature with near-zero training MAD is excluded from
that calibration artifact rather than allowed to create unstable scores.

The initial deterministic score is:

```text
strength_score =
    0.20 * z(residual_1d)
  + 0.15 * z(residual_3d)
  + 0.20 * z(down_residual)
  + 0.15 * z(up_residual)
  + 0.10 * z(drawdown_resilience)
  + 0.15 * z(bounce_residual)
  + 0.05 * z(relative_trend)
```

Convert it to the evidence engine's direction:

```text
failure_score = clamp(-strength_score / 3, -1, 1)
```

Semantics:

- `+1`: strong bounce-failure evidence
- `0`: neutral evidence
- `-1`: strong hold/pump evidence

Weights are versioned configuration, not hidden constants. Missing features
must not simply be replaced with zero inside the full-weight formula. Available
weights should be renormalized only when the configured minimum feature
coverage is met; otherwise the finding is unavailable.

Feature coverage is weight-aware:

```text
feature_coverage =
    sum(configured absolute weights for available features)
    / sum(configured absolute weights for all required score features)
```

When `feature_coverage >= 0.70`, renormalize only the available weights:

```text
effective_weight_i =
    configured_weight_i / sum(configured weights of available features)
```

The resulting `feature_mask` must have a compatible calibration artifact
before it can affect odds. An optional cross-sectional rank is not part of the
initial score shown above. It may be added in a later score version only after
walk-forward evidence shows incremental value beyond the core market-relative
features. Diagnostic-only metrics are not included in `feature_mask`.

### Deterministic evaluation sequence

The implementation must perform these steps in order:

1. Resolve module configuration and versions.
2. Load target, BTC, ETH, bounce anchor, and optional universe data from local
   storage with cutoff `evaluation_at`.
3. Validate finality, freshness, uniqueness, and exact timestamp alignment.
4. Fit lagged beta and derive benchmark wealth.
5. Compute raw metrics and missing-feature reasons.
6. Apply training-fitted normalizers and calculate `failure_score`.
7. Resolve a calibration artifact matching every relevant version and feature
   mask.
8. Calculate calibrated odds impact or neutral odds.
9. Build explanations from deterministic thresholds.
10. Serialize and persist the immutable finding and input hash.

## Interpretation

### Bounce-failure evidence

A bearish finding is supported by a combination of:

- Negative beta-adjusted residual returns
- Weak participation while BTC and ETH rise
- Greater-than-expected losses during benchmark weakness
- Negative bounce residual
- Falling relative-price trend
- Bottom-quartile Hyperliquid rank, when available

### Holding/pump evidence

A bullish finding is supported by a combination of:

- Positive down-market residual
- Shallower drawdown than beta predicts
- Strong participation during a BTC/ETH recovery
- Positive bounce residual
- Improving relative trend
- Top-quartile Hyperliquid rank, when available

Relative strength is not a prediction of absolute appreciation. A relatively
strong coin may still decline when the whole market declines.

Recommended display labels:

```text
Strong failure evidence
Moderate failure evidence
Neutral
Moderate holding evidence
Strong holding evidence
```

Label thresholds are presentational and versioned. The rating engine consumes
calibrated log-likelihood impact, not the label.

## Standard `EvidenceFinding`

Example:

```json
{
  "module_id": "hyperliquid.relative_strength.v1",
  "module_name": "Hyperliquid Relative Strength",
  "status": "available",
  "evaluated_at": "2026-06-24T12:00:00Z",
  "subject": "SOL",
  "verdict": "bounce_failure",
  "failure_score": 0.64,
  "reliability": 0.78,
  "freshness": 1.0,
  "confidence": 0.76,
  "calibration_status": "walk_forward_calibrated",
  "log_likelihood_ratio": 0.31,
  "odds_multiplier": 1.36,
  "sample_size": 284,
  "metrics": {
    "beta": 1.42,
    "beta_bars": 60,
    "up_capture": 0.71,
    "down_capture": 1.63,
    "residual_1d": -0.038,
    "residual_3d": -0.091,
    "down_residual": -0.012,
    "up_residual": -0.008,
    "bounce_residual": -0.054,
    "bounce_capture": 0.46,
    "relative_trend": -0.027,
    "relative_slope": -0.004,
    "rs_rank_3d": 0.14
  },
  "summary": "SOL is recovering materially less than BTC and ETH after adjusting for its normal beta.",
  "drivers": [
    "Bottom 14% of eligible Hyperliquid perpetuals over three days",
    "Lost more than expected during BTC downside bars",
    "Participated weakly in the current benchmark bounce"
  ],
  "contradictions": [
    "Short-term four-hour relative return has improved"
  ],
  "missing": [],
  "data_quality": {
    "coverage": 0.94,
    "alignment_quality": 1.0,
    "completed_bars": 60,
    "missing_features": [],
    "stale_seconds": 0,
    "last_complete_close_time": "2026-06-24T12:00:00Z"
  },
  "module_version": "1.0.0",
  "feature_version": "1.0.0",
  "benchmark_version": "btc70-eth30-4h-v1",
  "feature_mask": "core-v1",
  "calibration_version": "rs-cal-2026-06"
}
```

`probability`, `confidence`, and `failure_score` are distinct:

- `failure_score` describes this module's directional evidence.
- `log_likelihood_ratio` is its calibrated impact on engine odds.
- `confidence` describes how trustworthy this finding is, based on coverage,
  freshness, stability, and calibration support.
- The final failure probability belongs to the rating engine, not this module.

### Finding field contract

| Field | Required | Contract |
| --- | --- | --- |
| `module_id` | yes | Stable registry key |
| `module_name` | yes | Human-readable name |
| `status` | yes | `available`, `partial`, `unavailable`, or `error` |
| `evaluated_at` | yes | UTC evidence cutoff, never wall-clock display time |
| `subject` | yes | Canonical Hyperliquid coin |
| `verdict` | yes | `bounce_failure`, `hold_or_pump`, or `neutral` |
| `failure_score` | yes | Directional value in `[-1, 1]` |
| `reliability` | yes | Calibration reliability in `[0, 1]` |
| `freshness` | yes | Freshness factor in `[0, 1]` |
| `confidence` | yes | Explanatory confidence in `[0, 1]` |
| `calibration_status` | yes | Artifact state described below |
| `log_likelihood_ratio` | yes | Effective bounded odds contribution |
| `odds_multiplier` | yes | Exactly `exp(log_likelihood_ratio)` |
| `sample_size` | yes | Matching calibration sample size or `0` |
| `metrics` | yes | Raw, non-rounded machine values |
| `summary` | yes | One deterministic sentence |
| `drivers` | yes | Zero or more supporting observations |
| `contradictions` | yes | Zero or more opposing observations |
| `missing` | yes | Machine-readable missing reason codes |
| `data_quality` | yes | Coverage, freshness, counts, and gaps |
| version fields | yes | Module, feature, benchmark, and calibration versions |

Allowed calibration states:

```text
walk_forward_calibrated
provisional
stale_calibration
unsupported_feature_mask
not_applicable
```

`confidence` must never be substituted for probability and must never be used
as an odds multiplier. It is a UI/reliability summary derived from data
coverage, freshness, beta stability, rank-universe size, and calibration
support.

## Missing, partial, stale, and failed data

Allowed statuses:

```text
available
partial
unavailable
error
```

Required behavior:

- Missing target candles: `unavailable`.
- Missing BTC: `unavailable` unless a versioned configuration explicitly
  supports an ETH-only fallback.
- Missing ETH: `unavailable` by default; `partial` only if a configured BTC-only
  fallback has its own calibration.
- Fewer than 30 beta bars: omit beta-dependent features.
- Missing historical universe: omit cross-sectional ranks.
- Stale target or benchmark data: `unavailable`.
- Unfinalized candle: exclude it from calibrated calculation.
- Newly listed coin: metrics may be diagnostic, but odds remain neutral until
  minimum history and calibration requirements are met.
- Internal exception: catch it and return `error`.

Fallback benchmark modes must be calibrated separately. Changing benchmark
composition while reusing the full-benchmark calibration is not allowed.

Status precedence and odds behavior:

| Condition | Status | Directional metrics | Odds contribution |
| --- | --- | --- | --- |
| Module disabled or not registered | no finding or `unavailable` by engine convention | none | neutral |
| Required target/BTC/ETH data missing or stale | `unavailable` | optional diagnostics only | neutral |
| Minimum score coverage not met | `unavailable` | available metrics may be shown | neutral |
| Minimum coverage met but optional features missing | `partial` | yes | calibrated only for matching feature mask; otherwise neutral |
| All required features valid | `available` | yes | calibrated only with matching artifact |
| Valid metrics but no production calibration | `available` or `partial` | yes | neutral |
| Unexpected internal exception | `error` | none beyond safe context | neutral |

Machine-readable missing reason codes should include:

```text
target_history_missing
btc_history_missing
eth_history_missing
target_stale
benchmark_stale
unaligned_candles
duplicate_candles
minimum_beta_history
zero_benchmark_variance
minimum_up_bars
minimum_down_bars
bounce_anchor_missing
rank_universe_missing
rank_universe_too_small
unsupported_feature_mask
calibration_missing
calibration_version_mismatch
```

The evaluator must not synthesize zeros for missing metrics. JSON uses `null`
for an unavailable metric and adds the corresponding reason code. Human
summaries should distinguish "neutral observation" from "no observation."

Example unavailable result:

```json
{
  "module_id": "hyperliquid.relative_strength.v1",
  "module_name": "Hyperliquid Relative Strength",
  "status": "unavailable",
  "evaluated_at": "2026-06-24T12:00:00Z",
  "subject": "SOL",
  "verdict": "neutral",
  "failure_score": 0,
  "reliability": 0,
  "freshness": 0,
  "confidence": 0,
  "calibration_status": "not_applicable",
  "log_likelihood_ratio": 0,
  "odds_multiplier": 1,
  "sample_size": 0,
  "metrics": {},
  "summary": "Insufficient completed Hyperliquid history.",
  "drivers": [],
  "contradictions": [],
  "missing": [
    "minimum_beta_history"
  ],
  "data_quality": {
    "coverage": 0.31,
    "alignment_quality": 1.0,
    "completed_bars": 19,
    "missing_features": [
      "beta",
      "residual_1d",
      "residual_3d"
    ],
    "stale_seconds": 0
  },
  "module_version": "1.0.0",
  "feature_version": "1.0.0",
  "benchmark_version": "btc70-eth30-4h-v1",
  "feature_mask": "insufficient-history",
  "calibration_version": null
}
```

An unavailable or failed module always contributes:

```text
log_likelihood_ratio = 0
odds_multiplier = 1
```

The same neutral-odds rule applies to provisional, stale, mismatched, or
unsupported calibration even when the module has a strong directional
`failure_score`.

## Calibration and odds conversion

Outcome labels come from the central strategy evaluator. This module must not
define a private outcome that differs from the setup being rated.

An initial short-setup label may be:

```text
failure:
    the short reaches +2R before its stop, invalidation, or holding-window expiry

hold:
    the stop or invalidation occurs before +2R
```

The exact label, stop definition, invalidation rule, execution assumptions, and
holding window must be versioned with the backtest.

### Walk-forward procedure

1. Detect a setup using only information available at its historical decision
   time.
2. Generate and freeze the module's feature snapshot at that same cutoff.
3. Fit normalizers and any score parameters on the training window only.
4. Produce scores for the next chronological validation window.
5. Estimate score-conditioned failure rates with shrinkage toward the strategy
   base rate.
6. Record out-of-sample predictions and advance the walk-forward window.
7. Evaluate calibration only from concatenated out-of-sample predictions.

Use expanding-window or rolling-window folds, never random train/test splits.
Purge training setups whose outcome windows overlap the validation period, and
apply an embargo at least as long as the maximum outcome holding window when
adjacent setups can share future price bars.

### Probability-to-odds impact

For a calibrated score:

```text
module_odds =
    p_failure_given_score / (1 - p_failure_given_score)

base_odds =
    base_failure_rate / (1 - base_failure_rate)

odds_multiplier =
    module_odds / base_odds

log_likelihood_ratio =
    ln(odds_multiplier)
```

Use beta-binomial shrinkage or another documented Bayesian shrinkage method so
small bins do not generate extreme odds.

Recommended initial safety cap:

```text
log_likelihood_ratio in [-0.70, 0.70]
```

If the calibration sample is too small:

```text
calibration_status = "provisional"
log_likelihood_ratio = 0
odds_multiplier = 1
```

The UI may still explain the observed relative strength, but uncalibrated
evidence must not change the final probability.

### Effective contribution and quality discount

The calibration artifact first produces `raw_log_likelihood_ratio`. Production
uses a conservative reliability discount:

```text
quality_factor =
    feature_coverage
    * alignment_quality
    * freshness_factor

effective_reliability =
    calibration_reliability * quality_factor

log_likelihood_ratio =
    clamp(
        raw_log_likelihood_ratio * effective_reliability,
        -maximum_log_likelihood_impact,
        +maximum_log_likelihood_impact
    )

odds_multiplier = exp(log_likelihood_ratio)
```

Each factor is in `[0, 1]` and its formula is versioned. The initial freshness
factor should be:

```text
1.0                                 age <= one interval
linearly decays from 1.0 to 0.0      one interval < age <= stale limit
0.0                                 age > stale limit
```

The recommended stale limit is one interval plus 5 minutes, which makes this
initial rule effectively binary for finalized `4h` candles. A later
non-binary policy requires recalibration or explicit validation that it does
not alter score conditioning.

`calibration_reliability` should be a documented function of out-of-sample
sample size, fold stability, monotonicity, and calibration error. It may
discount an odds contribution but may never amplify it above the raw
calibrated value.

The central rating engine applies the module LLR to base odds:

```text
final_log_odds =
    base_log_odds
    + capped_market_relative_group_adjustment
```

Because relative strength shares the `market-relative` correlation group with
sector breadth and sector-relative strength, the group combiner must cap or
model their joint contribution. This module does not enforce the group cap
itself.

### Minimum production calibration gates

Initial recommended gates:

```text
total labeled setups >= 200
setups in each reported score bucket >= 25 after shrinkage
walk-forward folds >= 4
no fold contributes more than 50% of validation observations
out-of-sample score-to-failure relationship broadly monotonic
calibration artifact matches current feature and outcome versions
```

These are release gates, not guarantees of predictive value. If a gate fails,
the artifact remains provisional and contributes neutral odds.

### Calibration reporting

Track at minimum:

- Number of setups and outcomes
- Failure base rate
- Brier score
- Log loss
- Expected calibration error
- Reliability table by score/probability bucket
- Failure rate by score quintile
- Odds lift over the base strategy
- Results by market regime
- Results by liquidity band
- Stability across walk-forward folds

A useful module should show broadly monotonic failure rates as
`failure_score` increases. A high in-sample coefficient without out-of-sample
monotonicity is not sufficient.

## Leakage prevention

The implementation must enforce:

- Use only candles with `close_time <= evaluation_at`.
- Exclude a daily candle when the decision occurred before that candle closed.
- Fit beta from bars preceding the evaluated return window.
- Fit medians, deviations, percentile thresholds, weights, and calibration
  mappings on training data only.
- Determine rank eligibility from point-in-time instrument snapshots.
- Never rank against coins not listed or eligible at the historical timestamp.
- Freeze `bounce_start_at` from the setup engine; do not optimize it using later
  price action.
- Freeze the feature snapshot used for each historical decision.
- Do not backfill missing historical observations using future values.
- Do not select thresholds after inspecting final test-period performance.
- Keep the final evaluation period untouched until feature and calibration
  choices are frozen.

Required invariance test:

> Appending arbitrary future candles to the data store must not change the
> serialized finding for an earlier `evaluation_at`.

The equality comparison excludes only storage audit timestamps that are not
part of the finding. It includes metrics, status, feature mask, score,
explanations, calibration selection, LLR, and input hash.

Required leakage test fixtures:

1. **Future candle append:** evaluate, append extreme target/BTC/ETH candles
   after `evaluation_at`, and assert byte-identical canonical finding JSON.
2. **Future universe mutation:** add, delist, or increase volume for instruments
   after the cutoff and assert historical ranks do not change.
3. **Unfinished-bar mutation:** alter the current unfinished candle repeatedly
   and assert the calibrated finding does not change.
4. **Beta horizon embargo:** alter returns inside the measured residual horizon
   and prove the beta estimate itself is unchanged.
5. **Bounce anchor immutability:** alter prices before or after the supplied
   `bounce_start_at` without changing the selected anchor row unexpectedly.
6. **Normalizer isolation:** alter validation/test distributions and assert
   training medians, MADs, clips, and weights are unchanged.
7. **Outcome isolation:** alter labels with decision times after the fold's
   training cutoff and assert the fold artifact is unchanged.
8. **Calibration cutoff:** publish a newer artifact after a historical
   simulation's `as_of` time and assert the simulation continues using the
   artifact available at that `as_of` time.
9. **Pagination order:** return identical candles in different API page order
   and assert the deduplicated finding is identical.
10. **Timezone invariance:** evaluate equivalent UTC instants represented with
    different offsets and assert identical cutoff rows and output.

## Tests

### Formula tests

- Log-return calculation
- BTC/ETH benchmark weighting
- Candle alignment
- Beta estimation and clipping
- Residual-return calculation
- Up/down capture and denominator guards
- Down-market percentile selection
- Drawdown resilience
- Bounce residual
- Relative-wealth EMA trend and slope
- Cross-sectional percentile rank
- Robust normalization and score clipping
- Weight renormalization with optional features

### Behavioral tests

Use deterministic synthetic paths:

- Coin falls more and bounces less than the benchmark: positive failure score.
- Coin holds during a BTC decline: negative failure score.
- High-beta coin moves exactly as beta predicts: approximately neutral.
- Coin leads during both down and up regimes: holding evidence.
- Coin produces one anomalous candle but no persistent weakness: limited
  evidence after robust normalization.

### Missing-data tests

- Missing target candles
- Missing BTC candles
- Missing ETH candles
- Newly listed coin
- Insufficient beta history
- Incomplete current candle
- Gapped benchmark candles
- Stale target candles
- Delisted instrument
- Missing universe snapshots
- API timeout
- Malformed Hyperliquid payload

### Leakage tests

- Future rows appended after `evaluation_at` do not change output.
- Intraday evaluation excludes the unfinished daily candle.
- Beta uses only bars preceding its evaluated horizon.
- Historical rank uses only historical universe members.
- Validation distributions do not affect training normalization.
- Later setup outcomes do not affect earlier calibrated findings.

### Contract and resilience tests

- Module exceptions never crash the evidence engine.
- Disabled module is never invoked.
- Unavailable and error findings contribute odds multiplier `1`.
- Output validates against the shared `EvidenceFinding` schema.
- Removing the module produces the same engine result as disabling it.
- Optional cross-sectional failure does not discard valid benchmark features.
- A fallback benchmark cannot use a calibration fitted for another benchmark.

### Integration tests

- Parse recorded `candleSnapshot` responses.
- Parse recorded `metaAndAssetCtxs` responses.
- Handle canonical HIP-3 instrument names.
- Merge REST initialization with WebSocket candle updates idempotently.
- Persist and retrieve exact point-in-time feature snapshots.

## UI and explanation requirements

Card title:

```text
Relative Strength vs BTC/ETH
```

Primary presentation:

```text
Strong failure evidence
Odds impact: x1.36
Confidence: 76%
```

Example explanation:

> The coin lost more than expected during BTC weakness and recovered only 46%
> of its expected beta-adjusted bounce.

Show:

- One-day and three-day residual strength
- Down-market resilience
- Current bounce participation
- Relative trend
- Cross-sectional rank, when available
- Estimated beta
- Data coverage and freshness
- Calibration sample size and status
- Odds impact

The card must expose both supporting and contradictory observations. Do not
reduce the finding to an unexplained red or green score.

### UI/API field mapping

| UI element | Finding field(s) | Display rule |
| --- | --- | --- |
| Evidence label | `verdict`, `failure_score` | Versioned label thresholds |
| Odds impact | `odds_multiplier`, `log_likelihood_ratio` | Show `x1.00` and neutral reason when not calibrated |
| Confidence | `confidence` | Percentage or 0–100 score, separate from probability |
| Status badge | `status` | Available, partial, unavailable, or error |
| Calibration badge | `calibration_status`, `sample_size` | Include walk-forward sample count |
| Benchmark | `benchmark_version` | Show BTC/ETH weights in drill-down |
| Estimated beta | `metrics.beta` | Two decimals; include fitting bars |
| 1d/3d residual | `metrics.residual_1d`, `metrics.residual_3d` | Signed percentage |
| Up capture | `metrics.up_capture` | Multiple of benchmark move |
| Down capture | `metrics.down_capture` | Multiple; explain lower is more resilient |
| Down resilience | `metrics.down_residual` | Signed percentage or bps |
| Bounce participation | `metrics.bounce_residual`, `metrics.bounce_capture` | Residual primary, capture explanatory |
| RS trend | `metrics.relative_trend`, `metrics.relative_slope` | Signed trend with direction |
| RS rank | `metrics.rs_rank_1d`, `metrics.rs_rank_3d` | Percentile plus universe size |
| Drivers | `drivers[]` | Maximum three by absolute normalized contribution |
| Contradictions | `contradictions[]` | Maximum two strongest opposing observations |
| Missing inputs | `missing[]` | Human labels backed by reason codes |
| Data quality | `data_quality` | Aligned bars, coverage, last close, stale age |
| Versions | version fields | Available in details/debug panel |

Do not round values before scoring or persistence. UI formatting may round
percentages to one decimal, beta to two decimals, and odds multipliers to two
decimals. Tooltips must state that rank `0` is weakest and `1` is strongest,
while a higher `failure_score` means more bounce-failure evidence.

For `unavailable` or `error`, the card remains visible in the evidence ledger
when the module is enabled:

```text
Relative Strength vs BTC/ETH
Unavailable · neutral odds (x1.00)
Reason: ETH benchmark history is stale.
```

Required explanation fields:

```text
summary
drivers[]
contradictions[]
metrics{}
missing[]
data_quality
calibration_status
sample_size
```

When a finding is provisional, label it clearly:

```text
Observed relative weakness; not yet included in probability because historical
calibration is insufficient.
```

## Implementation recommendations

Recommended files:

```text
src/qualla/evidence/contracts.py
src/qualla/evidence/registry.py
src/qualla/evidence/modules/hyperliquid_relative_strength.py
src/qualla/evidence/features/relative_strength.py
src/qualla/evidence/calibration/relative_strength.py
src/qualla/evidence/storage.py

src/qualla/hyperliquid.py
src/qualla/storage.py
src/qualla/ui_server.py
src/qualla/ui_static/app.js
src/qualla/ui_static/styles.css

tests/evidence/modules/test_hyperliquid_relative_strength.py
tests/evidence/features/test_relative_strength_formulas.py
tests/evidence/modules/test_relative_strength_leakage.py
tests/evidence/modules/test_relative_strength_missing_data.py
tests/evidence/calibration/test_relative_strength_calibration.py
tests/evidence/test_optional_module_resilience.py
```

Repository-specific guidance:

- Extend the existing `src/qualla/hyperliquid.py` client and
  `normalize_candles` path for source parsing and finality instead of creating a
  second HTTP client.
- Extend `src/qualla/storage.py` or place an evidence-specific storage adapter
  behind it; preserve the existing CSV workflows until a migration is
  intentionally approved.
- Treat `hl-screener/hl_strength.py` as a research reference only. Its current
  BTC-only scores, cache behavior, and live universe are not point-in-time
  production evidence and must not be imported by the evaluator.
- Add API presentation through `src/qualla/ui_server.py`; keep final
  probability calculation in the shared rating engine.
- If the evidence package is introduced incrementally, the registry import
  must be optional so the current CLI, scanner, backtests, and UI continue to
  run without it.

Recommended module interface:

```python
class HyperliquidRelativeStrengthModule:
    module_id = "hyperliquid.relative_strength.v1"

    def evaluate(
        self,
        context: EvidenceContext,
    ) -> EvidenceFinding:
        ...
```

Minimum context:

```python
context.symbol
context.evaluation_at
context.bounce_start_at
context.setup_id
context.outcome_definition
context.market_data
context.calibration_as_of
context.strategy_id
```

The registry loads the module conditionally. Import failure, disabled
configuration, missing data, or evaluation failure must leave the evidence
engine operational.

Recommended configuration:

```yaml
evidence:
  modules:
    hyperliquid_relative_strength:
      enabled: true
      primary_interval: 4h
      beta_window: 60
      minimum_beta_bars: 30
      benchmark:
        BTC: 0.70
        ETH: 0.30
      allow_partial_benchmark: false
      include_cross_sectional_rank: true
      minimum_feature_coverage: 0.70
      capture_window: 60
      minimum_directional_bars: 8
      rank_minimum_universe: 20
      rank_minimum_day_notional_volume: 2000000
      finalization_grace_seconds: 5
      stale_grace_seconds: 300
      maximum_log_likelihood_impact: 0.70
```

Expose the finding through the complete evidence response:

```http
GET /api/evidence/{setup_id}
```

An optional diagnostic endpoint may expose the module result directly:

```http
GET /api/evidence/{setup_id}/modules/hyperliquid.relative_strength.v1
```

The module-specific endpoint is for inspection and UI drill-down. It does not
own or calculate the final engine probability.

## Acceptance criteria

The module is ready for integration when:

- It can evaluate target, BTC, and ETH using point-in-time completed candles.
- It returns a valid `EvidenceFinding` for available, partial, unavailable, and
  error states.
- Missing or failed data always produce neutral odds.
- Missing optional rank data does not block core benchmark-relative evidence.
- Historical findings are unchanged when future data is appended.
- Calibration uses chronological out-of-sample predictions.
- Provisional evidence cannot alter final engine odds.
- The engine functions identically when the module is disabled or absent.
- The UI can explain the finding, its contradictions, its data quality, and its
  calibrated odds impact without reading module-internal state.

## References

- [Hyperliquid Info endpoint](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint)
- [Hyperliquid perpetuals Info endpoints](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint/perpetuals)
- [Hyperliquid WebSocket subscriptions](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/websocket/subscriptions)
- [Hyperliquid historical data](https://hyperliquid.gitbook.io/hyperliquid-docs/historical-data)

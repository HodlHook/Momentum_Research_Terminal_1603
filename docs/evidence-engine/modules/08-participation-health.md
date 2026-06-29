# Module 08: Hyperliquid Participation Health

## Status

- Module ID: `hyperliquid.participation_health.v1`
- Module type: optional evidence provider
- Primary venue: Hyperliquid perpetuals
- Primary source: finalized Hyperliquid OHLCV candles
- Preferred enhancement: shared normalized Hyperliquid public trades and
  one-minute trade aggregates
- Optional context: point-in-time Hyperliquid asset-context snapshots
- Initial analysis profiles: `1d`, `4h`, and `1h`, calibrated separately
- Correlation group: `participation`
- Output: one standardized `EvidenceFinding`
- Trading authority: none

This module is an independent Lego piece. It may be disabled, absent, stale,
partially populated, or fail without preventing setup detection, scanning,
backtesting, execution simulation, or rating from the remaining evidence
modules. Disabled, missing, failed, stale, unsupported, and uncalibrated modes
contribute exactly neutral odds.

Normative terms have these meanings:

- **Must** is required for correctness, point-in-time safety, or shared-contract
  compatibility.
- **Should** is the recommended first implementation and may change only
  through versioned configuration.
- **May** is optional and must not become an undeclared dependency.

The production evaluator is pure with respect to external systems. It reads
already-collected, cutoff-safe market data, setup context, feature snapshots,
and calibration artifacts. It must not call Hyperliquid or another network
service during `evaluate()`.

## Purpose

The module answers:

> Is activity expanding, stable, or fading as the setup develops?

> Is the observed activity persistent across time buckets, or concentrated in
> one short burst?

> Does price progress have healthy activity confirmation, or is price moving
> while quote notional and trade count decline?

> Is rising activity producing meaningful price progress, or is high effort
> producing little retained movement?

> Is the apparent activity meaningful relative to this instrument's own
> historical liquidity?

The trading hypothesis is:

- A relief bounce whose quote notional and trade count steadily decline is
  more likely to be fragile than one with stable or expanding participation.
- A price rise supported by persistent activity across several completed
  buckets is healthier than the same rise caused by one isolated burst.
- High quote notional with little price progress may indicate inefficient
  participation and can support bounce-failure evidence, but it does not prove
  distribution, absorption, or seller control.
- Fresh, persistent participation accompanying progress can support
  hold-or-pump evidence.
- Raw volume alone is not sufficient evidence. Activity must be interpreted
  relative to history, liquidity, concentration, timing, and price progress.
- Trade count is the number of executions, not the number of unique people,
  wallets, accounts, or independent decision makers.

This module supplies evidence only. It must not place orders, reject setups,
alter stops, change setup scores, or independently determine final failure
probability.

## Scope

### Included

- Finalized candle base-volume trends
- Candle-derived quote-notional proxies
- Exact quote notional from persisted trades, when available
- Candle or trade-derived execution-count trends
- Average executed notional per trade
- Short-, medium-, and setup-anchored activity windows
- Robust instrument-relative activity baselines
- Recent-versus-prior activity ratios
- Robust activity slopes and acceleration
- Activity concentration across time buckets
- Effective active-bucket count
- Top-bucket and top-two-bucket activity shares
- Participation persistence and burst diagnostics
- Participation versus price-progress diagnostics
- Liquidity-normalized activity
- Fresh, sustained, declining, dormant, concentrated, and divergent states
- Point-in-time feature snapshots
- Walk-forward score-to-odds calibration
- Standard finding, missing-data, test, UI, and optional-module contracts

### Excluded

- Taker-side direction, CVD, or buy/sell imbalance
- Absorption inferred from signed aggressive flow
- Unique trader, wallet, or account counts
- Market-maker participation or inventory
- Order-book depth, imbalance, replenishment, cancellation, or queue behavior
- Open interest, funding, premium, and liquidation positioning
- Spot-versus-perpetual leadership
- Sector or market breadth
- Broad BTC/ETH relative strength
- Anchored VWAP and overhead-supply levels
- Social activity, sentiment, or narrative popularity
- Setup detection or retrospective anchor selection
- Post-evaluation outcome data

Module 02 owns signed trade flow, CVD, and absorption. Module 05 owns the
bounce's detailed path efficiency, candle geometry, close location, wick
rejection, moving-average behavior, and pullback structure. Module 10 owns
order-book liquidity and imbalance.

This module may use price progress as context for activity confirmation, but
its primary information is the temporal health of participation. It must not
reimplement the complete bounce-quality score. Calibration must report
incremental value beyond module 05, and the rating engine may apply an
additional empirical dependency discount if the two modules remain strongly
correlated despite belonging to different declared groups.

## Terminology and sign conventions

In this specification:

- **Base volume** is the sum of executed contract/base size represented by
  Hyperliquid candle field `v` or persisted trades.
- **Quote notional** is `price * base size`.
- **Candle quote-notional proxy** is base volume multiplied by the candle's
  declared representative price.
- **Trade count** is the number of executions represented by candle field `n`
  or the deduplicated persisted trade count.
- **Activity** is an umbrella term for quote notional and, when available,
  trade count.
- **Participation** describes activity behavior. It does not assert unique
  participant identity.
- **Fresh participation** is a versioned state in which recent activity rises
  materially above a previously quiet or normal baseline and persists long
  enough to pass concentration checks.
- **Declining participation** is a versioned state in which recent activity is
  lower than the immediately preceding comparable window and the medium-term
  trend is negative.
- Positive `failure_score` means bounce-failure evidence.
- Negative `failure_score` means hold-or-pump evidence.
- Positive `log_likelihood_ratio` increases failure odds.
- Negative `log_likelihood_ratio` decreases failure odds.

The shared finding field `freshness` means source-data freshness. It must not be
confused with the module metric `participation_recency_state`.

## Non-negotiable invariants

1. Every scored input bucket is final and has `close_time <= evaluation_at`.
2. The evaluator performs no network I/O.
3. Gaps are surfaced and never silently filled with zero activity.
4. Missing volume and true zero volume remain distinct.
5. Missing trade count and zero trades remain distinct.
6. Candle field `n` and persisted trade counts must not be added together.
7. Candle and trade source modes are never silently mixed inside one feature
   family.
8. A candle-derived quote-notional proxy must be labeled as a proxy.
9. Trade count must never be labeled as unique participants.
10. Setup-owned anchors are immutable inputs; the module never searches for a
    more favorable bounce or decline boundary.
11. Baselines, liquidity denominators, and normalizers use information
    available before the scored window.
12. Current `dayNtlVlm` must not be used as if it were a historical value.
13. Raw features, source modes, interval profiles, feature masks, thresholds,
    normalizers, score weights, and calibration artifacts are versioned.
14. Missing metrics are `null`, not synthetic zeros.
15. Unavailable, error, stale, provisional, mismatched, and unsupported modes
    contribute neutral odds.
16. Future candles, trades, contexts, calibrations, or source corrections
    cannot alter a frozen historical finding.
17. The existing setup score remains separate from this module's
    `failure_score`.
18. The final probability belongs to the central rating engine.

## High-level architecture

```text
Hyperliquid candle collector
    -> normalized finalized OHLCV + optional trade count
    -> gap/finality metadata

shared Hyperliquid trade recorder, when enabled
    -> deduplicated normalized public trades
    -> finalized one-minute quote-notional/count aggregates
    -> connection and gap coverage

asset-context collector, when enabled
    -> point-in-time daily notional and liquidity snapshots

participation feature builder
    -> declared source mode and interval profile
    -> pre-window robust baselines
    -> trend, concentration, progress, and liquidity-normalized features
    -> immutable feature snapshot

calibration pipeline
    -> chronological out-of-sample scores
    -> source/mask/profile-specific shrunk odds mapping

production evaluator
    -> one EvidenceFinding
    -> neutral odds unless matching production calibration exists
```

Collection, storage, aggregation, feature extraction, calibration, and
evaluation must remain separate concerns.

## Hyperliquid-first data sources

### Finalized candles

Use the Hyperliquid Info endpoint `candleSnapshot` through the existing shared
client and normalization path:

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

The repository currently maps:

| Hyperliquid field | Evidence-facing field | Use |
| --- | --- | --- |
| `s` | `coin` | Canonical Hyperliquid instrument |
| `i` | `interval` | Requested interval/profile identity |
| `t` | `open_time` / current `time` | Bucket opening time |
| `T` | `close_time` / current `end_time` | Bucket closing time |
| `o` | `open` | Open price |
| `h` | `high` | High price |
| `l` | `low` | Low price |
| `c` | `close` | Final close price |
| `v` | `base_volume` / current `volume` | Executed base volume |
| `n` | `trade_count` / current `trades` | Execution count, when supplied |

Hyperliquid's official Info documentation, checked on 2026-06-24, states that
time-range responses return at most 500 elements or distinct blocks and should
be paginated from the last returned timestamp. The collector must implement
timestamp pagination, deduplication, no-progress detection, retry, and rate
limiting. The repository's older `HYPERLIQUID_CANDLE_LIMIT = 5000` constant
must not be treated as the remote response guarantee.

The candle collector must preserve:

- Canonical `coin` and `dex`
- Requested interval
- Open and close timestamps
- Finality
- OHLC
- Base volume
- Trade count when present
- Collection and availability timestamps
- Parser/source version
- Raw payload hash
- Gap and coverage metadata

### Live candle updates

The collector may subscribe:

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

WebSocket updates for the current bucket are provisional. The evidence layer
uses a bucket only after the interval closes, a configured finalization grace
passes, and no unresolved gap overlaps the bucket.

### Public trades

The preferred enhanced mode reuses the shared public-trade recorder described
by module 02:

```json
{
  "method": "subscribe",
  "subscription": {
    "type": "trades",
    "coin": "SOL"
  }
}
```

The shared normalized trade record must preserve at least:

```text
network
dex
coin
block_time_ms
trade_time
tid
price
size_base
notional
source_side
aggressor_side
received_at
available_at
parser_version
raw_payload_hash
```

This module does not need aggressor side. It consumes:

```text
notional_volume
base_volume
trade_count
connection_coverage
is_final
gap state
aggregate_version
```

Unknown side does not exclude a valid execution from participation totals.
Self-match handling must follow the shared trade aggregate policy and be
declared in `aggregate_version`. The module must not build a second trade
recorder or a second deduplication rule.

The official WebSocket schema describes `tid` as a hash that becomes globally
unique when combined with block time and coin. Reuse the shared recommended
key:

```text
(network, dex, coin, block_time_ms, tid)
```

### Asset contexts

Use point-in-time `metaAndAssetCtxs` snapshots for optional liquidity
diagnostics:

```http
POST https://api.hyperliquid.xyz/info
Content-Type: application/json

{"type": "metaAndAssetCtxs"}
```

For HIP-3 perpetual dexs, request and persist each configured dex separately.
Do not silently mix the first perp dex with a builder-deployed dex.

Relevant fields include:

```text
dayNtlVlm
dayBaseVlm
openInterest
markPx
midPx
impactPxs
```

`dayNtlVlm` is a rolling point-in-time context value. It is valid only at its
snapshot timestamp. A current snapshot cannot be applied to an older setup.

### Historical-source limitations

Hyperliquid's public historical archive documentation states that the
`hyperliquid-archive` market-data area provides L2 snapshots and asset
contexts, not candles. It also documents separate node fill/trade data paths.

Consequences:

- Candle-native calibration requires this project's own persisted candle
  history or another explicitly versioned source.
- Trade-enhanced calibration requires continuous recording or an explicitly
  versioned, validated trade import.
- Candle-native and imported-trade modes require separate source manifests and
  calibration compatibility.
- A secondary venue must not be used as an invisible substitute for missing
  Hyperliquid participation.

## Source modes and precedence

Each feature snapshot declares exactly one source mode:

| Source mode | Quote notional | Trade count | Intrawindow resolution | Initial role |
| --- | --- | --- | --- | --- |
| `hl_trade_exact_v1` | Sum of persisted trade `price * size` | Deduplicated trades | `1m` aggregates | Preferred enhanced mode |
| `hl_candle_volume_count_v1` | Candle proxy | Candle field `n` | Analysis interval | Candle-native full mode |
| `hl_candle_volume_only_v1` | Candle proxy | Unavailable | Analysis interval | Phase 2 fallback |

Precedence:

1. Use `hl_trade_exact_v1` only when complete finalized trade aggregates cover
   every core scored window and the matching calibration exists.
2. Otherwise use `hl_candle_volume_count_v1` when finalized candles include
   valid trade counts.
3. Otherwise use `hl_candle_volume_only_v1`.

Do not splice exact trades into some core buckets and candle proxies into
others. A research-only reconciliation view may compare them, but one finding
must have one source mode.

When trade-enhanced data is complete for the recent window but not the baseline
window, the module may:

- Return candle-native evidence; or
- Select a separately defined hybrid feature mode only if the hybrid mode has
  explicit formulas, source flags, tests, and its own calibration.

The v1 production recommendation is to avoid hybrid scoring.

## Canonical stored buckets

### Finalized candle bucket

Recommended evidence-facing schema:

| Field | Type | Description |
| --- | --- | --- |
| `network` | string | Hyperliquid network |
| `dex` | string | Perpetual dex scope |
| `coin` | string | Canonical Hyperliquid instrument |
| `interval` | string | Candle interval |
| `open_time` | timestamp | Inclusive UTC start |
| `close_time` | timestamp | Exclusive or venue-declared UTC end |
| `open` | decimal | Open price |
| `high` | decimal | High price |
| `low` | decimal | Low price |
| `close` | decimal | Final close |
| `base_volume` | decimal/null | Hyperliquid `v` |
| `trade_count` | integer/null | Hyperliquid `n` |
| `is_final` | boolean | Finalized and safe for evidence |
| `available_at` | timestamp | Row committed and queryable |
| `source_version` | string | Collector/parser version |
| `raw_payload_hash` | string | Audit identity |
| `quality_flags_json` | JSON | Gaps, repairs, or source diagnostics |

Recommended unique key:

```text
(network, dex, coin, interval, open_time, source_version)
```

### One-minute participation aggregate

Reuse or extend the shared aggregate:

| Field | Type | Description |
| --- | --- | --- |
| `network` | string | Hyperliquid network |
| `dex` | string | Perpetual dex |
| `coin` | string | Canonical instrument |
| `bucket_start` | timestamp | Inclusive UTC minute |
| `bucket_end` | timestamp | Exclusive UTC minute |
| `open` | decimal/null | First ordered trade price |
| `high` | decimal/null | Maximum trade price |
| `low` | decimal/null | Minimum trade price |
| `close` | decimal/null | Last ordered trade price |
| `base_volume` | decimal | Included base volume |
| `notional_volume` | decimal | Included quote notional |
| `trade_count` | integer | Included deduplicated trades |
| `connection_coverage` | decimal | Proven stream coverage |
| `is_final` | boolean | Watermark passed and no open gap |
| `is_dirty` | boolean | Late data requires rebuild |
| `aggregate_version` | string | Deterministic aggregation version |
| `source_max_available_at` | timestamp | Latest contributing availability |

The participation module reads total activity fields only. It does not require
buy/sell fields.

### Participation feature snapshot

Recommended schema:

| Field | Type | Description |
| --- | --- | --- |
| `setup_id` | string | Stable setup identifier |
| `module_version` | string | Module implementation |
| `feature_version` | string | Formula and threshold identity |
| `source_mode` | string | Declared source mode |
| `source_manifest_version` | string | Input provenance |
| `interval_profile` | string | `1d-v1`, `4h-v1`, or `1h-v1` |
| `feature_mask` | string | Available feature families |
| `network` | string | Hyperliquid network |
| `dex` | string | Perpetual dex |
| `coin` | string | Canonical instrument |
| `evaluation_at` | timestamp | Event-time cutoff |
| `feature_freeze_at` | timestamp | Availability-time cutoff |
| `bounce_start_at` | timestamp/null | Setup-owned anchor |
| `window_start_at` | timestamp | Core scored-window start |
| `baseline_end_at` | timestamp | Last baseline bucket close |
| `feature_values_json` | JSON | Raw and normalized values |
| `state_values_json` | JSON | Participation state dimensions |
| `coverage_json` | JSON | Window and source coverage |
| `raw_score` | decimal/null | Pre-calibration directional score |
| `data_quality` | decimal | Composite data quality |
| `input_hash` | string | Canonical ordered source identity hash |
| `created_at` | timestamp | Snapshot creation time |

Snapshots used for decisions, reports, or calibration folds are immutable.
Corrections create a new source/version snapshot; they do not mutate history.

## Evaluation context

### Required context

| Field | Required | Description |
| --- | --- | --- |
| `setup_id` | yes | Stable setup identifier |
| `strategy_id` | yes | Strategy/setup family |
| `symbol` | yes | Canonical Hyperliquid instrument |
| `dex` | yes | Perpetual dex scope |
| `evaluation_at` | yes | Event-time evidence cutoff |
| `feature_freeze_at` | yes | Availability-time cutoff |
| `outcome_definition` | yes | Central calibration outcome identity |
| `market_data` | yes | Local immutable repository interfaces |
| `data_mode` | yes | `live_as_known` or `event_time_complete` |

### Optional context

| Field | Description |
| --- | --- |
| `bounce_start_at` | Setup-owned relief-bounce boundary |
| `bounce_start_price` | Setup-owned anchor price |
| `decline_start_at` | Setup-owned preceding-decline boundary |
| `setup_interval` | Strategy candle interval |
| `instrument_snapshot_repository` | Point-in-time asset contexts |
| `calibration_as_of` | Artifact knowledge-time cutoff |

The module must not derive a replacement anchor from future extrema. If the
bounce anchor is absent, it may evaluate rolling participation features under
a supported no-anchor feature mask.

## Interval profiles and windows

One finding uses one declared interval profile. Do not apply a `1d`
calibration to `4h` or trade-minute features.

Recommended initial profiles:

| Profile | Recent window | Prior comparison | Medium window | Baseline | Minimum baseline |
| --- | ---: | ---: | ---: | ---: | ---: |
| `1d-v1` | 3 bars | preceding 3 bars | 7 bars | 60 bars | 40 bars |
| `4h-v1` | 6 bars | preceding 6 bars | 18 bars | 90 bars | 60 bars |
| `1h-v1` | 24 bars | preceding 24 bars | 72 bars | 240 bars | 160 bars |

For the current repository's candle-native Phase 2 path, `1d-v1` can use the
existing stored daily candles at daily setup cutoffs. `4h-v1` is preferred for
more timely evidence once continuous finalized 4h collection is maintained.

Trade-enhanced mode may aggregate one-minute data into the profile's analysis
buckets for direct comparability, while retaining minute-level concentration
diagnostics. A distinct minute-native model must use a new profile and
calibration.

### Window boundaries

For `N_recent` completed buckets ending at `evaluation_at`:

```text
recent_window = last N_recent eligible completed buckets
prior_window = N_recent completed buckets immediately before recent_window
medium_window = last N_medium eligible completed buckets
baseline_window = trailing N_baseline buckets ending before recent_window
```

The baseline must not overlap the recent scored window. The recommended
baseline may overlap the prior comparison window only if the feature version
explicitly declares that behavior. The preferred v1 rule is:

```text
baseline_end_at = prior_window.start
```

This gives a clean pre-comparison normalization state.

### Setup-anchored window

When `bounce_start_at` is present:

```text
anchored_window =
    all eligible completed buckets with
    open_time >= aligned_bounce_start
    and close_time <= evaluation_at
```

If the setup anchor falls inside an analysis bucket:

- The candle-native v1 mode starts with the next complete bucket.
- Trade-enhanced mode may use exact one-minute aggregation after the anchor.
- The two behaviors require different feature masks.
- Do not include the full anchor candle and pretend all of its activity
  occurred after the anchor.

## Input validation and finality

Every candle bucket must satisfy:

```text
open > 0
high > 0
low > 0
close > 0
high >= max(open, close)
low <= min(open, close)
base_volume >= 0, when present
trade_count >= 0 and integer-like, when present
open_time < close_time
is_final = true
close_time <= evaluation_at
available_at <= feature_freeze_at
```

Every trade aggregate must satisfy:

```text
base_volume >= 0
notional_volume >= 0
trade_count >= 0
bucket_start < bucket_end
is_final = true
is_dirty = false
bucket_end <= evaluation_at
source_max_available_at <= feature_freeze_at
```

Required preprocessing:

- Parse timestamps as UTC.
- Preserve canonical dex-prefixed HIP-3 names.
- Sort by canonical time key.
- Reject duplicate authoritative keys.
- Verify expected interval spacing.
- Verify source-mode consistency.
- Distinguish missing buckets from valid zero-activity buckets.
- Exclude open or provisionally updated candles.
- Exclude aggregates touched by unresolved gaps.
- Retain source and availability times for leakage tests.

### Zero activity

A finalized candle with `base_volume = 0` or `trade_count = 0` may be valid,
especially for a thin instrument, but only when collector coverage proves that
the bucket was observed.

In trade mode:

```text
zero trades + healthy connection coverage = observed zero activity
zero trades + unknown connection coverage = missing activity
```

Do not create synthetic zero buckets across disconnects.

## Common notation

For analysis bucket `i`:

```text
Oi, Hi, Li, Ci = open, high, low, close
Vi = base volume
Ni = trade count, when available
Pi = representative price
Qi = quote notional
ri = ln(Ci / Ci-1)
```

For candle-native mode:

```text
Pi = (Hi + Li + Ci) / 3
Qi_proxy = Vi * Pi
```

For trade-enhanced mode:

```text
Qi_exact = sum(price_j * size_j for eligible trades j in bucket i)
Ni_exact = count(eligible deduplicated trades j in bucket i)
```

The representative-price formula is versioned. `hlc3` is recommended because
it is less sensitive than close-only notional to a final print. It remains a
proxy and must be named accordingly.

Use natural logarithms for ratios and return-like features. Use guarded
division:

```text
safe_divide(numerator, denominator, epsilon)
```

Undefined values are `null` with a reason code. Do not replace them with zero.
Do not round before scoring, persistence, hashing, or calibration lookup.

## Pre-window normalization state

### Quote-notional baseline

For baseline buckets `j`:

```text
log_quote_j = ln(max(Qj, quote_floor))

baseline_quote_median =
    median(Qj)

baseline_log_quote_median =
    median(log_quote_j)

baseline_log_quote_mad =
    median(abs(log_quote_j - baseline_log_quote_median))

baseline_log_quote_scale =
    max(1.4826 * baseline_log_quote_mad, minimum_log_scale)
```

Per-bucket robust quote activity:

```text
quote_activity_z_i =
    (ln(max(Qi, quote_floor)) - baseline_log_quote_median)
    / baseline_log_quote_scale
```

The baseline is invalid when:

- Fewer than the profile minimum valid buckets exist.
- More than the allowed baseline gap share is missing.
- The median is zero or below a source-specific floor.
- A unit/parser/source change occurs inside the baseline.
- The baseline uses buckets unavailable at the historical cutoff.

### Trade-count baseline

When counts are available:

```text
log_count_j = ln(1 + Nj)

baseline_log_count_median =
    median(log_count_j)

baseline_log_count_scale =
    max(
        1.4826 * MAD(log_count_j),
        minimum_log_count_scale
    )

trade_count_z_i =
    (ln(1 + Ni) - baseline_log_count_median)
    / baseline_log_count_scale
```

Count features require a source mode with consistent count semantics across
the full baseline and scored windows.

### Average trade notional

When `Ni > 0`:

```text
average_trade_notional_i = Qi / Ni
```

Store robust baseline and recent shifts:

```text
average_trade_notional_ratio =
    recent median average_trade_notional
    / baseline median average_trade_notional

trade_density_per_million =
    Ni / max(Qi / 1_000_000, notional_floor_millions)
```

Interpretation is limited:

- Rising quote notional with flat count means larger average executions.
- Rising count with flat quote notional means smaller average executions.
- Neither condition proves institutional, retail, whale, or unique-user
  participation.

## Volume and trade-count trend features

### Window totals and expected activity

For a window `W` of `n` buckets:

```text
quote_notional_W = sum(Qi for i in W)
trade_count_W = sum(Ni for i in W), when available

expected_quote_W =
    n * baseline_quote_median

relative_quote_activity_W =
    quote_notional_W / max(expected_quote_W, quote_floor)
```

For trade count:

```text
baseline_count_median =
    median(Nj over baseline)

expected_count_W =
    n * baseline_count_median

relative_trade_count_W =
    trade_count_W / max(expected_count_W, count_floor)
```

Also store log transforms:

```text
log_relative_quote_activity_W =
    ln(max(relative_quote_activity_W, ratio_floor))

log_relative_trade_count_W =
    ln(max(relative_trade_count_W, ratio_floor))
```

### Recent-versus-prior trend

For equal-length recent and prior windows:

```text
quote_recent_prior_ratio =
    quote_notional_recent
    / max(quote_notional_prior, quote_floor)

count_recent_prior_ratio =
    trade_count_recent
    / max(trade_count_prior, count_floor)

quote_recent_prior_log_change =
    ln(max(quote_recent_prior_ratio, ratio_floor))

count_recent_prior_log_change =
    ln(max(count_recent_prior_ratio, ratio_floor))
```

Equal duration and equal expected-bucket coverage are required. If the windows
have different valid durations, the feature is invalid rather than silently
annualized.

### Medium-window robust slope

For bucket index `x_i = 0..N-1`:

```text
y_quote_i = ln(max(Qi, quote_floor))
y_count_i = ln(1 + Ni)
```

Recommended robust slope:

```text
quote_slope =
    median(
        (y_quote_b - y_quote_a) / (x_b - x_a)
        for all a < b
    )
```

This is the Theil-Sen median pairwise slope. Use the same formula for count.
For large minute-native windows, a deterministic bounded pair sample may be
used only if the sample rule is fixed by feature version and golden-tested
against the full reference implementation.

Normalize slope into baseline scale:

```text
quote_slope_scaled =
    quote_slope / max(baseline_log_quote_scale, minimum_log_scale)

count_slope_scaled =
    count_slope / max(baseline_log_count_scale, minimum_log_count_scale)
```

Positive values mean rising activity; negative values mean declining activity.

### Activity acceleration

Compare slopes in the latest and preceding half of the medium window:

```text
quote_acceleration =
    quote_slope_latest_half - quote_slope_prior_half

count_acceleration =
    count_slope_latest_half - count_slope_prior_half
```

Acceleration is optional in the initial score. It is useful for distinguishing
fresh participation from a long-running high-activity state.

### Trend agreement

```text
trend_agreement =
    mean(
        sign-compatible indicators among:
        quote_recent_prior_log_change,
        quote_slope_scaled,
        count_recent_prior_log_change,
        count_slope_scaled
    )
```

Recommended encoding:

```text
+1 = metric exceeds rising threshold
 0 = stable band
-1 = metric is below declining threshold
```

The exact thresholds are versioned and may be training-fitted. Missing count
metrics are omitted from the denominator, not inserted as zero.

## Activity concentration

Activity concentration answers whether total participation was persistent
across the window or dominated by a small number of buckets.

### Quote-notional shares

For window `W` with positive total quote notional:

```text
share_i =
    Qi / sum(Qj for j in W)
```

Store:

```text
top_bucket_quote_share =
    max(share_i)

top_two_quote_share =
    sum(two largest share_i)

quote_hhi =
    sum(share_i^2)

quote_hhi_normalized =
    (quote_hhi - 1/N)
    / max(1 - 1/N, epsilon)

effective_quote_buckets =
    1 / quote_hhi

effective_quote_bucket_ratio =
    effective_quote_buckets / N
```

`quote_hhi_normalized` is bounded near `0` for evenly distributed activity and
near `1` for one-bucket concentration.

### Trade-count concentration

When counts exist:

```text
count_share_i =
    Ni / sum(Nj for j in W)

count_hhi =
    sum(count_share_i^2)

count_hhi_normalized =
    (count_hhi - 1/N)
    / max(1 - 1/N, epsilon)

effective_count_bucket_ratio =
    (1 / count_hhi) / N
```

### Active-bucket fraction

A bucket is active relative to the pre-window baseline when:

```text
quote_activity_z_i >= active_quote_z_threshold
```

Recommended initial threshold:

```text
active_quote_z_threshold = 0
```

Then:

```text
active_quote_bucket_fraction =
    active quote buckets / valid buckets
```

When counts exist:

```text
active_count_bucket_fraction =
    count buckets with trade_count_z_i >= 0
    / valid count buckets
```

The threshold and minimum bucket count must be versioned.

### Minute-level burst concentration

In `hl_trade_exact_v1`, retain an optional minute-level view inside the recent
analysis window:

```text
top_5m_quote_share
top_15m_quote_share
minute_quote_hhi_normalized
effective_active_minutes
```

These metrics identify whether a healthy-looking 4h or 1h bucket total was
driven by a very short burst. They require complete minute coverage and a
trade-mode calibration.

### Concentration interpretation

Potentially healthy:

- High or rising activity with low-to-moderate concentration
- Many active buckets
- Similar quote and count concentration
- Fresh activity persisting beyond one bucket

Potentially fragile:

- One bucket supplies most recent quote notional
- A single minute supplies most activity in trade mode
- Quote concentration rises while trade count falls
- Current price progress remains after activity collapses

Concentration alone does not determine direction. A concentrated liquidation,
news reaction, breakout, or rebalance may have different implications.
Calibration must learn the outcome relationship by strategy and regime.

## Participation versus price progress

This family measures whether activity and price progress confirm each other.
It does not infer buyer/seller intent.

### Price progress

For rolling window `W`:

```text
window_log_return =
    ln(C_end / C_before_window)
```

For an upward relief-bounce strategy:

```text
positive_progress =
    max(window_log_return, 0)
```

Normalize with pre-window robust volatility:

```text
TR_j =
    max(
        H_j - L_j,
        abs(H_j - C_j-1),
        abs(L_j - C_j-1)
    )

baseline_atr_pct =
    median(TR_j / C_j-1 over baseline)

positive_progress_atr =
    positive_progress / max(baseline_atr_pct, volatility_floor)
```

The strategy direction must be explicit. A future module version supporting
downward continuation or long setups must define direction-normalized progress
and use separate calibration.

### Activity effort per progress

```text
relative_quote_sum =
    sum(Qi / max(baseline_quote_median, quote_floor) for i in W)

quote_effort_per_progress =
    relative_quote_sum
    / max(positive_progress_atr, progress_floor_atr)
```

Recommended floor:

```text
progress_floor_atr = 0.25
```

Store:

```text
progress_censored =
    positive_progress_atr <= progress_floor_atr
```

This metric overlaps conceptually with module 05's volume-per-progress
feature. To preserve module boundaries:

- Module 08 uses it only as one participation-confirmation component.
- Module 08 does not add wick, close-location, path-efficiency, MA, pullback,
  or peak-giveback terms.
- Calibration must report ablation with and without module 05.
- If incremental value is negligible, this feature remains explanatory or is
  removed from the production score.

### Price progress on active buckets

For each valid transition:

```text
positive_return_i =
    max(ln(Ci / Ci-1), 0)
```

Then:

```text
positive_progress_on_active_quote_buckets =
    sum(
        positive_return_i
        where quote_activity_z_i >= active_quote_z_threshold
    )
    / max(sum(positive_return_i), return_floor)
```

This is null when total positive progress is below the return floor.

### Activity-return association

Recommended robust diagnostic:

```text
activity_return_rank_correlation =
    SpearmanCorr(
        quote_activity_z_i,
        direction_adjusted_return_i
    )
```

Use only when at least the configured minimum distinct observations exist.
Constant activity or constant returns produce `null`.

Do not overinterpret a positive correlation as causality.

### Price-without-participation divergence

For an upward bounce:

```text
price_without_participation =
    high positive_progress_atr
    and quote_recent_prior_log_change < declining_threshold
    and quote_slope_scaled < declining_slope_threshold
```

This supports failure evidence when historically calibrated.

### Activity-without-progress divergence

```text
activity_without_progress =
    relative_quote_activity_recent > high_activity_threshold
    and positive_progress_atr <= low_progress_threshold
```

This can support failure evidence, but summaries must say:

```text
High activity produced little upward progress.
```

They must not say:

```text
Sellers absorbed buyers.
Distribution is confirmed.
```

Those claims require signed flow or richer microstructure evidence.

## Liquidity-normalized activity

Raw USD notional is dominated by instrument size. The module uses several
distinct normalization layers.

### Instrument-relative activity

The primary normalization is:

```text
relative_quote_activity_recent =
    recent quote notional
    / expected recent quote notional from the pre-window baseline
```

This is available in all valid source modes and is the core liquidity
normalization.

### Lagged daily-notional capacity

When a valid point-in-time asset-context snapshot exists at or before the
scored window start:

```text
lagged_day_notional =
    latest valid dayNtlVlm snapshot with
    observed_at <= recent_window.start
```

Scale it to window duration:

```text
expected_capacity_notional =
    lagged_day_notional
    * recent_window_duration_seconds
    / 86_400

activity_to_lagged_day_capacity =
    quote_notional_recent
    / max(expected_capacity_notional, capacity_floor)
```

Rules:

- The context snapshot must precede the recent scored window.
- Snapshot age must be below the configured maximum.
- Current evaluation-time `dayNtlVlm` is not an acceptable lagged denominator.
- The metric is unavailable when the denominator is zero or below the floor.
- Context-derived and candle-only modes must have compatible calibration.

### Historical daily-turnover baseline

When lagged context snapshots are unavailable:

```text
trailing_daily_quote_notional =
    sum finalized quote-notional buckets by UTC day

median_daily_quote_notional_pre =
    median complete daily totals before recent_window
```

Then:

```text
activity_to_historical_daily =
    quote_notional_recent
    / max(
        median_daily_quote_notional_pre
        * recent_window_duration_days,
        capacity_floor
    )
```

This fallback is source-mode and interval-profile specific.

### Open-interest turnover diagnostic

When a lagged context contains valid `openInterest` and price:

```text
lagged_oi_notional =
    openInterest * oracle_or_mark_price

quote_turnover_to_oi =
    quote_notional_recent
    / max(lagged_oi_notional, oi_floor)
```

This is an optional diagnostic in v1. Module 03 owns positioning. Do not place
this ratio in the initial production score unless calibration proves
incremental participation information after module 03.

### Liquidity bands

Calibration should report and may hierarchically condition on lagged
liquidity bands:

```text
micro
small
mid
large
```

Bands are assigned from point-in-time lagged daily notional using thresholds
fitted or fixed before each validation fold. Future volume must not determine a
historical instrument's band.

## Participation states

State labels are deterministic explanations derived from metrics. They do not
receive hidden score bonuses. Threshold changes require a feature/state
version change.

### Activity-level state

Recommended initial state:

```text
quiet:
    recent_quote_activity_z <= -0.75

normal:
    -0.75 < recent_quote_activity_z < 0.75

elevated:
    0.75 <= recent_quote_activity_z < 1.50

extreme:
    recent_quote_activity_z >= 1.50
```

Where:

```text
recent_quote_activity_z =
    median(quote_activity_z_i over recent_window)
```

Thresholds are research defaults, not universal truths.

### Trend state

Recommended two-signal confirmation:

```text
rising:
    quote_recent_prior_ratio >= 1.25
    and quote_slope_scaled >= +0.20

declining:
    quote_recent_prior_ratio <= 0.80
    and quote_slope_scaled <= -0.20

stable:
    neither rising nor declining

mixed:
    ratio and slope materially disagree
```

When trade count is valid, store a separate `count_trend_state`. The combined
trend state is:

```text
confirmed_rising:
    quote rising and count rising

notional_led_rising:
    quote rising and count stable/declining

count_led_rising:
    count rising and quote stable/declining

confirmed_declining:
    quote declining and count declining

mixed:
    other material disagreement
```

Volume-only mode uses the quote trend state without pretending count
confirmation exists.

### Concentration state

Recommended initial classification:

```text
diffuse:
    effective_quote_bucket_ratio >= 0.70
    and top_bucket_quote_share <= 0.35

balanced:
    effective_quote_bucket_ratio >= 0.45
    and top_bucket_quote_share <= 0.55

concentrated:
    effective_quote_bucket_ratio < 0.45
    or top_bucket_quote_share > 0.55

single_burst:
    top_bucket_quote_share > 0.70
```

For very small windows, use profile-specific thresholds and minimum bucket
counts. A three-bucket daily window cannot use the same HHI interpretation as
a 24-bucket hourly window without profile-specific calibration.

### Participation recency

Define a rising threshold crossing:

```text
crossing_i =
    quote_activity_z_i >= fresh_level_threshold
    and quote_activity_z_i-1 < fresh_level_threshold
```

Recommended:

```text
fresh_level_threshold = 0.75
fresh_max_age_buckets = 2
fresh_min_active_bucket_fraction = 0.50
```

Then:

```text
fresh_participation:
    latest valid rising crossing occurred within fresh_max_age_buckets
    and quote trend is rising
    and concentration state is not single_burst
    and active_quote_bucket_fraction >= fresh_min_active_bucket_fraction

sustained_participation:
    activity is elevated or extreme
    and trend is stable or rising
    and effective_quote_bucket_ratio passes persistence threshold
    and first high-activity crossing is older than fresh_max_age_buckets

declining_participation:
    quote trend is declining
    and recent activity is below prior activity

dormant_participation:
    activity level is quiet
    and trend is stable or declining

mixed_participation:
    no other state applies
```

Fresh participation must require persistence. One isolated spike is
`fresh_concentrated_spike`, not healthy fresh participation.

### Progress-alignment state

Recommended states:

```text
confirmed_progress:
    positive_progress_atr >= progress_confirmation_threshold
    and quote trend is rising or stable
    and participation is not concentrated

price_without_participation:
    positive progress is meaningful
    and quote trend is declining

activity_without_progress:
    activity is elevated/extreme
    and positive progress is low/censored

quiet_no_progress:
    activity is quiet
    and positive progress is low/censored

mixed_alignment:
    no other state applies
```

### Combined participation-health state

The UI-facing combined state should be one of:

```text
fresh_broad_confirmation
healthy_sustained_participation
fresh_concentrated_spike
declining_participation
price_progress_without_participation
high_activity_low_progress
dormant_participation
mixed_participation
```

Recommended deterministic precedence:

1. `high_activity_low_progress`
2. `price_progress_without_participation`
3. `fresh_concentrated_spike`
4. `fresh_broad_confirmation`
5. `healthy_sustained_participation`
6. `declining_participation`
7. `dormant_participation`
8. `mixed_participation`

Precedence is for one display label only. All dimension states remain in
`metrics`.

## Feature families and masks

Recommended feature families:

```text
quote_level
quote_trend
quote_concentration
count_level
count_trend
count_concentration
trade_size
progress_alignment
lagged_liquidity
anchored_participation
minute_burst
```

Initial masks:

| Mask | Required families | Typical source |
| --- | --- | --- |
| `candle-volume-core-v1` | quote level, trend, concentration, progress | Candle volume only |
| `candle-volume-count-v1` | candle core plus count and trade size | Candle with `n` |
| `trade-exact-core-v1` | exact quote/count, concentration, progress | Shared trades |
| `trade-exact-minute-burst-v1` | trade core plus minute burst | Complete minute aggregates |
| `no-anchor-candle-core-v1` | rolling candle core only | Missing bounce anchor |
| `no-anchor-trade-core-v1` | rolling trade core only | Missing bounce anchor |

Each mask needs a matching calibration artifact. Missing count, context, or
anchor features are omitted; they are not filled with zero and passed into a
full-feature calibration.

## Directional score

The first implementation should use a transparent monotone score before
calibration. All normalizers are fitted on training data only.

### Health-oriented normalized components

Define higher values as healthier participation:

```text
quote_trend_health =
    robust_z_train(quote_recent_prior_log_change)

quote_slope_health =
    robust_z_train(quote_slope_scaled)

count_trend_health =
    robust_z_train(count_recent_prior_log_change), when available

persistence_health =
    robust_z_train(effective_quote_bucket_ratio)

concentration_health =
    -robust_z_train(quote_hhi_normalized)

progress_confirmation_health =
    robust_z_train(progress_alignment_composite)

freshness_health =
    robust_z_train(fresh_participation_composite)

liquidity_normalized_health =
    robust_z_train(log(activity_to_historical_daily)), when supported
```

Recommended progress composite:

```text
progress_alignment_composite =
    + 0.40 * z_train(positive_progress_on_active_quote_buckets)
    + 0.30 * z_train(activity_return_rank_correlation)
    - 0.30 * z_train(log1p(quote_effort_per_progress))
```

Renormalize available component weights only within a supported feature mask.

Recommended fresh-participation composite:

```text
fresh_participation_composite =
    + 0.45 * z_train(quote_acceleration)
    + 0.35 * z_train(active_quote_bucket_fraction)
    + 0.20 * z_train(1 - quote_hhi_normalized)
```

### Initial health score

Recommended full trade-count mode:

```text
participation_health_raw =
    + 0.20 * quote_trend_health
    + 0.15 * quote_slope_health
    + 0.15 * count_trend_health
    + 0.15 * persistence_health
    + 0.10 * concentration_health
    + 0.15 * progress_confirmation_health
    + 0.10 * freshness_health
```

Recommended volume-only mode:

```text
participation_health_raw =
    + 0.27 * quote_trend_health
    + 0.18 * quote_slope_health
    + 0.18 * persistence_health
    + 0.12 * concentration_health
    + 0.15 * progress_confirmation_health
    + 0.10 * freshness_health
```

Convert to failure orientation:

```text
failure_score =
    clamp(
        -tanh(participation_health_raw / score_temperature),
        -1,
        +1
    )
```

Recommended initial:

```text
score_temperature = 2.0
```

These weights are research defaults. They must not affect production odds
until validated out of sample.

### Feature coverage

```text
feature_coverage =
    sum(configured absolute weights for valid features)
    / sum(configured absolute weights for the selected mask)
```

Recommended gate:

```text
minimum_feature_coverage = 0.70
```

Within a supported partial mask, renormalize available configured weights:

```text
effective_weight_i =
    configured_weight_i
    / sum(configured weights for valid supported components)
```

Do not dynamically invent a feature mask from arbitrary available columns.
Masks are enumerated, versioned, and calibrated.

### No state bonus

Do not add:

```text
if state == fresh_broad_confirmation: score -= 0.2
if state == declining_participation: score += 0.2
```

States are explanations of the underlying features. Adding an uncalibrated
state bonus double-counts the same data.

## Data quality, source freshness, and confidence

### Coverage

For candles:

```text
candle_coverage =
    valid expected completed buckets
    / expected completed buckets
```

For trade mode:

```text
time_coverage =
    proven covered seconds
    / required seconds

bucket_coverage =
    valid finalized minute buckets
    / expected minute buckets
```

Do not infer trade coverage from activity. A quiet market can have complete
coverage.

### Source-data freshness

```text
stale_seconds =
    max(
        0,
        evaluation_at - last_eligible_close_time
    )

freshness =
    exp(
        -ln(2) * stale_seconds / freshness_half_life_seconds
    )
```

Profile-specific hard stale thresholds apply. For a daily profile evaluated at
a daily close, zero stale seconds is expected. For 4h or 1h evidence, a missing
latest completed bucket can make the module unavailable.

### Data quality

Recommended:

```text
data_quality =
    source_quality
    * coverage_quality
    * finality_quality
    * baseline_quality
    * feature_coverage
```

Example source quality:

```text
hl_trade_exact_v1 complete          1.00
hl_candle_volume_count_v1           0.92
hl_candle_volume_only_v1            0.85
explicit validated historical import source-specific
```

Quality factors may reduce reliability. They must never amplify a calibrated
odds adjustment.

### Confidence

Recommended explanatory confidence:

```text
confidence =
    clamp(
        0.25 * data_quality
      + 0.20 * freshness
      + 0.15 * baseline_stability
      + 0.15 * state_agreement
      + 0.25 * calibration_reliability,
        0,
        1
    )
```

`confidence` is not the final probability and not a substitute for calibration
support.

## Deterministic evaluation sequence

The implementation must:

1. Resolve module, feature, source, profile, state, and configuration versions.
2. Resolve canonical Hyperliquid network, dex, and instrument identity.
3. Resolve `evaluation_at`, `feature_freeze_at`, and optional setup anchors.
4. Select one eligible source mode without mixing core sources.
5. Load only rows with event time and availability time inside the cutoffs.
6. Validate schema, uniqueness, finality, interval, and coverage.
7. Build recent, prior, medium, baseline, and optional anchored windows.
8. Reject windows touched by unresolved gaps.
9. Construct exact or proxy quote notional according to source mode.
10. Compute pre-window quote and count baselines.
11. Compute activity level, recent/prior, slope, and acceleration features.
12. Compute quote and count concentration features.
13. Compute price progress and progress-alignment diagnostics.
14. Resolve lagged liquidity snapshots and liquidity-normalized diagnostics.
15. Select an enumerated supported feature mask.
16. Normalize features using training-fitted artifact parameters.
17. Calculate `failure_score`.
18. Classify activity, trend, concentration, recency, progress, and combined
    states.
19. Resolve a matching calibration artifact as of `calibration_as_of`.
20. Calculate bounded quality-discounted LLR or neutral odds.
21. Generate deterministic summary, drivers, contradictions, and missing
    reasons.
22. Persist the immutable feature snapshot, finding, and canonical input hash.

Canonical source ordering:

```text
(network, dex, coin, bucket_start, source_mode, source_version)
```

Canonical JSON must use stable key ordering and numeric serialization.

## Interpretation

### Bounce-failure evidence

Potential failure evidence includes:

- Quote notional declining across recent and medium windows
- Trade count confirming the decline
- Price continuing upward while activity fades
- High quote notional producing little upward progress
- Recent activity concentrated in one bucket or minute burst
- Low active-bucket fraction
- Falling count with rising notional, when accompanied by concentration and
  weak progress
- A fresh spike that immediately decays
- Dormant participation after an initial bounce

### Hold-or-pump evidence

Potential holding evidence includes:

- Fresh quote-notional expansion from a normal or quiet baseline
- Trade count confirming fresh activity
- Persistent activity across multiple completed buckets
- Low-to-moderate concentration
- Positive progress occurring on active buckets
- Stable activity after a fresh expansion
- Healthy activity relative to lagged historical liquidity

### Mixed evidence

Mixed states must remain visible:

- Quote notional rises while trade count falls.
- Trade count rises while quote notional is flat.
- Activity expands but price does not progress.
- Price progresses while activity declines.
- Activity is high but concentrated.
- A fresh broad expansion exists on the short window while the medium trend is
  still declining.
- Candle proxy is healthy while exact recent trade mode is incomplete.

Recommended display labels:

```text
Strong failure evidence
Moderate failure evidence
Neutral / mixed
Moderate holding evidence
Strong holding evidence
```

Labels are presentational. The engine consumes calibrated LLR.

## Standard `EvidenceFinding`

Example available result:

```json
{
  "module_id": "hyperliquid.participation_health.v1",
  "module_name": "Hyperliquid Participation Health",
  "status": "available",
  "evaluated_at": "2026-06-24T12:00:00Z",
  "subject": "SOL",
  "verdict": "bounce_failure",
  "failure_score": 0.54,
  "reliability": 0.76,
  "freshness": 1.0,
  "confidence": 0.74,
  "calibration_status": "walk_forward_calibrated",
  "log_likelihood_ratio": 0.24,
  "odds_multiplier": 1.27,
  "sample_size": 318,
  "metrics": {
    "source_mode": "hl_candle_volume_count_v1",
    "interval_profile": "4h-v1",
    "feature_mask": "candle-volume-count-v1",
    "quote_notional_recent": 18425000.0,
    "quote_notional_prior": 29110000.0,
    "quote_recent_prior_ratio": 0.633,
    "relative_quote_activity_recent": 0.71,
    "quote_slope_scaled": -0.48,
    "quote_acceleration": -0.19,
    "trade_count_recent": 18452,
    "trade_count_prior": 27111,
    "count_recent_prior_ratio": 0.681,
    "count_slope_scaled": -0.37,
    "average_trade_notional_recent": 998.55,
    "average_trade_notional_ratio": 0.93,
    "top_bucket_quote_share": 0.47,
    "top_two_quote_share": 0.68,
    "quote_hhi_normalized": 0.31,
    "effective_quote_bucket_ratio": 0.57,
    "active_quote_bucket_fraction": 0.33,
    "positive_progress_atr": 1.18,
    "quote_effort_per_progress": 3.62,
    "positive_progress_on_active_quote_buckets": 0.29,
    "activity_return_rank_correlation": -0.21,
    "activity_to_historical_daily": 0.76,
    "activity_level_state": "normal",
    "quote_trend_state": "declining",
    "count_trend_state": "declining",
    "combined_trend_state": "confirmed_declining",
    "concentration_state": "balanced",
    "participation_recency_state": "declining_participation",
    "progress_alignment_state": "price_without_participation",
    "combined_state": "price_progress_without_participation"
  },
  "summary": "SOL's bounce is still advancing, but quote notional and trade count have both declined versus the preceding window.",
  "drivers": [
    "Recent quote notional is 37% below the preceding equal-length window",
    "Trade count declined by 32% and confirms weaker activity",
    "Only 29% of positive price progress occurred in above-baseline activity buckets"
  ],
  "contradictions": [
    "Recent activity remains distributed across more than half of the available buckets"
  ],
  "missing": [],
  "data_quality": {
    "coverage": 1.0,
    "feature_coverage": 1.0,
    "baseline_bucket_count": 72,
    "recent_bucket_count": 6,
    "prior_bucket_count": 6,
    "medium_bucket_count": 18,
    "unresolved_gap_count": 0,
    "trade_count_coverage": 1.0,
    "last_complete_close_time": "2026-06-24T12:00:00Z",
    "stale_seconds": 0,
    "quote_notional_kind": "candle_hlc3_proxy",
    "missing_features": []
  },
  "module_version": "1.0.0",
  "feature_version": "1.0.0",
  "source_version": "hl-candle-parser-v1",
  "aggregate_version": null,
  "interval_profile_version": "4h-v1",
  "state_version": "participation-states-v1",
  "liquidity_policy_version": "lagged-own-history-v1",
  "feature_mask": "candle-volume-count-v1",
  "calibration_version": "participation-cal-2026-06"
}
```

### Finding field contract

| Field | Required | Contract |
| --- | --- | --- |
| `module_id` | yes | Stable registry key |
| `module_name` | yes | Human-readable name |
| `status` | yes | `available`, `partial`, `unavailable`, or `error` |
| `evaluated_at` | yes | UTC event-time cutoff |
| `subject` | yes | Canonical Hyperliquid instrument |
| `verdict` | yes | `bounce_failure`, `hold_or_pump`, or `neutral` |
| `failure_score` | yes | Directional value in `[-1, 1]` |
| `reliability` | yes | Calibration reliability in `[0, 1]` |
| `freshness` | yes | Source-data freshness in `[0, 1]` |
| `confidence` | yes | Explanatory confidence in `[0, 1]` |
| `calibration_status` | yes | Artifact state |
| `log_likelihood_ratio` | yes | Effective bounded odds contribution |
| `odds_multiplier` | yes | Exactly `exp(log_likelihood_ratio)` |
| `sample_size` | yes | Matching calibration sample size or `0` |
| `metrics` | yes | Raw values, normalized values, and states |
| `summary` | yes | One deterministic sentence |
| `drivers` | yes | Supporting observations |
| `contradictions` | yes | Opposing observations |
| `missing` | yes | Machine-readable reason codes |
| `data_quality` | yes | Coverage, gaps, finality, and source details |
| version fields | yes | Module, feature, source, profile, state, mask, calibration |

Allowed calibration states:

```text
walk_forward_calibrated
provisional
stale_calibration
unsupported_feature_mask
source_mode_mismatch
not_applicable
```

The module does not return final engine probability.

### Driver selection

Build drivers from signed normalized feature contributions:

```text
contribution_i =
    effective_weight_i * normalized_health_feature_i
```

Because `failure_score` is the negative of health:

- For positive failure evidence, choose up to three most negative health
  contributions.
- For hold-or-pump evidence, choose up to three strongest positive health
  contributions.
- Choose up to two strongest opposite contributions as contradictions.

Text is generated from raw persisted metrics using deterministic templates.
Do not generate explanations from rounded UI values.

Required wording discipline:

- Say `trade count`, not `traders`.
- Say `activity was concentrated`, not `few participants controlled the move`.
- Say `high activity produced little price progress`, not `distribution`.
- Say `candle-derived quote-notional proxy` when exact trades are unavailable.

## Missing, partial, stale, and failed data

Allowed statuses:

```text
available
partial
unavailable
error
```

### Status behavior

| Condition | Status | Odds contribution |
| --- | --- | --- |
| Disabled or unregistered | No finding or engine-standard unavailable | Neutral |
| Valid full selected mask | `available` | Matching calibration only |
| Valid rolling core, missing optional anchor | `partial` or supported no-anchor available | Matching no-anchor calibration only |
| Valid quote features, missing count | `partial` or volume-only available | Matching volume-only calibration only |
| Optional lagged context missing | `partial` or available without context | Matching mask only |
| Insufficient baseline | `unavailable` | Neutral |
| Required recent gap | `unavailable` | Neutral |
| Trade mode incomplete, candle fallback valid | Candle-mode finding | Candle calibration only |
| Valid metrics, no production calibration | `available` or `partial` | Neutral |
| Stale latest required bucket | `unavailable` | Neutral |
| Unexpected internal exception | `error` | Neutral |

Unavailable and error findings return:

```text
verdict = "neutral"
failure_score = 0
log_likelihood_ratio = 0
odds_multiplier = 1
```

Provisional findings may expose directional metrics and a nonzero
`failure_score`, but:

```text
log_likelihood_ratio = 0
odds_multiplier = 1
```

### Missing reason codes

Required codes include:

```text
candles_missing
candle_volume_missing
candle_trade_count_missing
trade_aggregates_missing
trade_coverage_low
trade_gap_overlap
aggregate_dirty
aggregate_not_final
source_mode_inconsistent
source_version_mismatch
interval_profile_unsupported
unfinished_bucket
stale_latest_bucket
duplicate_bucket
invalid_bucket_ohlc
negative_volume
invalid_trade_count
zero_activity_unverified
recent_window_insufficient
prior_window_insufficient
medium_window_insufficient
baseline_window_insufficient
baseline_coverage_low
baseline_quote_zero
baseline_count_zero
baseline_scale_zero
bounce_anchor_missing
bounce_anchor_unaligned
anchored_window_insufficient
price_history_missing
volatility_baseline_missing
price_progress_undefined
concentration_window_too_small
lagged_context_missing
lagged_context_stale
lagged_day_notional_zero
lagged_liquidity_unavailable
minimum_feature_coverage
unsupported_feature_mask
calibration_missing
calibration_version_mismatch
calibration_source_mode_mismatch
calibration_interval_mismatch
calibration_stale
```

Unavailable metrics are JSON `null`. Human copy must distinguish neutral
evidence from absent evidence.

### Example volume-only partial finding

```json
{
  "module_id": "hyperliquid.participation_health.v1",
  "module_name": "Hyperliquid Participation Health",
  "status": "partial",
  "evaluated_at": "2026-06-24T12:00:00Z",
  "subject": "SOL",
  "verdict": "hold_or_pump",
  "failure_score": -0.31,
  "reliability": 0.0,
  "freshness": 1.0,
  "confidence": 0.51,
  "calibration_status": "unsupported_feature_mask",
  "log_likelihood_ratio": 0,
  "odds_multiplier": 1,
  "sample_size": 0,
  "metrics": {
    "source_mode": "hl_candle_volume_only_v1",
    "feature_mask": "candle-volume-core-v1",
    "quote_recent_prior_ratio": 1.42,
    "count_recent_prior_ratio": null,
    "participation_recency_state": "fresh_participation",
    "combined_state": "fresh_broad_confirmation"
  },
  "summary": "Candle-derived quote activity is expanding, but trade-count confirmation is unavailable and this feature mask is not calibrated.",
  "drivers": [
    "Recent candle-derived quote activity is 42% above the preceding window"
  ],
  "contradictions": [],
  "missing": [
    "candle_trade_count_missing",
    "unsupported_feature_mask"
  ],
  "data_quality": {
    "coverage": 1.0,
    "feature_coverage": 0.74,
    "quote_notional_kind": "candle_hlc3_proxy",
    "missing_features": [
      "count_recent_prior_ratio",
      "count_slope_scaled",
      "average_trade_notional_ratio"
    ]
  },
  "module_version": "1.0.0",
  "feature_version": "1.0.0",
  "source_version": "hl-candle-parser-v1",
  "interval_profile_version": "4h-v1",
  "state_version": "participation-states-v1",
  "feature_mask": "candle-volume-core-v1",
  "calibration_version": null
}
```

## Calibration and odds conversion

No uncalibrated score may change production probability.

### Dataset construction

For every historical setup:

1. Use the setup's original `evaluation_at`.
2. Use the declared `feature_freeze_at` and data mode.
3. Select only source rows available by those cutoffs.
4. Resolve source mode, profile, and feature mask as production would.
5. Compute baselines from pre-window data only.
6. Freeze the feature snapshot before reading the outcome.
7. Join the centrally defined outcome.
8. Preserve setup family, coin, dex, liquidity band, market regime, source
   mode, and event-cluster identifiers.

Do not recalculate historical source modes from current data availability.

### Outcomes

Use central engine outcome definitions, for example:

```text
target_before_stop
stop_before_target
three_r_reached
expected_r
maximum_favorable_excursion
maximum_adverse_excursion
```

This module does not define its own favorable outcome to improve apparent
performance.

### Walk-forward protocol

Required:

- Chronological training and validation folds
- Purging for overlapping outcome windows
- Embargo after training labels
- Event-time cluster isolation for correlated market episodes
- Coin/episode cluster-aware uncertainty
- Training-only normalizers
- Training-only threshold selection
- Training-only feature selection
- Source/profile/mask compatibility
- Final untouched holdout before production publication

Random shuffled cross-validation is not acceptable.

### Required ablations

Report:

- Quote notional only
- Quote plus trade count
- Trend without concentration
- Trend plus concentration
- Without price-progress features
- Without fresh-participation features
- Candle proxy versus exact trades
- With and without lagged liquidity context
- Module 05 alone
- Module 08 alone
- Modules 05 and 08 together
- Incremental value beyond existing setup score
- Incremental value beyond modules 02, 03, and 05

If participation health does not add out-of-sample value beyond module 05, keep
it diagnostic or sharply shrink its production impact.

### Score-to-odds mapping

For a calibrated score bucket or monotone model:

```text
module_odds =
    p_failure_given_score / (1 - p_failure_given_score)

base_odds =
    base_failure_rate / (1 - base_failure_rate)

raw_odds_multiplier =
    module_odds / base_odds

raw_log_likelihood_ratio =
    ln(raw_odds_multiplier)
```

Use a conservative method such as:

- Beta-binomial shrunk score bins
- Isotonic regression with shrinkage
- Monotone splines with regularization
- A constrained logistic model with fold-stable coefficients

Small samples must not create extreme odds.

Recommended initial cap:

```text
maximum_log_likelihood_impact = 0.60
```

### Effective contribution

```text
effective_reliability =
    calibration_reliability
    * data_quality
    * freshness

log_likelihood_ratio =
    clamp(
        raw_log_likelihood_ratio * effective_reliability,
        -maximum_log_likelihood_impact,
        +maximum_log_likelihood_impact
    )

odds_multiplier =
    exp(log_likelihood_ratio)
```

Reliability discounts but never amplifies raw calibrated impact.

The central rating engine applies the `participation` correlation-group cap.
This module does not cap the group itself.

### Production calibration gates

Recommended initial gates:

```text
total labeled setups >= 250
effective labeled setups >= 150
walk-forward validation folds >= 4
setups per reported score bucket >= 25 after shrinkage
at least 3 liquidity bands represented overall
no single coin supplies more than 20% of effective validation weight
no single market episode supplies more than 30%
out-of-sample score relationship is directionally stable
calibration is not worse than the base model on log loss
artifact matches source mode, profile, mask, outcome, and versions
```

Trade-exact mode may initially have less history. It remains provisional until
its own gates pass. Do not transfer candle-mode calibration to exact trades.

### Calibration reporting

Track:

- Total and effective sample size
- Failure base rate
- Brier score
- Log loss
- Expected calibration error
- Reliability table by score bucket
- Failure rate by score quintile
- Odds lift over base rate
- Confidence intervals
- Fold stability
- Coefficient or bucket stability
- Results by strategy
- Results by interval profile
- Results by source mode
- Results by feature mask
- Results by liquidity band
- Results by market regime
- Results by quote-activity trend state
- Results by count-confirmation state
- Results by concentration state
- Results by participation-recency state
- Results by progress-alignment state
- Results by setup age
- Performance around listing-age bands
- Missingness pattern performance
- Incremental metrics beyond module 05

## Leakage prevention

The implementation must enforce both event-time and availability-time safety.

### Source cutoffs

- Candles require `close_time <= evaluation_at`.
- Candles require `available_at <= feature_freeze_at`.
- Trades require `trade_time <= evaluation_at`.
- Trades require `available_at <= feature_freeze_at`.
- Trade aggregates require all source rows to satisfy the same cutoffs.
- Asset-context snapshots require `observed_at <= the declared lag point`.
- Calibration artifacts require `published_at <= calibration_as_of`.

### Baseline cutoffs

- The quote/count baseline ends before the scored recent window.
- Volatility baselines end before the scored window.
- Lagged liquidity snapshots are selected at or before the recent-window
  start.
- Cross-sectional liquidity thresholds are fitted in the training fold only.
- Robust medians, MADs, clips, and winsorization thresholds are fitted without
  validation or outcome data.

### Current-day and partial-window leakage

Do not use a completed daily candle when the historical setup was evaluated
before that daily candle closed. Options:

- Use the last fully completed daily candle.
- Use a separately calibrated lower-interval profile.
- Return unavailable.

Do not annualize or extrapolate an incomplete current bucket into a completed
activity estimate for production scoring.

### Source-availability leakage

Do not choose trade-exact mode for old setups merely because imported trades
were added later. Historical evaluation must declare:

```text
live_as_known
```

or:

```text
event_time_complete
```

These modes require separate calibration if late data changes coverage or
feature values.

### Outcome leakage

- Do not choose thresholds after inspecting the same validation outcomes.
- Do not choose the "best" recent window per setup.
- Do not choose the most favorable source mode per setup after seeing outcome.
- Do not discard concentrated spikes because they later failed.
- Do not use post-entry volume to score a pre-entry finding.
- Do not use final trade duration or exit type in feature construction.

### Universe and survivorship leakage

- Delisted instruments remain in historical datasets when they were tradable.
- Newly listed instruments use only history available since listing.
- Current liquidity filters do not remove historically eligible thin coins.
- Future `dayNtlVlm` does not determine historical liquidity bands.

### Required leakage tests

1. Append extreme future volume; historical finding remains byte-equivalent.
2. Append extreme future trade count; historical finding remains unchanged.
3. Append future price progress; historical progress features remain unchanged.
4. Add a later context snapshot with very high `dayNtlVlm`; historical
   liquidity normalization remains unchanged.
5. Add late-arriving trades after `feature_freeze_at`; `live_as_known` snapshot
   remains unchanged.
6. Rebuild an `event_time_complete` snapshot under a distinct data mode and
   verify version separation.
7. Add a future calibration artifact; historical as-of lookup remains
   unchanged.
8. Move an outcome earlier/later without changing setup inputs; feature
   snapshot remains unchanged.
9. Shuffle input row order; canonical metrics and hash remain identical.
10. Change timezone representation of equivalent UTC instants; result remains
    identical.

## Tests

### Hyperliquid parser tests

- Parse candle `v` as base volume.
- Parse candle `n` as integer trade count.
- Preserve absent `n` as missing.
- Preserve true zero volume and zero trade count.
- Parse `t` and `T` as UTC.
- Preserve canonical primary-dex and HIP-3 names.
- Reject malformed numeric fields.
- Reject negative volume or count.
- Exclude unfinished candles.
- Paginate 500-element time-range responses without duplication.
- Detect no-progress pagination.
- Respect rate-limit retry behavior.

### Trade aggregate tests

- Deduplicate reconnect/replay trades.
- Rebuild quote notional and count deterministically.
- Include unknown-side trades in total activity.
- Apply shared self-match policy.
- Preserve zero-trade covered minutes.
- Do not synthesize zero minutes across gaps.
- Mark dirty aggregates after late rows.
- Finalize only after watermark and gap checks.
- Exact aggregate notional equals sum of source trade notionals.
- Exact aggregate count equals deduplicated source count.

### Quote-notional tests

- Candle proxy equals `base_volume * HLC3`.
- Exact trade notional equals `sum(price * size)`.
- Candle and exact modes remain separately labeled.
- Missing volume produces null quote notional.
- Zero volume produces zero only with proven bucket coverage.
- Price and size decimal handling meets tolerance.
- No integer overflow for high trade counts.

### Baseline tests

- Median quote baseline
- Log transform floor
- MAD scale
- Minimum scale floor
- Count baseline
- Average trade notional baseline
- Insufficient baseline rows
- Baseline gap threshold
- Unit/source version change
- Baseline ending before recent window
- No overlap under the configured v1 rule

### Trend formula tests

- Recent/prior quote ratio
- Recent/prior count ratio
- Equal-duration requirement
- Theil-Sen quote slope
- Theil-Sen count slope
- Scaled slope
- Half-window acceleration
- Rising threshold equality
- Declining threshold equality
- Mixed ratio/slope disagreement
- Quote/count trend agreement
- Missing count omitted from combination

### Concentration tests

- Equal shares produce minimum HHI.
- One-bucket activity produces maximum HHI.
- Normalized HHI bounds.
- Effective bucket count.
- Effective bucket ratio.
- Top-one and top-two shares.
- Active-bucket fraction.
- Count concentration.
- Zero-total window handling.
- Small-window profile thresholds.
- Minute burst metrics.

### Progress-alignment tests

- Log price progress
- ATR-percent baseline
- Positive progress clipping
- Progress floor and censored flag
- Quote effort per progress
- Positive progress on active buckets
- Spearman correlation with ties
- Constant-series null handling
- Price-without-participation state
- Activity-without-progress state
- No distribution/absorption language in generated copy

### Liquidity-normalization tests

- Instrument-relative quote activity
- Lagged `dayNtlVlm` selection before window start
- Context staleness
- Duration scaling
- Historical daily-notional fallback
- Zero denominator handling
- Point-in-time liquidity-band assignment
- Future context snapshot does not alter history
- Optional OI-turnover diagnostic remains outside v1 score

### State tests

- Quiet, normal, elevated, and extreme level states
- Rising, declining, stable, and mixed quote trends
- Confirmed rising and confirmed declining count states
- Notional-led and count-led states
- Diffuse, balanced, concentrated, and single-burst states
- Fresh participation requires persistence
- One spike becomes `fresh_concentrated_spike`
- Sustained participation
- Declining participation
- Dormant participation
- Every progress-alignment state
- Combined-state precedence
- State threshold boundaries
- No hidden state score bonus
- Deterministic summary and driver ordering

### Synthetic scenario tests

- Price rises with expanding, diffuse quote and count activity: holding
  evidence.
- Price rises while quote and count activity steadily decline: failure
  evidence.
- Quote activity spikes in one bucket and immediately disappears:
  concentrated fresh spike.
- High quote and count activity with flat price: high-activity/low-progress
  evidence.
- Low activity and flat price: dormant/neutral rather than strong failure by
  default.
- Quote rises while count falls: larger-execution mixed state.
- Count rises while quote remains flat: smaller-execution mixed state.
- Same total notional distributed across all buckets is healthier than one
  bucket, all else equal.
- Same relative activity on a small and large coin produces comparable
  instrument-relative features.
- Exact trade mode and candle proxy differ but each remains deterministic.

### Missing-data tests

- Missing candles
- Missing candle volume
- Missing candle trade count
- Missing trade aggregates
- Trade gap in recent window
- Trade gap only outside required windows
- Dirty aggregate
- Stale final bucket
- Duplicate candle
- Insufficient recent/prior/medium/baseline windows
- Zero baseline
- Missing bounce anchor
- Misaligned anchor
- Missing price history
- Missing volatility history
- Missing lagged context
- Stale lagged context
- Unsupported profile
- Unsupported feature mask
- Missing calibration
- Source-mode calibration mismatch
- Collector timeout isolated from evaluator

### Calibration tests

- Chronological fold construction
- Outcome-window purge
- Embargo
- Event-cluster isolation
- Training-only normalizers
- Training-only thresholds
- Source/profile/mask stratification
- Shrinkage toward base rate
- Small-bin protection
- Provisional neutral odds
- Version mismatch rejection
- Quality discount and LLR cap
- `odds_multiplier == exp(log_likelihood_ratio)`
- Incremental comparison with module 05
- Reproducible cluster bootstrap

### Contract and resilience tests

- Output validates against shared `EvidenceFinding`.
- Available, partial, unavailable, and error findings validate.
- Disabled module is never instantiated.
- Missing module leaves the engine operational.
- Evaluation exception is isolated.
- Unavailable, error, stale, and uncalibrated modes return multiplier `1`.
- Removing the module matches disabling it.
- Candle fallback does not require trade tables.
- Missing count does not erase valid quote diagnostics.
- The rating engine accepts zero, one, or many findings.

### Integration tests

- Parse recorded `candleSnapshot` fixtures.
- Parse recorded `metaAndAssetCtxs` fixtures.
- Replay recorded Hyperliquid trade fixtures.
- Reconcile exact trade aggregates to completed candles within documented
  tolerance.
- Merge REST candle initialization and WebSocket updates idempotently.
- Persist and retrieve immutable feature snapshots.
- Retrieve point-in-time calibration artifacts.
- Serve standardized findings through evidence API endpoints.
- Verify current scanner/backtest behavior is unchanged when evidence is off.

### Performance tests

- Build candle features for the full eligible universe within the batch target.
- Build one day of trade aggregates for a high-volume coin within the
  operational target.
- The optimized Theil-Sen or concentration path matches the reference
  implementation.
- API drill-down payload remains bounded.
- Snapshot input hashing does not require serializing every raw trade into the
  finding.

## UI and explanation requirements

Card title:

```text
Participation Health
```

Primary presentation example:

```text
Price progress without participation
Quote activity -37% · Trade count -32%
Odds impact: x1.27
Confidence: 74%
```

Example explanation:

> SOL's bounce is still advancing, but quote notional and trade count have both
> declined versus the preceding six completed 4h buckets.

### Required visible content

Show:

- Combined participation-health state
- Quote activity trend
- Trade-count trend when available
- Recent-versus-prior ratios
- Current activity versus historical baseline
- Concentration state
- Top-bucket share or effective bucket ratio
- Price-progress alignment
- Fresh, sustained, declining, dormant, or mixed recency state
- Source mode
- Exact notional versus candle proxy label
- Interval profile and completed-window boundaries
- Coverage, gaps, and latest completed bucket
- Calibration status and sample size
- Odds impact
- Confidence
- Drivers
- Contradictions
- Missing inputs

Do not reduce the card to a volume arrow or unexplained color.

### Recommended compact card

```text
Participation Health
Price progress without participation

Quote activity       0.63x prior window
Trade count          0.68x prior window
Activity spread      57% effective buckets
Price progress       +1.18 ATR

Source               Hyperliquid 4h candles
Notional             HLC3 proxy
Calibration          Walk-forward · 318 setups
Odds impact          x1.27
```

### Trend visualization

An optional mini-chart should show:

1. Quote-notional bars
2. Trade-count line or bars when available
3. Historical baseline band
4. Recent and prior window boundaries
5. Setup bounce anchor, when available
6. Price close line on a separate scale
7. A marker on the top-concentration bucket

Do not place price and notional on one unlabeled axis.

### UI/API field mapping

| UI element | Finding field(s) | Display rule |
| --- | --- | --- |
| Evidence label | `verdict`, `failure_score`, `metrics.combined_state` | Versioned text label |
| Quote trend | recent/prior ratio, slope, quote state | Ratio plus rising/stable/declining |
| Count trend | count ratio, slope, count state | Hide or show unavailable |
| Activity level | relative activity and level state | Multiples of own baseline |
| Trade size | average notional and ratio | Details only; no actor labels |
| Concentration | HHI, effective ratio, top share | Human label plus metric |
| Freshness state | `participation_recency_state` | Distinct from source freshness |
| Progress alignment | progress metrics and state | ATR-normalized progress |
| Liquidity normalization | historical/context ratio | Identify denominator |
| Source | source mode and notional kind | Exact or proxy badge |
| Window | profile and boundaries | Completed buckets only |
| Odds impact | LLR and multiplier | Show x1.00 with neutral reason |
| Confidence | `confidence` | Separate from probability |
| Calibration | status and sample size | Include walk-forward sample |
| Missing | `missing[]` | Human labels backed by codes |
| Quality | `data_quality` | Coverage, gaps, staleness |
| Versions | all version fields | Debug/details panel |

### Missing and provisional display

Unavailable:

```text
Participation Health
Unavailable · neutral odds (x1.00)
Reason: The recent completed window overlaps an unresolved trade-data gap.
```

Volume-only:

```text
Quote activity is available from Hyperliquid candles.
Trade-count confirmation is unavailable.
```

Provisional:

```text
Observed declining participation; not included in probability because this
source mode and feature mask lack production walk-forward calibration.
```

Stale:

```text
The latest expected completed 4h bucket is missing. Participation evidence is
stale and contributes neutral odds.
```

### Accessibility and formatting

- Do not rely on red/green alone.
- Use text labels and signed/ratio values.
- Distinguish `fresh participation` from `fresh data`.
- Label candle quote notional as `proxy`.
- Never render trade count as `participants`.
- Use one or two decimals for ratios and percentages.
- Use compact currency formatting for notional.
- Do not round before scoring or persistence.
- Tooltips must explain that activity concentration is across time buckets,
  not ownership concentration.
- Keep final engine probability outside the module card header unless clearly
  labeled as an engine-level result.

### Diagnostic endpoint

An optional bounded detail endpoint may return:

```http
GET /api/evidence/{setup_id}/modules/hyperliquid.participation_health.v1/activity
```

It may expose:

- Frozen bucket timestamps
- Quote notional
- Trade count
- Baseline values
- Activity z-scores
- Window membership
- Concentration contribution
- Close prices
- Gap flags

It must read the persisted feature snapshot or its frozen source manifest. It
must not rebuild a historical chart from current mutable data.

## Implementation recommendations

### Recommended files

```text
src/qualla/evidence/contracts.py
src/qualla/evidence/registry.py
src/qualla/evidence/modules/hyperliquid_participation_health.py
src/qualla/evidence/features/participation.py
src/qualla/evidence/calibration/participation_health.py
src/qualla/evidence/storage.py

src/qualla/hyperliquid.py
src/qualla/storage.py
src/qualla/trade_aggregates.py
src/qualla/trade_coverage.py

src/qualla/ui_server.py
src/qualla/ui_static/app.js
src/qualla/ui_static/styles.css

tests/evidence/features/test_participation_formulas.py
tests/evidence/features/test_participation_states.py
tests/evidence/modules/test_hyperliquid_participation_health.py
tests/evidence/modules/test_participation_missing_data.py
tests/evidence/modules/test_participation_leakage.py
tests/evidence/calibration/test_participation_calibration.py
tests/evidence/integration/test_participation_hyperliquid_fixtures.py
tests/evidence/test_optional_module_resilience.py
```

These paths are recommendations. Preserve existing module boundaries and avoid
file/package collisions.

### Repository-specific guidance

- Extend `src/qualla/hyperliquid.py` and its existing `normalize_candles`
  semantics. Do not create a second REST client.
- Correctly paginate current 500-element time-range responses instead of
  relying on the existing 5,000-row local limit constant.
- Preserve current `time`, `end_time`, `volume`, and `trades` CSV compatibility
  while exposing evidence-facing open/close/base-volume/count semantics.
- Extend `src/qualla/storage.py` additively or place evidence storage behind a
  shared adapter. Do not break existing CSV workflows without an intentional
  migration.
- Reuse the module 02 public-trade recorder and one-minute aggregate. There
  must be one deduplication and coverage truth.
- Keep the candle-native path independently usable so Phase 2 does not require
  continuous trade history.
- The current `ui_server._volume_trend` early-half/late-half mean ratio may be
  retained as a research diagnostic, but production evidence should use the
  versioned robust formulas in this specification.
- Do not calculate production evidence directly in `ui_server.py`. The server
  should serialize persisted findings and bounded drill-down data.
- Keep evidence package imports optional so CLI, scanner, backtest, and UI
  continue to work when evidence is absent.
- Preserve `Decimal` or source strings at ingestion/storage boundaries.
  `float64` is acceptable for feature computation with tested tolerances.

### Recommended pure functions

```python
def candle_quote_notional(
    high: float,
    low: float,
    close: float,
    base_volume: float,
) -> float:
    ...


def build_participation_windows(
    buckets: DataFrame,
    evaluation_at: datetime,
    profile: ParticipationIntervalProfile,
    bounce_start_at: datetime | None,
) -> ParticipationWindows:
    ...


def compute_activity_baseline(
    quote_notional: Series,
    trade_count: Series | None,
    policy: BaselinePolicy,
) -> ActivityBaseline:
    ...


def compute_activity_trends(
    recent: DataFrame,
    prior: DataFrame,
    medium: DataFrame,
    baseline: ActivityBaseline,
) -> ActivityTrendFeatures:
    ...


def compute_activity_concentration(
    quote_notional: Series,
    trade_count: Series | None,
) -> ActivityConcentrationFeatures:
    ...


def compute_progress_alignment(
    buckets: DataFrame,
    baseline: ActivityBaseline,
    volatility: VolatilityBaseline,
    strategy_direction: str,
) -> ProgressAlignmentFeatures:
    ...


def classify_participation_states(
    features: ParticipationFeatures,
    thresholds: ParticipationStateThresholds,
) -> ParticipationStates:
    ...
```

Pure functions accept already-cut-off data. They do not access databases,
networks, clocks, global mutable configuration, or outcomes.

### Recommended module interface

```python
class HyperliquidParticipationHealthModule:
    module_id = "hyperliquid.participation_health.v1"
    correlation_group = "participation"

    def evaluate(
        self,
        context: EvidenceContext,
    ) -> EvidenceFinding:
        ...
```

Minimum context:

```python
context.symbol
context.dex
context.setup_id
context.strategy_id
context.evaluation_at
context.feature_freeze_at
context.bounce_start_at
context.outcome_definition
context.market_data
context.data_mode
context.calibration_as_of
```

### Recommended typed models

```python
@dataclass(frozen=True)
class ParticipationIntervalProfile:
    name: str
    interval: str
    recent_bars: int
    prior_bars: int
    medium_bars: int
    baseline_bars: int
    minimum_baseline_bars: int


@dataclass(frozen=True)
class ActivityBaseline:
    quote_median: float
    quote_log_median: float
    quote_log_scale: float
    count_median: float | None
    count_log_median: float | None
    count_log_scale: float | None
    bucket_count: int
    coverage: float


@dataclass(frozen=True)
class ParticipationStates:
    activity_level_state: str
    quote_trend_state: str
    count_trend_state: str | None
    combined_trend_state: str
    concentration_state: str
    participation_recency_state: str
    progress_alignment_state: str
    combined_state: str
```

### Recommended configuration

```yaml
evidence:
  modules:
    hyperliquid_participation_health:
      enabled: true
      module_version: "1.0.0"
      feature_version: "1.0.0"
      correlation_group: participation

      source:
        preferred_mode: hl_trade_exact_v1
        allow_candle_fallback: true
        allow_hybrid_mode: false
        candle_notional_price: hlc3
        data_mode: live_as_known

      profiles:
        selected: 4h-v1
        definitions:
          1d-v1:
            interval: 1d
            recent_bars: 3
            prior_bars: 3
            medium_bars: 7
            baseline_bars: 60
            minimum_baseline_bars: 40
          4h-v1:
            interval: 4h
            recent_bars: 6
            prior_bars: 6
            medium_bars: 18
            baseline_bars: 90
            minimum_baseline_bars: 60
          1h-v1:
            interval: 1h
            recent_bars: 24
            prior_bars: 24
            medium_bars: 72
            baseline_bars: 240
            minimum_baseline_bars: 160

      baseline:
        maximum_missing_fraction: 0.10
        minimum_log_scale: 0.10
        minimum_log_count_scale: 0.10
        quote_floor: 1.0
        count_floor: 1.0
        baseline_ends_before_prior: true

      trend:
        rising_ratio: 1.25
        declining_ratio: 0.80
        rising_scaled_slope: 0.20
        declining_scaled_slope: -0.20

      concentration:
        active_quote_z_threshold: 0.0
        diffuse_effective_ratio: 0.70
        balanced_effective_ratio: 0.45
        diffuse_top_bucket_share: 0.35
        concentrated_top_bucket_share: 0.55
        single_burst_top_bucket_share: 0.70

      recency:
        fresh_level_z: 0.75
        fresh_max_age_buckets: 2
        fresh_min_active_bucket_fraction: 0.50

      progress:
        progress_floor_atr: 0.25
        progress_confirmation_atr: 0.75
        low_progress_atr: 0.25
        high_activity_ratio: 1.50
        minimum_rank_correlation_buckets: 8

      liquidity:
        use_lagged_asset_context: true
        maximum_context_age_hours: 24
        capacity_floor: 1000
        include_oi_turnover_diagnostic: true
        score_oi_turnover: false

      quality:
        minimum_recent_coverage: 1.0
        minimum_prior_coverage: 1.0
        minimum_medium_coverage: 0.90
        minimum_baseline_coverage: 0.90
        minimum_trade_time_coverage: 0.995
        finalization_grace_seconds: 5
        hard_stale_intervals: 1

      scoring:
        minimum_feature_coverage: 0.70
        score_temperature: 2.0
        maximum_log_likelihood_impact: 0.60

      calibration:
        minimum_raw_samples: 250
        minimum_effective_samples: 150
        minimum_walk_forward_folds: 4
```

All defaults are research starting points. Changes to source selection,
interval windows, representative price, baseline boundaries, thresholds,
feature formulas, state precedence, or score weights require a feature version
and calibration compatibility review.

### API exposure

Expose through:

```http
GET /api/evidence/{setup_id}
```

Optional module endpoint:

```http
GET /api/evidence/{setup_id}/modules/hyperliquid.participation_health.v1
```

Optional bounded activity endpoint:

```http
GET /api/evidence/{setup_id}/modules/hyperliquid.participation_health.v1/activity
```

Optional health endpoints:

```http
GET /api/evidence/health/hyperliquid-candles
GET /api/evidence/health/hyperliquid-trades
GET /api/evidence/health/gaps?coin=SOL
```

Operational endpoints do not calculate odds and require suitable access
control.

### Performance recommendations

- Precompute finalized exact one-minute quote-notional/count aggregates.
- Maintain rolling sums for standard windows.
- Cache pre-window robust baselines by source/profile/version.
- Use deterministic vectorized HHI and active-bucket calculations.
- Bound pairwise Theil-Sen computation or cache medium-window results.
- Persist source identity hashes instead of raw event arrays in findings.
- Reuse immutable snapshots across API requests.
- Return only bounded chart buckets in UI drill-downs.

Optimizations must match a straightforward reference implementation within
declared numerical tolerance.

## Optional Lego-module contract

Register through capability discovery:

```python
registry.register(
    module_id="hyperliquid.participation_health.v1",
    factory=HyperliquidParticipationHealthModule,
    correlation_group="participation",
    required_capabilities={
        "hyperliquid_finalized_candles",
        "setup_evaluation_context",
    },
    optional_capabilities={
        "hyperliquid_trades",
        "hyperliquid_trade_aggregates_1m",
        "hyperliquid_asset_context_snapshots",
        "setup_bounce_anchor",
    },
)
```

Behavior:

- If disabled, the registry does not instantiate the module.
- If finalized candles are absent, the engine records unavailable or omits the
  module according to the shared registry policy.
- If trades are absent, candle-native mode remains available.
- If candle trade counts are absent, volume-only mode may be selected.
- If a bounce anchor is absent, a supported no-anchor mask may be selected.
- If asset contexts are absent, own-history liquidity normalization remains
  available.
- Import, construction, and evaluation failures are isolated.
- No other module imports implementation details from this module.
- The rating engine accepts zero, one, or many findings.
- Removing or disabling the module cannot change setup generation.

Collector enablement and evaluator enablement are separate. Disabling this
module does not necessarily stop shared candle or trade collection used by
other modules.

## Operational requirements

Operators need commands or jobs to:

```text
start/restart Hyperliquid candle collection
inspect candle finality and gaps
backfill paginated candle history
start/restart shared public-trade collection
inspect trade connection coverage
repair or accept trade gaps
rebuild one-minute trade aggregates
reconcile candle and exact-trade activity
capture point-in-time asset contexts
build/rebuild participation feature snapshots
compare candle and trade source modes
run chronological calibration
publish or roll back calibration artifacts
inspect module health and calibration compatibility
```

All score-affecting configuration contributes to `feature_version` or an
immutable configuration hash.

## Acceptance criteria

The module is ready for integration when:

- It consumes only local cutoff-safe Hyperliquid data during evaluation.
- It supports a candle-native Phase 2 path.
- It reuses shared Hyperliquid trades for enhanced mode.
- It calculates quote-notional and trade-count trends with documented robust
  formulas.
- It labels candle quote notional as a proxy.
- It never equates trade count with unique participants.
- It calculates concentration, effective bucket count, and burst diagnostics.
- It relates activity to price progress without claiming unsupported
  distribution or absorption.
- It normalizes activity by pre-window own history and optional lagged
  point-in-time liquidity.
- It distinguishes fresh, sustained, declining, dormant, concentrated, and
  mixed states.
- Fresh participation requires persistence rather than one isolated spike.
- It returns valid available, partial, unavailable, and error findings.
- Missing count, context, anchor, or trades select explicit feature masks.
- Missing, stale, failed, provisional, and mismatched states contribute neutral
  odds.
- Historical findings are unchanged by future candles, trades, contexts, or
  calibrations.
- Calibration is chronological, purged, embargoed, source-specific, and
  profile-specific.
- Calibration demonstrates incremental value beyond module 05 or the module
  remains diagnostic.
- The `participation` group prevents double counting with future
  participation modules.
- The UI exposes trend, concentration, progress alignment, source mode,
  missing data, calibration, confidence, and odds impact.
- Existing scanner, backtest, CLI, and UI behavior is unchanged when the
  module is disabled or absent.

## References

- [Hyperliquid Info endpoint](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint)
- [Hyperliquid perpetuals Info endpoints](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint/perpetuals)
- [Hyperliquid WebSocket subscriptions](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/websocket/subscriptions)
- [Hyperliquid API rate limits](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/rate-limits-and-user-limits)
- [Hyperliquid historical data](https://hyperliquid.gitbook.io/hyperliquid-docs/historical-data)
- [Official Hyperliquid Python SDK](https://github.com/hyperliquid-dex/hyperliquid-python-sdk)

# Module 02: Hyperliquid Trade Flow, CVD, and Absorption

## Status

- Module ID: `hyperliquid.trade_flow_cvd.v1`
- Module type: optional evidence provider
- Primary venue: Hyperliquid perpetuals
- Primary input: public Hyperliquid `trades` WebSocket stream
- Canonical aggregation interval: `1m`
- Primary feature windows: `15m`, `60m`, and setup-defined bounce window
- Correlation group: `venue-flow`
- Output: one standardized `EvidenceFinding`
- Trading authority: none

This module is an independent Lego piece. It may be disabled, absent,
unavailable, stale, partially populated, or fail during collection or
evaluation without preventing setup detection, scanning, backtesting, or
rating with the remaining evidence modules.

The module never calls Hyperliquid during `evaluate()`. Collection, parsing,
deduplication, storage, aggregation, feature extraction, calibration, and
evaluation are separate concerns. Missing, failed, uncalibrated, or
unverifiably incomplete data contributes exactly neutral odds.

## Purpose

The module answers:

> Does executed taker flow support the current bounce, reject it, or show that
> aggressive buying or selling is being absorbed without corresponding price
> progress?

The trading hypotheses are:

- A bounce is more likely to fail when cumulative aggressive flow weakens,
  recent sell aggression gains price control, or aggressive buying produces
  little upward progress near the bounce high.
- A bounce is more likely to hold when aggressive buying produces efficient
  upward progress, pullback selling is absorbed without material downside, or
  CVD remains constructive while price consolidates.
- Executed volume alone is not evidence. Direction, price response,
  persistence, window coverage, and historical calibration determine whether
  the observation is useful.

The module supplies evidence, not a trade decision. It must not place orders,
reject setups, alter entries or stops, or independently define whether a setup
is valid.

## Scope

### Included

- Hyperliquid public trade WebSocket ingestion
- Venue-provided aggressor-side parsing
- Idempotent raw-trade storage and conflict detection
- Connection coverage and gap accounting
- Deterministic one-minute trade aggregation
- Buy and sell initiated base and notional volume
- Interval delta and delta ratio
- Rolling and setup-anchored cumulative volume delta
- CVD trend, acceleration, and price/CVD divergence
- Trade-derived price-response efficiency
- Trade-derived buy and sell absorption proxies
- Immutable point-in-time feature snapshots
- Walk-forward calibration into a module likelihood adjustment

### Excluded

- Order-book depth, resting liquidity, queue position, and cancellations
- Claims about the identity or intent of passive market makers
- Liquidation classification unless Hyperliquid supplies a separately verified
  liquidation event source
- Open interest, funding, basis, and premium
- Spot-versus-perpetual leadership
- Standalone volume participation scoring
- Cross-venue CVD
- Wallet profiling or address-based signals
- Trade execution or order management

Order-book absorption is outside this module. The term `absorption` here means
a statistical executed-flow proxy: unusually strong aggressive flow with weak
or opposite price response. The UI and API must call it `trade-derived
absorption` or `absorption proxy`, never direct proof of hidden resting
liquidity.

## Required invariants

1. Every accepted trade retains its original event time, source side, trade ID,
   and raw payload hash.
2. The same source trade can be received repeatedly without changing totals.
3. Conflicting payloads for the same source key are quarantined, never silently
   overwritten.
4. Connection coverage is measured independently of whether a coin traded.
5. CVD is calculated only across windows whose coverage is known.
6. Historical evaluation uses only trades at or before `evaluation_at`.
7. Absorption confirmation uses only price response completed by
   `evaluation_at`.
8. Unknown aggressor sides are never guessed from price ticks.
9. Uncalibrated observations may be displayed, but their odds impact is
   neutral.
10. Disabling or removing this module leaves all existing strategy behavior
    unchanged.

## Hyperliquid data sources

### Public trade WebSocket

Connect to:

```text
wss://api.hyperliquid.xyz/ws
```

Subscribe once per canonical Hyperliquid instrument:

```json
{
  "method": "subscribe",
  "subscription": {
    "type": "trades",
    "coin": "SOL"
  }
}
```

HIP-3 instruments must retain their canonical dex-prefixed names, for example
`xyz:XYZ100`. Do not normalize distinct Hyperliquid instruments into one bare
ticker.

The trade payload currently contains fields equivalent to:

```json
{
  "coin": "SOL",
  "side": "B",
  "px": "145.23",
  "sz": "12.4",
  "hash": "0x...",
  "time": 1782302400123,
  "tid": 981234567890,
  "users": ["0xbuyer...", "0xseller..."]
}
```

The parser must tolerate additional fields and reject missing required fields.
Numeric strings must be parsed as decimal values. `tid` must not pass through
a floating-point representation.

### Aggressor-side contract

Use the venue side directly:

```text
side == "B" -> aggressor_side = "buy"
side == "A" -> aggressor_side = "sell"
```

Preserve the original `side` value. Pin this mapping in recorded integration
fixtures and fail closed if Hyperliquid introduces an unknown value.

Do not use tick-rule, quote-rule, or Lee-Ready inference when a valid venue side
is present. Those methods can produce systematic CVD errors during fast or
crossed markets. If the side is absent or not one of the pinned values:

- Preserve the source value and store the trade with
  `aggressor_side = "unknown"`.
- Include its size in total-volume diagnostics only.
- Exclude it from signed delta, CVD, and absorption.
- Reduce side coverage.
- Raise a protocol-change alert.
- Return neutral odds if side coverage is below the configured minimum.

The `users` array may be retained for payload auditing, but this module must
not derive wallet signals from it. If the two addresses are identical or a
future source explicitly identifies a self-match, mark the trade
`self_match = true` and exclude it from signed-flow features by default.

### Instrument discovery

Use `metaAndAssetCtxs` outside the evaluation path to discover current
perpetual instruments and delisting state:

```http
POST https://api.hyperliquid.xyz/info
Content-Type: application/json

{"type": "metaAndAssetCtxs"}
```

The collector records a point-in-time subscription manifest. A current
instrument list must never be used to assume that a coin existed or was
subscribed at an earlier timestamp.

### Reconnect and historical recovery

The collector must process replayed or snapshot trade messages through the same
deduplication path as live messages. A reconnect is not proof that every missed
trade was recovered.

There is no assumption that an ordinary recent-trades REST request can repair
an arbitrary WebSocket outage. Historical recovery may use Hyperliquid's
published historical data, including `node_fills_by_block` data where
available. Historical formats must have explicit source and parser versions;
archive rows must not be mixed silently with live WebSocket rows.

If an outage cannot be proven complete after recovery, retain a gap record.
The evaluator must not interpret an unobserved interval as zero flow.

## Collection architecture

### Process boundaries

Recommended pipeline:

```text
instrument manifest
        |
        v
WebSocket collector
        |
        +--> raw message audit log
        |
        v
trade parser and validator
        |
        v
idempotent raw-trade store
        |
        +--> coverage and gap ledger
        |
        v
one-minute aggregator
        |
        v
point-in-time feature builder
        |
        v
EvidenceModule.evaluate()
```

The WebSocket callback must not perform slow feature calculations. It validates
the envelope, timestamps receipt, and puts bounded work onto a writer queue.
The writer persists in batches. Backpressure must be visible; dropping data
silently is prohibited.

### Connection lifecycle

For every collector session:

1. Generate a unique `session_id`.
2. Persist `connecting_at`.
3. Open the WebSocket and validate the subscription acknowledgement.
4. Record each coin's `subscribed_at`.
5. Update application-level liveness from received messages and protocol
   keepalives.
6. On disconnect, close the session's coverage interval at the last known
   healthy time.
7. Reconnect with bounded exponential backoff and jitter.
8. Resubscribe from the persisted manifest.
9. Process any replay through normal deduplication.
10. Open or close explicit gap records based on provable coverage.

Recommended defaults:

```yaml
connect_timeout_seconds: 10
heartbeat_timeout_seconds: 30
reconnect_backoff_seconds: [1, 2, 5, 10, 20, 30]
writer_batch_max_trades: 1000
writer_flush_max_milliseconds: 250
queue_high_watermark: 0.80
```

These values are operational configuration, not feature constants.

### Event time, receipt time, and availability time

Record three distinct timestamps:

- `trade_time`: the venue event time from `time`
- `received_at`: when this collector received the message
- `available_at`: when the validated row committed and became queryable

Do not substitute `received_at` for `trade_time`. Live reproducibility can
require both:

```text
trade_time <= evaluation_at
available_at <= feature_freeze_at
```

An offline research dataset may allow archive rows that were backfilled later,
but it must identify that mode as `event_time_complete` rather than pretending
to reproduce the information available to the live system.

### Message ordering

Persist a monotonic collector message sequence and the trade's index within its
message. These fields are audit aids, not global Hyperliquid sequence numbers.
The source does not provide a module-owned gapless global sequence.

For trades sharing the same millisecond, use this ordering hierarchy:

1. Source block/order metadata when supplied by a historical source
2. Stable source batch order and item index
3. First accepted live observation order

Record `ordering_quality` as `source_ordered`, `stream_ordered`, or
`timestamp_only`. Delta and volume remain deterministic without exact
same-millisecond order; open/close and path-dependent metrics must expose
degraded ordering quality.

## Deduplication and validation

### Canonical source key

Use Hyperliquid's documented public-trade uniqueness tuple:

```text
(block_time, coin, tid)
```

In the live payload, persist `time` as `block_time`. The recommended database
key is:

```text
(network, dex, coin, block_time_ms, tid)
```

Do not deduplicate by transaction hash alone. One transaction or block may
contain multiple fills.

### Idempotent insert behavior

For each parsed trade:

1. Canonicalize strings without changing coin identity.
2. Parse `px` and `sz` as positive decimals.
3. Validate `time`, `tid`, `side`, and coin.
4. Calculate a canonical payload hash.
5. Insert with `ON CONFLICT DO NOTHING`.
6. If the key exists, compare payload hashes.
7. Count an exact match as a duplicate.
8. Quarantine a different payload under the same key as a conflict.

Conflicts must increment a high-severity metric and must not mutate the
previously accepted row until a source-specific reconciliation procedure
resolves them.

### Validation rules

Reject or quarantine:

- Non-object trade items
- Missing coin, time, trade ID, price, or size
- Non-positive price or size
- Event time too far in the future relative to collector time
- Invalid decimal precision for the instrument, when metadata is known
- Malformed side types; well-formed but unrecognized values are retained as
  `unknown` and raise a protocol-change alert
- Payloads whose canonical coin differs from the subscribed channel

Configurable future-time tolerance should be small, for example five seconds.
A clock-skew alarm must distinguish a local clock problem from a bad venue
timestamp.

## Stored data

The table names are recommendations. Equivalent storage is acceptable if it
preserves the same keys, audit fields, point-in-time guarantees, and rebuild
capability.

### `hl_public_trades`

| Field | Type | Description |
| --- | --- | --- |
| `network` | string | `mainnet` or configured network |
| `source` | string | `hyperliquid_ws`, `hyperliquid_archive`, or another explicit source |
| `dex` | string | Empty for the primary perpetual dex |
| `coin` | string | Canonical Hyperliquid instrument |
| `block_time_ms` | integer | Venue `time` in milliseconds |
| `trade_time` | timestamp | UTC event timestamp |
| `tid` | integer/text | Trade ID without floating-point conversion |
| `source_side` | string | Original `B`, `A`, or unknown value |
| `aggressor_side` | string | `buy`, `sell`, or `unknown` |
| `price` | decimal | Executed price |
| `size_base` | decimal | Executed base size |
| `notional` | decimal | `price * size_base` |
| `tx_hash` | string | Source transaction hash when present |
| `buyer` | string/null | First source user, optional audit field |
| `seller` | string/null | Second source user, optional audit field |
| `self_match` | boolean | Excluded from signed flow by default |
| `session_id` | string | Collector session |
| `message_sequence` | integer | Collector-local message order |
| `message_item_index` | integer | Position within the message |
| `ordering_quality` | string | Ordering provenance |
| `received_at` | timestamp | Collector receipt time |
| `available_at` | timestamp | Successful commit time |
| `parser_version` | string | Payload parser version |
| `raw_payload_hash` | string | Canonical payload hash |
| `quality_flags_json` | JSON | Non-fatal parsing or provenance flags |

Recommended unique key:

```text
(network, dex, coin, block_time_ms, tid)
```

Store decimal values in fixed precision or source-string form. Binary floating
point must not be the authoritative raw representation.

### `hl_trade_collector_sessions`

| Field | Type | Description |
| --- | --- | --- |
| `session_id` | string | Unique collector connection |
| `network` | string | Hyperliquid network |
| `started_at` | timestamp | Connection attempt |
| `connected_at` | timestamp/null | Successful connection |
| `last_message_at` | timestamp/null | Most recent valid message |
| `disconnected_at` | timestamp/null | Session end |
| `disconnect_reason` | string/null | Close/error classification |
| `collector_version` | string | Deployed collector version |
| `manifest_version` | string | Subscription manifest |
| `host_id` | string | Collector instance |

### `hl_trade_subscription_coverage`

| Field | Type | Description |
| --- | --- | --- |
| `session_id` | string | Collector session |
| `coin` | string | Canonical instrument |
| `coverage_start` | timestamp | Start of proven subscription coverage |
| `coverage_end` | timestamp/null | End of proven coverage |
| `coverage_state` | string | `healthy`, `degraded`, or `unknown` |
| `source` | string | Live or archive recovery source |
| `reason` | string/null | Degradation reason |

Coverage is based on connection and subscription health, not the presence of
coin trades.

### `hl_trade_gaps`

| Field | Type | Description |
| --- | --- | --- |
| `gap_id` | string | Stable gap identifier |
| `coin` | string | Affected instrument or `*` for all |
| `gap_start` | timestamp | First unproven instant |
| `gap_end` | timestamp/null | Last unproven instant |
| `cause` | string | Disconnect, backpressure, storage failure, parser failure, or manual |
| `recovery_status` | string | `open`, `partially_recovered`, `verified`, or `accepted_missing` |
| `recovery_source` | string/null | Archive or replay source |
| `verified_at` | timestamp/null | Recovery verification time |
| `notes` | string/null | Operator audit text |

Deleting a gap because the stream later resumed is prohibited. Close it only
when recovered or explicitly accepted as missing.

### `hl_trade_aggregates_1m`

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
| `notional_volume` | decimal | Included notional |
| `buy_base_volume` | decimal | Buy-aggressor base volume |
| `sell_base_volume` | decimal | Sell-aggressor base volume |
| `buy_notional` | decimal | Buy-aggressor notional |
| `sell_notional` | decimal | Sell-aggressor notional |
| `unknown_notional` | decimal | Unknown-side notional |
| `delta_notional` | decimal | `buy_notional - sell_notional` |
| `delta_ratio` | decimal/null | Signed delta divided by directional notional |
| `trade_count` | integer | Included trades |
| `buy_trade_count` | integer | Buy-aggressor trades |
| `sell_trade_count` | integer | Sell-aggressor trades |
| `unknown_trade_count` | integer | Unknown-side trades |
| `self_match_count` | integer | Excluded self-matches |
| `side_coverage` | decimal | Directionally classified notional share |
| `connection_coverage` | decimal | Proven time coverage for the bucket |
| `ordering_quality` | string | Worst ordering quality in the bucket |
| `is_final` | boolean | Watermark passed and no known open gap |
| `is_dirty` | boolean | Late rows require rebuild |
| `aggregate_version` | string | Aggregation logic version |
| `source_max_available_at` | timestamp | Latest contributing row availability |
| `updated_at` | timestamp | Last deterministic rebuild |

Recommended unique key:

```text
(network, dex, coin, bucket_start, aggregate_version)
```

Do not store one permanently authoritative CVD value in this table. CVD
depends on its anchor, selected window, completeness rules, and feature
version. Store interval delta; derive CVD for each point-in-time snapshot.

### `trade_flow_feature_snapshots`

| Field | Type | Description |
| --- | --- | --- |
| `setup_id` | string | Setup being evaluated |
| `module_version` | string | Module implementation version |
| `coin` | string | Canonical instrument |
| `evaluation_at` | timestamp | Exact event-time cutoff |
| `feature_freeze_at` | timestamp | Availability-time cutoff |
| `bounce_start_at` | timestamp | Setup-owned anchor |
| `data_mode` | string | `live_as_known` or `event_time_complete` |
| `feature_version` | string | Feature definition |
| `aggregate_version` | string | Input aggregation definition |
| `source_manifest_version` | string | Input source provenance |
| `window_coverage_json` | JSON | Coverage and gaps by feature window |
| `feature_values_json` | JSON | Immutable raw feature values |
| `raw_score` | decimal | Pre-calibration score |
| `data_quality` | decimal | Module data quality |
| `created_at` | timestamp | Snapshot creation time |

Feature snapshots used for a decision or historical fold are immutable. New
logic creates a new version; it does not overwrite prior snapshots.

## Aggregation contract

### Canonical one-minute bucket

For bucket `k`, include accepted trades satisfying:

```text
bucket_start[k] <= trade_time < bucket_end[k]
```

Exclude quarantined rows and, by default, self-matches. Unknown-side trades
remain in total-volume and quality fields but not signed fields.

For each included directional trade `i`:

```text
notional_i = price_i * size_i
```

Then:

```text
buy_notional_k =
    sum(notional_i where aggressor_side_i = buy)

sell_notional_k =
    sum(notional_i where aggressor_side_i = sell)

directional_notional_k =
    buy_notional_k + sell_notional_k

delta_notional_k =
    buy_notional_k - sell_notional_k

delta_ratio_k =
    delta_notional_k / max(directional_notional_k, epsilon)

side_coverage_k =
    directional_notional_k / max(total_notional_k, epsilon)
```

`delta_ratio` is null when directional notional is zero. It is bounded to
`[-1, 1]` only to correct negligible decimal error; a material out-of-range
value is an aggregation failure.

### Finalization and late arrivals

Use an event-time watermark. Recommended initial settings:

```yaml
aggregate_interval: 1m
finalization_delay_seconds: 15
late_arrival_rebuild_horizon_hours: 24
```

A bucket is final only when:

- Its end is behind the watermark.
- Its connection coverage is complete enough for the configured mode.
- No open gap intersects it.
- All known raw writes through the watermark are committed.
- It has no unresolved trade conflict.

A late trade marks the affected bucket dirty. Rebuild the entire bucket from
raw trades; do not incrementally add an event a second time. Rebuilding must
produce byte-equivalent aggregate values for the same raw rows and version.

Feature snapshots already used for a live decision remain immutable. A late
arrival may create a corrected research snapshot under a new revision, but it
must not rewrite what the live system knew.

### Empty but covered buckets

A healthy subscription interval with no trades is a valid zero-activity
observation:

```text
trade_count = 0
notional_volume = 0
delta_notional = 0
```

An uncovered interval is missing data, not zero activity. The aggregator may
materialize both cases, but they must have different coverage states.

## Feature windows

All windows are half-open and end at `evaluation_at`:

```text
[window_start, evaluation_at]
```

Only trades with `trade_time <= evaluation_at` are eligible. When
`data_mode = live_as_known`, also require:

```text
available_at <= feature_freeze_at
```

Recommended windows:

- `recent_15m`: immediate control and follow-through
- `recent_60m`: primary CVD and absorption horizon
- `baseline_24h`: trailing normalization baseline, ending before the feature
  interval being normalized
- `bounce`: exact `bounce_start_at` supplied by the setup engine through
  `evaluation_at`

The module must not discover, shift, or retrospectively optimize
`bounce_start_at`. If a configured maximum bounce lookback truncates the
window, record the truncation and calibrate that mode separately.

For partial boundary minutes, aggregate eligible raw trades exactly to the
cutoff rather than including an entire minute after `evaluation_at`.

## CVD definitions

### Interval delta

Notional delta is the canonical signed-flow unit:

```text
D_k = buy_notional_k - sell_notional_k
V_k = buy_notional_k + sell_notional_k
```

Positive delta means buy aggressors crossed the spread for more notional than
sell aggressors. It does not mean price must rise.

Base-size delta may be retained diagnostically, but notional delta is primary
because it is more comparable across changing price levels.

### Anchored CVD

For anchor `a` and minute `t`:

```text
CVD(a, t) = sum(D_k for a <= k <= t)
```

Required anchors:

- Start of `recent_15m`
- Start of `recent_60m`
- `bounce_start_at`

Optional UI-only anchors may include UTC day start and user-selected chart
start. They must not enter the calibrated score unless explicitly versioned.

### Normalized CVD share

Raw notional CVD is liquidity dependent. Use:

```text
cvd_share(a, t) =
    sum(D_k) / max(sum(V_k), epsilon)
```

This produces a dimensionless value in approximately `[-1, 1]`.

Also retain:

```text
buy_share =
    sum(buy_notional_k) / max(sum(V_k), epsilon)

sell_share =
    sum(sell_notional_k) / max(sum(V_k), epsilon)
```

### CVD trend

Let `C_j` be the cumulative delta after minute `j` inside a window of `n`
minutes. Fit an ordinary least-squares slope against minute index:

```text
raw_cvd_slope_h = OLS_slope(j, C_j)

cvd_trend_h =
    raw_cvd_slope_h * n / max(sum(V_j), epsilon)
```

The normalized trend approximates the directional share implied by the fitted
CVD path. Require a configured minimum number of non-missing minute buckets.

### CVD acceleration

For two adjacent equal-length windows:

```text
cvd_acceleration_h =
    cvd_trend_recent_h - cvd_trend_previous_h
```

Positive acceleration means buy aggression is strengthening relative to the
previous window. Negative acceleration means sell aggression is strengthening
or buy aggression is fading.

### Price/CVD response gap

For horizon `h`:

```text
price_return_h = ln(last_price_h / first_price_h)

flow_price_gap_h =
    z_train(cvd_share_h) - z_train(price_return_h)
```

The normalizers are fitted on training data only and may be conditioned on
liquidity and volatility bands.

Interpretation:

- Large positive gap: aggressive buying is strong relative to achieved price
  progress; possible overhead buy absorption.
- Large negative gap: aggressive selling is strong relative to achieved
  downside; possible sell absorption/support.
- Similar standardized flow and price movement: flow is producing ordinary
  price response.

This gap is a relative feature, not proof of causality.

## Trade-derived absorption formulas

### Baseline normalizers

For minute `k`, calculate trailing values using buckets strictly before `k`:

```text
z_abs_delta_k =
    robust_z_train_or_past(abs(D_k))

z_volume_k =
    robust_z_train_or_past(V_k)
```

Use median and median absolute deviation with a versioned minimum baseline,
for example 360 completed one-minute buckets. Clip z-scores to `[-3, 3]`.
When the live trailing baseline is used, it must end before the evaluated
minute.

Estimate trailing one-minute volatility from prior returns:

```text
sigma_k =
    robust_scale(prior one-minute log returns)
```

Floor `sigma_k` with a versioned, training-derived minimum so a flat market
does not create infinite response scores.

### Aggressive pressure

For a directional minute:

```text
pressure_k =
    clamp(
        0.50 * max(z_abs_delta_k, 0) / 3
      + 0.30 * max(z_volume_k, 0) / 3
      + 0.20 * abs(delta_ratio_k),
        0,
        1
    )
```

Low-volume or weakly imbalanced minutes therefore contribute little even if
their price move is small.

### Aligned price response

```text
flow_sign_k = sign(D_k)

minute_return_k =
    ln(close_k / open_k)

aligned_response_k =
    flow_sign_k * minute_return_k / max(sigma_k, sigma_floor)
```

Positive aligned response means price moved with the aggressor side. Negative
response means price moved against it.

### No-progress score

Let `response_target` be a versioned positive value fitted or selected before
the final test period. A conservative initial diagnostic value is `0.50`
volatility units:

```text
no_progress_k =
    clamp(
        (response_target - aligned_response_k)
        / (2 * response_target),
        0,
        1
    )
```

This yields:

- Near `0` when strong aggressive flow obtains a strong same-direction move
- Near `0.5` when price makes no progress
- Near `1` when price moves materially against the aggressive side

### Interval absorption proxy

```text
absorption_strength_k =
    pressure_k * no_progress_k

signed_absorption_k =
    flow_sign_k * absorption_strength_k
```

Sign convention:

- Positive: buy aggression was absorbed; bearish overhead-supply evidence
- Negative: sell aggression was absorbed; bullish support evidence
- Near zero: low pressure or efficient same-direction price response

### Follow-through confirmation

For a configured confirmation horizon `m`, for example five completed minutes:

```text
follow_through_k_m =
    flow_sign_k
    * ln(price_at_k_plus_m / close_k)
    / max(sigma_k * sqrt(m), sigma_floor)
```

An absorption observation is more credible when follow-through remains weak or
opposite:

```text
confirmed_no_progress_k =
    clamp(
        (follow_through_target - follow_through_k_m)
        / (2 * follow_through_target),
        0,
        1
    )

confirmed_absorption_k =
    pressure_k
    * (
        immediate_weight * no_progress_k
      + follow_through_weight * confirmed_no_progress_k
    )
```

Only intervals whose full confirmation horizon ends at or before
`evaluation_at` may use confirmed absorption. Newer intervals may be shown as
`provisional_absorption` but must not be silently scored as confirmed.

### Window absorption balance

For horizon `h`:

```text
buy_absorption_h =
    sum(V_k * confirmed_absorption_k where D_k > 0)
    / max(sum(V_k where D_k > 0), epsilon)

sell_absorption_h =
    sum(V_k * confirmed_absorption_k where D_k < 0)
    / max(sum(V_k where D_k < 0), epsilon)

absorption_balance_h =
    buy_absorption_h - sell_absorption_h
```

Positive balance is bearish for a bounce: buys are being absorbed more than
sells. Negative balance is bullish: sells are being absorbed more than buys.

### Persistence

One isolated high-pressure interval is less reliable than repeated failure:

```text
buy_absorption_persistence_h =
    count(D_k > 0 and confirmed_absorption_k >= threshold)
    / max(count(D_k > 0 and pressure_k >= pressure_floor), 1)

sell_absorption_persistence_h =
    count(D_k < 0 and confirmed_absorption_k >= threshold)
    / max(count(D_k < 0 and pressure_k >= pressure_floor), 1)
```

Thresholds and minimum event counts are versioned and calibrated. Persistence
is null when no eligible high-pressure intervals exist.

### Recent aggressor control

Price control distinguishes absorbed pressure from effective pressure:

```text
buy_control_h =
    weighted_mean(
        max(aligned_response_k, 0),
        weight = pressure_k,
        where D_k > 0
    )

sell_control_h =
    weighted_mean(
        max(aligned_response_k, 0),
        weight = pressure_k,
        where D_k < 0
    )

sell_minus_buy_control_h =
    sell_control_h - buy_control_h
```

Positive `sell_minus_buy_control` means recent sell aggression has moved price
more efficiently than buy aggression.

## Primary feature set

The initial feature version should expose:

```text
delta_ratio_15m
delta_ratio_60m
bounce_delta_share
cvd_trend_15m
cvd_trend_60m
cvd_acceleration_15m
flow_price_gap_60m
flow_price_gap_bounce
buy_absorption_60m
sell_absorption_60m
absorption_balance_60m
buy_absorption_persistence_60m
sell_absorption_persistence_60m
sell_minus_buy_control_15m
directional_notional_60m
trade_count_60m
side_coverage_60m
connection_coverage_60m
```

### Minimum activity

Do not manufacture a directional conclusion from negligible flow. The feature
builder requires:

- Minimum directional trade count
- Minimum directional notional relative to the coin's trailing baseline
- Minimum side coverage
- Minimum connection coverage
- At least one valid CVD core feature
- At least one valid price-response or absorption core feature

Use relative liquidity thresholds where possible. A single fixed USD threshold
will behave inconsistently across BTC and small altcoins.

### Price source consistency

Price-response features should use prices derived from the same accepted trade
set. Hyperliquid candles may be used for reconciliation and alerting, not
silently substituted into the calibrated calculation.

If trade-derived OHLC materially disagrees with the corresponding completed
venue candle beyond a versioned tolerance:

- Flag the interval.
- Check gaps, source mapping, and ordering.
- Mark affected price-response features unavailable.
- Do not continue with apparently precise absorption values.

## Raw module score

Normalize features with training-fold distributions only:

```text
z(x) = robust_z_score_using_training_fold(x)
```

Clip normalized values to `[-3, 3]`.

Recommended initial deterministic score:

```text
raw_failure_signal =
    0.30 * z(absorption_balance_60m)
  + 0.25 * z(flow_price_gap_bounce)
  - 0.20 * z(cvd_trend_60m)
  - 0.15 * z(bounce_delta_share)
  + 0.10 * z(sell_minus_buy_control_15m)

failure_score =
    clamp(raw_failure_signal / 3, -1, 1)
```

Direction:

- Positive `absorption_balance_60m`: buy absorption, bearish
- Positive `flow_price_gap_bounce`: buying without matching price progress,
  bearish
- Positive `cvd_trend_60m`: improving buy flow, bullish, hence the negative
  score sign
- Positive `bounce_delta_share`: buy-dominated bounce, bullish unless
  contradicted by absorption, hence the negative score sign
- Positive `sell_minus_buy_control_15m`: sellers recently move price more
  efficiently, bearish

Weights are versioned configuration, not hidden constants. They are a
transparent starting model and must not affect production probability until
walk-forward calibration approves the feature version.

Missing features must not be replaced with numeric zero inside the full-weight
formula. Renormalize available weights only when:

- Minimum total feature coverage is met.
- Both the CVD and price-response feature families are represented.
- The missingness pattern has a matching calibration artifact.

Otherwise return `partial` with neutral odds.

## Interpretation

### Bounce-failure evidence

A bearish finding is supported by a combination of:

- Falling or negative setup-anchored CVD
- Negative CVD acceleration into the evaluation time
- Buy-dominated flow without corresponding upward price progress
- Repeated high-pressure buy absorption near the bounce high
- Sell aggression producing more efficient price movement than buy aggression
- Positive bounce flow/price gap

### Holding or pump evidence

A bullish finding is supported by a combination of:

- Positive, rising setup-anchored CVD
- Buy aggression producing efficient upward progress
- Aggressive selling during pullbacks failing to push price lower
- Repeated sell absorption with later price stability or recovery
- Buy control exceeding sell control
- Negative bounce flow/price gap caused by price holding despite sell pressure

### Neutral or mixed evidence

Examples:

- Positive CVD and strong price progress: healthy buy control, not absorption
- Positive CVD and flat price: possible bearish buy absorption
- Negative CVD and falling price: effective sell control, not bullish
  absorption
- Negative CVD and flat or rising price: possible bullish sell absorption
- Low pressure and flat price: no meaningful absorption conclusion
- Strong buy absorption and strong sell absorption in adjacent windows: mixed
  two-way trade, lower confidence

Recommended display labels:

```text
Strong failure evidence
Moderate failure evidence
Mixed trade flow
Moderate holding evidence
Strong holding evidence
```

Display thresholds are presentational and versioned. The engine consumes the
calibrated log-likelihood adjustment, not the label.

## Standard `EvidenceFinding`

Example available result:

```json
{
  "module_id": "hyperliquid.trade_flow_cvd.v1",
  "module_name": "Hyperliquid Trade Flow, CVD, and Absorption",
  "status": "available",
  "evaluated_at": "2026-06-24T12:00:00Z",
  "subject": "SOL",
  "verdict": "bounce_failure",
  "failure_score": 0.58,
  "reliability": 0.81,
  "freshness": 0.98,
  "confidence": 0.79,
  "calibration_status": "walk_forward_calibrated",
  "log_likelihood_ratio": 0.27,
  "odds_multiplier": 1.31,
  "sample_size": 346,
  "metrics": {
    "delta_ratio_15m": -0.18,
    "delta_ratio_60m": 0.09,
    "bounce_delta_share": 0.14,
    "cvd_trend_60m": -0.07,
    "cvd_acceleration_15m": -0.11,
    "flow_price_gap_bounce": 1.42,
    "buy_absorption_60m": 0.71,
    "sell_absorption_60m": 0.23,
    "absorption_balance_60m": 0.48,
    "sell_minus_buy_control_15m": 0.36,
    "directional_notional_60m": 18425000.0
  },
  "summary": "Aggressive buying has produced weak price progress while recent sell flow is gaining control.",
  "drivers": [
    "Buy absorption exceeded sell absorption over the last 60 minutes",
    "Bounce CVD was positive but price response lagged its historical relationship",
    "Sell aggression became more price-efficient in the last 15 minutes"
  ],
  "contradictions": [
    "The full bounce window still has positive net taker delta"
  ],
  "missing": [],
  "data_quality": {
    "connection_coverage": 0.998,
    "side_coverage": 0.999,
    "completed_minutes": 60,
    "open_gaps": 0,
    "stale_seconds": 4,
    "ordering_quality": "stream_ordered",
    "data_mode": "live_as_known"
  },
  "module_version": "1.0.0",
  "feature_version": "1.0.0",
  "aggregate_version": "1.0.0",
  "calibration_version": "flow-cal-2026-06"
}
```

The finding contract has these semantics:

- `failure_score` is the directional module score in `[-1, 1]`.
- `log_likelihood_ratio` is the calibrated adjustment supplied to the rating
  engine.
- `odds_multiplier = exp(log_likelihood_ratio)`.
- `confidence` reflects coverage, freshness, source quality, feature stability,
  and calibration support.
- The module does not return or own the final failure probability.
- `metrics` contains raw or clearly named normalized feature values, not
  unexplained model internals.
- `drivers` and `contradictions` are derived deterministically from metrics and
  versioned explanation thresholds.

Example provisional result:

```json
{
  "module_id": "hyperliquid.trade_flow_cvd.v1",
  "status": "available",
  "verdict": "bounce_failure",
  "failure_score": 0.58,
  "calibration_status": "provisional",
  "log_likelihood_ratio": 0,
  "odds_multiplier": 1,
  "summary": "Observed buy absorption is not included in probability because this feature version is not calibrated."
}
```

## Missing, partial, stale, and failed behavior

Allowed statuses:

```text
available
partial
unavailable
error
```

### Available

Return `available` when:

- Required windows meet connection and side coverage thresholds.
- No unresolved gap overlaps a required core window.
- Required aggregates are final through the evaluation cutoff.
- Minimum activity is met.
- At least one CVD and one response/absorption core feature are valid.
- Source, aggregate, feature, and calibration versions are compatible.

An available finding may still be `provisional`; provisional means valid
directional diagnostics but neutral production odds.

### Partial

Return `partial` when useful metrics exist but a non-core feature or window is
missing, for example:

- The `15m` window is complete but part of a long bounce window predates
  collection.
- Same-millisecond ordering quality prevents one path-dependent feature.
- Absorption confirmation is incomplete for the newest minutes.
- One optional persistence metric lacks enough events.

Default partial behavior:

```text
log_likelihood_ratio = 0
odds_multiplier = 1
```

A partial mode may affect odds only if that exact source, coverage,
missingness, and feature mode has its own out-of-sample calibration artifact.

### Unavailable

Return `unavailable` for:

- No trade data for the coin
- Missing or invalid `bounce_start_at` when bounce features are required
- Open or unverified gap in a core window
- Stale collector or aggregate pipeline
- Insufficient minimum directional activity
- Side coverage below threshold
- Connection coverage below threshold
- Unknown aggressor-side protocol
- Aggregate/raw reconciliation failure
- Incompatible parser, aggregate, feature, or calibration versions
- Newly listed instrument without sufficient baseline

Example:

```json
{
  "module_id": "hyperliquid.trade_flow_cvd.v1",
  "status": "unavailable",
  "failure_score": 0,
  "reliability": 0,
  "freshness": 0,
  "confidence": 0,
  "calibration_status": "not_applicable",
  "log_likelihood_ratio": 0,
  "odds_multiplier": 1,
  "summary": "Trade-flow coverage is incomplete during the required bounce window.",
  "missing": [
    "verified_trade_coverage:bounce_start_at..evaluation_at"
  ]
}
```

### Error

Catch module-local exceptions and return `error`. Include a safe error code and
trace identifier for operations; do not expose raw payloads or stack traces to
the public UI.

Every `partial`, `unavailable`, or `error` finding without a matching
calibration mode contributes:

```text
log_likelihood_ratio = 0
odds_multiplier = 1
```

### Staleness

Staleness must use pipeline health, not merely time since the coin's last
trade.

Recommended live checks:

```text
collector_lag =
    now - collector_last_healthy_message_at

aggregate_lag =
    evaluation_at - latest_final_aggregate_cutoff

feature_lag =
    now - latest_feature_snapshot_created_at
```

Initial operational thresholds:

```yaml
collector_warning_seconds: 15
collector_unavailable_seconds: 45
aggregate_warning_seconds: 30
aggregate_unavailable_seconds: 120
```

For a quiet coin, zero trades can remain valid when the subscription coverage
interval is healthy and other collector liveness proves the stream is active.
No-trade activity may still fail the module's minimum-activity rule, but it is
not automatically a collector outage.

Historical evaluation has no wall-clock stale check. It instead requires
complete point-in-time coverage through `evaluation_at`.

### Freshness score

For available live data:

```text
freshness =
    exp(-max(collector_lag, aggregate_lag) / freshness_half_life)
```

Clamp to `[0, 1]`. Do not use freshness attenuation to disguise a hard stale
failure; beyond the unavailable threshold, odds are neutral.

## Data quality and confidence

Recommended module data quality:

```text
coverage_quality =
    min(connection_coverage, side_coverage)

ordering_quality_score =
    1.00 for source_ordered
    0.95 for stream_ordered
    0.75 for timestamp_only

gap_quality =
    1 if no open gap intersects required windows else 0

activity_quality =
    clamp(
        log1p(directional_notional)
        / log1p(training_liquidity_target),
        0,
        1
    )

data_quality =
    coverage_quality
    * ordering_quality_score
    * gap_quality
    * activity_quality
```

Exact weights or products must be versioned. Confidence additionally includes
calibration reliability and fold stability:

```text
confidence =
    data_quality
    * freshness
    * calibration_reliability
    * feature_stability
```

Confidence is not probability and must not be displayed as one.

## Calibration and odds conversion

Outcome labels come from the central setup evaluator. This module must not
invent a private label optimized for trade-flow features.

An initial short-setup label may be:

```text
failure:
    the short reaches +2R before stop, invalidation, or holding-window expiry

hold:
    stop or invalidation occurs before +2R
```

The target, stop, fill assumptions, fees, slippage, invalidation, and holding
window are versioned centrally.

### Point-in-time calibration dataset

Each row must contain:

- Setup ID and strategy version
- Exact `evaluation_at`
- Exact `bounce_start_at`
- Feature snapshot ID and all data versions
- Data mode and feature-freeze time
- Coverage, gap, and source-quality fields
- Raw feature values and failure score
- Central outcome and outcome end time
- Market regime and liquidity band
- Whether windows overlap another setup from the same coin

Do not keep only successful feature rows. Missing and unavailable rows are
needed to measure coverage bias.

### Walk-forward procedure

1. Detect each setup using information available at its decision time.
2. Build and freeze its feature snapshot at that cutoff.
3. Purge training observations whose outcome windows overlap the validation
   boundary.
4. Fit normalizers, thresholds, feature weights, and score mapping on the
   training fold only.
5. Produce predictions for the next chronological validation fold.
6. Shrink score-conditioned failure rates toward the strategy base rate.
7. Concatenate untouched out-of-sample predictions.
8. Evaluate calibration, monotonicity, stability, and coverage.
9. Freeze the artifact before testing the final holdout period.

Use expanding or rolling chronological folds, never random train/test splits.
Group or purge nearby same-coin setups when overlapping trade windows and
outcomes would make observations dependent.

### Calibration modes

Separate artifacts are required when any material input contract differs:

- Live WebSocket versus historical archive source
- `live_as_known` versus `event_time_complete`
- Full versus partial bounce coverage
- Aggressor-side mapping version
- Aggregate version
- Absorption confirmation horizon
- Feature version
- Strategy and outcome definition
- Liquidity band, if the mapping is not stable across bands

Do not reuse calibration after changing the meaning of `side`, CVD anchor,
absorption formula, or data completeness.

### Probability-to-odds impact

For a calibrated score or calibrated model output:

```text
module_odds =
    p_failure_given_features / (1 - p_failure_given_features)

base_odds =
    base_failure_rate / (1 - base_failure_rate)

odds_multiplier =
    module_odds / base_odds

log_likelihood_ratio =
    ln(odds_multiplier)
```

Use beta-binomial bin shrinkage, isotonic regression with safeguards, or
another documented conservative method. Small samples must not create extreme
odds.

Recommended initial module cap:

```text
log_likelihood_ratio in [-0.70, 0.70]
```

The rating engine applies the `venue-flow` correlation-group cap across this
module and the spot-versus-perpetual leadership module. Two correlated flow
observations must not receive independent full weight.

If calibration is insufficient:

```text
calibration_status = "provisional"
log_likelihood_ratio = 0
odds_multiplier = 1
```

### Calibration reporting

Track at minimum:

- Eligible setups, available findings, and coverage rate
- Missingness by cause
- Failure base rate
- Brier score
- Log loss
- Expected calibration error
- Reliability table by probability bucket
- Failure rate by failure-score quintile
- Odds lift over strategy base rate
- Confidence intervals
- Results by market regime
- Results by coin liquidity band
- Results by bounce duration
- Results by source and data mode
- Stability across walk-forward folds
- Calibration after the venue-flow group cap

Useful evidence should show stable out-of-sample separation. A visually
convincing CVD chart or an in-sample absorption coefficient is not sufficient.

## Leakage prevention

The implementation must enforce:

- `trade_time <= evaluation_at` for every contributing event.
- `available_at <= feature_freeze_at` in `live_as_known` mode.
- No entire boundary minute may be included past the exact cutoff.
- Absorption follow-through must end by `evaluation_at`.
- Trailing baselines for minute `k` use only data strictly before `k`.
- Training normalizers never use validation or test distributions.
- `bounce_start_at` comes from the frozen setup context.
- The module never chooses the best-looking CVD anchor after seeing the
  outcome.
- Historical instrument eligibility comes from point-in-time manifests.
- Gaps are not backfilled with zero-volume buckets.
- Late trades do not rewrite the original live snapshot.
- Archive-complete research snapshots are not mislabeled as live-as-known.
- Calibration thresholds are frozen before final holdout evaluation.
- Outcome data is unavailable to feature code.
- Setup windows whose outcomes overlap fold boundaries are purged.

Required invariance tests:

> Appending trades after `evaluation_at` must not change the serialized finding
> for that earlier cutoff.

> Adding a late-arriving trade with `trade_time <= evaluation_at` but
> `available_at > feature_freeze_at` must not change a `live_as_known`
> snapshot.

> Moving the outcome column or later setup results must not change any feature
> snapshot.

## Tests

### Parser and aggressor-side tests

- Parse recorded WebSocket subscription acknowledgements.
- Parse one and multiple trades per message.
- Map `B` to buy aggression and `A` to sell aggression.
- Preserve canonical HIP-3 coin names.
- Parse `tid` without floating-point loss.
- Parse decimal price and size exactly.
- Store unknown added fields without parser failure.
- Reject missing required fields.
- Preserve unknown side values as directionally excluded rows and alert.
- Exclude self-matches from signed flow by default.
- Reject a payload whose coin differs from its subscription.

### Deduplication tests

- Replaying the same message does not change raw or aggregate totals.
- Duplicate trades in two collector sessions remain one source trade.
- Same transaction hash with different trade IDs stores multiple trades.
- Same `(time, coin, tid)` with a different payload is quarantined.
- Re-aggregation after duplicate replay is byte-equivalent.
- Live and archive copies of the same trade reconcile to one canonical event.

### Aggregation formula tests

- Buy, sell, total, and unknown notional
- Base volume and trade counts
- Delta notional
- Delta ratio bounds
- Side coverage
- Empty covered minute
- Missing uncovered minute
- Exact minute boundary behavior
- Partial final minute at evaluation cutoff
- Deterministic OHLC ordering
- Dirty-bucket rebuild after a late trade
- Aggregate finalization watermark

### CVD formula tests

- Anchored CVD
- Rolling CVD
- Normalized CVD share
- Buy and sell shares
- OLS CVD trend
- CVD acceleration across adjacent windows
- Bounce anchor at an intra-minute timestamp
- Price/CVD response gap
- Zero directional volume handling
- Decimal accumulation without material drift

### Absorption formula tests

- High buy pressure with strong upward response: low buy absorption.
- High buy pressure with flat price: positive buy absorption.
- High buy pressure with falling price: stronger buy absorption.
- High sell pressure with strong downward response: low sell absorption.
- High sell pressure with flat price: negative signed sell absorption.
- High sell pressure with rising price: stronger sell absorption.
- Low pressure with flat price: near-zero absorption.
- Confirmation horizon incomplete: provisional, not confirmed.
- Follow-through against aggressor side increases confirmed absorption.
- Window absorption is notional weighted.
- Buy-minus-sell absorption balance has the documented sign.
- Persistence is null when no high-pressure events exist.
- Volatility floor prevents division explosions.

### Behavioral tests

Use deterministic synthetic streams:

- Buy CVD rises and price rises efficiently: holding evidence.
- Buy CVD rises while price stalls at the bounce high: failure evidence.
- Sell CVD dominates while price holds: holding evidence from sell absorption.
- Sell CVD dominates and price falls efficiently: failure evidence.
- CVD rolls over from positive to negative before evaluation: failure score
  increases.
- Two-way absorbed flow produces mixed evidence and lower confidence.
- One anomalous large trade without persistence has limited impact.
- A low-liquidity coin with too few trades returns unavailable rather than an
  extreme score.

### Gap, stale, and missing-data tests

- Disconnect fully inside the `60m` window
- Disconnect at the bounce-window boundary
- Reconnect with exact duplicate replay
- Reconnect with partially recovered gap
- Writer queue overflow attempt
- Storage outage after receipt but before commit
- Collector healthy but target coin has no trades
- Collector heartbeat stale
- Aggregate pipeline stale while collector remains healthy
- Side coverage below threshold
- Missing bounce start
- Newly listed coin with no baseline
- Unknown instrument mapping
- Raw/aggregate reconciliation mismatch
- Historical archive parser version mismatch

### Leakage tests

- Future trades appended after `evaluation_at` do not change output.
- A trade after the cutoff in the same minute is excluded.
- Late-arriving pre-cutoff trade is excluded from a frozen live snapshot.
- Absorption confirmation never reads beyond `evaluation_at`.
- Baseline z-scores use only prior buckets.
- Validation data does not affect training normalizers.
- Later outcomes do not affect earlier features.
- Changing current instrument metadata does not alter historical eligibility.
- Event-time-complete and live-as-known snapshots cannot share calibration
  silently.

### Contract and resilience tests

- Output validates against the shared `EvidenceFinding` schema.
- Module exceptions return `error` and do not crash the engine.
- Disabled module is never collected or evaluated when collection is dedicated
  to it.
- Removing the module produces the same engine result as disabling it.
- Unavailable, uncalibrated partial, and error findings have multiplier `1`.
- A provisional available finding has multiplier `1`.
- Incompatible calibration versions fail neutral.
- Correlation group is exactly `venue-flow`.
- The module never returns final engine probability.

### Integration tests

- Record and replay real Hyperliquid trade WebSocket fixtures.
- Reconnect and resubscribe to multiple coins.
- Persist raw trades and rebuild one-minute aggregates.
- Parse a small historical archive fixture.
- Reconcile aggregate OHLC/volume with an independent completed venue candle
  within tolerance.
- Persist and retrieve an exact point-in-time feature snapshot.
- Evaluate a setup entirely from local storage with network disabled.
- Expose finding JSON through the shared evidence API.

### Performance and soak tests

- Sustain peak observed trade rate with queue headroom.
- Reconnect repeatedly without multiplying subscriptions.
- Run at least 24 hours with no aggregate drift.
- Rebuild one day for a high-volume coin within the operational target.
- Verify bounded memory under a slow storage writer.
- Verify storage retention and partition rotation.

## Operations

### Recommended commands

Suggested CLI surfaces:

```text
qualla collect-hl-trades
qualla aggregate-hl-trades
qualla backfill-hl-trades
qualla audit-hl-trade-gaps
qualla rebuild-hl-trade-aggregates
qualla snapshot-evidence-features --module hyperliquid.trade_flow_cvd.v1
qualla calibrate-evidence --module hyperliquid.trade_flow_cvd.v1
```

Commands should support:

- Network and API URL
- Coin allowlist or point-in-time manifest
- Shard index and shard count
- Storage location
- Start and end timestamps for offline work
- Dry run
- Parser and aggregate version
- Maximum write batch
- Structured log output

### Process deployment

For an initial deployment, one collector may subscribe to the eligible
universe. Shard by stable hash of canonical coin when message rate or
subscription count requires it:

```text
shard = stable_hash(dex + ":" + coin) % shard_count
```

Persist the shard count and manifest version. Changing shard topology must not
create overlapping writers without idempotent keys.

Run collection separately from API/UI processes. A UI restart must not interrupt
market-data capture.

### Storage recommendations

For a single-node research deployment:

- SQLite in WAL mode may hold metadata, sessions, gaps, snapshots, and modest
  raw volumes.
- Partitioned Parquet is preferable for long raw-trade retention and bulk
  calibration scans.
- One-minute aggregates may live in SQLite or partitioned analytical storage.

For higher throughput, use a transactional database or append log with the same
dedup and version contracts. Storage technology must not change feature
semantics.

Partition raw trades by at least:

```text
source / network / dex / UTC date / coin-or-shard
```

Write temporary partitions atomically, validate row counts and hashes, then
publish. Do not expose half-written files to the aggregator.

### Retention

Recommended minimum:

- Raw trades: retain through all calibration and audit horizons
- One-minute aggregates: retain indefinitely or rebuildably
- Session and gap ledgers: retain indefinitely
- Feature snapshots used by decisions: retain indefinitely
- Raw WebSocket envelopes: short retention is acceptable after parsed rows,
  payload hashes, and audit samples are secured

Deletion must not make a published calibration artifact irreproducible.

### Metrics

Expose at minimum:

```text
hl_trade_ws_connected
hl_trade_ws_sessions_total
hl_trade_subscription_count
hl_trade_messages_total
hl_trades_received_total
hl_trades_inserted_total
hl_trades_duplicates_total
hl_trade_conflicts_total
hl_trade_parse_errors_total
hl_trade_unknown_side_total
hl_trade_queue_depth
hl_trade_queue_high_watermark_total
hl_trade_write_latency_seconds
hl_trade_event_lag_seconds
hl_trade_open_gaps
hl_trade_gap_seconds
hl_trade_aggregate_lag_seconds
hl_trade_dirty_buckets
hl_trade_reconciliation_failures_total
hl_trade_disk_bytes
```

Label cardinality must be controlled. Per-coin metrics are appropriate only for
a bounded eligible universe; raw trade IDs and wallet addresses must never be
metric labels.

### Alerts

Page or raise high-severity alerts for:

- No healthy collector session
- Sustained queue saturation or dropped work
- Storage commits failing
- Trade-key payload conflicts
- Unknown aggressor side values
- Open gaps exceeding the recovery objective
- Aggregate lag beyond the unavailable threshold
- Raw/aggregate reconciliation failure
- Disk exhaustion risk

Warn without paging for:

- Increased duplicate rate after reconnect
- One low-liquidity coin with insufficient activity
- Timestamp-only ordering degradation
- Optional feature coverage loss

### Recovery runbook

1. Preserve the failed session and gap interval.
2. Restore collector and storage health.
3. Resume subscriptions.
4. Attempt replay/archive recovery for the exact gap.
5. Insert recovered trades through canonical deduplication.
6. Rebuild affected one-minute buckets.
7. Compare counts, notional, and OHLC with independent source summaries.
8. Mark the gap `verified` only with documented evidence.
9. Recompute research snapshots if desired under a new revision.
10. Never mutate already displayed live-as-known findings.

## UI and explanation requirements

Card title:

```text
Trade Flow & Absorption
```

Primary presentation:

```text
Moderate failure evidence
Odds impact: x1.31
Confidence: 79%
```

Example explanation:

> Buyers generated positive net taker flow during the bounce, but price made
> little progress and sell flow became more effective in the last 15 minutes.

Show:

- Setup-anchored CVD line overlaid with price
- `15m` and `60m` delta ratio
- Bounce delta share
- CVD trend and acceleration
- Buy and sell absorption proxy
- Absorption balance
- Recent buy-versus-sell control
- Required-window coverage and open gaps
- Last finalized trade cutoff
- Source/data mode
- Calibration status, sample size, and odds impact

The CVD chart must:

- Label its anchor
- Mark uncovered intervals rather than drawing through them
- Distinguish provisional from finalized minutes
- Avoid interpolating across gaps
- Allow price and CVD to use separate labeled axes

Absorption markers must say `proxy` in their tooltip and include:

- Aggressor direction
- Aggressive notional
- Delta ratio
- Immediate price response
- Follow-through response
- Whether confirmation was complete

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

Do not reduce the result to red/green CVD. Positive CVD can be bearish when
buying is absorbed, and negative CVD can be bullish when selling fails to move
price.

When provisional:

```text
Observed trade-flow imbalance; not included in probability because historical
calibration is insufficient.
```

When stale or gapped:

```text
Trade-flow evidence unavailable: the required window contains an unverified
collection gap. Neutral odds applied.
```

The UI must not expose wallet addresses from the public trade payload.

## Implementation recommendations

Recommended files:

```text
src/qualla/evidence/modules/hyperliquid_trade_flow_cvd.py
src/qualla/evidence/features/trade_flow.py
src/qualla/evidence/features/absorption.py
src/qualla/evidence/calibration/trade_flow.py

src/qualla/hyperliquid_trades_ws.py
src/qualla/hyperliquid_trade_parser.py
src/qualla/hyperliquid_trade_backfill.py

src/qualla/trade_storage.py
src/qualla/trade_aggregates.py
src/qualla/trade_coverage.py

tests/evidence/modules/test_hyperliquid_trade_flow_cvd.py
tests/evidence/modules/test_trade_flow_missing_data.py
tests/evidence/modules/test_trade_flow_leakage.py
tests/evidence/features/test_cvd.py
tests/evidence/features/test_absorption.py
tests/hyperliquid/test_trades_ws.py
tests/storage/test_trade_dedup.py
tests/storage/test_trade_aggregation.py
```

The current project has flat `hyperliquid.py` and `storage.py` modules. The
recommended names above avoid a file/package collision. If those shared
modules are deliberately converted into packages, equivalent nested paths such
as `hyperliquid/trades_ws.py` and `storage/trades.py` are appropriate. Preserve
one symbol, network, timeout, and metadata convention. WebSocket lifecycle code
should remain separate from synchronous REST request code.

Recommended module interface:

```python
class HyperliquidTradeFlowCvdModule:
    module_id = "hyperliquid.trade_flow_cvd.v1"
    correlation_group = "venue-flow"

    def evaluate(
        self,
        context: EvidenceContext,
    ) -> EvidenceFinding:
        ...
```

Minimum context:

```python
context.symbol
context.setup_id
context.evaluation_at
context.feature_freeze_at
context.bounce_start_at
context.outcome_definition
context.market_data
context.data_mode
```

`context.market_data` supplies local repositories or immutable query
interfaces. `evaluate()` must not open a WebSocket, call the Info endpoint, or
start a backfill.

Recommended configuration:

```yaml
evidence:
  modules:
    hyperliquid_trade_flow_cvd:
      enabled: true
      correlation_group: venue-flow
      aggregate_interval: 1m
      windows:
        recent: [15m, 60m]
        baseline: 24h
      minimum_directional_trades_60m: 20
      minimum_connection_coverage: 0.995
      minimum_side_coverage: 0.995
      minimum_feature_coverage: 0.70
      absorption:
        response_target_volatility_units: 0.50
        confirmation_minutes: 5
        immediate_weight: 0.50
        follow_through_weight: 0.50
        pressure_floor: 0.40
        persistence_threshold: 0.60
      finalization_delay_seconds: 15
      collector_unavailable_seconds: 45
      aggregate_unavailable_seconds: 120
      freshness_half_life_seconds: 60
      maximum_log_likelihood_impact: 0.70
```

All thresholds that affect features or availability belong in versioned
configuration and calibration metadata.

Expose the finding through:

```http
GET /api/evidence/{setup_id}
```

Optional diagnostic endpoint:

```http
GET /api/evidence/{setup_id}/modules/hyperliquid.trade_flow_cvd.v1
```

Optional operational endpoints:

```http
GET /api/evidence/health/collectors/trades
GET /api/evidence/health/gaps?coin=SOL
```

Operational endpoints require appropriate access control and must not expose
wallet addresses or raw payloads.

## Optional Lego-module behavior

The registry must support:

```yaml
evidence:
  modules:
    hyperliquid_trade_flow_cvd:
      enabled: false
```

When disabled:

- Do not instantiate the evaluator.
- Do not require its storage tables for engine startup.
- Do not require the dedicated collector unless another module consumes it.
- Omit it from eligible checks or mark it disabled according to the shared UI
  contract.
- Produce no probability adjustment.

When collection is shared with another module, disabling this evaluator may
leave collection running. Collector ownership and evidence-module enablement
must be separate configuration decisions.

Import failure, unavailable storage, stale collection, malformed payloads, or
evaluation exceptions must remain isolated to this module. The rating engine
continues with all other evidence and reports this module as missing or
failed.

## Acceptance criteria

The module is ready for integration when:

- It records Hyperliquid trades continuously with venue-side aggressor
  classification.
- Duplicate reconnect/replay messages do not alter totals.
- Trade-key conflicts are quarantined and alerted.
- Connection coverage and trade activity are represented separately.
- One-minute aggregates rebuild deterministically from raw trades.
- CVD supports exact rolling and setup-defined anchors.
- Absorption is calculated as a documented flow/price-response proxy.
- Follow-through never crosses `evaluation_at`.
- Available, partial, unavailable, and error findings validate against the
  shared contract.
- Missing, stale, failed, partial-uncalibrated, and provisional findings always
  contribute neutral odds.
- Historical findings are unchanged when future trades are appended.
- Frozen live findings are unchanged by later-arriving data.
- Calibration is chronological, purged, out-of-sample, and source/version
  specific.
- The `venue-flow` group cap prevents correlated evidence double counting.
- The engine behaves identically when the module is disabled or absent.
- The UI explains CVD, absorption proxy, contradictions, freshness, gaps,
  calibration, and odds impact without reading internal state.
- Collection, aggregation, feature building, and evaluation can be operated
  and tested independently.

## References

- [Hyperliquid WebSocket subscriptions](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/websocket/subscriptions)
- [Hyperliquid WebSocket](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/websocket)
- [Hyperliquid Info endpoint](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint)
- [Hyperliquid perpetuals Info endpoints](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint/perpetuals)
- [Hyperliquid historical data](https://hyperliquid.gitbook.io/hyperliquid-docs/historical-data)
- [Hyperliquid API rate limits and user limits](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/rate-limits-and-user-limits)

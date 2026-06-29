# Module 10: Hyperliquid Order-Book Liquidity and Imbalance

## Status

- Module ID: `hyperliquid.order_book.v1`
- Module type: optional evidence provider
- Primary venue: Hyperliquid
- Primary instruments: Hyperliquid perpetuals
- Optional instruments: Hyperliquid spot and configured HIP-3 perpetual dexes
- Primary inputs: public `l2Book` and `bbo` WebSocket subscriptions
- Recovery input: Hyperliquid Info `l2Book` snapshot
- Historical input: locally recorded snapshots and the official Hyperliquid
  historical L2 archive
- Canonical observation: full-precision L2 snapshot, at most 20 levels per side
- Canonical feature windows: latest state, `30s`, `2m`, and setup-defined
  pre-evaluation window
- Correlation group: `microstructure`
- Output: one standardized `EvidenceFinding`
- Trading authority: none

This module is an independent Lego piece. It may be disabled, absent,
unavailable, stale, partially populated, or fail during collection or
evaluation without preventing setup detection, scanning, backtesting, or
rating with the remaining evidence modules. Missing, stale, failed,
unsupported, or uncalibrated modes contribute exactly neutral odds.

Normative terms have these meanings:

- **Must** is required for correctness, point-in-time safety, or
  interoperability.
- **Should** is the recommended initial implementation and may change only
  through versioned configuration.
- **May** is optional and must not become an undeclared dependency.

The production evaluator is pure with respect to external systems. It reads
already-collected snapshots, coverage records, immutable feature snapshots,
and calibration artifacts. It must not open a WebSocket, call the Hyperliquid
Info endpoint, download archive data, or read the wall clock during
`evaluate()`.

## Purpose

The module answers:

> Is the visible Hyperliquid order book currently supportive of the relief
> bounce, resistant to it, or fragile enough that modest aggressive flow may
> move price sharply?

> Is visible liquidity persistent and replenishing, or is the apparent depth
> transient, flickering, stale, or unsupported by subsequent execution?

> What spread and modeled slippage would a strategy-sized order face at the
> exact evidence cutoff?

For a relief-bounce failure strategy, the initial directional hypotheses are:

- Persistent ask-side depth, ask replenishment, and stable overhead walls near
  the bounce price can support bounce-failure evidence.
- Thin bids, elevated modeled sell slippage, and a bid book that repeatedly
  fails to replenish can support downside-fragility and bounce-failure
  evidence.
- Persistent bid depth, bid replenishment, and a positive microprice
  displacement can contradict bounce failure and support hold-or-pump
  evidence.
- Thin asks and elevated modeled buy slippage can indicate upside squeeze risk
  even when the static book initially looks ask-heavy.
- A single large level or one imbalanced snapshot is weak evidence. Duration,
  repeat observations, execution response, coverage, and historical
  calibration determine whether it is useful.

These are feature-design priors, not hard-coded probabilities. Visible
liquidity can be canceled, replaced, moved, or partially hidden between
snapshots. The module must describe observable behavior and must not claim to
know trader identity or intent.

This module supplies evidence, not a trade decision. It must not place orders,
cancel orders, reject setups, change entries or stops, size positions, or
independently decide whether a setup is valid.

## Scope

### Included

- Hyperliquid `l2Book` WebSocket collection
- Hyperliquid `bbo` WebSocket collection
- REST/Info `l2Book` bootstrap and recovery snapshots
- Full-snapshot normalization and validation
- Local snapshot-to-snapshot transition derivation
- Connection sessions, coverage intervals, and gap ledgers
- Point-in-time best bid, best ask, midpoint, spread, and microprice
- Symmetric basis-point depth bands
- Base and notional depth
- Top-level, banded, and distance-weighted imbalance
- Imbalance persistence and sign stability
- Snapshot-only replenishment proxies
- Trade-assisted replenishment estimates when compatible trade data exists
- Large-level detection and wall persistence
- Wall flicker, pull, migration, touch, and execution diagnostics
- Strategy-sized buy and sell slippage simulation
- Book truncation and censored-fill handling
- Spoof-like/noise safeguards without intent attribution
- Immutable point-in-time feature snapshots
- Walk-forward calibration into one module likelihood adjustment
- UI and operational diagnostics

### Excluded

- Individual order IDs, queue position, or queue-priority estimation
- Guaranteed reconstruction of adds, cancels, and executions
- Claims that a level is manipulative or that a participant is spoofing
- Hidden liquidity, iceberg detection, or maker identity
- Cross-venue order-book aggregation
- Mempool or validator-ordering prediction
- Liquidation maps
- Open interest, funding, premium, and positioning
- Executed trade-flow CVD, except as an optional replenishment input
- Candle-derived overhead supply
- Trade execution or order management

Module 02 owns executed trade flow and trade-derived absorption. Module 06
owns candle/trade-derived overhead supply. This module owns visible
Hyperliquid book state and its observed evolution. The rating engine must
prevent correlated microstructure features from receiving unlimited combined
weight.

## Required invariants

1. A Hyperliquid `l2Book` message is treated as a complete current snapshot of
   the returned book, not as an incremental venue delta.
2. No feature code may apply a snapshot as if it contained add, update, or
   delete instructions.
3. Local deltas are derived only by comparing two validated adjacent
   snapshots from the same canonical subscription and uninterrupted coverage
   segment.
4. A reconnect or gap invalidates transitions across the boundary. It does
   not require replaying venue deltas because the next valid `l2Book` message
   is itself a fresh snapshot.
5. The API returns at most 20 levels per side. Missing deeper levels are
   unknown, not zero.
6. Canonical collection uses full precision. Aggregated `nSigFigs` books are
   separate source modes and cannot silently share features or calibration
   with full-precision books.
7. Price and size strings are parsed with decimal-safe semantics before any
   notional, depth, or slippage calculation.
8. Bid levels must be strictly descending and ask levels strictly ascending
   after normalization.
9. A crossed or malformed book is quarantined and cannot contribute
   directional evidence.
10. A stale BBO alone does not imply stale market data because Hyperliquid BBO
    updates are sent only when the BBO changes on a block.
11. State-only features may recover from the first valid fresh full snapshot
    after reconnect. Path-dependent features remain unavailable until their
    required window has adequate post-gap coverage.
12. Features at `evaluation_at` use only source events and received data
    allowed by the selected point-in-time data mode.
13. No current snapshot, current instrument mapping, or future baseline may
    alter an earlier frozen finding.
14. Unsupported feature masks and provisional calibration always produce
    `log_likelihood_ratio = 0` and `odds_multiplier = 1`.
15. Disabling or removing this module leaves existing setup generation,
    scanner behavior, backtests, and other evidence findings unchanged.

## Sign conventions

All formulas and output fields use these conventions:

- Positive raw book imbalance means more visible bid liquidity than ask
  liquidity.
- Negative raw book imbalance means more visible ask liquidity than bid
  liquidity.
- Positive replenishment imbalance means stronger bid replenishment.
- Negative replenishment imbalance means stronger ask replenishment.
- Positive wall imbalance means more persistent bid-wall liquidity.
- Negative wall imbalance means more persistent ask-wall liquidity.
- Positive microprice displacement means the microprice is above midpoint.
- Positive slippage asymmetry means modeled sell slippage exceeds modeled buy
  slippage.
- Positive `failure_score` means bounce-failure evidence.
- Negative `failure_score` means hold-or-pump evidence.
- Positive `log_likelihood_ratio` increases failure odds.
- Negative `log_likelihood_ratio` decreases failure odds.

For a short relief-bounce strategy, bid-heavy imbalance generally enters the
initial failure-score model with a negative sign, while sell-side fragility
generally enters with a positive sign. Calibration is authoritative; the UI
must not infer probability directly from color or sign.

## Hyperliquid protocol contract

### WebSocket endpoint

Connect to:

```text
wss://api.hyperliquid.xyz/ws
```

Testnet uses:

```text
wss://api.hyperliquid-testnet.xyz/ws
```

Mainnet and testnet data must never share storage partitions, feature
versions, or calibration artifacts.

### Canonical L2 subscription

Subscribe once per canonical instrument:

```json
{
  "method": "subscribe",
  "subscription": {
    "type": "l2Book",
    "coin": "SOL"
  }
}
```

The canonical production subscription omits `nSigFigs` and `mantissa`, which
requests full precision. If the client library serializes an explicit null,
the normalized subscription identity must still distinguish full precision
from every aggregated mode.

Hyperliquid documents `WsBook` as:

```text
coin: string
levels: [WsLevel[], WsLevel[]]
time: number

WsLevel:
    px: string
    sz: string
    n: number
```

The first side is bids and the second side is asks. Pin this ordering with
recorded fixtures and startup validation. Do not infer sides by sorting one
mixed array.

Hyperliquid describes the feed as a snapshot feed pushed on qualifying blocks,
with an interval of at least approximately 0.5 seconds between pushes. This is
not a delivery SLA. Collector health must use observed lag, connection state,
and configurable thresholds rather than assuming exactly two messages per
second.

### Aggregated L2 subscriptions

The API supports optional price aggregation:

```json
{
  "method": "subscribe",
  "subscription": {
    "type": "l2Book",
    "coin": "SOL",
    "nSigFigs": 5,
    "mantissa": 2
  }
}
```

Valid documented `nSigFigs` values are `2`, `3`, `4`, `5`, and null/full
precision. `mantissa` is only valid when `nSigFigs == 5` and accepts `1`, `2`,
or `5`.

Aggregated subscriptions may be useful for UI rendering or research, but they
must have:

- Their own subscription identity.
- Their own raw rows.
- Their own feature mode.
- Their own depth and wall semantics.
- Their own calibration artifact.

Do not merge an aggregated level into full-precision storage. The `n` field
may represent multiple underlying orders or levels after aggregation and must
be interpreted only according to the source mode.

### BBO subscription

Subscribe independently:

```json
{
  "method": "subscribe",
  "subscription": {
    "type": "bbo",
    "coin": "SOL"
  }
}
```

Hyperliquid documents `WsBbo` as:

```text
coin: string
time: number
bbo: [WsLevel | null, WsLevel | null]
```

The BBO feed emits only when the best bid or offer changes on a block.
Therefore:

- BBO is a low-volume top-of-book change stream, not a heartbeat.
- Silence may mean an unchanged BBO.
- `bbo` should cross-check top-of-book changes and improve UI latency.
- `l2Book` remains the canonical source for depth, walls, and slippage.
- BBO cannot establish deep-book coverage.
- A fresh L2 snapshot may validate an older unchanged BBO.

If BBO and L2 observations have compatible source times but disagree beyond a
versioned alignment tolerance, mark the interval inconsistent. Do not overwrite
one source with the other.

### REST/Info L2 snapshot

The recovery request is:

```http
POST https://api.hyperliquid.xyz/info
Content-Type: application/json

{
  "type": "l2Book",
  "coin": "SOL"
}
```

The same optional `nSigFigs` and `mantissa` fields apply. Hyperliquid returns
at most 20 levels per side.

REST snapshots may be used for:

- Collector startup diagnostics.
- Explicit bootstrap before a WebSocket snapshot arrives.
- Post-reconnect verification.
- Manual gap investigation.
- Low-frequency health checks within rate limits.

They must not be inserted into a WebSocket sequence as if they were missed
deltas. Store `transport = "rest"` and a distinct source mode. A REST snapshot
may restore state-only availability, but transitions into or out of it require
an explicitly calibrated mixed-transport mode.

The documented Info rate-limit weight for `l2Book` is currently `2`. WebSocket
collection should be the normal realtime path.

### Instrument identity

Perpetual `coin` values use the canonical names returned by Hyperliquid
metadata. HIP-3 instruments retain their dex prefix, for example
`xyz:XYZ100`.

Spot identity follows Hyperliquid's API naming rules:

- `PURR/USDC` for PURR.
- `@{index}` for other spot pairs unless the official API explicitly supports
  another canonical request name.

UI aliases must not replace source identities in storage. Persist at minimum:

```text
network
dex
instrument_type
canonical_coin
display_symbol
metadata_snapshot_id
```

A source remapping creates a new effective-dated identity row. Current UI
labels are not evidence that an earlier historical symbol mapped to the same
book.

## Collection architecture

Collection, normalization, storage, feature building, calibration, and
evaluation are separate:

```text
instrument discovery
    -> canonical subscriptions

WebSocket collector
    -> raw L2 snapshots
    -> raw BBO changes
    -> session and coverage ledger

normalizer and validator
    -> canonical snapshot headers
    -> canonical level rows
    -> invalid-payload quarantine

transition builder
    -> local level deltas
    -> depth-band time series
    -> replenishment and wall observations

feature builder
    -> immutable point-in-time feature snapshot

calibration pipeline
    -> chronological out-of-sample score-to-odds mapping

production evaluator
    -> one EvidenceFinding
    -> neutral odds without matching production calibration
```

### Subscription ownership

The collector manager should:

1. Resolve the configured point-in-time instrument universe.
2. Assign subscriptions to a bounded set of WebSocket connections.
3. Record the exact subscription payload and canonical subscription key.
4. Wait for and record subscription acknowledgements.
5. Reject payloads whose coin does not match the subscription.
6. Resubscribe after reconnect without multiplying duplicate subscriptions.
7. Send `{ "method": "ping" }` when needed to prevent the documented
   60-second idle timeout.
8. Maintain a separate connection/session record from message data.
9. Apply bounded backpressure and fail visibly before silently dropping data.

Current documented limits include 10 WebSocket connections, 30 new
connections per minute, and 1000 subscriptions. Keep limits in operational
configuration rather than duplicating them in feature logic.

### Raw message envelope

Wrap each received payload before parsing:

```text
network
transport
connection_id
session_id
subscription_key
subscription_payload
channel
source_time_ms
received_at
monotonic_received_ns
payload_bytes
payload_hash
parser_version
collector_version
```

`received_at` is the collector's UTC wall-clock observation. The monotonic
timestamp orders messages within one process session and must not be compared
across processes.

Store exact payload bytes or a canonical lossless representation before
normalization. Additional source fields must not break parsing.

### Parsing and validation

For every L2 snapshot:

1. Validate the channel and payload shape.
2. Validate `coin` against the subscription.
3. Parse `time` as integer epoch milliseconds.
4. Require exactly two side arrays.
5. Parse every `px` and `sz` as positive decimal values.
6. Parse `n` as a non-negative integer.
7. Reject duplicate prices within one side in full-precision mode.
8. Sort only for validation; if source order is wrong, quarantine by default
   rather than silently repairing it.
9. Require bids strictly descending.
10. Require asks strictly ascending.
11. Require best bid below best ask when both sides are present.
12. Preserve empty-side snapshots, but mark the book one-sided.
13. Compute and persist a canonical content hash.

Validation reason codes include:

```text
unexpected_channel
subscription_ack_missing
coin_mismatch
source_time_missing
source_time_invalid
levels_shape_invalid
level_price_invalid
level_size_invalid
level_order_count_invalid
duplicate_price
bid_order_invalid
ask_order_invalid
crossed_book
level_count_exceeded
unknown_protocol_shape
```

An invalid payload is stored in quarantine with its raw hash and reason. It
must not become the current valid state.

### Ordering and duplicate handling

Hyperliquid L2 snapshots do not expose a documented sequence number. The
collector must not invent one with venue semantics.

Use:

```text
session_ordinal
```

as a local monotonically increasing receipt ordinal within a collector
session. It is operational metadata only.

Exact duplicate messages may be deduplicated by:

```text
(network, subscription_key, source_time_ms, canonical_content_hash)
```

Do not deduplicate by source time alone. Two different payloads with the same
millisecond timestamp must both be retained and flagged for ordering review.

If source times regress within a session:

- Preserve the message.
- Mark `source_time_regression = true`.
- Exclude transitions whose temporal order is ambiguous.
- Raise an operational metric.
- Continue accepting later valid snapshots.

For deterministic replay, sort by:

```text
source_time_ms,
received_at,
session_ordinal,
canonical_content_hash
```

The selected tie-break rule is part of `snapshot_ordering_version`.

### Sessions, coverage, and gaps

Create a session row for every connection lifecycle:

```text
session_id
network
connection_id
opened_at
authenticated_at_or_null
first_ack_at
last_message_at
closed_at
close_code
close_reason
collector_host
collector_version
```

Coverage is not inferred solely from message count. Persist intervals:

```text
subscription_key
coverage_start
coverage_end
coverage_state
reason
session_id
```

Allowed coverage states:

```text
connected_unacked
covered
degraded
disconnected
writer_blocked
storage_failed
protocol_error
unknown
```

Open a gap when:

- The socket disconnects.
- The subscription is not acknowledged within the timeout.
- L2 inter-arrival age exceeds the configured hard threshold.
- The writer queue drops or refuses a message.
- Storage durability cannot be confirmed.
- Parser/protocol errors prevent state acceptance.
- Source-time ordering becomes unusable.

Close the gap only after a valid new full snapshot is durably stored. The
first post-gap snapshot restores current state but does not retroactively fill
the gap.

### Reconnect behavior

On disconnect:

1. Close affected coverage intervals.
2. Exponentially back off with jitter within configured limits.
3. Open a new session.
4. Resubscribe idempotently.
5. Record fresh acknowledgements.
6. Accept the first valid full L2 snapshot as a new state anchor.
7. Mark the transition from the pre-gap snapshot invalid.
8. Rebuild path features only from covered post-gap observations.

Hyperliquid's general WebSocket documentation says clients should reconnect
and that snapshots can recover missed state. This module must not depend on a
backlog of incremental book deltas. L2 recovery is state replacement by a
fresh snapshot.

### Backpressure and durability

The collector must use a bounded queue. Required behavior:

- High-watermark metrics before the queue is full.
- A durable append path or explicit storage-failure state.
- No unbounded in-memory buffering.
- No silent oldest-message eviction.
- No silent newest-message drop.
- Coverage gap creation if durability cannot be guaranteed.
- Process health failure when configured lossless guarantees cannot be met.

If a lower-fidelity sampling mode is intentionally enabled, it must be a
different `collection_mode` and calibration population. It must record which
snapshots were intentionally sampled out.

## Snapshot and delta semantics

### Venue snapshot

Each accepted `l2Book` payload replaces the module's known returned state for
that subscription:

```text
book_t = normalize(payload_t)
```

It is not:

```text
book_t = apply_delta(book_t_minus_1, payload_t)
```

No zero-size deletion convention is assumed because the source message is not
an incremental update.

### Local derived transition

For adjacent valid snapshots `t-1` and `t` in one uninterrupted coverage
segment, derive local changes by joining levels on exact decimal price:

```text
size_delta(side, price, t) =
    size(side, price, t) - size(side, price, t-1)
```

with missing joined values interpreted only for transition classification:

```text
previous missing, current present -> entered returned book
previous present, current missing -> exited returned book
both present, delta > 0           -> visible size increased
both present, delta < 0           -> visible size decreased
```

`exited returned book` does not prove cancellation. A level may:

- Have been fully executed.
- Have been canceled.
- Have moved outside the 20-level response.
- Have been merged differently in an aggregated source mode.

Likewise, `entered returned book` does not prove a new order. It may have moved
inside the returned top 20 as nearer levels disappeared.

Use names such as:

```text
visible_size_increase
visible_size_decrease
entered_returned_book
exited_returned_book
```

Do not name these fields `order_add`, `order_cancel`, or `execution` without a
separately verified source.

### Transition eligibility

A transition is eligible only when:

```text
same network
same canonical coin
same transport mode
same nSigFigs/mantissa mode
same parser semantics
same coverage segment
source time is non-decreasing under the ordering policy
inter-arrival age <= maximum_transition_gap
both snapshots valid
```

Otherwise persist:

```text
transition_valid = false
transition_invalid_reason = <reason>
```

State features can use the later snapshot if it is fresh. Replenishment,
flicker, wall lifetime, and persistence features cannot bridge the invalid
transition.

## Storage model

CSV files are not appropriate for sustained sub-second multi-level order-book
collection. Use SQLite for a small pilot or a transactional/partitioned
columnar store for production. Raw immutable partitions should be compressed.
Repository interfaces must hide the physical backend from feature code.

### `hl_book_subscriptions`

| Column | Type | Contract |
| --- | --- | --- |
| `subscription_key` | string | Stable hash of network, instrument, feed, and aggregation mode |
| `network` | string | `mainnet` or `testnet` |
| `dex` | string | First perp dex, HIP-3 dex, or spot namespace |
| `instrument_type` | string | `perp` or `spot` |
| `coin` | string | Canonical Hyperliquid source identity |
| `feed_type` | string | `l2Book` or `bbo` |
| `n_sig_figs` | integer/null | Null means full precision |
| `mantissa` | integer/null | Valid only with `n_sig_figs = 5` |
| `valid_from` | timestamp | Effective start |
| `valid_to` | timestamp/null | Effective end |
| `metadata_snapshot_id` | string | Point-in-time identity source |
| `configuration_version` | string | Subscription policy |

### `hl_l2_snapshots`

| Column | Type | Contract |
| --- | --- | --- |
| `snapshot_id` | string | Immutable source-derived ID |
| `subscription_key` | string | Canonical subscription |
| `source_time_ms` | integer | Hyperliquid event time |
| `received_at` | timestamp | Collector receipt time |
| `session_id` | string | Collector session |
| `session_ordinal` | integer | Local receipt order |
| `transport` | string | `websocket`, `rest`, or `archive` |
| `bid_level_count` | integer | Returned bid count |
| `ask_level_count` | integer | Returned ask count |
| `best_bid` | decimal/null | Validated top bid |
| `best_ask` | decimal/null | Validated top ask |
| `is_crossed` | boolean | Validation diagnostic |
| `is_one_sided` | boolean | One side empty |
| `payload_hash` | string | Raw payload hash |
| `content_hash` | string | Canonical normalized hash |
| `parser_version` | string | Parser semantics |
| `ordering_version` | string | Replay ordering semantics |
| `valid` | boolean | Feature eligibility |
| `invalid_reason` | string/null | Quarantine reason |
| `source_time_regression` | boolean | Ordering diagnostic |

Recommended uniqueness:

```text
(subscription_key, source_time_ms, content_hash, transport)
```

### `hl_l2_levels`

| Column | Type | Contract |
| --- | --- | --- |
| `snapshot_id` | string | Parent snapshot |
| `side` | string | `bid` or `ask` |
| `level_index` | integer | Source rank, zero-based |
| `price` | decimal | Exact normalized price |
| `size_base` | decimal | Exact normalized base size |
| `notional` | decimal | `price * size_base` |
| `order_count` | integer | Source `n` |
| `distance_from_mid_bps` | decimal/null | Derived after book validation |

Primary key:

```text
(snapshot_id, side, level_index)
```

Also index:

```text
(snapshot_id, side, price)
```

### `hl_bbo_updates`

| Column | Type | Contract |
| --- | --- | --- |
| `bbo_id` | string | Immutable ID |
| `subscription_key` | string | BBO subscription |
| `source_time_ms` | integer | Hyperliquid event time |
| `received_at` | timestamp | Collector receipt |
| `session_id` | string | Collector session |
| `bid_price` | decimal/null | Best bid |
| `bid_size` | decimal/null | Best-bid size |
| `bid_order_count` | integer/null | Best-bid `n` |
| `ask_price` | decimal/null | Best ask |
| `ask_size` | decimal/null | Best-ask size |
| `ask_order_count` | integer/null | Best-ask `n` |
| `content_hash` | string | Canonical hash |
| `valid` | boolean | Validation state |
| `invalid_reason` | string/null | Reason |

### `hl_book_coverage_intervals`

| Column | Type | Contract |
| --- | --- | --- |
| `coverage_id` | string | Immutable interval ID |
| `subscription_key` | string | Covered stream |
| `start_at` | timestamp | Inclusive |
| `end_at` | timestamp/null | Exclusive/open |
| `state` | string | Coverage state |
| `reason` | string | Transition reason |
| `session_id` | string | Session |
| `observed_messages` | integer | Diagnostic count |
| `maximum_interarrival_ms` | integer/null | Diagnostic |
| `durable` | boolean | Storage guarantee |

### `hl_book_transitions`

This table may be materialized or rebuilt deterministically:

| Column | Type | Contract |
| --- | --- | --- |
| `transition_id` | string | Immutable ID |
| `previous_snapshot_id` | string | Earlier state |
| `current_snapshot_id` | string | Later state |
| `start_time_ms` | integer | Earlier source time |
| `end_time_ms` | integer | Later source time |
| `elapsed_ms` | integer | Transition duration |
| `coverage_segment_id` | string | Required continuity |
| `valid` | boolean | Path-feature eligibility |
| `invalid_reason` | string/null | Gap/mode/order reason |
| `transition_version` | string | Join semantics |

Level transition details may be a child table or a compressed structured
column.

### `order_book_feature_snapshots`

| Column | Type | Contract |
| --- | --- | --- |
| `feature_snapshot_id` | string | Immutable feature ID |
| `setup_id` | string | Central setup identity |
| `module_id` | string | `hyperliquid.order_book.v1` |
| `coin` | string | Canonical instrument |
| `evaluation_at` | timestamp | Evidence cutoff |
| `feature_freeze_at` | timestamp | Availability cutoff |
| `data_mode` | string | Point-in-time source mode |
| `source_mode` | string | Live WS, archive, REST, or explicit combination |
| `latest_snapshot_id` | string/null | State anchor |
| `window_start_at` | timestamp | Earliest required observation |
| `feature_mask` | string | Exact available feature family |
| `features_json` | JSON | Raw metrics and states |
| `quality_json` | JSON | Coverage, gaps, truncation, staleness |
| `input_hash` | string | Canonical source hash |
| `feature_version` | string | Formula version |
| `created_at` | timestamp | Build time, not evidence time |

Uniqueness:

```text
(setup_id, module_id, feature_version, feature_mask, data_mode)
```

Rebuilding with identical inputs must produce byte-equivalent canonical
feature JSON and the same input hash.

### `order_book_calibrations`

| Column | Type | Contract |
| --- | --- | --- |
| `calibration_version` | string | Immutable artifact ID |
| `module_id` | string | Module registry key |
| `feature_version` | string | Exact feature contract |
| `feature_mask` | string | Supported inputs |
| `data_mode` | string | Live-as-known or other explicit mode |
| `source_mode` | string | Collection/archive population |
| `strategy_version` | string | Setup definition |
| `outcome_version` | string | Central label definition |
| `liquidity_band_policy` | string | Stratification |
| `normalizer_json` | JSON | Training-only transforms |
| `mapping_json` | JSON | Score/model to LLR mapping |
| `training_start` | timestamp | Earliest training cutoff |
| `training_end` | timestamp | Latest training cutoff |
| `published_at` | timestamp | Artifact availability |
| `sample_size` | integer | Raw out-of-sample observations |
| `effective_sample_size` | decimal | Cluster-adjusted |
| `metrics_json` | JSON | Calibration diagnostics |
| `status` | string | Provisional/production/retired |

Calibration artifacts are append-only. Rollback changes artifact selection,
not historical feature rows.

## Point-in-time data modes

At minimum support:

```text
live_as_known
event_time_complete
archive_as_published
```

### `live_as_known`

Include a snapshot only when:

```text
source_time <= evaluation_at
received_at <= feature_freeze_at
```

This mode reproduces what the production system could actually know. Late
messages received after the feature freeze do not rewrite the finding.

### `event_time_complete`

Include every accepted event with:

```text
source_time <= evaluation_at
```

regardless of later receipt or archive availability. This is useful for
research but can overstate production coverage and quality. It requires its
own calibration.

### `archive_as_published`

Use only archive objects whose publication or ingestion availability is
consistent with the simulated research cutoff. The official archive is
uploaded approximately monthly, can be delayed, and may be incomplete.

For a historical strategy simulation, either:

- Model when archive data became available, or
- Label the run explicitly as retrospective archive-complete research.

Do not describe retrospectively downloaded archive snapshots as
`live_as_known`.

## Book validity and reference prices

For a two-sided valid book:

```text
best_bid = highest bid price
best_ask = lowest ask price

mid =
    (best_bid + best_ask) / 2

spread_abs =
    best_ask - best_bid

spread_bps =
    spread_abs / mid * 10_000
```

Requirements:

```text
best_bid > 0
best_ask > 0
best_bid < best_ask
mid > 0
```

If either side is empty:

- Preserve the snapshot.
- Set two-sided reference metrics to null.
- Mark `one_sided_book`.
- Return unavailable for the core production feature mask unless a dedicated
  one-sided calibration exists.

Do not substitute mark price, oracle price, last trade, or `allMids` for a
missing book midpoint in core order-book formulas.

### Microprice

Using best-level base size:

```text
microprice =
    (
        best_ask * best_bid_size
        + best_bid * best_ask_size
    )
    / (best_bid_size + best_ask_size)
```

This cross-weights price by opposite-side size. If the denominator is zero,
the metric is null.

```text
microprice_displacement_bps =
    (microprice - mid) / mid * 10_000
```

Positive displacement indicates greater visible bid pressure at the touch.
Do not call microprice a forecast. It is one local state feature.

## Depth bands

### Canonical basis-point bands

Recommended initial bands:

```text
5 bps
10 bps
25 bps
50 bps
100 bps
```

For band width `b`:

```text
bid_lower_bound(b) = mid * (1 - b / 10_000)
ask_upper_bound(b) = mid * (1 + b / 10_000)
```

Include:

```text
bid level if bid_lower_bound(b) <= price <= best_bid
ask level if best_ask <= price <= ask_upper_bound(b)
```

Band definitions are midpoint-relative and symmetric. Do not use a percent
distance on one side and tick count on the other.

### Base and notional depth

For side `s` and band `b`:

```text
depth_base(s, b) =
    sum(size_base_i)

depth_notional(s, b) =
    sum(price_i * size_base_i)
```

Persist both. Notional depth is the primary cross-coin comparison metric.
Base depth remains useful for reconciliation and exact order sizing.

### Band completeness

Because the response is capped at 20 levels per side, every side-band receives
one of:

```text
complete
truncated
empty
invalid
```

A side-band is complete when either:

- The side returned fewer than 20 levels, so the response did not hit the
  documented cap; or
- The farthest returned level reaches or passes the requested band boundary.

For bids:

```text
minimum_returned_bid <= bid_lower_bound(b)
```

For asks:

```text
maximum_returned_ask >= ask_upper_bound(b)
```

If 20 levels are returned and the farthest level remains inside the band, the
band is truncated. Its observed depth is a lower bound, not total depth.

Never:

- Fill unknown deeper levels with zero.
- Extrapolate from visible levels in production evidence.
- Compare a complete bid band with a truncated ask band as if symmetric.
- Use a truncated band in a calibration trained on complete bands.

### Common-complete band

For every snapshot, define:

```text
maximum_common_complete_band_bps
```

as the widest configured band complete on both sides. Core symmetric imbalance
uses only complete bands. Wider incomplete depths may be shown as lower-bound
diagnostics.

### Distance-weighted depth

For each level:

```text
distance_bps_i =
    abs(price_i - mid) / mid * 10_000

weight_i(tau) =
    exp(-distance_bps_i / tau)
```

Recommended initial `tau` values:

```text
5 bps
10 bps
25 bps
```

Then:

```text
weighted_depth_notional(side, tau) =
    sum(weight_i(tau) * price_i * size_i)
```

The calculation uses only returned levels. A weighted metric is production
eligible only when its residual unobserved weight beyond the returned edge is
below a versioned tolerance or the side returned fewer than 20 levels.

### Depth normalization

Raw notional depth varies heavily by coin and regime. Persist raw values and
derive training-only normalized forms such as:

```text
log_depth =
    log1p(depth_notional)

depth_z =
    robust_z(
        log_depth,
        trailing_same_coin_same_band_history
    )
```

The trailing baseline must end strictly before the scored observation.
Medians, MADs, percentile cutoffs, winsorization, and liquidity bands are fit
inside each training fold.

## Imbalance

### Top-level imbalance

For best-level notionals:

```text
top_imbalance =
    (best_bid_notional - best_ask_notional)
    / (best_bid_notional + best_ask_notional)
```

Return null when the denominator is zero.

### Banded imbalance

For complete band `b`:

```text
imbalance_b =
    (bid_depth_notional_b - ask_depth_notional_b)
    / (bid_depth_notional_b + ask_depth_notional_b)
```

The result lies in `[-1, 1]` when both depths are non-negative and the
denominator is positive.

### Distance-weighted imbalance

```text
weighted_imbalance_tau =
    (
        weighted_bid_depth_tau
        - weighted_ask_depth_tau
    )
    / (
        weighted_bid_depth_tau
        + weighted_ask_depth_tau
    )
```

### Multi-band shape

Persist the vector:

```text
[
    imbalance_5bps,
    imbalance_10bps,
    imbalance_25bps,
    imbalance_50bps,
    imbalance_100bps
]
```

and shape diagnostics:

```text
near_vs_far_imbalance =
    imbalance_10bps - imbalance_50bps

imbalance_consistency =
    fraction of complete bands sharing the median sign
```

Do not average null or truncated bands as zero.

### Temporal aggregation

For window `W`, calculate time-weighted values from piecewise-constant
snapshots:

```text
time_weighted_mean(x, W) =
    sum(x_i * covered_duration_i)
    / sum(covered_duration_i)
```

Cap any one observation's carried duration at the configured maximum
inter-arrival interval. Time beyond that cap becomes uncovered rather than
letting one stale snapshot dominate the window.

Required temporal features:

```text
imbalance_mean_W
imbalance_median_W
imbalance_min_W
imbalance_max_W
imbalance_last_W
imbalance_slope_W
imbalance_sign_persistence_W
imbalance_positive_duration_share_W
imbalance_negative_duration_share_W
imbalance_flip_count_W
```

Sign persistence with deadband `epsilon`:

```text
positive if imbalance > epsilon
negative if imbalance < -epsilon
neutral otherwise
```

The deadband is fit or versioned. It prevents tiny oscillations around zero
from appearing as meaningful flips.

### Imbalance shock

Using a trailing prior baseline:

```text
imbalance_shock =
    current_imbalance
    - trailing_median_imbalance

imbalance_shock_z =
    robust_z_current_against_prior_history
```

The current evaluation window must not enter its own baseline.

## Replenishment

Replenishment is path-dependent. It is unavailable across gaps or when
transition coverage is insufficient.

### Snapshot-only replenishment proxy

For side `s`, price `p`, and valid transition:

```text
visible_increase(s, p, t) =
    max(size_t(s, p) - size_t_minus_1(s, p), 0)

visible_decrease(s, p, t) =
    max(size_t_minus_1(s, p) - size_t(s, p), 0)
```

For levels that remain inside the configured near-touch band:

```text
recovery_after_depletion(s, p, t, H) =
    max(
        maximum_future_size_within_H(s, p)
        - post_depletion_size(s, p, t),
        0
    )
```

The future horizon must end at or before `evaluation_at`. A depletion near the
cutoff without a complete recovery horizon is right-censored and excluded from
confirmed replenishment.

Window metrics:

```text
snapshot_replenished_notional_side =
    sum(price * confirmed_recovery_size)

snapshot_depleted_notional_side =
    sum(price * visible_decrease_size)

snapshot_replenishment_ratio_side =
    snapshot_replenished_notional_side
    / max(snapshot_depleted_notional_side, floor)
```

This is a visible-size recovery proxy. It must not be labeled proof of new
maker orders.

### Trade-assisted replenishment

When module 02's compatible raw trade repository is available, allocate
aggressive execution volume by exact price and interval:

```text
buy_taker_execution_at_price
    -> consumes visible asks

sell_taker_execution_at_price
    -> consumes visible bids
```

For a same-price level:

```text
expected_residual_size =
    max(previous_visible_size - compatible_executed_size, 0)

estimated_replenished_size =
    max(current_visible_size - expected_residual_size, 0)
```

Requirements:

- Trade and book coin identities match.
- Side mapping version is compatible.
- Trade source time lies inside the transition.
- Both streams have adequate live-as-known coverage.
- Price precision is exact.
- The level remained observable or the transition classifier can establish
  its return without truncation ambiguity.

Even trade-assisted replenishment is an estimate because:

- Executions can occur between snapshots.
- Cancellations and new orders can offset each other.
- A level can leave the returned top 20.
- Multiple state changes can occur in one interval.

Name fields `estimated_replenished_size`, not `maker_added_size`.

### Replenishment pressure

For side `s` and window `W`:

```text
replenishment_intensity_s =
    replenished_notional_s
    / max(executed_or_depleted_notional_s, floor)

replenishment_persistence_s =
    replenishing_eligible_duration_s
    / eligible_duration_s
```

Side imbalance:

```text
replenishment_imbalance =
    (bid_replenishment_intensity - ask_replenishment_intensity)
    / (
        bid_replenishment_intensity
        + ask_replenishment_intensity
        + epsilon
    )
```

Persist event counts and denominator notionals. A ratio from one tiny event is
not production eligible.

### Replenishment states

Recommended deterministic labels:

```text
bid_replenishing
ask_replenishing
two_sided_replenishing
neither_replenishing
insufficient_events
coverage_incomplete
```

Thresholds require:

- Minimum eligible transitions.
- Minimum depleted or executed notional.
- Minimum persistence.
- Maximum gap share.
- Maximum truncation ambiguity.

## Wall detection and persistence

### Wall candidate

A visible level becomes a wall candidate only when it satisfies both a local
and historical criterion.

Local relative-size criterion:

```text
level_share_of_near_depth =
    level_notional
    / near_band_side_notional
```

Historical robust criterion:

```text
level_size_z =
    robust_z(
        log1p(level_notional),
        prior_same_coin_same_side_same_distance_bucket_history
    )
```

Recommended candidate rule:

```text
level_share_of_near_depth >= configured minimum
and level_size_z >= configured threshold
```

The initial implementation may additionally require:

```text
order_count >= minimum_order_count
```

but must not assume `n == 1` proves spoofing. A single-order level is a
concentration diagnostic only.

### Distance buckets

Compare walls within stable midpoint-distance buckets:

```text
0-5 bps
5-10 bps
10-25 bps
25-50 bps
50-100 bps
```

A level 2 bps from the touch should not share an unconditional baseline with a
level 80 bps away.

### Wall identity

Exact price is the primary wall identity in full-precision mode:

```text
(subscription_key, side, price, coverage_segment_id)
```

Optional zone tracking may group adjacent ticks:

```text
wall_zone_id =
    versioned_tick_or_bps_bucket(side, price)
```

Exact-price and zone-based persistence are distinct features and require
separate versions.

### Persistence metrics

For each candidate wall:

```text
first_seen_at
last_seen_at
observed_duration_seconds
eligible_duration_seconds
occupancy_ratio
snapshot_count
minimum_notional
median_notional
maximum_notional
time_weighted_notional
minimum_distance_bps
median_distance_bps
maximum_distance_bps
order_count_median
```

where:

```text
occupancy_ratio =
    duration wall meets candidate threshold
    / eligible covered duration
```

Do not count uncovered time as absence or presence.

### Wall lifecycle classifications

Classify observable behavior without intent attribution:

```text
persistent
flickering
pulled_before_touch
partially_depleted
executed_through
migrated_toward_touch
migrated_away_from_touch
reappeared_same_price
reappeared_nearby
truncation_ambiguous
right_censored
```

`executed_through` requires compatible trade evidence or a price transition
that makes the classification unambiguous under a versioned rule.

`pulled_before_touch` requires:

- The wall was persistent before disappearance.
- Price did not trade at or through the wall under the available trade/BBO
  evidence.
- Coverage remained continuous.
- The level did not merely leave the returned top 20.

Otherwise use `disappeared_unclassified`.

### Wall persistence score

An interpretable initial diagnostic:

```text
wall_persistence_score =
    occupancy_ratio
    * duration_saturation
    * size_stability
    * proximity_weight
    * execution_credibility
```

with:

```text
duration_saturation =
    min(observed_duration_seconds / target_duration_seconds, 1)

size_stability =
    1 - min(robust_coefficient_of_variation, 1)

proximity_weight =
    exp(-median_distance_bps / wall_distance_tau_bps)
```

`execution_credibility` downweights pull-before-touch and flicker behavior and
may increase when a wall repeatedly replenishes after compatible executions.
All factors and caps are versioned.

Aggregate per side:

```text
persistent_wall_notional_side =
    sum(time_weighted_notional * wall_persistence_score)

wall_imbalance =
    (
        persistent_bid_wall_notional
        - persistent_ask_wall_notional
    )
    / (
        persistent_bid_wall_notional
        + persistent_ask_wall_notional
        + epsilon
    )
```

### Setup-relative walls

For a relief bounce, also measure wall distance from frozen setup references:

```text
bounce_high
planned_entry
invalidation_price
current_mid
```

Examples:

```text
ask_wall_distance_to_bounce_high_bps
ask_wall_distance_to_planned_entry_bps
bid_wall_distance_to_invalidation_bps
```

Setup references come from `EvidenceContext`. The module must not derive or
optimize them after observing the book.

## Spread and executable slippage

### Spread state

Persist:

```text
spread_abs
spread_bps
spread_ticks
spread_percentile_prior_24h
spread_z_prior_24h
```

Tick size must come from point-in-time instrument metadata or be derived under
a versioned, validated policy. Do not assume a fixed decimal increment across
coins.

Wide spread primarily reduces execution quality and evidence reliability. It
does not automatically imply either failure or holding direction.

### Market-order simulation

Simulate immediate execution against the visible snapshot without fees.

For a buy order with target quote notional `Q`, walk asks from best to worst:

```text
remaining_quote = Q
for ask level in ascending price:
    level_quote = price * size
    take_quote = min(remaining_quote, level_quote)
    take_base = take_quote / price
    accumulate cost and base
```

For a sell order with target base size `B`, walk bids from best to worst:

```text
remaining_base = B
for bid level in descending price:
    take_base = min(remaining_base, level_size)
    accumulate proceeds
```

Support both base-sized and quote-notional-sized requests, but normalize the
strategy's canonical sizing convention before feature calculation.

### VWAP and slippage

For a completely filled buy:

```text
buy_vwap =
    total_quote_spent / total_base_bought

buy_slippage_mid_bps =
    (buy_vwap - mid) / mid * 10_000

buy_slippage_touch_bps =
    (buy_vwap - best_ask) / best_ask * 10_000
```

For a completely filled sell:

```text
sell_vwap =
    total_quote_received / total_base_sold

sell_slippage_mid_bps =
    (mid - sell_vwap) / mid * 10_000

sell_slippage_touch_bps =
    (best_bid - sell_vwap) / best_bid * 10_000
```

Slippage is reported as a positive cost in both directions.

### Censored fills

If the target order cannot be fully filled within returned levels:

```text
fill_fraction < 1
slippage_complete = false
slippage_bps = null
visible_cost_lower_bound = calculated partial cost
```

Do not pretend the final returned level is the worst executable price. The
book is capped at 20 levels.

Store:

```text
filled_base
filled_quote
fill_fraction
levels_consumed
edge_price
book_exhausted
band_truncated
```

### Notional buckets

Calculate slippage for:

1. The frozen strategy order size, when available.
2. Versioned fixed quote-notional buckets.
3. Optional lagged-liquidity-relative buckets.

Example initial fixed buckets:

```text
$1,000
$5,000
$10,000
$25,000
$50,000
```

Do not apply all buckets to all coins in production scoring. Select eligible
buckets based on point-in-time liquidity, and calibrate the selected policy.

Liquidity-relative size must use lagged information:

```text
target_notional =
    min(
        strategy_planned_notional,
        configured_fraction_of_lagged_day_notional,
        configured_fraction_of_lagged_open_interest_notional
    )
```

Current outcome or future volume may not determine the bucket.

### Slippage asymmetry

For the same quote notional and complete fills:

```text
slippage_asymmetry =
    (
        sell_slippage_mid_bps
        - buy_slippage_mid_bps
    )
    / (
        sell_slippage_mid_bps
        + buy_slippage_mid_bps
        + epsilon
    )
```

Positive values indicate greater visible downside execution fragility.
Negative values indicate greater upside execution fragility.

Also persist the unscaled difference:

```text
slippage_difference_bps =
    sell_slippage_mid_bps - buy_slippage_mid_bps
```

## Spoof-like and noise safeguards

The module must not label an order, wallet, participant, or market as
`spoofing`. It may expose neutral diagnostics such as `flicker`,
`pulled_before_touch`, or `low_credibility_wall`.

### Minimum persistence

A level cannot become production wall evidence from one snapshot. Require:

- Minimum observed duration.
- Minimum eligible snapshot count.
- Minimum occupancy ratio.
- Continuous coverage.
- Stable source mode.

### Size concentration

Persist:

```text
level_order_count
average_size_per_reported_order
single_level_share
top_one_level_share
top_three_level_share
```

Concentrated liquidity receives a lower credibility factor unless historical
calibration proves otherwise. `n == 1` is not proof of manipulation.

### Flicker rate

For a candidate price or zone:

```text
flicker_rate =
    threshold_crossing_count
    / eligible_observation_minutes
```

High add/remove oscillation without executions reduces wall credibility.

### Pull-before-touch rate

```text
pull_before_touch_rate =
    qualifying_pulls_before_touch
    / qualifying_wall_episodes
```

Require a minimum episode count. A right-censored episode is not a pull.

### Distance migration

Track whether a large level repeatedly moves:

- Away from advancing price.
- Toward the touch.
- With a nearly constant distance from midpoint.
- Between nearby exact prices.

Repeated movement away from contact may reduce credibility. Do not infer that
the same participant moved the order.

### Execution confirmation

When compatible trades exist, increase credibility for liquidity that:

- Remains visible through repeated aggressive executions.
- Replenishes at the same price after execution.
- Is partially depleted in proportion to observed trading.

Decrease credibility for large levels that disappear without compatible
trades before contact, subject to top-20 truncation safeguards.

### Temporal smoothing

Production scoring should use time-weighted medians, trimmed means, or robust
EWMA values rather than only the final snapshot. A final snapshot remains
visible in diagnostics but cannot dominate a multi-minute score without a
dedicated calibrated mode.

### Single-snapshot cap

No single snapshot may contribute more than a versioned fraction of:

```text
imbalance window weight
wall persistence score
replenishment score
```

### Price-move guard

Rapid midpoint movement can mechanically change which levels fall inside a
band. Separate:

```text
same-price state change
band membership change caused by midpoint movement
top-20 rank entry/exit
```

Do not count all band turnover as cancellation or replenishment.

### Crossed and locked diagnostics

Crossed books are invalid. A zero spread/locked book is also invalid under the
initial production contract unless Hyperliquid explicitly documents and
fixtures a valid locked state.

### BBO/L2 consistency

For nearest compatible source times:

```text
bbo_bid == l2_best_bid
bbo_ask == l2_best_ask
```

within exact decimal equality or a documented tick tolerance. Mismatches:

- Reduce alignment quality.
- Invalidate top-of-book transition features when persistent.
- Trigger protocol/collector diagnostics.
- Do not automatically invalidate deep state if the L2 snapshot itself is
  otherwise valid and calibration supports that mode.

### Outlier controls

Winsorization thresholds, robust z-score floors, and liquidity strata are fit
on training data only. Hard safety bounds may reject impossible values, but
must not encode outcome-tuned thresholds.

## Feature windows and alignment

Recommended windows:

```text
state: latest valid snapshot at or before evaluation_at
very_recent: 30 seconds
recent: 2 minutes
context: 10 minutes
bounce: bounce_start_at through evaluation_at, capped by configuration
baseline: trailing 24 hours and 7 days
```

The module should not require the entire bounce window for the core mask.
Long bounces can create excessive storage and regime mixing. Recommended:

```text
bounce_microstructure_window_start =
    max(
        bounce_start_at,
        evaluation_at - maximum_bounce_book_lookback
    )
```

Persist whether the bounce window was capped.

### Exact cutoff

The latest eligible snapshot is:

```text
max snapshot under ordering policy where
    source_time <= evaluation_at
    and availability rule for data_mode passes
```

A snapshot after the cutoff in the same millisecond or collector batch is
excluded according to the canonical ordering rule.

### Window coverage

For each window:

```text
coverage_ratio =
    eligible_covered_duration
    / requested_duration

largest_gap_seconds
gap_count
valid_snapshot_count
median_interarrival_ms
p95_interarrival_ms
```

State-only availability and path availability are separate:

```text
state_available =
    latest valid snapshot fresh enough

path_available_W =
    coverage_ratio_W >= threshold
    and largest_gap_seconds_W <= threshold
    and valid_transition_count_W >= threshold
```

### Baseline alignment

Trailing baselines:

- End strictly before the current scored window.
- Use the same source and feature mode.
- Use only point-in-time eligible rows.
- Exclude known invalid or stale intervals.
- Preserve missingness rather than filling with neutral values.

## Feature set

### Core state features

The initial core state mask includes:

```text
spread_bps
spread_ticks
microprice_displacement_bps
bid_depth_5bps
ask_depth_5bps
bid_depth_10bps
ask_depth_10bps
imbalance_5bps
imbalance_10bps
weighted_imbalance_5bps
weighted_imbalance_10bps
maximum_common_complete_band_bps
strategy_buy_slippage_bps
strategy_sell_slippage_bps
slippage_asymmetry
```

Only complete bands and complete strategy-size fills enter the core score.

### Temporal imbalance features

```text
imbalance_mean_30s
imbalance_mean_2m
imbalance_slope_2m
imbalance_sign_persistence_2m
imbalance_flip_count_2m
microprice_displacement_mean_30s
microprice_displacement_mean_2m
```

### Replenishment features

```text
bid_replenished_notional_2m
ask_replenished_notional_2m
bid_replenishment_intensity_2m
ask_replenishment_intensity_2m
replenishment_imbalance_2m
bid_replenishment_persistence_2m
ask_replenishment_persistence_2m
replenishment_event_count
replenishment_mode
```

### Wall features

```text
persistent_bid_wall_notional_2m
persistent_ask_wall_notional_2m
wall_imbalance_2m
nearest_persistent_bid_wall_distance_bps
nearest_persistent_ask_wall_distance_bps
largest_bid_wall_persistence_score
largest_ask_wall_persistence_score
bid_wall_pull_before_touch_rate
ask_wall_pull_before_touch_rate
bid_wall_flicker_rate
ask_wall_flicker_rate
wall_credibility
```

### Liquidity and fragility features

```text
depth_asymmetry_10bps
depth_asymmetry_25bps
buy_fill_fraction
sell_fill_fraction
buy_slippage_bps
sell_slippage_bps
slippage_difference_bps
slippage_asymmetry
spread_percentile
depth_percentile
book_exhaustion_side
```

### Quality features

```text
state_age_ms
coverage_30s
coverage_2m
largest_gap_2m
snapshot_count_2m
transition_count_2m
complete_band_count
truncated_band_count
bbo_l2_alignment_rate
invalid_snapshot_rate
source_time_regression_count
trade_book_alignment_quality
```

Quality features may determine availability and confidence. They must not
become accidental directional alpha unless explicitly calibrated and
interpreted.

## State classification

Recommended descriptive states:

```text
ask_pressure_persistent
bid_support_persistent
downside_fragile
upside_fragile
two_sided_deep
two_sided_thin
mixed_microstructure
transient_imbalance
insufficient_path
stale_or_invalid
```

An initial rule layer may create explanations, but production odds come from
walk-forward calibration.

Examples:

### `ask_pressure_persistent`

```text
imbalance_mean_2m < negative threshold
and ask_wall_persistence > threshold
and ask_replenishment_persistence > threshold
and path coverage passes
```

### `bid_support_persistent`

```text
imbalance_mean_2m > positive threshold
and bid_wall_persistence > threshold
and bid_replenishment_persistence > threshold
and path coverage passes
```

### `downside_fragile`

```text
sell_slippage_bps materially exceeds buy_slippage_bps
and bid depth is below its prior baseline
and sell fill is complete or censored in an explicitly supported direction
```

### `upside_fragile`

```text
buy_slippage_bps materially exceeds sell_slippage_bps
and ask depth is below its prior baseline
```

### `transient_imbalance`

```text
absolute latest imbalance is high
but persistence is low or flip count is high
```

Transient imbalance should usually reduce reliability rather than create a
large directional score.

## Initial failure-score model

Define normalized features where positive values indicate the named
phenomenon:

```text
ask_imbalance_pressure =
    -normalized_persistent_book_imbalance

ask_replenishment_pressure =
    -normalized_replenishment_imbalance

ask_wall_pressure =
    -normalized_wall_imbalance

downside_fragility =
    normalized_slippage_asymmetry

positive_microprice_pressure =
    normalized_microprice_displacement

spread_stress =
    normalized_spread
```

An interpretable provisional score:

```text
raw_failure_signal =
      w_imbalance * ask_imbalance_pressure
    + w_replenishment * ask_replenishment_pressure
    + w_walls * ask_wall_pressure
    + w_fragility * downside_fragility
    - w_microprice * positive_microprice_pressure
```

Spread stress is initially a reliability modifier, not a directional term:

```text
failure_score =
    tanh(raw_failure_signal)
```

Recommended initial research weights:

```text
w_imbalance     = 0.30
w_replenishment = 0.20
w_walls         = 0.20
w_fragility     = 0.20
w_microprice    = 0.10
```

These weights are transparent starting values only. They must not change
production probability until trained and validated out of sample.

### Feature masks

Recommended masks:

```text
state_core_v1
state_temporal_v1
state_temporal_walls_v1
state_temporal_replenishment_v1
full_trade_assisted_v1
archive_state_temporal_v1
```

Each mask requires its own compatible calibration. Missing path features must
not be set to zero and passed to the full model.

### Driver selection

Build drivers from signed normalized contributions:

```text
contribution_i =
    effective_weight_i * normalized_feature_i
```

For positive `failure_score`, select up to three largest positive
contributions. For negative `failure_score`, select up to three largest
negative contributions and phrase them as hold-or-pump evidence.

Contradictions are the largest contributions in the opposite direction.
Driver text is deterministic and generated from raw persisted metrics, not
rounded UI values.

## Evaluation sequence

For one setup:

1. Resolve canonical instrument identity as known at `evaluation_at`.
2. Resolve the exact data mode, source mode, and feature version.
3. Load the latest eligible validated L2 snapshot.
4. Verify state freshness.
5. Verify BBO/L2 consistency when BBO exists.
6. Compute midpoint, spread, microprice, and complete depth bands.
7. Simulate strategy-sized and configured-bucket slippage.
8. Load the required covered window.
9. Compute time-weighted imbalance and microprice features.
10. Build eligible local transitions without crossing gaps.
11. Compute snapshot-only or compatible trade-assisted replenishment.
12. Detect and score wall episodes.
13. Resolve prior-only normalizers.
14. Assign the exact feature mask.
15. Apply quality gates.
16. Compute and persist the raw feature snapshot.
17. Resolve a calibration artifact as of `calibration_as_of` matching every
    required version and mode.
18. Produce one `EvidenceFinding`.
19. Return neutral odds when calibration is absent, provisional, stale, or
    incompatible.

The evaluator should consume an existing immutable feature snapshot whenever
one exists. Feature construction may be a separate deterministic service or
repository operation.

## Standard `EvidenceFinding`

Example:

```json
{
  "module_id": "hyperliquid.order_book.v1",
  "module_name": "Hyperliquid Order-Book Liquidity and Imbalance",
  "status": "available",
  "evaluated_at": "2026-06-24T12:00:00Z",
  "subject": "SOL",
  "verdict": "bounce_failure",
  "failure_score": 0.55,
  "reliability": 0.72,
  "freshness": 0.96,
  "confidence": 0.69,
  "calibration_status": "walk_forward_calibrated",
  "log_likelihood_ratio": 0.24,
  "odds_multiplier": 1.27,
  "sample_size": 286,
  "metrics": {
    "book_state": "ask_pressure_persistent",
    "latest_snapshot_time": "2026-06-24T11:59:59.800Z",
    "state_age_ms": 200,
    "best_bid": 145.20,
    "best_ask": 145.22,
    "mid": 145.21,
    "spread_bps": 1.38,
    "microprice": 145.206,
    "microprice_displacement_bps": -0.28,
    "bid_depth_5bps": 412000.0,
    "ask_depth_5bps": 691000.0,
    "bid_depth_10bps": 803000.0,
    "ask_depth_10bps": 1325000.0,
    "imbalance_5bps": -0.253,
    "imbalance_10bps": -0.245,
    "weighted_imbalance_10bps": -0.271,
    "imbalance_mean_30s": -0.231,
    "imbalance_mean_2m": -0.198,
    "imbalance_sign_persistence_2m": 0.84,
    "imbalance_flip_count_2m": 2,
    "bid_replenishment_intensity_2m": 0.38,
    "ask_replenishment_intensity_2m": 0.91,
    "replenishment_imbalance_2m": -0.411,
    "replenishment_mode": "trade_assisted",
    "persistent_bid_wall_notional_2m": 218000.0,
    "persistent_ask_wall_notional_2m": 604000.0,
    "wall_imbalance_2m": -0.470,
    "nearest_persistent_ask_wall_distance_bps": 8.2,
    "largest_ask_wall_persistence_score": 0.82,
    "buy_slippage_bps": 3.4,
    "sell_slippage_bps": 7.8,
    "slippage_difference_bps": 4.4,
    "slippage_asymmetry": 0.393,
    "strategy_order_notional": 25000.0,
    "buy_fill_fraction": 1.0,
    "sell_fill_fraction": 1.0,
    "maximum_common_complete_band_bps": 25,
    "source_mode": "live_ws_full_precision",
    "data_mode": "live_as_known"
  },
  "summary": "SOL shows persistent ask-side liquidity and replenishment while the visible bid book implies materially higher sell slippage.",
  "drivers": [
    "The normalized 10 bps depth imbalance was -24.5%, with ask-heavy conditions present for 84% of the last two minutes",
    "Ask replenishment intensity was 0.91 versus 0.38 on bids",
    "A persistent ask wall remained 8.2 bps above midpoint while modeled sell slippage exceeded buy slippage by 4.4 bps"
  ],
  "contradictions": [
    "The nearest 5 bps still contained $412k of visible bid depth"
  ],
  "missing": [],
  "data_quality": {
    "state_coverage": 1.0,
    "path_coverage_30s": 1.0,
    "path_coverage_2m": 0.995,
    "largest_gap_seconds_2m": 0.7,
    "valid_snapshot_count_2m": 219,
    "valid_transition_count_2m": 218,
    "invalid_snapshot_rate_2m": 0.0,
    "bbo_l2_alignment_rate": 0.99,
    "complete_band_count": 3,
    "truncated_band_count": 2,
    "replenishment_event_count": 34,
    "trade_book_alignment_quality": 0.93,
    "wall_credibility": 0.81,
    "stale_seconds": 0.2,
    "missing_features": []
  },
  "module_version": "1.0.0",
  "feature_version": "ob-full-v1",
  "collection_version": "hl-ws-full-precision-v1",
  "snapshot_ordering_version": "source-receipt-ordinal-v1",
  "depth_band_version": "mid-bps-5-10-25-50-100-v1",
  "replenishment_version": "trade-assisted-same-price-v1",
  "wall_version": "robust-zone-persistence-v1",
  "slippage_version": "visible-vwap-censored-v1",
  "feature_mask": "full_trade_assisted_v1",
  "calibration_version": "order-book-cal-2026-06"
}
```

### Finding field contract

| Field | Required | Contract |
| --- | --- | --- |
| `module_id` | yes | Stable registry key |
| `module_name` | yes | Human-readable name |
| `status` | yes | `available`, `partial`, `unavailable`, or `error` |
| `evaluated_at` | yes | UTC evidence cutoff |
| `subject` | yes | Canonical Hyperliquid coin |
| `verdict` | yes | `bounce_failure`, `hold_or_pump`, or `neutral` |
| `failure_score` | yes | Directional value in `[-1, 1]` |
| `reliability` | yes | Calibration reliability in `[0, 1]` |
| `freshness` | yes | Freshness factor in `[0, 1]` |
| `confidence` | yes | Explanatory trust in `[0, 1]` |
| `calibration_status` | yes | Artifact state |
| `log_likelihood_ratio` | yes | Effective bounded odds contribution |
| `odds_multiplier` | yes | Exactly `exp(log_likelihood_ratio)` |
| `sample_size` | yes | Matching calibration sample size or `0` |
| `metrics` | yes | Raw machine metrics and states |
| `summary` | yes | Deterministic one-sentence explanation |
| `drivers` | yes | Zero or more supporting observations |
| `contradictions` | yes | Zero or more opposing observations |
| `missing` | yes | Machine-readable missing reason codes |
| `data_quality` | yes | Freshness, coverage, gaps, truncation, alignment |
| version fields | yes | Module, feature, collection, formulas, mask, calibration |

Allowed calibration states:

```text
walk_forward_calibrated
provisional
stale_calibration
unsupported_feature_mask
not_applicable
```

`failure_score`, `confidence`, and final probability are distinct:

- `failure_score` describes module direction.
- `log_likelihood_ratio` is the calibrated odds contribution.
- `confidence` summarizes data and calibration quality.
- Final failure probability belongs to the rating engine.

## Missing, partial, stale, and failed data

Allowed statuses:

```text
available
partial
unavailable
error
```

### Recommended status behavior

| Condition | Status | Directional metrics | Odds contribution |
| --- | --- | --- | --- |
| Module disabled or not registered | no finding or engine-standard unavailable | none | neutral |
| No L2 snapshot before cutoff | `unavailable` | none | neutral |
| Latest L2 snapshot hard stale | `unavailable` | optional stale display | neutral |
| Crossed/malformed latest book | `unavailable` | diagnostics only | neutral |
| One-sided book | `unavailable` | optional raw side | neutral unless separately calibrated |
| Fresh state, no path coverage | `partial` | state metrics | matching state-only calibration |
| Fresh state and imbalance path, no replenishment/walls | `partial` | core temporal metrics | matching mask only |
| Full snapshot path, no trades | `available` or `partial` | snapshot replenishment proxy | matching snapshot-only calibration |
| Full compatible trade-assisted path | `available` | full metrics | matching calibration |
| Wide bands truncated, core bands complete | `available` or `partial` | complete core bands | matching mask |
| Strategy size exceeds visible book | `partial` | censored fill diagnostics | only dedicated censored calibration |
| BBO missing but L2 fresh | `available` or `partial` | L2 features | matching no-BBO mask if required |
| BBO quiet and L2 confirms unchanged top | `available` or `partial` | normal L2 features | matching mask |
| Valid features, no production calibration | `available` or `partial` | visible | neutral |
| Unexpected internal exception | `error` | none or diagnostics | neutral |

Unavailable and error findings return:

```text
failure_score = 0
reliability = 0
log_likelihood_ratio = 0
odds_multiplier = 1
sample_size = 0
```

For provisional or unsupported calibration, directional metrics and
`failure_score` may remain visible, but:

```text
log_likelihood_ratio = 0
odds_multiplier = 1
```

### Freshness policy

Recommended initial defaults:

```text
fresh_state_seconds:            2
degraded_state_seconds:         5
hard_stale_state_seconds:      10
maximum_transition_gap_seconds: 3
minimum_path_coverage_30s:    0.98
minimum_path_coverage_2m:     0.98
maximum_largest_gap_2m_seconds: 3
```

These are starting operational values and must be validated against observed
Hyperliquid delivery. They are configuration and feature-version inputs.

Freshness:

```text
state_age =
    evaluation_at - latest_eligible_source_time
```

Recommended factor:

```text
freshness = 1
    when state_age <= fresh_state_seconds

freshness = linear decay from 1 to 0
    when fresh_state_seconds < state_age <= hard_stale_state_seconds

freshness = 0
    when state_age > hard_stale_state_seconds
```

A hard-stale state is unavailable, not merely low confidence.

Do not calculate BBO staleness from time since the last BBO change alone.
Use connection coverage and L2 confirmation.

### Missing reason codes

Required codes include:

```text
module_disabled
instrument_mapping_missing
instrument_mapping_ambiguous
metadata_snapshot_missing
subscription_missing
subscription_ack_missing
l2_snapshot_missing
l2_snapshot_stale
l2_snapshot_invalid
one_sided_book
crossed_book
best_bid_missing
best_ask_missing
midpoint_invalid
bbo_missing
bbo_l2_mismatch
connection_gap
path_coverage_low
largest_gap_too_large
valid_snapshot_count_low
valid_transition_count_low
source_time_regression
storage_durability_unknown
writer_overflow
band_5bps_incomplete
band_10bps_incomplete
band_25bps_incomplete
requested_band_truncated
strategy_order_size_missing
strategy_buy_fill_censored
strategy_sell_fill_censored
slippage_unavailable
replenishment_events_low
replenishment_horizon_incomplete
trade_stream_missing
trade_book_alignment_low
wall_history_insufficient
wall_episodes_low
wall_truncation_ambiguous
baseline_history_insufficient
normalizer_missing
unsupported_source_mode
unsupported_data_mode
unsupported_feature_mask
calibration_missing
calibration_version_mismatch
calibration_stale
internal_error
```

Unavailable metrics use JSON `null`, not synthetic zero. Empty visible depth is
different from unknown depth beyond the returned top 20.

### Example state-only partial finding

```json
{
  "module_id": "hyperliquid.order_book.v1",
  "module_name": "Hyperliquid Order-Book Liquidity and Imbalance",
  "status": "partial",
  "evaluated_at": "2026-06-24T12:00:00Z",
  "subject": "SOL",
  "verdict": "neutral",
  "failure_score": 0.18,
  "reliability": 0,
  "freshness": 0.98,
  "confidence": 0,
  "calibration_status": "unsupported_feature_mask",
  "log_likelihood_ratio": 0,
  "odds_multiplier": 1,
  "sample_size": 0,
  "metrics": {
    "book_state": "insufficient_path",
    "spread_bps": 1.4,
    "imbalance_10bps": -0.16,
    "replenishment_imbalance_2m": null,
    "wall_imbalance_2m": null,
    "source_mode": "live_ws_full_precision"
  },
  "summary": "The current book is ask-heavy, but recent collection coverage is insufficient for calibrated path evidence.",
  "drivers": [
    "Visible ask depth exceeded bid depth within 10 bps"
  ],
  "contradictions": [],
  "missing": [
    "path_coverage_low",
    "unsupported_feature_mask"
  ],
  "data_quality": {
    "state_coverage": 1.0,
    "path_coverage_2m": 0.41,
    "largest_gap_seconds_2m": 37.2,
    "stale_seconds": 0.2,
    "missing_features": [
      "replenishment_imbalance_2m",
      "wall_imbalance_2m"
    ]
  },
  "module_version": "1.0.0",
  "feature_version": "ob-full-v1",
  "collection_version": "hl-ws-full-precision-v1",
  "snapshot_ordering_version": "source-receipt-ordinal-v1",
  "depth_band_version": "mid-bps-5-10-25-50-100-v1",
  "replenishment_version": "snapshot-recovery-v1",
  "wall_version": "robust-zone-persistence-v1",
  "slippage_version": "visible-vwap-censored-v1",
  "feature_mask": "state_core_v1",
  "calibration_version": null
}
```

## Data quality, reliability, and confidence

### State quality

```text
state_quality =
    validity
    * two_sided_quality
    * freshness
    * core_band_completeness
    * bbo_alignment_quality
```

### Path quality

```text
path_quality =
    minimum_required_window_coverage
    * transition_quality
    * ordering_quality
    * durability_quality
```

### Wall quality

```text
wall_quality =
    wall_history_quality
    * episode_count_quality
    * continuity_quality
    * truncation_quality
    * wall_credibility
```

### Replenishment quality

```text
replenishment_quality =
    event_count_quality
    * horizon_completion_quality
    * continuity_quality
    * trade_alignment_quality_if_used
```

### Slippage quality

```text
slippage_quality =
    min(buy_fill_quality, sell_fill_quality)
    * band_completeness_quality
    * state_freshness
```

### Overall data quality

For the active feature mask:

```text
data_quality =
    weighted_geometric_mean(
        required_quality_components
    )
```

Do not include a missing optional family in the denominator for a mask that
does not require it.

### Reliability

`reliability` is calibration support:

```text
reliability =
    calibration_reliability
    * fold_stability
    * liquidity_stratum_support
    * source_mode_support
```

### Confidence

```text
confidence =
    data_quality
    * freshness
    * reliability
    * feature_stability
```

The exact composition is versioned. Confidence is not probability and cannot
replace the final failure probability.

## Calibration and odds conversion

### Central outcome

Use the central setup outcome definition. This module must not invent a label
optimized for a visually attractive book pattern.

An initial short-setup outcome may be:

```text
failure:
    the short reaches +2R before stop, invalidation, or holding-window expiry

hold:
    stop or invalidation occurs before +2R
```

Entry, stop, target, fees, realized slippage, holding window, and tie-breaking
come from the versioned central evaluator.

### Calibration row

Each setup row contains:

- Setup ID and strategy version
- Exact `evaluation_at`
- Exact `feature_freeze_at`
- Instrument and metadata snapshot
- Data mode and source mode
- Latest source snapshot ID
- Required window and coverage
- Raw feature values
- Feature mask and all formula versions
- Raw `failure_score`
- Missing and quality states
- Point-in-time liquidity stratum
- Central outcome and outcome end time
- Market regime
- Whether its feature and outcome windows overlap other setups

Keep unavailable and partial rows. Dropping them creates coverage and
survivorship bias.

### Walk-forward procedure

1. Detect setups using information available at each historical decision time.
2. Freeze each book feature snapshot at the exact cutoff.
3. Split chronologically.
4. Purge training observations whose outcome or microstructure windows overlap
   validation boundaries.
5. Apply an embargo appropriate to the maximum feature/outcome horizon.
6. Fit robust baselines, normalizers, wall thresholds, and score weights on
   training folds only.
7. Produce untouched validation scores.
8. Fit conservative score-to-probability or score-to-LLR mappings using
   training predictions only.
9. Concatenate out-of-sample predictions.
10. Evaluate calibration, lift, monotonicity, coverage, and stability.
11. Freeze all choices before the final holdout.

Use expanding or rolling chronological folds, never random row splits.
Cluster or purge:

- Same-coin setups with overlapping book windows.
- Setups sharing one market-wide shock.
- Repeated snapshots from the same wall episode.
- Related HIP-3 or spot/perp instruments when dependence is material.

### Required calibration modes

Separate artifacts are required when any of these differ:

```text
live WebSocket versus official archive
live_as_known versus event_time_complete
full precision versus nSigFigs aggregation
WebSocket-only versus mixed REST state
state-only versus temporal imbalance
snapshot-only versus trade-assisted replenishment
complete versus censored slippage
wall formula version
depth-band version
strategy order-size policy
instrument type
perp dex
strategy version
outcome version
liquidity stratum policy
```

Do not reuse calibration after changing band boundaries, wall thresholds,
transition ordering, stale limits, replenishment horizon, or source
availability semantics.

### Liquidity stratification

Order-book behavior is highly scale-dependent. At minimum report and test:

```text
high liquidity
medium liquidity
low liquidity
newly listed or sparse
```

Strata use lagged point-in-time notional volume, open interest, spread, and
book depth. A global partially pooled model is preferred to unstable
coin-specific models.

Use hierarchical shrinkage or explicit pooling:

```text
global effect
    + liquidity-band deviation
    + optional instrument-class deviation
```

Small strata shrink toward global/base odds.

### Odds conversion

For calibrated conditional failure probability:

```text
module_odds =
    p_failure_given_features
    / (1 - p_failure_given_features)

base_odds =
    base_failure_rate
    / (1 - base_failure_rate)

raw_odds_multiplier =
    module_odds / base_odds

raw_log_likelihood_ratio =
    ln(raw_odds_multiplier)
```

Apply conservative shrinkage and a module cap:

```text
effective_log_likelihood_ratio =
    clamp(
        raw_log_likelihood_ratio
        * calibration_reliability
        * data_quality,
        -maximum_log_likelihood_impact,
        maximum_log_likelihood_impact
    )

odds_multiplier =
    exp(effective_log_likelihood_ratio)
```

Quality and reliability discounting must happen exactly once. If the shared
rating engine owns the discount, the module passes the calibrated raw LLR and
the engine writes the effective LLR. If the module owns it, the rating engine
must not multiply it again. Persist or expose raw and effective values
separately whenever both exist.

Recommended initial cap:

```text
maximum_log_likelihood_impact = 0.60
```

The rating engine additionally applies the `microstructure` correlation-group
cap. If trade-flow features and order-book features remain dependent across
groups, combined-model ablation must detect and limit double counting.

If calibration is insufficient:

```text
calibration_status = "provisional"
log_likelihood_ratio = 0
odds_multiplier = 1
```

### Minimum production gates

Recommended gates:

- Matching feature, source, data, strategy, and outcome versions
- Minimum raw and effective out-of-sample sample sizes
- Adequate coverage across liquidity bands
- Stable sign/order across walk-forward folds
- No material Brier or log-loss degradation
- Controlled expected calibration error
- No extreme bucket based on small counts
- Stable results after excluding the largest market event clusters
- Incremental value beyond spread-only and depth-only baselines
- Incremental value beyond module 02 where trade-assisted features are used
- Final holdout untouched during design

### Required calibration reporting

Report:

- Eligible setups
- Available, partial, unavailable, and error counts
- Coverage rate by reason
- Failure base rate
- Brier score
- Log loss
- Expected calibration error
- Reliability table by predicted-probability bucket
- Failure rate by failure-score quintile
- Odds lift over strategy base rate
- Confidence intervals
- Raw and effective sample size
- Stability across folds
- Results by coin and liquidity band
- Results by spread regime
- Results by volatility regime
- Results by source/data mode
- Results by feature mask
- Results with and without suspected low-credibility walls
- Results with and without trade-assisted replenishment
- Combined performance after microstructure group cap

A compelling heatmap or one successful wall episode is not calibration.

## Leakage prevention

The implementation must enforce:

- `snapshot.source_time <= evaluation_at`.
- `snapshot.received_at <= feature_freeze_at` in `live_as_known`.
- BBO and trades obey the same mode-specific availability rules.
- No transition uses a later snapshot beyond `evaluation_at`.
- No replenishment confirmation horizon crosses `evaluation_at`.
- No wall lifetime extends beyond `evaluation_at`.
- Right-censored walls are not relabeled using later behavior.
- Baselines end strictly before the scored window.
- Current evaluation observations do not enter their own robust baseline.
- Training normalizers do not use validation/test rows.
- Wall thresholds do not use the final holdout.
- Strategy order size is frozen before observing the book outcome.
- Setup anchors come from frozen `EvidenceContext`.
- Historical instrument identity comes from point-in-time metadata.
- Current tick size or current symbol mapping cannot rewrite historical rows.
- Archive publication timing is represented by data mode.
- Gaps are not filled with repeated snapshots beyond the carry cap.
- Missing deeper levels are not filled with zero.
- Future outcomes are unavailable to feature code.
- Calibration artifact selection is bounded by `calibration_as_of`.
- Setup/outcome overlap is purged at fold boundaries.

Required invariance:

> Appending snapshots, BBO changes, trades, metadata, or calibrations after the
> historical cutoffs must not change the canonical serialized finding.

> Adding a late-arriving pre-cutoff snapshot after `feature_freeze_at` must not
> change a frozen `live_as_known` finding.

> A wall that disappears after `evaluation_at` must remain right-censored in
> the earlier finding.

> An archive downloaded later must not silently replace a live-as-known gap.

## Tests

### Protocol and parser tests

- Parse recorded `l2Book` subscription acknowledgements.
- Parse recorded `bbo` acknowledgements.
- Parse a normal two-sided L2 snapshot.
- Parse an empty bid side.
- Parse an empty ask side.
- Preserve canonical HIP-3 coin names.
- Preserve canonical spot `@index` identity.
- Parse decimal prices and sizes without float coercion.
- Parse `n` as integer.
- Preserve unknown added fields.
- Reject missing `coin`.
- Reject missing or invalid `time`.
- Reject malformed `levels`.
- Reject negative or zero price.
- Reject negative size.
- Reject non-integer `n`.
- Reject duplicate full-precision prices on one side.
- Reject unsorted bids.
- Reject unsorted asks.
- Reject crossed books.
- Reject more than 20 source levels per side unless a documented protocol
  version changes the contract.
- Reject payload coin/subscription mismatch.
- Pin first array as bids and second as asks.

### Snapshot semantics tests

- A new snapshot replaces returned state.
- Zero-size deletion logic is never applied.
- Same price with changed size creates a local visible-size delta.
- A missing prior price is classified as entered returned book.
- A missing current price is classified as exited returned book.
- Exiting the top 20 is not labeled cancellation.
- Entering the top 20 is not labeled new order.
- Different payloads with the same source millisecond are both retained.
- Exact duplicate payload replay is idempotent.
- Source-time regression invalidates ambiguous transitions.
- Reconnect invalidates the boundary transition.
- First post-reconnect snapshot restores state availability.
- Path windows remain partial until post-gap coverage passes.

### BBO tests

- Parse bid and ask BBO.
- Parse null bid or null ask.
- BBO silence does not mark data stale when L2 remains healthy.
- BBO/L2 exact match passes.
- Temporary timestamp-skew mismatch is aligned within tolerance.
- Persistent mismatch reduces quality and alerts.
- BBO cannot satisfy depth-band requirements.
- L2 remains canonical for slippage.

### Depth-band formula tests

- Exact 5/10/25/50/100 bps boundaries.
- Boundary levels are included.
- Bid and ask formulas are symmetric.
- Base depth sums correctly.
- Notional depth sums exactly.
- Fewer than 20 levels marks reachable bands complete.
- Twenty levels crossing a band edge marks that band complete.
- Twenty levels remaining inside a band marks it truncated.
- Truncated depth is retained as a lower bound.
- Truncated side cannot enter symmetric imbalance.
- Maximum common complete band is correct.
- Distance weights are correct.
- Weighted depth excludes ineligible unknown tails.
- Midpoint movement changes band membership without creating false local
  adds/cancels.

### Spread and microprice tests

- Midpoint and spread absolute.
- Spread bps.
- Spread ticks with valid metadata.
- Invalid tick metadata.
- Microprice with bid-heavy touch lies above midpoint.
- Microprice with ask-heavy touch lies below midpoint.
- Equal best sizes produce midpoint.
- Zero denominator produces null.
- One-sided book produces null reference metrics.

### Imbalance tests

- Top imbalance bounds.
- Banded imbalance bounds.
- Weighted imbalance bounds.
- Zero denominator returns null.
- Bid-heavy book is positive.
- Ask-heavy book is negative.
- Null bands are not treated as zero.
- Multi-band consistency.
- Near-versus-far shape.
- Time-weighted mean with irregular intervals.
- Carry-duration cap creates uncovered time.
- Sign deadband.
- Persistence duration share.
- Flip count.
- Slope.
- Shock baseline excludes current window.

### Slippage tests

- One-level complete buy.
- Multi-level complete buy.
- One-level complete sell.
- Multi-level complete sell.
- Buy VWAP and midpoint slippage.
- Sell VWAP and midpoint slippage.
- Touch-relative slippage.
- Exact partial level consumption.
- Quote-sized request.
- Base-sized request.
- Insufficient ask book returns censored buy.
- Insufficient bid book returns censored sell.
- Censored slippage is null, not final-level extrapolation.
- Fill fraction and levels consumed.
- Buy/sell same-notional comparison.
- Slippage asymmetry sign.
- Strategy notional frozen before evaluation.
- Decimal arithmetic produces stable results.

### Replenishment tests

- Visible size increase at same price.
- Visible size decrease at same price.
- Recovery within confirmation horizon.
- No recovery.
- Partial recovery.
- Repeated depletion and recovery.
- Confirmation horizon crossing cutoff is right-censored.
- Gap inside the recovery horizon invalidates the event.
- Snapshot-only mode uses visible recovery naming.
- Buy trades align to asks.
- Sell trades align to bids.
- Trade-assisted expected residual formula.
- New visible size above expected residual becomes estimated replenishment.
- Trade side version mismatch disables trade assistance.
- Trade/book source-time mismatch reduces quality.
- Top-20 exit remains ambiguous.
- Minimum event and notional gates.
- Replenishment imbalance sign.

### Wall tests

- Candidate local share threshold.
- Candidate historical robust-z threshold.
- Distance-bucket baseline.
- Exact-price identity.
- Optional zone identity.
- Duration and occupancy under irregular snapshots.
- Uncovered time excluded from denominator.
- Persistent wall.
- Flickering wall.
- Pulled-before-touch wall with continuous coverage.
- Disappearance during a gap is unclassified.
- Disappearance after trading through can be executed-through.
- Top-20 rank exit is truncation ambiguous.
- Reappearance at same price.
- Reappearance nearby.
- Migration toward touch.
- Migration away from touch.
- Wall right-censored at evaluation cutoff.
- Single-order wall is a concentration diagnostic only.
- Wall persistence score factor bounds.
- Side aggregate and wall imbalance.

### Spoof/noise safeguard tests

- One-snapshot large level cannot become persistent evidence.
- High flicker reduces credibility.
- Repeated pull-before-touch reduces credibility.
- Execution-supported replenishment increases credibility under the configured
  version.
- Rapid midpoint move does not create false cancellation counts.
- Large but distant wall receives lower proximity weight.
- One anomalous imbalance snapshot has capped window influence.
- Median/trimmed aggregation resists one extreme observation.
- Low observation count returns partial rather than extreme evidence.
- No output string accuses a participant of spoofing.

### Freshness, gap, and missing-data tests

- Fresh snapshot.
- Degraded snapshot.
- Hard-stale snapshot.
- Collector disconnected.
- Collector connected but subscription unacknowledged.
- Writer queue overflow.
- Storage failure.
- Parser protocol change.
- Gap fully inside 30-second window.
- Gap at window boundary.
- Gap before latest fresh snapshot.
- State available while path unavailable.
- Missing BBO with valid L2.
- Quiet BBO with unchanged L2.
- Missing strategy order size.
- Core bands complete but wider bands truncated.
- Strategy-size fill censored.
- Missing wall baseline.
- Missing trade stream.
- Trade alignment below threshold.

### Behavioral tests

Use deterministic synthetic books:

- Persistent ask imbalance plus ask replenishment increases failure score.
- Persistent bid imbalance plus bid replenishment decreases failure score.
- Ask wall with repeated execution-backed replenishment strengthens failure
  evidence.
- Large ask wall that flickers before touch has limited influence.
- Thin bids and higher sell slippage increase downside-fragility evidence.
- Thin asks and higher buy slippage increase hold/pump or squeeze evidence.
- Deep two-sided book with low imbalance is near neutral.
- Static final ask-heavy snapshot after a bid-heavy two-minute path is mixed,
  not automatically extreme.
- Conflicting wall and slippage features populate contradictions.
- Wide spread lowers confidence without forcing direction.
- Low-liquidity censored book returns partial or unavailable according to mask.

### Leakage tests

- Future L2 snapshots do not change earlier findings.
- Future BBO changes do not change earlier findings.
- Future trades do not change earlier replenishment.
- A snapshot after cutoff in the same collector batch is excluded.
- Late-arriving pre-cutoff snapshot is excluded from frozen live-as-known mode.
- Wall disappearance after cutoff does not reclassify earlier wall.
- Replenishment confirmation never reads beyond cutoff.
- Current window does not enter its own baseline.
- Validation rows do not affect training normalizers.
- Current metadata does not alter historical instrument identity.
- Current tick size does not alter historical spread ticks.
- Archive-complete and live-as-known modes cannot share calibration silently.
- Future calibration publication does not change historical artifact
  selection.
- Later outcomes do not change features.

### Contract and resilience tests

- Output validates against shared `EvidenceFinding`.
- `odds_multiplier == exp(log_likelihood_ratio)`.
- Available, partial, unavailable, and error statuses serialize.
- Unsupported masks produce neutral odds.
- Provisional calibration produces neutral odds.
- Calibration mismatch produces neutral odds.
- Module exception is isolated from the rating engine.
- Disabled module is not instantiated.
- Missing storage tables do not break startup when disabled.
- Removing the module yields the same rating result as disabling it.
- Correlation group is exactly `microstructure`.
- The module never returns final engine probability.

### Integration tests

- Record and replay real Hyperliquid L2 fixtures.
- Record and replay real BBO fixtures.
- Reconnect and resubscribe multiple instruments.
- Prevent duplicate subscriptions after reconnect.
- Persist raw snapshots and normalized levels.
- Rebuild transitions deterministically.
- Compare REST and nearest WebSocket snapshot without merging modes.
- Parse a small official archive L2 fixture.
- Persist and retrieve a frozen feature snapshot.
- Evaluate entirely from local storage with network disabled.
- Join compatible module 02 trades for replenishment.
- Expose finding JSON through the shared evidence API.
- Render a historical UI card from the frozen finding without live fetches.

### Performance and soak tests

- Sustain peak observed snapshot rate with configured universe.
- Keep writer queue below high watermark under normal load.
- Reconnect repeatedly within rate limits.
- Run at least 24 hours without transition drift.
- Verify bounded memory under slow storage.
- Verify raw partition rotation and compaction.
- Rebuild one day for a high-volume coin within the operational target.
- Query a setup window within the UI latency target.
- Verify decimal calculations do not become the dominant bottleneck.

## Operations

### Recommended commands

Suggested CLI surfaces:

```text
qualla collect-hl-order-books
qualla collect-hl-order-books --coins SOL,BTC --with-bbo
qualla snapshot-hl-order-book --coin SOL
qualla audit-hl-order-book-gaps
qualla audit-hl-order-book-gaps --coin SOL
qualla rebuild-hl-order-book-transitions
qualla build-order-book-features
qualla backfill-hl-order-books-from-archive
qualla reconcile-hl-order-book-sources
qualla calibrate-order-book-evidence
qualla compact-hl-order-book-storage
```

Backfill and archive commands must require explicit:

```text
source_mode
data_mode
network
date range
instrument list
```

### Health metrics

Expose at minimum:

```text
websocket_connections_open
websocket_reconnects_total
subscriptions_requested
subscriptions_acknowledged
subscription_ack_latency_ms
l2_messages_total
bbo_messages_total
invalid_messages_total
duplicate_messages_total
source_time_regressions_total
crossed_books_total
one_sided_books_total
l2_interarrival_ms
l2_source_lag_ms
l2_receive_to_commit_ms
writer_queue_depth
writer_queue_high_watermark
storage_failures_total
open_coverage_gaps
gap_seconds_total
bbo_l2_mismatches_total
transition_invalid_total
feature_build_lag_seconds
raw_partition_bytes
```

Tag by network, subscription, coin, source mode, and collector host where
cardinality remains operationally safe.

### Alerts

Page or notify on:

- No valid L2 messages for an actively subscribed liquid coin beyond the hard
  threshold.
- Reconnect storm.
- Subscription acknowledgement failures.
- Writer queue near capacity.
- Any silent-drop attempt.
- Storage commit failures.
- Parser/protocol shape change.
- Sustained crossed-book rate.
- Sustained BBO/L2 mismatch.
- Large source-time regressions.
- Feature builder lag beyond the rating SLA.
- Disk/partition capacity risk.

Lower-severity alerts:

- Rising truncated-band share.
- Falling path coverage.
- Elevated wall flicker across the universe.
- Archive gaps.
- Calibration coverage drift.

### Runbooks

#### Reconnect storm

1. Confirm Hyperliquid endpoint health.
2. Check close codes and local network errors.
3. Verify connection and subscription rate limits.
4. Ensure backoff/jitter is active.
5. Confirm duplicate subscriptions are not multiplying.
6. Keep gaps open until fresh snapshots commit.
7. Do not backfill transitions with repeated states.

#### Parser change

1. Preserve raw payloads.
2. Quarantine unknown shapes.
3. Disable directional output for affected subscriptions.
4. Update fixtures and parser version.
5. Reprocess raw messages into a new normalized version.
6. Rebuild features and recalibrate if semantics changed.

#### Storage backlog

1. Inspect queue depth and commit latency.
2. Stop adding optional subscriptions before dropping required data.
3. Mark coverage degraded if durability is uncertain.
4. Rotate/compact partitions.
5. Recover from raw durable logs if available.
6. Do not mark the interval covered until reconciliation passes.

#### Archive backfill

1. Record exact official archive object path and retrieval time.
2. Validate decompression and schema.
3. Store source hashes.
4. Detect missing hours and coins.
5. Keep `archive` transport distinct.
6. Rebuild only archive-compatible feature modes.
7. Never rewrite frozen live-as-known snapshots.

### Retention

Recommended policy:

- Keep raw payload envelopes long enough for parser reprocessing and audits.
- Keep normalized snapshot headers and levels for the full calibration
  horizon, compressed and partitioned.
- Keep coverage and gap ledgers indefinitely.
- Keep immutable feature snapshots and calibrations indefinitely.
- Derive optional 1-second or 5-second research aggregates for fast queries,
  but do not discard raw data until retention policy explicitly allows it.

Retention changes are operational policy and must not silently change
historical feature reproducibility.

### Capacity planning

Estimate storage from measured:

```text
snapshots per second
levels per snapshot
bytes per raw payload
bytes per normalized level
instrument count
retention days
compression ratio
```

Do not size production from one quiet-hour sample. Measure high-volatility
periods and reconnect bursts.

## UI and API

### Module card

The card should show:

- Verdict and descriptive book state
- Status
- Odds impact
- Confidence
- Calibration state and sample size
- Snapshot age
- Spread
- 5/10/25 bps bid and ask depth
- Imbalance and persistence
- Replenishment side and mode
- Nearest persistent bid/ask walls
- Strategy-size buy/sell slippage
- Drivers
- Contradictions
- Missing inputs
- Coverage, gaps, truncation, and source mode

Do not reduce the module to one red/green imbalance number.

### Recommended compact display

```text
Order Book · Ask pressure persistent
Failure evidence · x1.27 odds · 69% confidence

Spread                 1.4 bps
Depth within 10 bps    $803k bid / $1.33m ask
2m imbalance           -19.8% · persistent 84%
Replenishment          Ask-led · trade-assisted
Nearest ask wall       8.2 bps · persistence 0.82
$25k slippage          Buy 3.4 bps / Sell 7.8 bps
Freshness              0.2s · 99.5% path coverage
```

### Depth visualization

An optional visualization may show:

- Bid and ask depth bars by distance from midpoint.
- Persistent wall markers.
- Strategy order-size walk.
- Complete versus truncated edge.

The chart must:

- Use the frozen snapshot or frozen window.
- Label lower-bound/truncated depth.
- Avoid implying levels beyond the returned top 20 are empty.
- Distinguish observed wall persistence from a one-snapshot large level.

### Time-series drill-down

Optional:

```text
midpoint
spread
10 bps imbalance
microprice displacement
bid/ask replenishment intensity
wall episodes
coverage gaps
```

Historical views must read frozen source/feature data. They must not fetch the
current book for an old setup.

### Wall wording

Allowed:

```text
persistent ask wall
large visible ask level
ask liquidity pulled before touch
low-credibility flickering level
```

Avoid:

```text
spoof order
manipulator
guaranteed resistance
maker defending this price
```

### Missing and provisional display

State fresh, path missing:

```text
Current book available
Path evidence unavailable because the last two minutes contain a collection
gap. Neutral odds unless a state-only calibration is available.
```

Provisional:

```text
Observed ask-side pressure; not included in probability because this
microstructure feature mode lacks sufficient walk-forward calibration.
```

Truncated:

```text
Depth beyond 25 bps is a visible lower bound because the response reached the
20-level limit.
```

### Accessibility and formatting

- Do not rely on color alone.
- Pair positive/negative imbalance with `bid-heavy` or `ask-heavy`.
- Show exact side labels.
- Use bps for spread and slippage.
- Use compact currency notation with exact values in tooltips.
- Show fill fraction when slippage is censored.
- Show freshness in seconds.
- Show complete/truncated badges.
- Explain that visible liquidity can change or be canceled.
- Keep engine-level failure probability outside the module card header unless
  clearly labeled as the combined result.

### API

Expose through:

```http
GET /api/evidence/{setup_id}
```

Optional module endpoint:

```http
GET /api/evidence/{setup_id}/modules/hyperliquid.order_book.v1
```

Optional frozen diagnostics:

```http
GET /api/evidence/{setup_id}/modules/hyperliquid.order_book.v1/depth
GET /api/evidence/{setup_id}/modules/hyperliquid.order_book.v1/timeline
GET /api/evidence/{setup_id}/modules/hyperliquid.order_book.v1/walls
```

Operational endpoints:

```http
GET /api/evidence/health/collectors/order-books
GET /api/evidence/health/order-book-gaps?coin=SOL
```

Operational endpoints require access control. Public evidence endpoints should
not expose raw infrastructure hostnames or unrestricted raw payload archives.

No module-specific endpoint owns or calculates final engine probability.

## Implementation recommendations

### Repository-specific guidance

The current project has:

```text
src/qualla/hyperliquid.py
src/qualla/storage.py
src/qualla/cli.py
src/qualla/ui_server.py
src/qualla/ui_static/
```

Recommendations:

- Extend `HyperliquidClient` in `src/qualla/hyperliquid.py` with a small
  synchronous `l2_book_snapshot()` recovery method.
- Keep long-running WebSocket lifecycle code out of the synchronous requests
  client.
- Avoid creating a `src/qualla/hyperliquid/` package while
  `src/qualla/hyperliquid.py` exists unless an intentional package migration
  updates all imports.
- Add a WebSocket dependency explicitly to `pyproject.toml` during
  implementation; do not build a protocol client on undocumented internals.
- Keep decimal parsing in the order-book parser. The existing candle-oriented
  float conversions are not appropriate for exact book math.
- Do not store production L2 history as one CSV per coin.
- Add an evidence repository abstraction rather than expanding
  `src/qualla/storage.py` into one monolithic high-frequency store.
- Preserve existing scanner and CSV workflows.
- Keep UI integration additive in `ui_server.py` and `ui_static`.
- Keep registry imports optional.

### Recommended files

```text
src/qualla/evidence/contracts.py
src/qualla/evidence/registry.py
src/qualla/evidence/modules/hyperliquid_order_book.py
src/qualla/evidence/features/order_book.py
src/qualla/evidence/features/order_book_walls.py
src/qualla/evidence/features/order_book_replenishment.py
src/qualla/evidence/features/order_book_slippage.py
src/qualla/evidence/calibration/order_book.py

src/qualla/hyperliquid_orderbook_ws.py
src/qualla/hyperliquid_orderbook_parser.py
src/qualla/orderbook_repository.py
src/qualla/orderbook_archive.py
src/qualla/orderbook_coverage.py

tests/evidence/modules/test_hyperliquid_order_book.py
tests/evidence/modules/test_order_book_missing_data.py
tests/evidence/modules/test_order_book_leakage.py
tests/evidence/features/test_order_book_depth.py
tests/evidence/features/test_order_book_imbalance.py
tests/evidence/features/test_order_book_replenishment.py
tests/evidence/features/test_order_book_walls.py
tests/evidence/features/test_order_book_slippage.py
tests/evidence/calibration/test_order_book_calibration.py
tests/hyperliquid/test_orderbook_ws.py
tests/hyperliquid/test_orderbook_parser.py
tests/storage/test_orderbook_repository.py
tests/evidence/test_optional_module_resilience.py
```

Equivalent names are acceptable. Preserve separation between:

```text
network lifecycle
protocol parsing
durable storage
feature formulas
evaluation
calibration
UI serialization
```

### Decimal policy

Recommended:

```python
from decimal import Decimal
```

Use `Decimal` or exact scaled integers for:

```text
price
size
notional accumulation
VWAP
slippage simulation
content hashing
```

Convert to floats only at the model/calibration boundary when the transform is
documented and exact source values remain persisted.

Do not round before:

- Snapshot hashing
- Level joins
- Depth sums
- Slippage fills
- Feature persistence
- Calibration input creation

### Recommended pure functions

```python
def normalize_l2_snapshot(
    payload: dict[str, object],
    subscription: BookSubscription,
    received_at: datetime,
) -> NormalizedBookSnapshot:
    ...


def validate_book(
    snapshot: NormalizedBookSnapshot,
) -> BookValidation:
    ...


def derive_book_transition(
    previous: NormalizedBookSnapshot,
    current: NormalizedBookSnapshot,
    coverage: CoverageSegment,
) -> BookTransition:
    ...


def compute_depth_bands(
    snapshot: NormalizedBookSnapshot,
    bands_bps: tuple[int, ...],
) -> DepthBandResult:
    ...


def compute_book_imbalance(
    depth: DepthBandResult,
    distance_taus_bps: tuple[int, ...],
) -> ImbalanceResult:
    ...


def simulate_visible_execution(
    snapshot: NormalizedBookSnapshot,
    request: ExecutionRequest,
) -> ExecutionSimulation:
    ...


def detect_wall_episodes(
    snapshots: Sequence[NormalizedBookSnapshot],
    transitions: Sequence[BookTransition],
    baseline: WallBaseline,
    cutoff: datetime,
) -> WallEpisodeResult:
    ...


def estimate_replenishment(
    snapshots: Sequence[NormalizedBookSnapshot],
    transitions: Sequence[BookTransition],
    trades: Sequence[Trade] | None,
    cutoff: datetime,
) -> ReplenishmentResult:
    ...


def build_order_book_features(
    context: OrderBookFeatureContext,
) -> OrderBookFeatureSnapshot:
    ...
```

Pure functions receive already-cut-off inputs. They do not access network,
database, global configuration, or current time.

### Recommended module interface

```python
class HyperliquidOrderBookModule:
    module_id = "hyperliquid.order_book.v1"
    correlation_group = "microstructure"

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
context.instrument_type
context.setup_id
context.strategy_id
context.evaluation_at
context.feature_freeze_at
context.calibration_as_of
context.bounce_start_at
context.bounce_high
context.planned_entry
context.invalidation_price
context.planned_order_notional
context.outcome_definition
context.data_mode
context.market_data
```

`context.market_data` supplies repository interfaces or immutable query
objects. It must not expose an HTTP client to the evaluator.

### Recommended repository interfaces

```python
class OrderBookRepository(Protocol):
    def latest_snapshot(
        self,
        instrument: InstrumentIdentity,
        cutoff: PointInTimeCutoff,
        source_mode: str,
    ) -> NormalizedBookSnapshot | None:
        ...

    def snapshot_window(
        self,
        instrument: InstrumentIdentity,
        start: datetime,
        cutoff: PointInTimeCutoff,
        source_mode: str,
    ) -> BookWindow:
        ...

    def coverage(
        self,
        subscription_key: str,
        start: datetime,
        end: datetime,
    ) -> CoverageReport:
        ...

    def feature_snapshot(
        self,
        setup_id: str,
        feature_version: str,
        feature_mask: str,
        data_mode: str,
    ) -> OrderBookFeatureSnapshot | None:
        ...
```

### Recommended configuration

```yaml
evidence:
  modules:
    hyperliquid_order_book:
      enabled: true
      correlation_group: microstructure

      collection:
        network: mainnet
        source_mode: live_ws_full_precision
        subscribe_l2: true
        subscribe_bbo: true
        n_sig_figs: null
        mantissa: null
        heartbeat_seconds: 30
        reconnect_min_seconds: 0.5
        reconnect_max_seconds: 30
        subscription_ack_timeout_seconds: 10
        writer_queue_capacity: 50000
        writer_queue_high_watermark: 0.80

      freshness:
        fresh_state_seconds: 2
        degraded_state_seconds: 5
        hard_stale_state_seconds: 10
        maximum_transition_gap_seconds: 3

      windows:
        very_recent_seconds: 30
        recent_seconds: 120
        context_seconds: 600
        maximum_bounce_book_lookback_seconds: 600
        baseline_hours: 24
        long_baseline_days: 7

      coverage:
        minimum_path_coverage_30s: 0.98
        minimum_path_coverage_2m: 0.98
        maximum_largest_gap_2m_seconds: 3
        minimum_valid_snapshots_30s: 20
        minimum_valid_snapshots_2m: 80

      depth:
        bands_bps: [5, 10, 25, 50, 100]
        weighted_taus_bps: [5, 10, 25]
        minimum_core_common_complete_band_bps: 10

      imbalance:
        sign_deadband: 0.05
        maximum_single_snapshot_weight: 0.10

      replenishment:
        mode: prefer_trade_assisted
        confirmation_seconds: 15
        minimum_events: 5
        minimum_depleted_notional: 10000
        maximum_trade_book_alignment_ms: 1000

      walls:
        minimum_level_share: 0.20
        minimum_robust_z: 3.0
        minimum_observed_seconds: 15
        target_duration_seconds: 60
        minimum_snapshot_count: 10
        minimum_occupancy_ratio: 0.70
        distance_tau_bps: 20
        minimum_order_count: 1

      slippage:
        fixed_quote_buckets: [1000, 5000, 10000, 25000, 50000]
        require_strategy_order_size_for_core: true
        allow_censored_production_mode: false

      scoring:
        maximum_log_likelihood_impact: 0.60
        minimum_feature_coverage: 0.75

      storage:
        raw_retention_days: 30
        normalized_retention_days: 365
        partition_hours: 1
        compression: zstd
```

All values that affect features, masks, availability, or quality are persisted
in version metadata. Environment-only operational values such as hostnames and
credentials do not enter feature versions.

## Optional Lego-module contract

Register through capability discovery:

```python
registry.register(
    module_id="hyperliquid.order_book.v1",
    factory=HyperliquidOrderBookModule,
    correlation_group="microstructure",
    required_capabilities={
        "hyperliquid_l2_snapshots",
        "hyperliquid_book_coverage",
        "point_in_time_instrument_metadata",
    },
    optional_capabilities={
        "hyperliquid_bbo_updates",
        "hyperliquid_trades",
        "setup_bounce_anchor",
        "strategy_order_notional",
        "hyperliquid_l2_archive",
    },
)
```

Behavior:

- If disabled, the registry does not instantiate the module.
- If required capabilities are absent, the engine records unavailable or
  omits it under the shared registry policy.
- Missing BBO may select a supported no-BBO mask.
- Missing trades selects snapshot-only replenishment when calibrated.
- Missing bounce anchor removes setup-relative wall features.
- Missing strategy order notional selects a supported fixed-bucket mask or
  returns partial.
- Archive capability is not required for live evaluation.
- Collector enablement is separate from evaluator enablement because another
  module or research workflow may consume the same data.
- Import, construction, storage, and evaluation failures are isolated.
- No other module imports private implementation details.
- The rating engine accepts zero, one, or many findings and always produces a
  result.

Adding or removing this module must not alter setup detection, candle
collection, existing CLI defaults, or unrelated evidence findings.

## Acceptance criteria

The module is ready for integration when:

- It collects full-precision Hyperliquid L2 snapshots continuously.
- It collects or explicitly omits BBO under a supported mask.
- It treats every L2 message as a full snapshot.
- It never applies venue-delta semantics.
- It derives local transitions only across validated continuous coverage.
- Reconnect restores state without fabricating missing transitions.
- Exact duplicate replay is idempotent.
- Conflicting same-time payloads remain auditable.
- Decimal price and size remain exact through depth and slippage calculations.
- It respects the 20-level cap and marks incomplete bands as truncated.
- It calculates complete symmetric depth bands and imbalance.
- It calculates time-weighted imbalance with stale carry caps.
- It computes snapshot-only replenishment and optional trade-assisted estimates
  under distinct versions.
- It detects wall candidates from local share and prior-only robust baselines.
- It measures persistence, flicker, pulls, migration, and right censoring
  without claiming intent.
- It simulates strategy-sized buy and sell execution and handles censored
  fills.
- It returns valid available, partial, unavailable, and error findings.
- Missing, stale, failed, unsupported, provisional, and uncalibrated states
  always contribute neutral odds.
- Historical findings are unchanged when future snapshots, trades, metadata,
  archive objects, or calibrations are appended.
- Live-as-known and retrospective archive modes cannot share calibration
  silently.
- Calibration is chronological, purged, embargoed, out of sample, and
  liquidity/source/mask aware.
- The microstructure group cap prevents double counting.
- The engine behaves identically when the module is disabled or absent.
- The UI exposes spread, depth, imbalance, replenishment, walls, slippage,
  truncation, freshness, coverage, calibration, contradictions, and odds
  impact.
- Collection, parsing, storage, transition building, feature extraction,
  calibration, evaluation, and UI rendering can be operated and tested
  independently.

## References

- [Hyperliquid WebSocket subscriptions](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/websocket/subscriptions)
- [Hyperliquid WebSocket](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/websocket)
- [Hyperliquid WebSocket timeouts and heartbeats](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/websocket/timeouts-and-heartbeats)
- [Hyperliquid Info endpoint](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint)
- [Hyperliquid API rate limits and user limits](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/rate-limits-and-user-limits)
- [Hyperliquid historical data](https://hyperliquid.gitbook.io/hyperliquid-docs/historical-data)
- [Hyperliquid order book](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/order-book)

# Module 06: Anchored VWAP and Overhead Supply Evidence

## Status

Implementation specification.

- Module ID: `hyperliquid.overhead_supply.v1`
- Primary venue: Hyperliquid perpetuals
- Primary inputs: finalized Hyperliquid candles
- Preferred enhancement: persisted Hyperliquid trades
- Correlation group: `price-structure`
- Output: one standardized `EvidenceFinding`
- Network I/O during evaluation: prohibited

This module is optional. Disabling it, omitting it, or failing to collect its
inputs must not change setup detection, prevent a rating, or break another
evidence module. Missing, failed, stale, uncalibrated, or unsupported modes
contribute neutral odds.

The module observes whether a relief bounce is approaching, rejecting, or
accepting above price areas where prior trading and market structure imply
potential supply. It does not place orders, choose entries, move stops, reject
setups, or claim to know the current cost basis of token holders.

## Purpose

For a short relief-bounce setup, the useful question is not merely whether
price is below an average. The module should answer:

> Is the bounce running into a point-in-time-known concentration of prior
> trading, old support/resistance, or anchored average cost, and is price being
> rejected there or accepted through it?

The evidence is strongest when independent structural observations agree:

- Price remains below a relevant anchored VWAP.
- The bounce tests an anchored VWAP or volume zone from below and rejects.
- A former support level broke and now acts as resistance.
- A high-volume price area lies immediately above the evaluation price.
- A brief reclaim fails and closes back below the level.
- Several independently selected levels cluster within a narrow price band.

The evidence is contradictory when:

- Price reclaims the relevant anchored VWAP and remains accepted above it.
- Former resistance becomes support on a successful retest.
- The nearest overhead zone is distant relative to current volatility.
- Price traverses the profile with expanding participation and closes above the
  zone.
- A supposed supply level has already been invalidated by sustained acceptance
  above it.

Anchored VWAP and volume-by-price are descriptive summaries of past execution.
They are not proof that the same participants still hold positions. References
to “trapped holders” in this specification always mean a calibrated proxy
based on prior volume, adverse price displacement, and failed reclaim behavior.

## Scope and module boundary

### Included

- Deterministic, point-in-time anchor selection
- Setup-supplied structural anchors
- Confirmed swing, impulse, and level-break anchor candidates
- Trade-derived anchored VWAP
- Candle-derived anchored VWAP proxy
- Trade-derived volume-by-price profiles
- Candle-derived volume-by-price proxies
- Detection and clustering of old support and resistance
- Broken-support and trapped-holder supply proxies
- Per-level reclaim, rejection, acceptance, and failed-reclaim states
- Composite overhead-zone features
- Immutable feature snapshots
- Directional scoring
- Walk-forward calibration to the central strategy outcome
- Standardized `EvidenceFinding` output
- UI explanation and chart-overlay requirements

### Excluded

- Wallet-level realized price or on-chain holder cost basis
- Liquidation maps inferred from third-party models
- Exchange-wide volume profiles unless explicitly introduced as a separately
  sourced and calibrated mode
- Order-book walls or resting liquidity; those belong to the microstructure
  module
- OI, funding, premium, or liquidation-state interpretation
- Spot-versus-perpetual leadership
- Retrospective selection of the anchor that best explains the later move
- Manual chart annotations that lack a persisted point-in-time audit record
- Final strategy probability calculation
- Entry, stop, target, or position-sizing decisions

## Non-negotiable invariants

1. Every source row used by a historical finding has an event time at or before
   `evaluation_at`.
2. Every selected anchor has both `anchor_at` and `known_at`.
3. An anchor is eligible only when `known_at <= evaluation_at`.
4. The setup engine owns setup boundaries. This module may consume them but
   may not revise them after observing later price action.
5. Trade and candle modes use different feature masks and calibration
   artifacts.
6. A candle profile is always labeled as a proxy; it is never presented as
   exact volume transacted at each price.
7. Unfinalized candles and incomplete trade buckets cannot affect calibrated
   historical findings.
8. Missing values remain `null`; they are never silently replaced with zero.
9. Structural levels are detected with versioned rules and stored with their
   point-in-time confirmation timestamps.
10. Reclaim and rejection states use completed observations only.
11. No uncalibrated directional score changes production odds.
12. The module returns one joint finding. AVWAP, profile, and structural-level
    components are not separate additive odds contributions.

## Conceptual model

The module has three evidence families:

```text
anchored average cost
    + historical price-volume concentration
    + prior support/resistance behavior
    -> current interaction state
    -> one overhead-supply finding
```

Each family is imperfect:

- AVWAP compresses all post-anchor trading into one average.
- Volume-by-price shows where trading occurred, not who still owns inventory.
- Support/resistance detection depends on interval and confirmation rules.

The module therefore scores confluence and interaction, not the mere existence
of a line. A level far above price is weak current evidence. A level that price
has already accepted above is not overhead supply. A level tested and rejected
at the evaluation cutoff is materially different from one never approached.

## Operating modes

The evaluator chooses exactly one source mode for a finding.

| Source mode | AVWAP source | Profile source | Structural levels | Initial role |
| --- | --- | --- | --- | --- |
| `hl_trade_full` | Hyperliquid trades | Hyperliquid trades | candles | preferred full mode |
| `hl_trade_avwap_candle_profile` | Hyperliquid trades | candles | candles | partial enhanced mode |
| `hl_candle_proxy` | candles | candles | candles | Phase 2 candle-native mode |
| `structure_only` | unavailable | unavailable | candles | diagnostic fallback only |

Mode selection is deterministic:

1. Use `hl_trade_full` when trade coverage, deduplication, and price/size
   validity satisfy the configured thresholds for the complete required
   horizon.
2. Use `hl_trade_avwap_candle_profile` only when AVWAP trade coverage is valid
   but a stable trade profile cannot be constructed.
3. Use `hl_candle_proxy` when finalized candle history is sufficient.
4. Use `structure_only` only when explicitly enabled and separately
   calibrated; otherwise return `partial` or `unavailable`.

The evaluator must not splice trade AVWAP from one subwindow and candle AVWAP
from another into one nominal series. A mode switch inside an anchor window
invalidates that anchor unless a versioned hybrid mode explicitly defines and
calibrates the transition.

Each mode requires its own:

- `feature_mask`
- `source_version`
- calibration artifact
- minimum coverage rules
- UI source label

## Hyperliquid data sources

### Instrument identity and metadata

Use the Hyperliquid Info endpoint:

```http
POST https://api.hyperliquid.xyz/info
Content-Type: application/json

{"type": "metaAndAssetCtxs"}
```

Persist the canonical Hyperliquid instrument name and dex scope. HIP-3
instruments retain their canonical dex-prefixed names. Current metadata is not
evidence that an instrument existed historically, so historical evaluation
requires point-in-time instrument snapshots.

The evaluator must reject ambiguous aliases. It should receive a resolved
canonical instrument from the shared context rather than attempting ticker
normalization itself.

### Candle history

Use `candleSnapshot` for initialization and gap repair:

```http
POST https://api.hyperliquid.xyz/info
Content-Type: application/json

{
  "type": "candleSnapshot",
  "req": {
    "coin": "SOL",
    "interval": "1h",
    "startTime": 1782201600000,
    "endTime": 1782288000000
  }
}
```

The existing repository client in `src/qualla/hyperliquid.py` already parses:

```text
t -> time
T -> end_time
o -> open
h -> high
l -> low
c -> close
v -> volume
s -> coin
n -> trades
```

Production evidence storage should normalize these further to:

```text
open_time
close_time
base_volume
trade_count
is_final
ingested_at
parser_version
```

A candle is eligible only when:

```text
close_time <= evaluation_at
and is_final = true
```

Recommended finality rule at collection:

```text
close_time <= collector_clock - finalization_grace_seconds
```

The initial finalization grace is 5 seconds. Historical backfills must still
persist explicit finality rather than infer it from file age.

Hyperliquid candle snapshots have a finite recent-history window. The system
must continuously record candles or import a separately identified historical
source for deeper profiles. A secondary source cannot silently reuse a
Hyperliquid-native calibration.

### Trades

Subscribe to the instrument's Hyperliquid trade feed and persist raw normalized
events:

```json
{
  "method": "subscribe",
  "subscription": {
    "type": "trades",
    "coin": "SOL"
  }
}
```

The adapter must preserve:

- Venue-native trade identity or a deterministic composite dedupe key
- Exchange event timestamp
- Collector receipt timestamp
- Price
- Base size
- Side when available
- Instrument and dex identity
- Parser version
- Backfill or live provenance
- Raw payload hash

Aggressor side is not required for AVWAP or total volume-by-price. Unknown side
does not invalidate those features. Side-specific supply diagnostics are out of
scope for version 1 and should not be inferred from price movement.

Trades used in a historical finding must satisfy:

```text
exchange_time <= evaluation_at
received_at <= historical_data_availability_cutoff
```

The second condition matters when simulating what the live system actually
knew. A research rebuild may use repaired historical data only under a
separately labeled `reconciled` data-availability policy.

### Reference price

The calibrated historical reference price should use:

1. Finalized trade VWAP for the last complete configured bucket, when the
   active mode is trade-based
2. Finalized candle close at or before `evaluation_at`

Do not use a future close, a current mutable candle, or a mark price mixed into
a trade-based historical profile. Mark, midpoint, and BBO may be shown as live
diagnostics but require a separately defined live presentation policy.

## Stored data

The table names below are recommendations. Existing shared market-data tables
may be reused if they preserve the same identity, finality, coverage, and
point-in-time guarantees.

### `hl_market_candles`

Reuse the shared candle schema:

| Field | Type | Description |
| --- | --- | --- |
| `source` | string | `hyperliquid` or explicit historical adapter |
| `dex` | string | Hyperliquid dex scope |
| `coin` | string | Canonical instrument |
| `interval` | string | Candle interval |
| `open_time` | timestamp | Inclusive candle start |
| `close_time` | timestamp | Candle completion time |
| `open` | decimal | Open |
| `high` | decimal | High |
| `low` | decimal | Low |
| `close` | decimal | Close |
| `base_volume` | decimal | Base-unit volume |
| `trade_count` | integer/null | Trade count |
| `is_final` | boolean | Finality flag |
| `ingested_at` | timestamp | Audit time |
| `parser_version` | string | Normalization version |

Recommended unique key:

```text
(source, dex, coin, interval, open_time)
```

### `market_trades`

Reuse the shared normalized trade table:

| Field | Type | Description |
| --- | --- | --- |
| `venue` | string | `hyperliquid` |
| `dex` | string | Hyperliquid dex scope |
| `market_type` | string | Normally `perp` |
| `instrument_id` | string | Canonical Hyperliquid name |
| `trade_id` | string | Venue ID or deterministic dedupe key |
| `exchange_time` | timestamp | Event time |
| `received_at` | timestamp | Collector receipt time |
| `price` | decimal | Trade price |
| `size` | decimal | Base size |
| `aggressor_side` | string | `buy`, `sell`, or `unknown` |
| `is_backfill` | boolean | Backfill provenance |
| `raw_payload_hash` | string | Audit hash |
| `parser_version` | string | Parser semantics |

Recommended unique key:

```text
(venue, dex, market_type, instrument_id, trade_id)
```

Never deduplicate solely by timestamp. Duplicate removal must be deterministic
and tested independently of input order.

### `price_structure_anchors`

| Field | Type | Description |
| --- | --- | --- |
| `anchor_id` | string | Immutable anchor identity |
| `coin` | string | Canonical instrument |
| `dex` | string | Hyperliquid dex scope |
| `interval` | string | Detection interval |
| `anchor_type` | string | Versioned type |
| `anchor_at` | timestamp | Event time represented by the anchor |
| `known_at` | timestamp | Earliest time the anchor was knowable |
| `anchor_price` | decimal/null | Event price for explanation |
| `source_bar_open_time` | timestamp/null | Source candle identity |
| `confirmation_bar_open_time` | timestamp/null | Confirmation identity |
| `setup_id` | string/null | Owning setup when setup-supplied |
| `detector_version` | string | Anchor-selection rules |
| `input_hash` | string | Ordered source and config hash |
| `created_at` | timestamp | Audit time |

Recommended unique key:

```text
(anchor_id, detector_version)
```

An anchor record is immutable. A changed confirmation rule creates a new
detector version and new anchor ID.

### `price_structure_levels`

| Field | Type | Description |
| --- | --- | --- |
| `level_id` | string | Immutable structural-level identity |
| `coin` | string | Canonical instrument |
| `dex` | string | Hyperliquid dex scope |
| `interval` | string | Detection interval |
| `level_kind` | string | `support`, `resistance`, or `profile_zone` |
| `lower_price` | decimal | Inclusive lower edge |
| `center_price` | decimal | Representative center |
| `upper_price` | decimal | Inclusive upper edge |
| `first_event_at` | timestamp | First contributing event |
| `last_event_at` | timestamp | Last contributing event |
| `known_at` | timestamp | Earliest confirmed availability |
| `touch_count` | integer | Point-in-time touches |
| `rejection_count` | integer | Confirmed rejections |
| `break_at` | timestamp/null | Confirmed break event |
| `break_known_at` | timestamp/null | Earliest break confirmation |
| `strength_inputs_json` | JSON | Raw level-strength components |
| `detector_version` | string | Rules and thresholds |
| `input_hash` | string | Reproducibility hash |

### `overhead_supply_feature_snapshots`

| Field | Type | Description |
| --- | --- | --- |
| `setup_id` | string | Setup being evaluated |
| `module_version` | string | Module implementation version |
| `feature_version` | string | Feature-definition version |
| `source_version` | string | Market-data source semantics |
| `source_mode` | string | Active operating mode |
| `feature_mask` | string | Available feature-set ID |
| `coin` | string | Canonical instrument |
| `dex` | string | Hyperliquid dex scope |
| `evaluation_at` | timestamp | Exact evidence cutoff |
| `decline_start_at` | timestamp/null | Setup-owned boundary |
| `bounce_start_at` | timestamp/null | Setup-owned boundary |
| `reference_price` | decimal | Price used for distances/states |
| `selected_anchors_json` | JSON | Ordered anchors and provenance |
| `selected_levels_json` | JSON | Relevant zones and states |
| `feature_values_json` | JSON | Raw and normalized features |
| `coverage_json` | JSON | Source and horizon coverage |
| `raw_score` | decimal/null | Pre-calibration score |
| `data_quality` | decimal | Composite quality |
| `finding_json` | JSON | Exact emitted finding |
| `input_hash` | string | Source rows, config, and versions |
| `created_at` | timestamp | Audit timestamp |

Recommended unique key:

```text
(setup_id, module_version, feature_version, source_mode, evaluation_at)
```

Snapshots used for a decision or backtest are immutable. Rebuilding under a
new source repair, anchor detector, binning rule, or level detector creates a
new version rather than overwriting the original finding.

### `overhead_supply_calibrations`

| Field | Type | Description |
| --- | --- | --- |
| `calibration_version` | string | Immutable artifact ID |
| `module_version` | string | Matching module |
| `feature_version` | string | Matching features |
| `source_version` | string | Matching source semantics |
| `source_mode` | string | Trade/candle/structure mode |
| `feature_mask` | string | Supported feature set |
| `anchor_policy_version` | string | Anchor hierarchy |
| `level_detector_version` | string | Structural rules |
| `profile_version` | string | Binning and allocation rules |
| `outcome_version` | string | Central strategy outcome |
| `strategy_id` | string | Supported setup family |
| `instrument_scope` | string | Vanilla perp, HIP-3, or supported pool |
| `regime_scope` | string | Global or supported regime |
| `train_start` | timestamp | First training cutoff |
| `train_end` | timestamp | Last training cutoff |
| `sample_size` | integer | Raw labeled setups |
| `effective_sample_size` | decimal | Cluster-adjusted sample size |
| `normalizer_json` | JSON | Training-only feature transforms |
| `mapping_json` | JSON | Score/state-to-LLR mapping |
| `metrics_json` | JSON | Out-of-sample diagnostics |
| `artifact_hash` | string | Integrity hash |
| `created_at` | timestamp | Publication time |

The evaluator rejects an artifact when any required semantic version, source
mode, feature mask, strategy, outcome, or instrument scope differs.

## Evaluation context

Minimum context:

```python
context.setup_id
context.symbol
context.venue
context.dex
context.setup_side
context.strategy_id
context.evaluation_at
context.decline_start_at
context.bounce_start_at
context.break_level
context.break_level_known_at
context.outcome_definition
context.market_data
context.calibration_as_of
```

Optional setup-owned anchors:

```python
context.structure_anchors
context.setup_pivot_at
context.setup_pivot_known_at
context.impulse_start_at
context.breakdown_at
context.breakdown_known_at
```

For the primary short relief-bounce use case:

```text
decline_start_at < bounce_start_at <= evaluation_at
```

All context timestamps must be UTC and immutable for a stored setup. If a
boundary is absent, the module may omit features that require it. It may not
search forward or optimize the boundary to maximize apparent resistance.

The module should remain side-aware. Version 1 is calibrated for short
relief-bounce failure evidence. A mirrored long implementation must use a
separate module/feature version because “overhead supply” becomes “underlying
demand,” state signs reverse, and empirical calibration may differ.

## Anchor contract

Every anchor must satisfy:

```text
anchor_at <= known_at <= evaluation_at
```

Definitions:

- `anchor_at`: the historical event whose subsequent trading should be
  accumulated.
- `known_at`: the earliest timestamp at which the live system could have
  identified and selected that event under the versioned rule.
- `effective_anchor_at`: the first eligible source observation included in
  AVWAP after applying source granularity and partial-bucket rules.

These timestamps are deliberately distinct. A swing high may occur at
`anchor_at`, but it is not knowable as a confirmed swing until later bars have
closed. Historical evaluation may anchor back to that swing high only after
its `known_at`.

Required serialized anchor fields:

```text
anchor_id
anchor_type
anchor_at
known_at
effective_anchor_at
anchor_price
selection_rank
selection_reason
source_interval
source_mode
```

## Anchor selection known at evaluation time

### Selection hierarchy

The default short-side hierarchy is:

1. Setup-supplied decline or impulse anchor
2. Setup-supplied broken-support anchor
3. Confirmed pre-evaluation swing high associated with the decline
4. Confirmed high-volume bearish impulse start
5. Confirmed structural support-break event
6. Bounce-start anchor for acceptance diagnostics

The hierarchy is not “choose the line closest to current price.” It is a
versioned provenance order. Distance and confluence affect features after
selection; they do not retrospectively decide which anchor history to keep.

Recommended anchor roles:

| Role | Typical type | Purpose |
| --- | --- | --- |
| `decline_cost_basis` | `setup_decline_start` or confirmed swing high | Average execution since distribution/decline began |
| `break_cost_basis` | `support_break` or bearish impulse | Average execution since a structural failure |
| `bounce_cost_basis` | `setup_bounce_start` | Whether the rebound itself remains accepted |
| `recent_rejection` | confirmed rejection impulse | Optional recent supply diagnostic |

Version 1 should select at most:

```text
2 primary overhead AVWAP anchors
1 bounce AVWAP anchor
```

Limiting anchor count prevents a chart full of lines and reduces multiple-
testing bias. Additional anchors may be stored diagnostically but cannot enter
the score without a new feature version and calibration.

### Setup-supplied anchors

Setup-owned anchors are preferred because they reflect the strategy's
point-in-time setup definition.

Required validation:

- The setup record was created or frozen no later than `evaluation_at`.
- `anchor_at` corresponds to a source row available in the historical store.
- `known_at` is present and no later than `evaluation_at`.
- The anchor precedes the period it is meant to summarize.
- The setup ID and strategy version match the evaluation context.

If the existing setup engine supplies only an event timestamp but not
`known_at`, the migration must derive `known_at` from the original setup
decision record, not from a later chart scan. If that is impossible, the
anchor is diagnostic and cannot affect calibrated odds.

### Confirmed swing anchors

A pivot detector must use symmetric event definition but delayed availability.
For example, with `left_bars = 3` and `right_bars = 3`, a swing high at bar
`t` satisfies:

```text
high[t] >= max(high[t-3 : t])
and
high[t] > max(high[t+1 : t+3])
```

Its timestamps are:

```text
anchor_at = close_time[t]
known_at = close_time[t + right_bars]
```

The detector may use only completed bars. Ties require a deterministic rule,
such as selecting the earliest bar in a plateau. The exact inequality, tie
rule, and left/right windows are versioned.

At `evaluation_at`, select the latest eligible confirmed swing associated with
the setup's decline window, subject to:

- `known_at <= evaluation_at`
- minimum prominence relative to pre-anchor ATR
- maximum age
- no later structural invalidation before evaluation

Prominence uses only information available at `known_at`. Do not calculate
prominence from the full future drawdown.

### Bearish impulse anchors

A bearish impulse may be confirmed when completed bars show a versioned
combination of:

- Negative return exceeding an ATR or volatility threshold
- Range expansion
- Elevated volume relative to a trailing baseline
- Close location near the bar low
- Follow-through below a pre-existing level

The anchor event may be the impulse bar open or the last completed bar before
the impulse. The choice must be fixed in `anchor_policy_version`.

Example:

```text
anchor_at = open_time of first impulse bar
known_at = close_time of confirmation bar
```

All baselines used to identify the impulse are fitted from bars ending before
or at `known_at`.

### Support-break anchors

A support level must exist and be known before it can break:

```text
support_known_at < break_at
```

A break is confirmed using completed closes, not an intrabar low alone.
Initial recommended rule:

```text
close below support_lower - break_buffer
for break_confirmation_bars completed bars
```

with:

```text
break_buffer =
    max(minimum_break_bps * support_center,
        break_atr_fraction * ATR_known_before_break)
```

The break anchor may be:

- The first break bar open
- The first break bar close
- The final confirmation bar close

Version 1 should use the first break bar open as `anchor_at` and the final
confirmation bar close as `known_at`. This preserves the economic start of the
break while respecting delayed knowledge.

### Bounce-start anchor

`bounce_start_at` must come from the setup engine. The module aligns it to
source data with:

```text
latest completed candle close <= bounce_start_at
```

for close-based structural features, and:

```text
first trade with exchange_time >= bounce_start_at
```

for trade AVWAP.

The module must not replace the supplied bounce start with the lowest low found
after the fact.

### Anchor eligibility and invalidation

An anchor is ineligible when:

- `known_at > evaluation_at`
- Required source data begins after the anchor
- It is outside the configured maximum age
- It belongs to another setup or strategy version
- Its structural level was already accepted above before the current bounce
  under the versioned invalidation rule
- Its detector or source version is unsupported by the active calibration
- It depends on an unfinished candle

Anchor invalidation must itself be point-in-time. A later reclaim after
`evaluation_at` cannot remove an anchor from an earlier finding.

### Deterministic tie-breaking

If multiple anchors share a role and rank:

1. Prefer setup-supplied provenance.
2. Prefer earlier `known_at`.
3. Prefer greater pre-known prominence.
4. Prefer more recent `anchor_at`.
5. Break remaining ties by stable `anchor_id`.

No tie-break may use post-evaluation returns, outcome labels, future rejection
quality, or final profitability.

## Anchored VWAP construction

### Trade-derived AVWAP

For valid Hyperliquid trades `i` in:

```text
effective_anchor_at <= exchange_time_i <= evaluation_at
```

define:

```text
trade_notional_i = price_i * size_i

AVWAP_trade =
    sum(trade_notional_i)
    / sum(size_i)
```

Required guards:

- `price_i > 0`
- `size_i > 0`
- finite numeric values
- deduplicated trade identity
- instrument identity matches the context
- denominator exceeds configured minimum volume

Persist:

```text
trade_count
base_volume
quote_notional
first_trade_at
last_trade_at
time_coverage
gap_count
maximum_gap_seconds
```

Trade AVWAP does not require aggressor side.

### Candle-derived AVWAP proxy

For finalized candles `j`, use a versioned representative price. Initial
recommendation:

```text
typical_price_j = (high_j + low_j + close_j) / 3

AVWAP_candle =
    sum(typical_price_j * base_volume_j)
    / sum(base_volume_j)
```

This is a proxy because candle volume is not distributed at the typical price
in reality. The UI and finding source must label it:

```text
Candle AVWAP proxy
```

Alternative representative prices such as `OHLC4` require a new feature
version. Calibration cannot mix them.

Required guards:

- Finalized candles only
- Positive finite volume
- Valid OHLC ordering
- No duplicate open times
- Expected interval continuity above the configured coverage threshold
- Anchor alignment as specified below

### Partial first bucket

If an anchor falls inside a candle:

- Trade mode includes trades at or after the exact anchor timestamp.
- Candle mode excludes the partial candle and begins with the next fully
  eligible candle.

Do not assume a uniform intrabar volume distribution to prorate the first
candle. Persist:

```text
anchor_at
effective_anchor_at
anchor_alignment_delay_seconds
```

If the delay exceeds the configured tolerance, the affected AVWAP is partial
or unavailable.

### AVWAP bands

Optional volatility bands may support distance interpretation:

```text
weighted_variance =
    sum(weight_i * (price_i - AVWAP)^2)
    / sum(weight_i)

AVWAP_sigma = sqrt(weighted_variance)
```

where:

- `price_i` is trade price in trade mode
- `price_i` is typical candle price in candle mode
- `weight_i` is base size or base volume

Bands:

```text
AVWAP +/- 1 sigma
AVWAP +/- 2 sigma
```

Bands are optional in version 1 and should be diagnostic until their
incremental value is demonstrated. Weighted variance must use the same anchor,
source mode, and eligible observations as AVWAP.

### Price-to-AVWAP features

For anchor `a` and reference price `P`:

```text
distance_fraction_a =
    (P - AVWAP_a) / AVWAP_a
```

Short-side sign convention:

- Negative: price is below AVWAP; AVWAP is overhead.
- Near zero: price is testing AVWAP.
- Positive: price is above AVWAP.

Volatility-normalized distance:

```text
distance_atr_a =
    (P - AVWAP_a) / ATR_at_evaluation
```

Overhead distance:

```text
overhead_distance_atr_a =
    max(AVWAP_a - P, 0) / ATR_at_evaluation
```

Never normalize using ATR calculated from bars after `evaluation_at`.

## Volume-by-price evidence

### Interpretation boundary

Volume-by-price answers:

> At which prices did this venue record trading during the selected historical
> window?

It does not answer:

- Which participants still hold the asset
- Whether buyers or sellers initiated all volume
- Whether volume was opening or closing exposure
- Whether positions migrated to another venue
- Whether a visible high-volume node will resist price

Accordingly, profile-derived features are evidence candidates whose direction
and magnitude must be learned out of sample.

### Profile window

The default profile window begins at the oldest selected primary overhead
anchor and ends at `evaluation_at`:

```text
profile_start_at =
    min(primary_overhead_anchor.effective_anchor_at)
```

If no primary anchor is available, a fixed trailing window may be used only as
a separately versioned fallback:

```text
profile_start_at = evaluation_at - trailing_profile_window
```

Setup-relative and fixed-trailing profiles must have distinct feature masks or
calibration artifacts.

Cap the maximum lookback to control stale structure and computational cost.
Initial recommendation:

```text
minimum profile history: 3 days
default trailing fallback: 30 days
maximum profile history: 90 days
```

These are starting values for research, not production truths.

### Price bins

Use log-price bins so percentage width remains comparable across instruments:

```text
x = ln(price)
```

Recommended adaptive bin width:

```text
atr_fraction = ATR_14 / reference_price

bin_width_log =
    clamp(
        max(minimum_bin_bps / 10_000,
            atr_bin_fraction * atr_fraction),
        minimum_bin_log,
        maximum_bin_log
    )
```

Initial research defaults:

```text
minimum_bin_bps = 10
atr_bin_fraction = 0.10
minimum_bin_log = 0.001
maximum_bin_log = 0.01
```

The grid origin must be deterministic:

```text
bin_index(price) = floor(ln(price) / bin_width_log)
```

This prevents the grid from shifting when future prices are appended. Tick
size may enforce a minimum realizable price width but must not be obtained from
future metadata.

Any change to bin width, origin, smoothing, or window creates a new
`profile_version`.

### Trade-derived profile

For each valid trade:

```text
bin_base_volume[k] += size_i
bin_quote_notional[k] += price_i * size_i
bin_trade_count[k] += 1
```

The primary profile weight should be quote notional:

```text
profile_weight[k] = bin_quote_notional[k]
```

Quote notional better represents economic concentration across large price
changes. Base volume remains available diagnostically.

Optional time decay:

```text
decay_weight_i =
    2 ^ (-(evaluation_at - exchange_time_i) / half_life)
```

Version 1 should persist both raw and decayed profiles but use raw notional in
the primary score until walk-forward evidence supports decay. If decay enters
the score, the half-life becomes part of `profile_version`.

### Candle-derived profile proxy

A candle does not reveal its true intrabar volume distribution. Version 1
should use a conservative range-allocation proxy in log-price space.

For candle `j` with:

```text
L_j = ln(low_j)
H_j = ln(high_j)
V_j = base_volume_j * typical_price_j
```

allocate quote-notional proxy to every overlapping bin `k`:

```text
overlap_jk =
    max(0, min(H_j, bin_high_k) - max(L_j, bin_low_k))

weight_jk =
    overlap_jk / max(H_j - L_j, epsilon)

bin_quote_notional_proxy[k] += V_j * weight_jk
```

For a zero-range candle, allocate all proxy notional to the bin containing the
typical price.

Properties:

- Total allocated proxy notional equals candle notional proxy.
- Wide candles distribute volume rather than creating false precision at the
  close.
- The method does not claim that volume was uniform in actual execution.

Do not use future lower-interval candles to refine a historical higher-
interval profile unless those lower-interval rows were collected and available
at the original decision time under the active source policy.

Trade and candle profiles must never share a calibration artifact.

### Profile smoothing

To reduce one-bin noise, optional smoothing may use a symmetric fixed kernel:

```text
smoothed[k] =
    0.25 * raw[k - 1]
    + 0.50 * raw[k]
    + 0.25 * raw[k + 1]
```

Boundary weights are renormalized. Smoothing is versioned and cannot depend on
future profile shape. Unsmoothed values remain persisted for audit.

### Value area and high-volume nodes

Compute:

```text
POC = center of highest-weight bin
```

For a configured value-area share, initially 70%:

1. Start at the POC.
2. Add the larger adjacent bin on either side.
3. Continue outward until cumulative weight reaches the target share.
4. Resolve equal weights by lower bin index first.

Persist:

```text
point_of_control
value_area_low
value_area_high
value_area_share
```

High-volume nodes are local maxima in the smoothed profile that satisfy:

- Minimum share of total profile weight
- Minimum prominence relative to adjacent troughs
- Minimum separation from an already selected stronger node

Node detection uses the profile available at `evaluation_at` only. Maximum
node count should be small and versioned, initially five.

### Overhead profile metrics

Let `P` be the reference price and `U` the upper search bound. Define:

```text
overhead_weight =
    sum(profile_weight[k]
        for bins with center_k > P and center_k <= U)

total_relevant_weight =
    sum(profile_weight[k]
        for bins in the profile's relevant price range)

overhead_volume_share =
    overhead_weight / total_relevant_weight
```

Choose `U` deterministically:

```text
U = min(
    highest selected structural zone upper edge,
    P + overhead_search_atr * ATR,
    profile maximum price
)
```

If no structural upper bound exists, use the ATR cap. Initial research default:

```text
overhead_search_atr = 3.0
```

Nearest high-volume-node distance:

```text
nearest_hvn_overhead_distance_atr =
    min((hvn_center - P) / ATR for hvn_center > P)
```

Local supply density:

```text
local_overhead_density =
    overhead weight within [P, P + 1 ATR]
    / total profile weight within [P - 1 ATR, P + 1 ATR]
```

Profile concentration:

```text
normalized_bin_share[k] =
    profile_weight[k] / sum(profile_weight)

profile_hhi =
    sum(normalized_bin_share[k]^2)
```

These metrics are descriptive. A high overhead share may be bearish, neutral,
or irrelevant depending on distance and current acceptance state.

## Old support and resistance

### Level detection

Structural levels are zones, not exact single prices. Detect candidate pivot
events using completed candles, then cluster nearby event prices.

Candidate support events may include:

- Confirmed pivot lows
- Repeated lower-wick rejections
- Closes that held above the same area after tests

Candidate resistance events may include:

- Confirmed pivot highs
- Repeated upper-wick rejections
- Closes that failed below the same area after tests

Every pivot event has its own `event_at` and `known_at`. Clustering at an
evaluation cutoff uses only events with:

```text
known_at <= evaluation_at
```

Recommended clustering distance:

```text
level_merge_distance =
    max(level_merge_bps * candidate_price,
        level_merge_atr_fraction * ATR_known_at_event)
```

Do not recompute old event thresholds using current ATR. Persist the event's
point-in-time volatility context.

### Touch definition

A candle touches a zone when:

```text
high >= zone_lower
and low <= zone_upper
```

Count a new touch only after price has moved away by a configured reset
distance or a minimum number of bars. This prevents one multi-bar test from
becoming many independent touches.

For each touch, persist:

- Touch time
- Approach direction
- Maximum penetration
- Close location relative to the zone
- Subsequent move measured only after it became knowable
- Volume relative to the trailing baseline

Level strength at `evaluation_at` may use only touch outcomes whose
confirmation windows ended by `evaluation_at`.

### Level strength

Initial raw components:

```text
touch_count_score
rejection_count_score
recency_score
volume_support_score
duration_score
role_reversal_score
```

Example deterministic pre-calibration strength:

```text
level_strength_raw =
    0.25 * clipped_touch_count
    + 0.20 * clipped_rejection_count
    + 0.15 * recency_score
    + 0.15 * volume_support_score
    + 0.10 * duration_score
    + 0.15 * role_reversal_score
```

The weights are research defaults only. Production should either freeze them
before testing or fit them inside each training fold. Never tune them on the
final test period.

### Broken support becoming resistance

A prior support zone becomes a broken-support candidate only when:

1. The support was known before the break.
2. Completed candles confirm a close below the zone and break buffer.
3. The break was known by `evaluation_at`.
4. Price has not already established accepted trade back above the zone.

Persist:

```text
support_known_at
break_at
break_known_at
break_distance_atr
break_volume_ratio
time_below_zone
retest_count_after_break
```

This role reversal is often more relevant than a generic old resistance level,
but it still requires empirical calibration.

### Trapped-holder supply proxy

The module cannot observe actual holder inventory. It may calculate a
`trapped_supply_proxy` for a broken support zone:

```text
prebreak_zone_volume_share =
    profile weight in zone during prebreak accumulation window
    / total profile weight in that window

adverse_displacement =
    max(zone_center - postbreak_low_known_by_evaluation, 0)
    / ATR_at_break

unreclaimed_fraction =
    fraction of completed postbreak closes below zone_center

trapped_supply_proxy =
    prebreak_zone_volume_share
    * clip(adverse_displacement / displacement_cap, 0, 1)
    * unreclaimed_fraction
    * recency_weight
```

Optional modifiers:

- Elevated break volume
- Failed reclaim count
- Number of pre-break support touches
- Time spent trading in the zone before break

The proxy must be named and explained as a proxy in APIs and UI. Do not label
it “holders trapped” without qualification.

To avoid leakage:

- `postbreak_low_known_by_evaluation` uses only lows at or before the cutoff.
- The pre-break window ends before `break_at`.
- The support zone was frozen before the break.
- Recency is measured at `evaluation_at`.

## Zone construction and confluence

The evaluator converts AVWAPs, profile nodes, and structural levels into
comparable zones.

### AVWAP zone

For AVWAP `A`:

```text
half_width =
    max(avwap_zone_bps * A,
        avwap_zone_atr_fraction * ATR_at_evaluation)

zone = [A - half_width, A + half_width]
```

### Profile-node zone

Use the selected node's contiguous high-density bins, bounded by adjacent local
profile troughs and a maximum ATR width.

### Structural zone

Use the persisted lower and upper level edges from the detector. Do not shrink
or expand a historical zone to fit the current rejection wick.

### Zone clustering

Merge overlapping or near-overlapping zones when:

```text
gap_between_zones <= confluence_merge_atr * ATR_at_evaluation
```

The merged zone retains all components:

```text
component_types
component_ids
component_strengths
earliest_known_at
latest_known_at
```

Confluence count is the number of distinct evidence families, not the number
of nearly identical lines:

```text
families = {
    avwap,
    profile,
    structural_support_resistance
}
```

Thus two AVWAP anchors contribute one family for confluence count, though
their spread may be diagnostic.

Recommended zone ranking:

```text
zone_rank_score =
    distance_relevance
    * (
        structural_strength
        + profile_strength
        + avwap_strength
        + confluence_bonus
    )
```

All component transformations are versioned. Select at most three overhead
zones for scoring and UI.

## Reclaim, rejection, and acceptance states

### Buffers and completed bars

For zone `[L, U]`, define:

```text
test_buffer =
    max(test_buffer_bps * zone_center,
        test_buffer_atr_fraction * ATR_at_evaluation)

acceptance_buffer =
    max(acceptance_buffer_bps * zone_center,
        acceptance_buffer_atr_fraction * ATR_at_evaluation)
```

All states use completed candles from the configured interaction interval.
Version 1 should use `1h` interaction candles when available and a separately
calibrated `4h` fallback.

An intrabar wick may establish a test but not a confirmed reclaim or
acceptance.

### State machine

Each selected overhead zone has exactly one state at `evaluation_at`:

```text
untested_below
approaching_below
testing_from_below
rejected
reclaim_pending
reclaimed
accepted_above
failed_reclaim
invalidated
```

#### `untested_below`

```text
reference_price < L - test_buffer
and no post-break/test candle reached L - test_buffer
```

Interpretation: potential supply exists but has not interacted with the
current bounce.

#### `approaching_below`

```text
reference_price < L
and distance to L <= approach_distance_atr * ATR
and no valid test yet
```

Interpretation: overhead is near enough to matter, but rejection is not
confirmed.

#### `testing_from_below`

At least one completed candle overlaps the zone, but no completed rejection or
reclaim confirmation exists.

Interpretation: unresolved. The finding should avoid strong directional
language.

#### `rejected`

Initial confirmation:

```text
test occurred from below
and close <= L - rejection_close_buffer
and post-test downside excursion >= rejection_followthrough_atr * ATR
```

Follow-through must be fully known by `evaluation_at`. If there has not been
enough time for confirmation, remain `testing_from_below`.

#### `reclaim_pending`

A completed candle closes above `U + acceptance_buffer`, but the configured
acceptance bar count or retest requirement is not yet complete.

Interpretation: contradictory but not yet established.

#### `reclaimed`

Price has the configured number of completed closes above the zone, but the
minimum acceptance duration or retest has not yet been met.

#### `accepted_above`

Initial recommended rule:

```text
at least acceptance_closes completed closes above U + acceptance_buffer
and time_above_zone >= minimum_acceptance_duration
and no close back below L during the confirmation window
```

An optional retest rule may require a completed test of the upper zone edge
that closes back above it. Whether retest is mandatory belongs to
`state_version`.

Interpretation: the zone is no longer valid overhead supply for the current
evaluation and becomes holding/pump contradiction evidence.

#### `failed_reclaim`

Price first satisfied `reclaim_pending` or `reclaimed`, then closed back below
`L - rejection_close_buffer` within the configured failure window.

Interpretation: stronger failure evidence than a first rejection, subject to
calibration.

#### `invalidated`

The zone was accepted above before the current setup's bounce window or is
otherwise outside the detector's valid lifetime. It remains in audit history
but is excluded from current overhead scoring.

### State transition rules

Allowed progression:

```text
untested_below
    -> approaching_below
    -> testing_from_below
    -> rejected

testing_from_below
    -> reclaim_pending
    -> reclaimed
    -> accepted_above

reclaim_pending or reclaimed
    -> failed_reclaim

accepted_above
    -> invalidated for current overhead role
```

Historical state reconstruction must process candles in timestamp order. It
must not infer a direct state from the final close alone.

### AVWAP interaction state

AVWAP lines use the same state vocabulary by wrapping the line in an AVWAP
zone. Persist:

```text
first_test_at
latest_test_at
maximum_penetration_atr
close_after_test_distance_atr
followthrough_atr
closes_above
closes_below
time_above_seconds
state_known_at
```

## Feature definitions

### AVWAP features

For each selected anchor:

```text
avwap
distance_fraction
distance_atr
overhead_distance_atr
avwap_slope
interaction_state
test_count
rejection_followthrough_atr
time_above_fraction
```

AVWAP slope should be calculated over a fixed trailing completed interval:

```text
avwap_slope =
    (AVWAP_at_evaluation - AVWAP_at_prior_cutoff)
    / ATR_at_evaluation
```

The prior cutoff and both AVWAP values use only data available at their
respective timestamps.

### Profile features

```text
point_of_control_distance_atr
value_area_position
overhead_volume_share
local_overhead_density
nearest_hvn_overhead_distance_atr
nearest_hvn_strength
profile_hhi
profile_skew_above_below
profile_coverage
```

Value-area position:

```text
-1  reference price below value area
 0  reference price inside value area
+1  reference price above value area
```

Also persist continuous distances to value-area low and high.

### Structural features

```text
nearest_old_resistance_distance_atr
nearest_broken_support_distance_atr
nearest_level_strength
broken_support_count_overhead
failed_reclaim_count
trapped_supply_proxy_max
trapped_supply_proxy_sum_capped
structural_zone_confluence
```

### Interaction features

```text
nearest_zone_state
strongest_zone_state
zones_rejected_count
zones_accepted_count
nearest_rejection_followthrough_atr
maximum_failed_reclaim_strength
distance_to_nearest_active_zone_atr
overhead_confluence_families
```

### Bounce-relative features

When `bounce_start_at` is valid:

```text
bounce_return
bounce_atr
bounce_avwap
price_vs_bounce_avwap_atr
overhead_distance_from_bounce_low_atr
fraction_of_bounce_spent_below_primary_avwap
```

These features distinguish a healthy accepted rebound from a wick into
overhead supply.

## Raw module score

The module emits one directional `failure_score` in `[-1, 1]`.

Positive values indicate bounce-failure evidence. Negative values indicate
holding/reclaim evidence.

### Component scores

Recommended components:

```text
avwap_overhead_score
profile_overhead_score
structural_supply_score
interaction_state_score
acceptance_contradiction_score
```

Each component is built from robustly normalized features:

```text
z_f =
    clip(
        (x_f - training_median_f)
        / max(1.4826 * training_MAD_f, epsilon),
        -z_cap,
        +z_cap
    )
```

Medians, MADs, missing indicators, clips, and weights are fitted on each
walk-forward training fold only.

### Initial deterministic research score

Before sufficient calibration data exists, a provisional score may use:

```text
raw_linear_score =
    0.25 * avwap_overhead_score
    + 0.20 * profile_overhead_score
    + 0.20 * structural_supply_score
    + 0.25 * interaction_state_score
    - 0.30 * acceptance_contradiction_score
```

Then:

```text
failure_score = tanh(raw_linear_score)
```

Weights must be frozen before out-of-sample evaluation. They are not production
odds and must not be interpreted as probabilities.

### State priors for deterministic scoring

Initial ordinal mapping:

| State | Failure direction |
| --- | --- |
| `failed_reclaim` | strongest positive |
| `rejected` | positive |
| `approaching_below` | mildly positive |
| `untested_below` | weakly positive only when near |
| `testing_from_below` | neutral |
| `reclaim_pending` | mildly negative |
| `reclaimed` | negative |
| `accepted_above` | strongest negative |
| `invalidated` | excluded |

These are hypotheses for feature direction. Calibration may show nonlinearity,
distance interactions, or no useful lift.

### Distance gating

Potential supply should fade with distance:

```text
distance_relevance(d) =
    exp(-d / distance_half_life_atr)
```

for `d >= 0`.

An old, strong zone three ATR above price should not score like an active
rejection at the current price. The half-life is versioned and must be fitted
or frozen within training only.

### Confluence without double counting

AVWAP, profile, and structural observations can arise from the same historical
trading. Confluence should be a bounded interaction:

```text
confluence_bonus =
    min(
        maximum_confluence_bonus,
        per_family_bonus * max(family_count - 1, 0)
    )
```

Do not add separate calibrated LLRs for each component. The module returns one
joint LLR to the `price-structure` group, where the rating engine also controls
correlation with bounce-quality evidence.

### Deterministic evaluation sequence

1. Validate context and canonical instrument.
2. Load completed candles and eligible trades bounded by `evaluation_at`.
3. Resolve source mode and coverage.
4. Load setup-supplied anchors.
5. Load or detect eligible point-in-time structural anchors and levels.
6. Apply deterministic anchor hierarchy and tie-breaking.
7. Construct AVWAPs.
8. Construct the matching source-mode profile.
9. Build and cluster active overhead zones.
10. Replay interaction states through completed candles.
11. Calculate raw features and data quality.
12. Assign `feature_mask`.
13. Calculate provisional directional score.
14. Select a matching calibration artifact available by
    `calibration_as_of`.
15. Apply calibrated and quality-discounted LLR, or neutral odds.
16. Persist immutable snapshot and return one `EvidenceFinding`.

## Interpretation

### Bounce-failure evidence

Examples:

- Price tested the decline AVWAP from below and closed back under it.
- A broken support zone, trade-profile high-volume node, and decline AVWAP
  overlap within 0.3 ATR.
- A reclaim above old support failed within two completed bars.
- The nearest overhead profile node is close and the bounce remains below its
  own AVWAP.
- Most relevant profile volume sits above the current price and within the
  configured active search range.

### Holding or pump evidence

Examples:

- Price closed above the primary decline AVWAP for several completed bars.
- A former resistance zone was reclaimed and held on retest.
- Price accepted above the value-area high and nearest high-volume node.
- All selected overhead zones are invalidated or more than the configured
  relevance distance away.
- The bounce spends most of its duration above the bounce AVWAP and primary
  structural zone.

### Neutral or mixed evidence

Examples:

- Price is currently inside an overhead zone without confirmation.
- Candle and structural proxies disagree.
- One AVWAP is rejected while a stronger broken-support zone is reclaimed.
- The nearest profile node is strong but distant.
- Trade coverage is adequate for AVWAP but not for the profile.

The summary and drivers must preserve mixed evidence rather than forcing a
single simplistic “supply present” label.

## Data quality and confidence

Track independent quality components:

```text
candle_coverage
trade_time_coverage
trade_volume_coverage
maximum_gap_seconds
anchor_provenance_quality
anchor_alignment_quality
profile_coverage
level_history_coverage
interaction_confirmation_quality
freshness
source_mode_quality
calibration_reliability
```

Recommended composite:

```text
source_quality =
    geometric_mean(
        required available source factors
    )

structure_quality =
    anchor_provenance_quality
    * level_history_coverage
    * interaction_confirmation_quality

data_quality =
    sqrt(source_quality * structure_quality)

confidence =
    data_quality
    * freshness
    * calibration_reliability
```

Exact formulas are versioned. Missing optional trade data should not force
zero confidence in a valid candle mode. Instead, the selected mode receives
its own source-quality policy and calibration.

`confidence` describes trust in the finding. It is not probability and cannot
be substituted for an odds multiplier.

## Standard `EvidenceFinding`

Example trade-full finding:

```json
{
  "module_id": "hyperliquid.overhead_supply.v1",
  "module_name": "Anchored VWAP and Overhead Supply",
  "status": "available",
  "evaluated_at": "2026-06-24T12:00:00Z",
  "subject": "SOL",
  "verdict": "bounce_failure",
  "failure_score": 0.72,
  "reliability": 0.80,
  "freshness": 1.0,
  "confidence": 0.78,
  "calibration_status": "walk_forward_calibrated",
  "log_likelihood_ratio": 0.34,
  "odds_multiplier": 1.40,
  "sample_size": 263,
  "source": {
    "venue": "hyperliquid",
    "dex": "",
    "instrument": "SOL",
    "source_mode": "hl_trade_full",
    "avwap_source": "trades",
    "profile_source": "trades",
    "interaction_interval": "1h"
  },
  "anchors": [
    {
      "anchor_id": "sol-decline-2026-06-21-v1",
      "anchor_type": "setup_decline_start",
      "role": "decline_cost_basis",
      "anchor_at": "2026-06-21T04:00:00Z",
      "known_at": "2026-06-21T08:00:00Z",
      "effective_anchor_at": "2026-06-21T04:00:02Z",
      "avwap": 142.18,
      "distance_atr": -0.31,
      "state": "rejected"
    },
    {
      "anchor_id": "sol-break-2026-06-22-v1",
      "anchor_type": "support_break",
      "role": "break_cost_basis",
      "anchor_at": "2026-06-22T09:00:00Z",
      "known_at": "2026-06-22T11:00:00Z",
      "effective_anchor_at": "2026-06-22T09:00:01Z",
      "avwap": 141.74,
      "distance_atr": -0.22,
      "state": "failed_reclaim"
    }
  ],
  "metrics": {
    "reference_price": 140.92,
    "atr": 3.98,
    "primary_avwap": 142.18,
    "primary_avwap_distance_atr": -0.31,
    "overhead_volume_share": 0.61,
    "local_overhead_density": 0.68,
    "nearest_hvn_price": 142.05,
    "nearest_hvn_overhead_distance_atr": 0.28,
    "nearest_broken_support_price": 141.80,
    "nearest_broken_support_distance_atr": 0.22,
    "trapped_supply_proxy_max": 0.64,
    "overhead_confluence_families": 3,
    "nearest_zone_state": "failed_reclaim",
    "rejection_followthrough_atr": 0.47
  },
  "summary": "SOL failed a reclaim into a three-way cluster of decline AVWAP, prior support, and high-volume trade-profile supply.",
  "drivers": [
    "The reclaim above broken support failed within two completed one-hour bars",
    "Decline AVWAP and the nearest high-volume node overlap within 0.1 ATR",
    "61% of relevant profile notional is above the current price"
  ],
  "contradictions": [
    "The bounce remains above its own anchored VWAP"
  ],
  "missing": [],
  "data_quality": {
    "coverage": 0.94,
    "trade_time_coverage": 0.96,
    "candle_coverage": 1.0,
    "anchor_provenance_quality": 1.0,
    "profile_coverage": 0.93,
    "maximum_gap_seconds": 74,
    "last_complete_close_time": "2026-06-24T12:00:00Z",
    "stale_seconds": 0
  },
  "module_version": "1.0.0",
  "feature_version": "1.0.0",
  "source_version": "hl-trades-v1",
  "anchor_policy_version": "overhead-anchor-v1",
  "level_detector_version": "sr-zones-v1",
  "profile_version": "log-profile-trade-v1",
  "state_version": "reclaim-state-v1",
  "feature_mask": "trade-full-v1",
  "calibration_version": "overhead-trade-full-2026-06"
}
```

### Finding field contract

| Field | Required | Contract |
| --- | --- | --- |
| `module_id` | yes | Stable registry key |
| `module_name` | yes | Human-readable name |
| `status` | yes | `available`, `partial`, `unavailable`, or `error` |
| `evaluated_at` | yes | UTC evidence cutoff |
| `subject` | yes | Canonical Hyperliquid instrument |
| `verdict` | yes | `bounce_failure`, `hold_or_pump`, `neutral`, or `insufficient_evidence` |
| `failure_score` | yes | Directional value in `[-1, 1]` |
| `reliability` | yes | Calibration reliability in `[0, 1]` |
| `freshness` | yes | Freshness factor in `[0, 1]` |
| `confidence` | yes | Explanatory confidence in `[0, 1]` |
| `calibration_status` | yes | Shared calibration state |
| `log_likelihood_ratio` | yes | Effective bounded odds contribution |
| `odds_multiplier` | yes | Exactly `exp(log_likelihood_ratio)` |
| `sample_size` | yes | Matching calibration sample size or `0` |
| `source` | yes | Venue, mode, instrument, and intervals |
| `anchors` | yes | Selected anchor provenance; may be empty |
| `metrics` | yes | Raw machine values; unavailable metrics are `null` |
| `summary` | yes | Deterministic concise sentence |
| `drivers` | yes | Supporting observations |
| `contradictions` | yes | Opposing observations |
| `missing` | yes | Machine-readable reason codes |
| `data_quality` | yes | Coverage, gaps, finality, and freshness |
| version fields | yes | Exact source/feature/detector/calibration semantics |

Allowed calibration states:

```text
walk_forward_calibrated
provisional
stale_calibration
unsupported_feature_mask
not_applicable
```

The final failure probability belongs to the central rating engine.

## Missing, partial, stale, and failed data

### Status matrix

| Condition | Status | Directional metrics | Odds impact |
| --- | --- | --- | --- |
| Valid full trade mode and matching calibration | `available` | full | calibrated |
| Valid candle proxy and matching candle calibration | `available` | proxy | calibrated |
| Optional anchors or one evidence family missing | `partial` | available subset | calibrated only for matching feature mask |
| Trade gaps force valid candle fallback | `available` or `partial` | candle mode | only candle-mode calibration |
| No eligible primary anchor and fallback disabled | `unavailable` | optional diagnostics | neutral |
| Candle history below minimum | `unavailable` | optional diagnostics | neutral |
| Reference price stale | `unavailable` | no current interaction state | neutral |
| Only unfinished interaction candle available | `partial` or `unavailable` | prior confirmed state only | matching calibration or neutral |
| Structure-only mode without calibration | `partial` | structure diagnostics | neutral |
| Valid metrics but no matching artifact | `available` or `partial` | yes | neutral |
| Unexpected internal exception | `error` | safe context only | neutral |

### Required degradation behavior

- Missing trades may degrade to candle mode when candle mode is enabled.
- Trade mode must not fill missing trade intervals with candle volume.
- Missing profile data may retain AVWAP and structural features under a
  matching partial feature mask.
- Missing structural-level history may retain AVWAP/profile features under a
  matching partial feature mask.
- Missing `bounce_start_at` removes bounce-relative features.
- Missing setup-supplied anchors may use eligible detector anchors.
- If all eligible anchors are diagnostic-only, odds remain neutral.
- A stale reference price invalidates current interaction states.
- A source mode change requires a new feature mask and calibration lookup.
- A newly listed instrument may produce diagnostic metrics but remains neutral
  until minimum history and calibration requirements are met.
- An internal exception is caught and returned as `error`.

### Missing reason codes

Use machine-readable codes including:

```text
target_history_missing
target_history_insufficient
target_candles_stale
target_trades_missing
target_trades_gapped
target_trades_stale
duplicate_trades_unresolved
invalid_trade_values
unfinished_candle_only
reference_price_missing
reference_price_stale
setup_anchor_missing
setup_anchor_known_at_missing
eligible_anchor_missing
anchor_after_evaluation
anchor_source_history_missing
anchor_alignment_excessive
bounce_anchor_missing
decline_anchor_missing
profile_history_insufficient
profile_coverage_insufficient
profile_denominator_zero
level_history_insufficient
structural_levels_missing
interaction_history_insufficient
atr_missing
atr_zero
unsupported_source_mode
unsupported_feature_mask
calibration_missing
calibration_version_mismatch
calibration_not_available_as_of
```

Unavailable metrics are `null`, not zero. A missing profile is not
`overhead_volume_share = 0`.

### Example unavailable finding

```json
{
  "module_id": "hyperliquid.overhead_supply.v1",
  "module_name": "Anchored VWAP and Overhead Supply",
  "status": "unavailable",
  "evaluated_at": "2026-06-24T12:00:00Z",
  "subject": "XYZ",
  "verdict": "insufficient_evidence",
  "failure_score": 0,
  "reliability": 0,
  "freshness": 0,
  "confidence": 0,
  "calibration_status": "not_applicable",
  "log_likelihood_ratio": 0,
  "odds_multiplier": 1,
  "sample_size": 0,
  "source": {
    "venue": "hyperliquid",
    "instrument": "XYZ",
    "source_mode": null
  },
  "anchors": [],
  "metrics": {},
  "summary": "No point-in-time eligible anchor has sufficient finalized history.",
  "drivers": [],
  "contradictions": [],
  "missing": [
    "eligible_anchor_missing",
    "target_history_insufficient"
  ],
  "data_quality": {
    "coverage": 0.18,
    "completed_bars": 11,
    "stale_seconds": 0
  },
  "module_version": "1.0.0",
  "feature_version": "1.0.0",
  "source_version": "hl-candles-v1",
  "anchor_policy_version": "overhead-anchor-v1",
  "level_detector_version": "sr-zones-v1",
  "profile_version": "log-profile-candle-proxy-v1",
  "state_version": "reclaim-state-v1",
  "feature_mask": "insufficient-history",
  "calibration_version": null
}
```

Unavailable, error, provisional, stale, mismatched, and unsupported findings
always contribute:

```text
log_likelihood_ratio = 0
odds_multiplier = 1
```

## Calibration and odds conversion

Outcome labels come from the central strategy evaluator. This module must not
define a private target, stop, invalidation rule, holding period, or execution
assumption.

For a short relief-bounce setup, an example central outcome is:

```text
bounce_failure:
    target is reached before stop/invalidation/holding-window expiry

hold_or_squeeze:
    stop or invalidation occurs before target, or the centrally defined
    non-failure outcome occurs
```

The exact outcome and strategy versions are stored with every calibration
artifact.

### Calibration strata

At minimum, calibration separates:

```text
hl_trade_full
hl_trade_avwap_candle_profile
hl_candle_proxy
structure_only
```

Additional separation may be required for:

- Interaction interval
- Vanilla perpetual versus HIP-3 instrument
- Setup-relative versus trailing profile
- Full versus partial feature mask
- Strategy family
- Structural-anchor policy

Pool strata only when out-of-sample analysis supports shared behavior. Never
pool modes merely to increase nominal sample size.

### Walk-forward procedure

1. Detect each setup using information available at its historical decision
   time.
2. Freeze setup boundaries and setup-owned anchors.
3. Reconstruct only anchors and levels with `known_at <= evaluation_at`.
4. Build the immutable AVWAP/profile/structure snapshot.
5. Assign exact source mode, feature mask, and semantic versions.
6. Fit bin-level transformations, normalizers, state interactions, and score
   parameters on the training window only.
7. Generate scores for the next chronological validation window.
8. Map score and key state interactions to failure odds with shrinkage toward
   the strategy base rate.
9. Purge training setups whose outcome windows overlap validation.
10. Apply an embargo at least as long as the maximum outcome holding window
    when adjacent setups share future bars.
11. Concatenate only out-of-sample predictions for acceptance reporting.

Use expanding or rolling chronological folds. Random splits are prohibited.

### Clustered observations

Many coins reject the same market-wide level during one liquidation or relief
rally. Report uncertainty clustered by:

```text
market_event_bucket
evaluation_date
symbol
```

The initial market-event bucket may group setups within six hours. Report both
raw and effective sample size. A calibration dominated by one broad market
event is provisional even when raw setup count is large.

### Score-to-odds mapping

For a calibrated score/state bucket:

```text
module_odds =
    p_failure_given_evidence
    / (1 - p_failure_given_evidence)

base_odds =
    strategy_base_failure_rate
    / (1 - strategy_base_failure_rate)

raw_odds_multiplier =
    module_odds / base_odds

raw_log_likelihood_ratio =
    ln(raw_odds_multiplier)
```

Use beta-binomial shrinkage, monotonic isotonic mapping when justified, a
regularized logistic model, or another documented conservative method.
Sparse failed-reclaim or confluence states must shrink strongly toward the
base rate.

Recommended initial module cap:

```text
raw_log_likelihood_ratio in [-0.70, 0.70]
```

Quality discount:

```text
effective_log_likelihood_ratio =
    clamp(
        raw_log_likelihood_ratio
        * data_quality
        * freshness
        * calibration_reliability,
        -maximum_log_likelihood_impact,
        +maximum_log_likelihood_impact
    )

odds_multiplier =
    exp(effective_log_likelihood_ratio)
```

Quality and reliability may attenuate an adjustment but may not reverse its
sign or create an adjustment for an uncalibrated mode.

### Correlation-group rule

The module contributes one LLR to:

```text
correlation_group = price-structure
```

The rating engine must not add:

```text
avwap_llr
profile_llr
old_resistance_llr
trapped_supply_llr
rejection_llr
```

as independent contributions. They are internal features of one finding.

Module 05 bounce quality shares the `price-structure` group. The central engine
must cap or jointly calibrate their combined contribution because both may
encode rejection and weak bounce behavior.

### Minimum production gates

Initial recommended release gates:

```text
raw labeled setups >= 200
effective sample size >= 120
walk-forward folds >= 4
each production source mode independently passes gates
no fold contributes more than 50% of validation observations
no market-event cluster dominates the reported effect
out-of-sample Brier score and log loss are not materially worse than base rate
score/state relationship is stable enough to justify the mapping
artifact matches every semantic version and feature mask
```

If a gate fails:

```text
calibration_status = provisional
log_likelihood_ratio = 0
odds_multiplier = 1
```

### Calibration reporting

Track at minimum:

- Raw and effective sample size
- Symbol count and market-event cluster count
- Strategy base failure rate
- Failure rate by score quintile
- Failure rate by nearest-zone state
- Failure rate by source mode
- Failure rate by anchor type
- Failure rate by confluence family count
- Failure rate by distance-to-zone bucket
- Brier score and Brier skill score
- Log loss
- Expected calibration error
- Reliability table
- Odds lift with confidence intervals
- Results by liquidity band
- Results by market regime
- Results by vanilla perpetual and HIP-3 scope
- Walk-forward fold stability
- Sensitivity to bin width, level width, and state buffers
- Trade-mode versus candle-proxy divergence
- Incremental value beyond Module 05 bounce quality

The last item is mandatory. A useful standalone signal that adds no
out-of-sample value after the price-structure group combiner should not receive
an independent production budget.

## Leakage prevention

The implementation must enforce:

- Use only candles with `close_time <= evaluation_at`.
- Use only trades with `exchange_time <= evaluation_at`.
- Respect historical receipt-time policy for live-known simulations.
- Exclude unfinished candles and provisional trade buckets.
- Freeze setup boundaries and setup-supplied anchors.
- Require `known_at <= evaluation_at` for every detected anchor and level.
- Delay swing availability by right-side confirmation bars.
- Define support before its break.
- Fit ATR, volume baselines, prominence, normalizers, thresholds, and weights
  on eligible historical data only.
- Do not select the anchor whose AVWAP is closest to the later rejection.
- Do not select the profile window that maximizes later predictive lift outside
  the training fold.
- Do not use future lower-interval data to reconstruct unavailable historical
  intrabar profiles.
- Select calibration artifacts published by `calibration_as_of`.
- Freeze source mode and feature mask for each historical snapshot.
- Do not overwrite historical findings after collector repair; publish a new
  reconciled snapshot/version.
- Keep final test-period results untouched until rules and versions are frozen.

Required invariance:

> Appending arbitrary future candles, trades, metadata, anchors, or level
> events after `evaluation_at` must not change the canonical serialized finding
> for that historical cutoff.

### Required leakage fixtures

1. **Future candle append:** append extreme future candles and assert the
   finding is byte-identical.
2. **Future trade append:** append large trades at the AVWAP and assert the
   earlier AVWAP/profile is unchanged.
3. **Swing confirmation:** show that a pivot event is ineligible before its
   right-side confirmation bar closes and eligible afterward.
4. **Future-best-anchor trap:** create several historical anchors, then a later
   perfect rejection at one of them; assert earlier anchor selection does not
   change.
5. **Support-before-break:** create a level only visible after the break and
   assert it cannot become a historical broken-support feature.
6. **Partial candle mutation:** mutate the current unfinished candle and assert
   calibrated output is unchanged.
7. **Trade repair policy:** add repaired trades after the original live cutoff
   and assert original snapshots remain unchanged while a reconciled version
   may differ.
8. **Profile-grid stability:** append a future all-time high and assert old bin
   identities do not shift.
9. **Normalizer isolation:** change validation/test distributions and assert
   training transforms are unchanged.
10. **Outcome isolation:** change labels after the fold cutoff and assert the
    earlier artifact is unchanged.
11. **Calibration publication cutoff:** publish a later artifact and assert a
    historical simulation keeps the artifact available at its original
    `calibration_as_of`.
12. **Input-order invariance:** shuffle candle and trade rows and assert
    deduplicated canonical output is identical.
13. **Timezone invariance:** represent equivalent instants with different
    offsets and assert identical anchors, states, and features.

## Tests

### Parser and collection tests

- Parse recorded Hyperliquid candle responses.
- Preserve candle open and close timestamps.
- Parse numeric strings safely.
- Mark finalized and provisional candles correctly.
- Parse recorded Hyperliquid trade messages.
- Deduplicate trade IDs and composite keys.
- Reject invalid price or size.
- Preserve canonical HIP-3 names and dex scope.
- Merge initialization, WebSocket updates, and gap repair idempotently.
- Distinguish true zero activity from collector outage.
- Persist collector gaps and parser versions.

### Anchor tests

- Setup-supplied anchor is preferred.
- Anchor event and known times are distinct.
- Swing high becomes eligible only after right-side confirmation.
- Plateau ties select the documented bar.
- Bearish impulse uses pre-known ATR and volume baselines.
- Support-break anchor requires support known before break.
- Bounce anchor never moves to a later lower low.
- Maximum-age filtering is deterministic.
- Unsupported detector version is rejected.
- Tie-breaking is stable under source row reordering.
- At most the configured anchor count enters the score.

### AVWAP formula tests

- Exact trade VWAP on a hand-calculated fixture.
- Candle typical-price VWAP on a hand-calculated fixture.
- Zero and invalid volume guards.
- Duplicate trades do not double-count.
- Partial first candle is excluded in candle mode.
- Exact post-anchor trades are included in trade mode.
- AVWAP variance and bands match hand calculations.
- Price/ATR distance signs follow the short-side convention.
- AVWAP slope uses only eligible prior cutoffs.
- Trade and candle modes never share one source label.

### Volume-profile tests

- Deterministic log-bin index.
- Grid does not shift when future extremes are appended.
- Trade notional sums exactly across bins.
- Candle range allocation conserves proxy notional.
- Zero-range candle allocates to one bin.
- Smoothing conserves total weight after boundary normalization.
- POC tie-breaking is deterministic.
- Value-area expansion follows documented adjacent-bin rules.
- HVN prominence and separation are deterministic.
- Overhead volume share uses the correct upper bound.
- Missing denominator returns `null`, not zero.
- Profile window ends exactly at `evaluation_at`.

### Structural-level tests

- Pivot events are delayed until confirmation.
- Touch reset prevents one test from becoming many touches.
- Zone clustering respects point-in-time ATR.
- Support exists before role reversal.
- Break requires completed close confirmation.
- Old resistance and broken support remain distinct provenance types.
- Accepted-above zones are invalidated for overhead scoring.
- Trapped-supply proxy uses pre-break volume only.
- Trapped-supply proxy is bounded and labeled as a proxy.
- Later deeper lows do not change an earlier proxy.

### State-machine tests

Use deterministic synthetic paths for every transition:

- `untested_below -> approaching_below`
- `approaching_below -> testing_from_below`
- `testing_from_below -> rejected`
- `testing_from_below -> reclaim_pending`
- `reclaim_pending -> reclaimed`
- `reclaimed -> accepted_above`
- `reclaim_pending -> failed_reclaim`
- `reclaimed -> failed_reclaim`
- `accepted_above -> invalidated`

Also test:

- A wick above does not equal reclaim.
- One close above does not equal acceptance when multiple closes are required.
- A rejection lacks confirmation until follow-through is known.
- State reconstruction is invariant to input order.
- State at an earlier cutoff is unchanged by later transitions.
- Interaction-interval fallback uses a separate feature mask.

### Behavioral tests

- Nearby three-family confluence with failed reclaim produces positive failure
  score.
- Accepted trade above the primary AVWAP and old resistance produces negative
  score.
- Strong but distant overhead zones have limited impact.
- High overhead profile share without a test is weaker than a confirmed
  rejection.
- Candle proxy and trade profile disagreement produces mixed evidence, not a
  fabricated full-mode conclusion.
- Reclaimed primary level outweighs weak distant supply.
- No active overhead zone produces neutral or holding evidence, not an error.
- A newly listed instrument with too little history stays neutral.

### Missing-data tests

- Missing target candles
- Insufficient candle history
- Missing trades with candle fallback enabled
- Missing trades with fallback disabled
- Trade gap inside an anchor window
- Duplicate trade conflict
- Missing reference price
- Stale reference price
- Missing setup anchor
- Missing anchor `known_at`
- No eligible detected anchors
- Missing bounce boundary
- Missing structural-level history
- Zero profile volume
- Missing ATR
- Incomplete current candle
- Unsupported source mode
- Unsupported feature mask
- Missing calibration artifact
- Malformed stored snapshot

### Leakage tests

- All required fixtures from the leakage section.
- Future bars cannot alter anchor ranking.
- Future metadata cannot rename historical instruments.
- Future profile range cannot shift historical bins.
- Future support touches cannot increase historical level strength.
- Future acceptance cannot invalidate an earlier active zone.
- Reconciled data cannot overwrite original decision-time snapshots.

### Calibration tests

- Random split configuration is rejected.
- Purging removes overlapping outcome windows.
- Embargo is applied.
- Training-only normalizers remain isolated.
- Sparse states shrink toward base odds.
- Source modes select different artifacts.
- Feature-mask mismatch produces neutral odds.
- Calibration published after `calibration_as_of` is rejected.
- Effective sample size reflects clustering.
- Quality discount attenuates but never reverses LLR.
- LLR cap is enforced.
- `odds_multiplier == exp(log_likelihood_ratio)`.
- Provisional artifact contributes exactly `1.0`.

### Contract and resilience tests

- Output validates against the shared `EvidenceFinding` schema.
- All four statuses are supported.
- Disabled module is never invoked.
- Import, construction, or evaluation error cannot crash the engine.
- Unavailable and error findings contribute multiplier `1`.
- Removing the module matches disabling it.
- Module returns one LLR, not component LLRs.
- Correlation-group metadata is `price-structure`.
- Raw metrics retain full precision.
- Summary, drivers, and contradictions are deterministic.
- Identical inputs produce identical canonical JSON and input hash.

### Integration tests

- Evaluate a complete `hl_trade_full` fixture.
- Evaluate a complete `hl_candle_proxy` fixture.
- Degrade from trade to candle mode after a recorded gap.
- Persist and retrieve anchors with `anchor_at` and `known_at`.
- Persist and retrieve a point-in-time structural level and break.
- Persist and retrieve immutable feature snapshots.
- Render selected anchors and zones through the evidence API.
- Verify existing scanners and backtests work with the module absent.

### UI tests

- Trade and candle-proxy badges are visibly different.
- Candle proxy is never labeled exact volume profile.
- Anchor event time and type appear in drill-down.
- Reclaim, rejection, and acceptance states render correctly.
- Missing data displays a reason rather than zero values.
- Provisional evidence states neutral odds.
- Drivers and contradictions render independently.
- Odds impact and confidence are separate.
- Invalidated zones are hidden by default but available in debug details.
- Charts never use future candles in a historical setup view.

## UI and explanation requirements

Card title:

```text
Anchored VWAP & Overhead Supply
```

Primary failure presentation:

```text
Failed reclaim into overhead supply
Odds impact: x1.40
Confidence: 78%
Source: Hyperliquid trades
```

Primary holding presentation:

```text
Primary overhead zone reclaimed and accepted
Odds impact: x0.78
Confidence: 74%
```

Candle-mode presentation:

```text
Overhead structure detected
Source: Hyperliquid candle proxies
```

### Required visible fields

- Source mode
- Reference price and evaluation cutoff
- Primary anchor type and event time
- Primary AVWAP and ATR-normalized distance
- Nearest active overhead zone
- Zone component families
- Current interaction state
- Nearest high-volume node or candle-profile proxy node
- Broken-support level when relevant
- Trapped-supply proxy label when relevant
- Profile and source coverage
- Freshness
- Calibration status and sample size
- Odds impact
- Confidence

### Explanation examples

Failure:

> Price briefly reclaimed broken support, then closed back below a zone where
> the decline AVWAP and Hyperliquid trade-profile high-volume node overlap.

Holding:

> Price has remained above the primary decline AVWAP and prior resistance for
> three completed one-hour bars, weakening the overhead-supply thesis.

Provisional:

> A candle-derived supply cluster is visible, but this source mode is not yet
> included in probability because walk-forward calibration is insufficient.

Unavailable:

> No eligible point-in-time anchor has enough finalized Hyperliquid history.

Do not write:

```text
64% of holders are trapped above price
```

Acceptable:

```text
The trapped-supply proxy is elevated because substantial pre-break volume
traded near the level and price has remained below it.
```

### Chart treatment

The drill-down chart should show:

- Candlesticks through `evaluation_at`
- Primary and secondary AVWAP lines
- Optional AVWAP bands
- Shaded structural/profile zones
- Profile histogram aligned to the price axis
- `decline_start_at`, `bounce_start_at`, and `evaluation_at`
- Anchor event markers
- Anchor `known_at` in tooltip
- Reclaim/rejection transition markers
- Data gaps

Historical charts must hard-stop at `evaluation_at` by default. A post-outcome
review may reveal later candles only after an explicit UI action and must
visually separate evidence-time data from outcome-time data.

Recommended zone colors:

- Active overhead: amber
- Confirmed rejection/failed reclaim: red
- Reclaimed pending acceptance: blue
- Accepted/invalidation: muted green
- Missing/proxy uncertainty: gray hatch or dashed outline

Color cannot be the only state indicator. Include labels and patterns suitable
for color-vision deficiency.

### UI/API mapping

| UI element | Finding field(s) | Display rule |
| --- | --- | --- |
| Evidence label | `verdict`, `failure_score`, strongest state | Versioned thresholds |
| Odds impact | `odds_multiplier`, `log_likelihood_ratio` | Show `x1.00` and neutral reason when uncalibrated |
| Confidence | `confidence` | Separate percentage |
| Status | `status` | Available, partial, unavailable, error |
| Source badge | `source.source_mode` | Explicit trade or candle proxy |
| Anchor list | `anchors[]` | Type, event, known time, AVWAP, state |
| Primary AVWAP | `metrics.primary_avwap` | Price precision appropriate to instrument |
| AVWAP distance | `metrics.primary_avwap_distance_atr` | Signed ATR and percentage |
| Profile | profile metrics | Label proxy when candle-derived |
| Structural level | broken-support/resistance metrics | Show zone edges, not false single-price precision |
| Trapped supply | proxy metrics | Always include “proxy” |
| Zone state | interaction metrics | Human label plus confirmation time |
| Drivers | `drivers[]` | Maximum three strongest |
| Contradictions | `contradictions[]` | Maximum two strongest |
| Missing | `missing[]` | Human copy backed by reason codes |
| Quality | `data_quality` | Coverage, gaps, last complete row |
| Calibration | status, sample, version | Show walk-forward sample count |
| Versions | version fields | Debug/details panel |

UI formatting may round prices and percentages, but persisted and scored values
remain unrounded.

## Implementation recommendations

### Recommended files

```text
src/qualla/evidence/modules/hyperliquid_overhead_supply.py
src/qualla/evidence/features/anchored_vwap.py
src/qualla/evidence/features/volume_profile.py
src/qualla/evidence/features/price_structure.py
src/qualla/evidence/features/reclaim_states.py
src/qualla/evidence/calibration/overhead_supply.py
src/qualla/evidence/storage/overhead_supply.py

src/qualla/hyperliquid/trades.py
src/qualla/hyperliquid/candles.py

tests/evidence/modules/test_hyperliquid_overhead_supply.py
tests/evidence/features/test_anchored_vwap.py
tests/evidence/features/test_volume_profile.py
tests/evidence/features/test_price_structure_levels.py
tests/evidence/features/test_reclaim_states.py
tests/evidence/modules/test_overhead_supply_missing_data.py
tests/evidence/modules/test_overhead_supply_leakage.py
tests/evidence/calibration/test_overhead_supply_calibration.py
tests/evidence/integration/test_overhead_supply_fixtures.py
```

Likely shared files to extend:

```text
src/qualla/evidence/contracts.py
src/qualla/evidence/registry.py
src/qualla/evidence/rating.py
src/qualla/evidence/api.py
src/qualla/ui_server.py
src/qualla/ui_static/app.js
src/qualla/ui_static/styles.css
src/qualla/hyperliquid.py
src/qualla/storage.py
```

These are recommendations, not authorization to duplicate existing clients or
storage abstractions.

### Repository-specific guidance

- Extend `src/qualla/hyperliquid.py` and its existing `normalize_candles`
  semantics rather than creating a conflicting candle parser.
- Extend `src/qualla/storage.py` additively or place evidence storage behind a
  shared adapter. Preserve current CSV workflows until an intentional
  migration is approved.
- The existing candle table uses `time` and optional `end_time`; evidence
  ingestion should explicitly normalize these to open/close semantics and
  finality.
- Do not calculate production evidence directly inside
  `src/qualla/ui_server.py`. The UI server should serialize persisted findings.
- Keep the evidence package import optional so existing CLI, scanner, backtest,
  and UI flows work when the package is absent.
- Share normalized trades with the spot/perpetual and trade-flow modules.
  There should be one Hyperliquid trade recorder, not one per evidence module.
- Share structural boundaries from the setup engine. Do not create a private
  retrospective setup detector inside this module.

### Recommended module interface

```python
class HyperliquidOverheadSupplyModule:
    module_id = "hyperliquid.overhead_supply.v1"
    correlation_group = "price-structure"

    def evaluate(
        self,
        context: EvidenceContext,
    ) -> EvidenceFinding:
        ...
```

Recommended internal boundaries:

```text
Hyperliquid collectors
    -> immutable normalized candles/trades
    -> point-in-time anchor and level store
    -> AVWAP/profile feature builder
    -> interaction-state replay
    -> immutable feature snapshot
    -> calibration lookup
    -> EvidenceFinding
```

The evaluator performs no network I/O.

### Recommended typed models

```python
@dataclass(frozen=True)
class PriceStructureAnchor:
    anchor_id: str
    anchor_type: str
    role: str
    anchor_at: datetime
    known_at: datetime
    effective_anchor_at: datetime
    anchor_price: Decimal | None
    source_interval: str
    detector_version: str


@dataclass(frozen=True)
class PriceZone:
    zone_id: str
    lower: Decimal
    center: Decimal
    upper: Decimal
    component_types: tuple[str, ...]
    component_ids: tuple[str, ...]
    known_at: datetime
    state: str
    state_known_at: datetime


@dataclass(frozen=True)
class SourceCoverage:
    mode: str
    start_at: datetime
    end_at: datetime
    expected_buckets: int
    observed_buckets: int
    maximum_gap_seconds: int
    coverage: float
```

Use `Decimal` at ingestion and persistence boundaries. `float64` is acceptable
for vectorized feature computation when tests define numerical tolerances.

### Recommended configuration

```yaml
evidence:
  modules:
    hyperliquid_overhead_supply:
      enabled: true
      module_version: "1.0.0"
      feature_version: "1.0.0"
      correlation_group: price-structure

      source:
        preferred_mode: hl_trade_full
        allow_candle_fallback: true
        allow_structure_only: false
        historical_availability_policy: live_known

      intervals:
        structure: 4h
        interaction: 1h
        candle_profile: 1h
        trade_bucket: 1m

      anchors:
        maximum_primary_overhead: 2
        include_bounce_anchor: true
        maximum_age_days: 90
        swing_left_bars: 3
        swing_right_bars: 3
        minimum_prominence_atr: 1.0
        maximum_alignment_delay_seconds: 3600

      avwap:
        candle_price: hlc3
        minimum_base_volume: 0
        minimum_trade_time_coverage: 0.90
        bands_enabled: true

      profile:
        minimum_history_days: 3
        trailing_fallback_days: 30
        maximum_history_days: 90
        minimum_bin_bps: 10
        atr_bin_fraction: 0.10
        minimum_bin_log: 0.001
        maximum_bin_log: 0.01
        smoothing_kernel: [0.25, 0.50, 0.25]
        value_area_share: 0.70
        maximum_hvn_count: 5
        overhead_search_atr: 3.0
        minimum_coverage: 0.85

      levels:
        merge_bps: 20
        merge_atr_fraction: 0.15
        touch_reset_atr: 0.50
        minimum_touches: 2
        break_confirmation_bars: 2
        minimum_break_bps: 15
        break_atr_fraction: 0.10
        maximum_active_zones: 3

      states:
        test_buffer_bps: 10
        test_buffer_atr_fraction: 0.05
        acceptance_buffer_bps: 10
        acceptance_buffer_atr_fraction: 0.05
        rejection_followthrough_atr: 0.25
        acceptance_closes: 2
        minimum_acceptance_duration_bars: 2
        failed_reclaim_window_bars: 4

      quality:
        finalization_grace_seconds: 5
        hard_stale_seconds: 3900
        minimum_candle_coverage: 0.85
        minimum_level_history_coverage: 0.80

      scoring:
        minimum_feature_coverage: 0.70
        distance_half_life_atr: 1.0
        maximum_confluence_bonus: 0.30
        maximum_log_likelihood_impact: 0.70

      calibration:
        minimum_raw_samples: 200
        minimum_effective_samples: 120
        minimum_walk_forward_folds: 4
```

All values are initial research defaults. Changes that alter source inclusion,
anchor selection, profile shape, state transitions, or scoring require a new
semantic version and calibration compatibility review.

### API exposure

Expose through:

```http
GET /api/evidence/{setup_id}
```

Optional diagnostic endpoint:

```http
GET /api/evidence/{setup_id}/modules/hyperliquid.overhead_supply.v1
```

Optional chart-data endpoint:

```http
GET /api/evidence/{setup_id}/modules/hyperliquid.overhead_supply.v1/chart
```

The chart endpoint may return bounded AVWAP series, profile bins, zones, and
state transitions. It must enforce the historical evaluation cutoff unless an
explicit post-outcome review mode is requested.

Useful collector-health endpoint:

```http
GET /api/evidence/health/hyperliquid-market-structure
```

It may expose candle/trade gaps and latest finalized timestamps. It does not
calculate setup odds.

### Performance recommendations

- Pre-aggregate trades into immutable one-minute price-volume bins while
  retaining raw events for audit.
- Cache cumulative price-volume sums per anchor-independent time partition for
  faster AVWAP queries.
- Use sparse profile maps keyed by deterministic log-bin index.
- Precompute confirmed pivot events and level clusters incrementally.
- Replay state only from the later of zone creation, break confirmation, or
  setup bounce start.
- Bound API chart payloads by selected anchors and active zones.
- Hash ordered source identities instead of serializing raw trades into the
  feature snapshot.

Performance optimizations must preserve exact equivalence with the reference
implementation. Add golden tests comparing optimized and straightforward
calculations.

## Optional Lego-module contract

Register through capability discovery:

```python
registry.register(
    module_id="hyperliquid.overhead_supply.v1",
    factory=HyperliquidOverheadSupplyModule,
    correlation_group="price-structure",
    required_capabilities={
        "hyperliquid_finalized_candles",
        "setup_evaluation_context",
    },
    optional_capabilities={
        "hyperliquid_trades",
        "persisted_setup_anchors",
        "persisted_price_structure_levels",
        "lower_interval_candles",
    },
)
```

Behavior:

- If disabled, the registry does not instantiate the module.
- If required capabilities are absent, the engine records it as unavailable or
  omits it according to the shared registry contract.
- If optional trade capability is absent, the module may select candle mode.
- If persisted anchors are absent, the module may run the point-in-time
  detector.
- Import, construction, and evaluation failures are isolated.
- No other module imports implementation details from this module.
- The rating engine accepts zero, one, or many findings.
- Removing the module cannot change setup generation.

This preserves the Lego property while allowing the richer trade mode to be
added after the candle-native Phase 2 implementation.

## Operational requirements

Operators need commands or jobs for:

```text
start/restart Hyperliquid candle collection
start/restart Hyperliquid trade collection
inspect and repair candle/trade gaps
reconcile duplicate or conflicting trade events
backfill candle history
import explicitly versioned historical data
build/rebuild point-in-time anchors and levels
build immutable feature snapshots
compare trade and candle-proxy modes
run walk-forward calibration
publish or roll back calibration artifacts
inspect module and collector health
```

Every rebuild command must require explicit:

```text
source_version
anchor_policy_version
level_detector_version
profile_version
state_version
feature_version
```

Do not provide an unversioned “recompute latest and overwrite” path for
historical evidence.

## Acceptance criteria

The module is ready for integration when:

- It selects anchors using event and known timestamps bounded by
  `evaluation_at`.
- It never retrospectively picks the best-looking anchor.
- It calculates exact trade AVWAP and separately labeled candle AVWAP proxy.
- It calculates exact trade profiles and separately labeled candle-profile
  proxies.
- Its profile bins and structural zones are deterministic and point-in-time.
- Old support exists before a break can create role-reversal supply.
- Trapped-holder evidence is explicitly represented as a proxy.
- Reclaim, rejection, acceptance, and failed-reclaim states replay from
  completed candles.
- It returns valid `available`, `partial`, `unavailable`, and `error`
  findings.
- Missing, failed, stale, unsupported, and uncalibrated findings contribute
  neutral odds.
- Trade and candle modes use matching source-specific calibration artifacts.
- Historical findings are unchanged when future market data or structure is
  appended.
- Walk-forward calibration uses purging, embargo, shrinkage, and clustered
  uncertainty.
- The rating engine caps correlation with other `price-structure` evidence.
- The UI explains source mode, anchors, zones, current state, contradictions,
  data quality, and odds impact.
- Existing scanner, backtest, CLI, and UI behavior is unchanged when the module
  is disabled or absent.

## References

- [Hyperliquid Info endpoint](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint)
- [Hyperliquid perpetuals Info endpoints](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint/perpetuals)
- [Hyperliquid WebSocket subscriptions](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/websocket/subscriptions)
- [Hyperliquid historical data](https://hyperliquid.gitbook.io/hyperliquid-docs/historical-data)
- [Official Hyperliquid Python SDK](https://github.com/hyperliquid-dex/hyperliquid-python-sdk)

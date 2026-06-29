# Module 04: Spot-versus-Perpetual Leadership

## Status

- Module ID: `hyperliquid.spot_perp_leadership.v1`
- Module type: optional evidence provider
- Primary venue: Hyperliquid
- Perpetual source: Hyperliquid only
- Preferred spot source: Hyperliquid spot
- Optional fallback: allowlisted external spot venue
- Primary feature interval: `1m`, aggregated into setup-relative and fixed horizons
- Correlation group: `venue-flow`
- Output: one standardized `EvidenceFinding`
- Trading authority: none

This module is an independent Lego piece. It may be disabled, missing,
unavailable, stale, partially populated, or fail during evaluation without
preventing setup detection, scanning, backtesting, or rating with the remaining
evidence modules. When it cannot produce calibrated evidence, it contributes
neutral odds.

The module must not place orders, reject setups, alter stops, choose an entry,
or independently decide whether a setup is valid.

## Purpose

The module answers:

> Is the move being led and confirmed by real spot demand, or is it being
> driven primarily by leveraged perpetual trading without comparable spot
> participation?

The primary trading hypotheses are:

- A bounce led by perpetual returns, perpetual taker buying, and widening
  perpetual premium while spot lags is more likely to be fragile and fail.
- A move led or confirmed by spot returns and spot taker buying, with a stable
  or narrowing perpetual premium, is more likely to hold or continue.
- A decline led by spot selling can indicate broad distribution and should not
  automatically be interpreted as bullish merely because the perpetual is
  weaker over one short window.
- Basis, relative returns, and CVD are related but non-identical observations.
  The module should prefer agreement among them and explicitly surface
  contradictions.

The module supplies evidence, not a causal claim. Cross-venue timing,
liquidity, market-maker inventory, quote-currency moves, funding, and feed
quality can all create apparent leadership without durable directional
information.

## Scope and module boundary

### Included

- Safe point-in-time mapping between one Hyperliquid perpetual and one spot
  pair
- Hyperliquid-native spot and perpetual price comparison
- Optional external spot fallback when native spot is absent or unusable
- Synchronized spot and perpetual log returns
- Perpetual premium/basis level, change, and surprise
- Spot and perpetual taker CVD, normalized by traded notional
- Spot-versus-perpetual return and CVD gaps
- Setup-relative leadership during the current decline and bounce
- Optional statistical lead/lag diagnostics
- Mapping, source, freshness, coverage, and quote-conversion quality

### Excluded

- Absolute perpetual CVD and absorption as standalone signals
- Funding and open-interest crowding
- Liquidation flow
- Order-book imbalance and depth
- Market-wide or sector-wide relative strength
- Token issuance, unlocks, or on-chain flows
- Trade execution or arbitrage

Absolute perpetual flow belongs to the trade-flow module. This module may use
perpetual CVD only to calculate a spot-minus-perpetual differential. The rating
engine must keep this module in the `venue-flow` correlation group and cap its
combined impact with other flow-derived modules.

## Operating modes and source hierarchy

The perpetual leg is always Hyperliquid. The spot leg follows this hierarchy:

1. Hyperliquid spot trades plus synchronized Hyperliquid perpetual trades.
2. Hyperliquid spot and perpetual prices without sufficient trade history.
3. Allowlisted external spot trades plus Hyperliquid perpetual trades.
4. Allowlisted external spot prices plus Hyperliquid perpetual prices.
5. No valid spot source: return `unavailable`.

The four usable modes are distinct feature and calibration populations:

| Source mode | Spot source | Return/basis features | Differential CVD | Calibration |
| --- | --- | --- | --- | --- |
| `hl_native_full` | Hyperliquid | yes | yes | native full |
| `hl_native_price_only` | Hyperliquid | yes | no | native price-only |
| `external_full` | One allowlisted external venue | yes | yes | venue-specific or approved pooled external |
| `external_price_only` | One allowlisted external venue | yes | no | venue-specific or approved pooled external |

The evaluator must never apply a calibration artifact from one row of this
table to another. A price-only finding may still be `available` if its own
price-only model is calibrated. It is `partial` when useful diagnostic metrics
exist but the active feature mode has incomplete coverage.

### Source selection rules

- Prefer valid Hyperliquid spot even when an external venue has more volume.
- Use an external venue only when external fallback is enabled and the native
  pair is absent, unmappable, stale, or below configured coverage/liquidity
  requirements.
- Select the external venue from a versioned allowlist and deterministic
  priority rule. Do not select whichever venue gives the strongest historical
  signal.
- Freeze the selected source for the complete evaluation horizon. Do not splice
  Hyperliquid and external spot data inside one feature window.
- Persist `source_mode`, venue, instrument ID, mapping version, and source
  selection reason in every feature snapshot.
- A source change creates a new snapshot and uses the matching calibration; it
  must not mutate a prior decision.

Recommended initial external behavior:

```yaml
external_spot:
  enabled: false
  venue_priority:
    - binance
    - coinbase
    - kraken
  allow_price_only: true
  allow_cross_venue_cvd: true
  permit_composite_spot: false
```

Venue names are examples, not mandatory dependencies. Each enabled adapter
must have recorded fixtures, documented aggressor-side semantics, point-in-time
instrument metadata, and a separately versioned quality policy.

## Hyperliquid data sources

### Perpetual metadata and contexts

Use the Hyperliquid Info endpoint:

```http
POST https://api.hyperliquid.xyz/info
Content-Type: application/json

{"type": "metaAndAssetCtxs"}
```

Use this response to discover the current perpetual universe and record the
canonical perpetual instrument name. HIP-3 names must retain their dex prefix,
for example `xyz:XYZ100`.

Current metadata is not evidence that a perpetual existed at an earlier
timestamp. Persist point-in-time metadata snapshots.

### Spot metadata and contexts

Use:

```http
POST https://api.hyperliquid.xyz/info
Content-Type: application/json

{"type": "spotMetaAndAssetCtxs"}
```

The spot metadata contains:

- A token table with stable token indexes, token IDs, names, decimal metadata,
  canonical flags, and optional contract identifiers
- A spot universe whose entries identify the base and quote token indexes,
  pair index, exchange-facing name, and canonical flag
- Asset contexts containing fields such as mark, mid, previous-day price, and
  daily notional volume

Build spot identity by joining universe token indexes to the token table. Do
not infer base and quote assets by splitting a display symbol.

The official SDK maps a human-readable `BASE/QUOTE` alias to the exchange pair
name, but the persisted mapping must retain the pair index and both token IDs.
Names are presentation fields, not durable identity.

The metadata and context arrays must be joined according to the documented
response contract and validated against each context's coin identifier. A
length mismatch, unexpected order, duplicate pair index, or contradictory coin
name invalidates that snapshot rather than silently shifting rows.

### Candles

Use `candleSnapshot` for initialization and gap repair:

```http
POST https://api.hyperliquid.xyz/info
Content-Type: application/json

{
  "type": "candleSnapshot",
  "req": {
    "coin": "@107",
    "interval": "1m",
    "startTime": 1782201600000,
    "endTime": 1782288000000
  }
}
```

The exact exchange-facing spot coin name must come from the point-in-time
metadata adapter. The example `@107` is illustrative and must never be
hardcoded for a token.

Request matching completed candles for:

- The mapped spot pair
- The target Hyperliquid perpetual
- The quote-conversion pair when the spot quote is not already the configured
  common quote

Persist locally because API snapshots alone are not a point-in-time historical
database.

### Trades and live prices

Subscribe to trades for both mapped instruments:

```json
{
  "method": "subscribe",
  "subscription": {
    "type": "trades",
    "coin": "@107"
  }
}
```

```json
{
  "method": "subscribe",
  "subscription": {
    "type": "trades",
    "coin": "SOL"
  }
}
```

For synchronized live prices, prefer:

1. Bid/ask midpoint from `bbo` or top-of-book `l2Book`
2. A recent trade-derived one-minute VWAP or last price
3. Finalized one-minute candle close for historical evaluation

`allMids` and asset contexts may support monitoring and gap detection.
Hyperliquid mark price may be shown diagnostically, but the primary executable
spot-versus-perpetual basis must not silently mix a mark price on one leg with
a trade or midpoint price on the other.

All calibrated historical calculations use persisted data. The evaluator must
not call Hyperliquid or an external venue directly.

## Safe pair mapping

Pair mapping is a prerequisite, not a string utility. A wrong mapping can
produce numerically plausible but meaningless evidence.

### Canonical identity

Represent the economic underlying independently from venue symbols:

```text
underlying_id
    -> Hyperliquid perpetual instrument
    -> Hyperliquid spot base token + quote token + pair
    -> optional external spot instrument
```

Recommended mapping record:

| Field | Type | Description |
| --- | --- | --- |
| `mapping_id` | string | Immutable mapping record ID |
| `mapping_version` | string | Mapping rules version |
| `underlying_id` | string | Internal economic asset identity |
| `valid_from` | timestamp | Inclusive point-in-time start |
| `valid_to` | timestamp/null | Exclusive point-in-time end |
| `perp_venue` | string | Always `hyperliquid` in v1 |
| `perp_dex` | string | Empty for the primary dex or HIP-3 dex name |
| `perp_instrument` | string | Canonical Hyperliquid perpetual name |
| `perp_underlying_units` | decimal | Underlying tokens represented by one instrument unit |
| `spot_venue` | string | `hyperliquid` or allowlisted fallback venue |
| `spot_instrument` | string | Venue-native request identifier |
| `spot_pair_index` | integer/null | Hyperliquid spot pair index when applicable |
| `spot_base_asset_id` | string | Token ID or venue-stable asset ID |
| `spot_quote_asset_id` | string | Token ID or venue-stable asset ID |
| `spot_underlying_units` | decimal | Underlying tokens represented by one spot base unit |
| `price_orientation` | string | `quote_per_base`; inverse mappings rejected by default |
| `quote_conversion_id` | string/null | Point-in-time conversion series |
| `mapping_confidence` | decimal | Quality score from 0 to 1 |
| `mapping_method` | string | `metadata_exact`, `manual_approved`, or other allowlisted method |
| `approved_by` | string/null | Audit field for manual exceptions |
| `raw_metadata_hash` | string | Source metadata audit hash |

### Required mapping checks

A mapping is usable only when all applicable checks pass:

1. The perpetual exists and is active at `evaluation_at`.
2. The spot pair exists and is active at `evaluation_at`.
3. Base and quote identities are resolved from metadata IDs, not ticker text.
4. The base economic asset matches `underlying_id`.
5. Any contract-size or ticker multiplier is explicit.
6. The pair orientation is known.
7. The quote currency is either the common quote or has a valid synchronized
   conversion series.
8. The mapping has one active record at `evaluation_at`.
9. No two active mappings claim the same venue instrument for conflicting
   underlyings.
10. The required metadata snapshot predates or equals `evaluation_at`.

Reject the mapping when any required check is ambiguous.

### Symbol aliases and multipliers

Never map by lowercasing and stripping suffixes. In particular:

- Do not assume `kTOKEN`, `1000TOKEN`, or similar perpetual names represent the
  unscaled spot token.
- Do not assume bridged, wrapped, or L1-specific tokens are economically
  identical.
- Do not assume duplicate ticker names on different contracts are the same
  token.
- Do not assume a token rename preserves identity.
- Do not assume `USD`, `USDC`, and `USDT` are exactly interchangeable.

Multipliers require metadata-backed or manually approved mapping records.

Normalize each venue price to common quote per one economic underlying token:

```text
normalized_price =
    raw_price
    * quote_to_common_rate
    / underlying_units_per_instrument_unit
```

Example:

```text
perp raw price                         = 8.20
perp underlying units per instrument  = 1,000
quote-to-common rate                  = 1.00
normalized perp price                 = 0.00820
```

Sizes normalize in the opposite direction:

```text
underlying_quantity =
    raw_size * underlying_units_per_instrument_unit
```

The normalized quote notional is:

```text
common_notional =
    raw_size
    * raw_price
    * quote_to_common_rate
```

The implementation should verify that the equivalent expression using
normalized price and underlying quantity agrees within decimal tolerance.

### Quote conversion

The default common quote is `USDC`. For a spot pair quoted in another asset:

```text
spot_price_common =
    spot_price_in_quote
    * quote_price_in_common
```

Rules:

- Use synchronized conversion prices with the same cutoff and bucket.
- Do not hardcode stablecoin parity.
- Record conversion source and staleness.
- Do not chain more than the configured maximum number of conversions; default
  is one.
- Reject a bucket when conversion data exceed the staleness threshold.
- Calibrate quote-converted modes separately if their behavior differs
  materially from direct-quote modes.

### Mapping confidence

Recommended initial confidence:

| Mapping | Confidence |
| --- | ---: |
| Exact Hyperliquid token-ID mapping, direct quote | `1.00` |
| Exact external asset-ID mapping, direct quote | `0.90` |
| Verified multiplier or one-hop quote conversion | subtract `0.05` each |
| Manually approved wrapped/economic equivalence | maximum `0.75` |
| Ticker-only inference | unusable |

Mapping confidence affects finding confidence, not directional score. A low
mapping-confidence finding must never receive a stronger odds adjustment.

## Stored data

Names are recommendations and may be adapted to an existing market-data layer
if the same identity, audit, and point-in-time guarantees are preserved.

### `instrument_identity_mappings`

Persist the full mapping record described above. Recommended unique constraint:

```text
(underlying_id, perp_venue, perp_instrument, spot_venue, valid_from)
```

Enforce non-overlapping validity ranges for the same mapping scope.

### `market_trades`

| Field | Type | Description |
| --- | --- | --- |
| `venue` | string | `hyperliquid` or external venue |
| `market_type` | string | `spot` or `perp` |
| `instrument_id` | string | Venue-native canonical identifier |
| `trade_id` | string | Venue trade ID or deterministic dedupe key |
| `exchange_time` | timestamp | Exchange event time |
| `received_at` | timestamp | Collector receipt time |
| `price` | decimal | Raw venue price |
| `size` | decimal | Raw venue size |
| `aggressor_side` | string | `buy`, `sell`, or `unknown` |
| `quote_asset_id` | string | Quote identity at collection time |
| `is_backfill` | boolean | Backfill provenance |
| `raw_payload_hash` | string | Audit and dedupe support |
| `parser_version` | string | Side and schema interpretation version |

Recommended unique key:

```text
(venue, market_type, instrument_id, trade_id)
```

If a source lacks a stable trade ID, use a documented composite key that
includes all available event identity fields. Never deduplicate solely by
timestamp.

### `market_price_buckets`

| Field | Type | Description |
| --- | --- | --- |
| `venue` | string | Price source venue |
| `market_type` | string | `spot`, `perp`, or `fx` |
| `instrument_id` | string | Canonical venue instrument |
| `interval` | string | Default `1m` |
| `open_time` | timestamp | Bucket start |
| `close_time` | timestamp | Bucket end |
| `open` | decimal | Raw open |
| `high` | decimal | Raw high |
| `low` | decimal | Raw low |
| `close` | decimal | Raw finalized close |
| `vwap` | decimal/null | Trade VWAP |
| `base_volume` | decimal/null | Base volume |
| `quote_volume` | decimal/null | Quote notional |
| `trade_count` | integer/null | Number of trades |
| `is_final` | boolean | Finalized bucket |
| `coverage_seconds` | integer | Observed seconds in bucket |
| `source_kind` | string | `trades`, `bbo`, `candle`, or other |
| `ingested_at` | timestamp | Audit timestamp |

### `spot_perp_feature_snapshots`

| Field | Type | Description |
| --- | --- | --- |
| `setup_id` | string | Setup being evaluated |
| `module_version` | string | Module implementation version |
| `feature_version` | string | Feature-definition version |
| `evaluation_at` | timestamp | Exact evidence cutoff |
| `bounce_start_at` | timestamp/null | Setup-owned bounce boundary |
| `decline_start_at` | timestamp/null | Setup-owned decline boundary |
| `underlying_id` | string | Economic identity |
| `mapping_id` | string | Frozen mapping record |
| `source_mode` | string | One of the four supported modes |
| `spot_venue` | string | Selected spot venue |
| `spot_instrument` | string | Frozen spot identifier |
| `perp_instrument` | string | Frozen Hyperliquid identifier |
| `feature_values_json` | JSON | Immutable raw and normalized features |
| `coverage_json` | JSON | Per-leg and per-feature coverage |
| `raw_score` | decimal/null | Pre-calibration directional score |
| `data_quality` | decimal | Composite quality |
| `created_at` | timestamp | Snapshot creation time |

Feature snapshots used in decisions or backtests are immutable. A mapping,
parser, formula, source, or normalizer change creates a new version.

## Time alignment and price construction

All comparisons require a common UTC grid.

Default historical grid:

```text
interval = 1 minute
bucket = [minute_start, minute_end)
```

Only buckets with `close_time <= evaluation_at` are eligible.

### Price precedence

For each leg and timestamp, use one matched price class:

1. Synchronized BBO midpoint on both legs
2. Synchronized trade VWAP on both legs
3. Finalized candle close on both legs

Do not use midpoint for spot and mark for perpetual in the same primary basis
observation. A lower-precedence matched pair is preferable to unlike price
classes.

For historical feature generation, finalized one-minute trade VWAP or candle
close is the default. For a provisional live UI, BBO midpoint may be displayed
if both legs are within the configured synchronization tolerance.

### Synchronization

Recommended defaults:

```yaml
alignment:
  interval: 1m
  live_max_timestamp_skew_seconds: 2
  historical_max_missing_buckets: 2
  maximum_forward_fill_buckets: 0
  minimum_window_coverage: 0.80
```

Use exact matched buckets for calibrated features. Do not forward-fill returns,
CVD, or basis through a trading halt. A diagnostic chart may visually connect
points, but the calculation must retain gaps.

When one leg lacks a bucket:

- Exclude that pairwise observation.
- Reduce feature coverage.
- Return `partial` or `unavailable` when coverage crosses configured
  thresholds.

## Formula definitions

Let:

```text
S_t = normalized spot price in common quote per underlying token
P_t = normalized perpetual price in common quote per underlying token
```

Every feature records its start timestamp, end timestamp, observation count,
and coverage.

### Perpetual basis/premium

Use log basis for modeling:

```text
log_basis_t = ln(P_t / S_t)
```

Use arithmetic basis points for display:

```text
basis_bps_t = 10,000 * (P_t / S_t - 1)
```

Hyperliquid perpetuals do not have a fixed maturity. Do not label this value
annualized futures basis.

Basis change over horizon `h`:

```text
basis_change_h =
    log_basis_t - log_basis_(t-h)
```

Positive basis change means the perpetual became richer relative to spot.
During a bounce, that is consistent with perpetual leadership. Negative change
means spot caught up or led.

Robust trailing basis surprise:

```text
basis_center_t = median(log_basis over prior W buckets)
basis_scale_t  = 1.4826 * MAD(log_basis over prior W buckets)

basis_z_t =
    (log_basis_t - basis_center_t)
    / max(basis_scale_t, basis_scale_floor)
```

Default:

```text
W = 7 completed days of one-minute buckets
minimum = 3 completed days
```

The window ends before the evaluated feature bucket. If the robust scale is
effectively zero, report the raw basis and omit `basis_z`.

### Synchronized returns

Use log returns:

```text
spot_return_h = ln(S_t / S_(t-h))
perp_return_h = ln(P_t / P_(t-h))
```

Define spot leadership as:

```text
return_gap_h = spot_return_h - perp_return_h
```

Interpretation:

- Positive: spot outperformed the perpetual over the horizon.
- Negative: the perpetual outperformed spot.
- Near zero: price confirmation or no detectable leadership.

Recommended fixed horizons:

```text
15m, 1h, 6h, 24h
```

Setup-relative horizons:

```text
return_gap_bounce =
    spot_return(evaluation_at, bounce_start_at)
    - perp_return(evaluation_at, bounce_start_at)

return_gap_decline =
    spot_return(bounce_start_at, decline_start_at)
    - perp_return(bounce_start_at, decline_start_at)
```

`bounce_start_at` and `decline_start_at` are immutable setup-engine inputs.
This module must not optimize or rediscover them from later price action.

### Trade signing and CVD

Each venue adapter must normalize documented trade-side semantics into:

```text
aggressor_sign_i =
    +1 for buyer-initiated trade
    -1 for seller-initiated trade
```

Never infer aggressor side from price movement when the feed provides no
reliable side. Trades with unknown side may count toward volume coverage but
must not enter signed CVD.

Common-quote signed notional:

```text
signed_notional_i =
    aggressor_sign_i
    * raw_size_i
    * raw_price_i
    * quote_to_common_rate_i
```

For venue `v` over window `[a, b]`:

```text
CVD_v(a, b) =
    sum(signed_notional_i)
```

Normalize for liquidity differences:

```text
notional_v(a, b) =
    sum(abs(signed_notional_i))

cvd_imbalance_v(a, b) =
    CVD_v(a, b) / notional_v(a, b)
```

`cvd_imbalance` lies in `[-1, 1]` when all included trades have valid sides.

Define spot CVD leadership:

```text
cvd_gap_h =
    cvd_imbalance_spot(h)
    - cvd_imbalance_perp(h)
```

Interpretation:

- Positive: spot taker flow is more buy-dominant than perpetual taker flow.
- Negative: perpetual taker flow is more buy-dominant, or spot is more
  sell-dominant.

Also persist:

```text
signed_side_coverage_v =
    known_side_trade_notional_v / total_trade_notional_v

trade_time_coverage_v =
    observed_trade_buckets_v / expected_trade_buckets
```

Omit CVD features unless both legs satisfy the configured signed-side and time
coverage thresholds.

### Volume confirmation

Optional supporting metric:

```text
spot_notional_share_h =
    spot_notional_h / (spot_notional_h + perp_notional_h)
```

Cross-venue spot and perpetual notional are comparable only after common-quote
conversion. This metric is diagnostic by default because venue market share
can change structurally.

### Statistical lead/lag diagnostic

For one-minute returns and positive lag `k`:

```text
rho_spot_leads(k) =
    corr(spot_return_t, perp_return_(t+k))

rho_perp_leads(k) =
    corr(perp_return_t, spot_return_(t+k))

lead_edge =
    max(rho_spot_leads(k), k in 1..K)
    - max(rho_perp_leads(k), k in 1..K)
```

Positive `lead_edge` indicates spot tends to lead; negative indicates the
perpetual tends to lead.

Recommended defaults:

```text
K = 5 one-minute buckets
window = prior 24 hours
minimum paired observations = 360
```

Lead/lag correlations are unstable under autocorrelation, asynchronous trading,
and regime changes. Keep this metric diagnostic until it demonstrates
walk-forward value. If used in scoring, estimate confidence with a
block-bootstrap or another dependence-aware method fitted only on training
data.

## Feature interpretation

### Bounce-failure evidence

A fragile, perpetual-led bounce is supported by a combination of:

- Negative `return_gap_bounce`
- Negative short-horizon return gaps
- Negative `cvd_gap_bounce`
- Positive `basis_change_bounce`
- High positive `basis_z`
- Negative `lead_edge`
- Rising perpetual price with weak, flat, or falling spot price
- Perpetual taker buying without comparable spot taker buying

### Holding/pump evidence

Spot-confirmed strength is supported by a combination of:

- Positive `return_gap_bounce`
- Positive spot CVD with weaker or neutral perpetual CVD
- Stable or narrowing perpetual basis
- Positive `lead_edge`
- Spot retaining gains when the perpetual briefly deleverages

### Contradictory states

The module must not force all inputs into one narrative. Examples:

- Spot leads returns while perpetual CVD is more buy-dominant.
- Spot CVD confirms but basis widens sharply.
- Perpetual leads the first 15 minutes but spot leads the complete bounce.
- Native spot is illiquid while external spot shows confirmation.
- Spot leads price during a broad selloff because the perpetual is liquidating,
  not because spot demand is strong.

These should appear in `contradictions[]`, feature metrics, and confidence.

## Raw module score

Normalize features with training-period distributions only:

```text
z(x) = robust_z_score(x)
```

Use training median and median absolute deviation, then clip normalized values
to `[-3, 3]`.

Define each component so positive means spot leadership:

```text
spot_leadership_score =
    0.30 * z(return_gap_bounce)
  + 0.20 * z(return_gap_1h)
  + 0.15 * z(return_gap_24h)
  + 0.20 * z(cvd_gap_bounce)
  + 0.10 * z(-basis_change_bounce)
  + 0.05 * z(-basis_z)
```

Convert to evidence-engine direction:

```text
failure_score =
    clamp(-spot_leadership_score / 3, -1, 1)
```

Semantics:

- `+1`: strong bounce-failure evidence
- `0`: neutral or contradictory evidence
- `-1`: strong holding/pump evidence

This formula is an initial deterministic specification, not a claim that the
weights are optimal.

### Feature-mode handling

- `cvd_gap_bounce` is excluded in price-only modes.
- `lead_edge` remains diagnostic until a later model version explicitly
  enables and calibrates it.
- Setup-relative features are omitted when the setup context lacks the
  corresponding boundary.
- Available weights may be renormalized only when the active source mode meets
  its versioned minimum feature coverage.
- Do not replace missing values with zero in the full-mode formula.
- Each source mode has its own normalizers, feature set, score version, and
  calibration artifact.
- A mode with no valid calibration produces neutral odds even when its
  directional score is available for explanation.

Recommended minimums:

```yaml
minimum_feature_coverage:
  hl_native_full: 0.75
  hl_native_price_only: 0.80
  external_full: 0.80
  external_price_only: 0.85
```

## Data quality and confidence

Directional score and data quality must remain separate.

Recommended quality components:

```text
data_quality =
    0.25 * mapping_confidence
  + 0.20 * price_pair_coverage
  + 0.20 * trade_time_coverage
  + 0.15 * signed_side_coverage
  + 0.10 * freshness_quality
  + 0.10 * quote_conversion_quality
```

For price-only modes, omit unavailable trade components and renormalize quality
weights according to a versioned policy.

Confidence additionally includes:

- Calibration sample size and out-of-sample stability
- Source-mode reliability
- Contradiction intensity
- Mapping type
- Native versus cross-venue comparability
- Feed gap and collector health
- Liquidity sufficiency on both legs

Data quality and confidence may attenuate a calibrated log-likelihood
adjustment according to the shared rating-engine policy. They must never change
its sign or manufacture an adjustment for an uncalibrated finding.

## Standard `EvidenceFinding`

Example native full-mode finding:

```json
{
  "module_id": "hyperliquid.spot_perp_leadership.v1",
  "module_name": "Spot vs Perp Leadership",
  "status": "available",
  "evaluated_at": "2026-06-24T12:00:00Z",
  "subject": "SOL",
  "verdict": "bounce_failure",
  "failure_score": 0.67,
  "reliability": 0.81,
  "freshness": 1.0,
  "confidence": 0.79,
  "calibration_status": "walk_forward_calibrated",
  "log_likelihood_ratio": 0.29,
  "odds_multiplier": 1.34,
  "sample_size": 241,
  "source": {
    "source_mode": "hl_native_full",
    "spot_venue": "hyperliquid",
    "spot_instrument": "@107",
    "perp_venue": "hyperliquid",
    "perp_instrument": "SOL",
    "common_quote": "USDC",
    "mapping_id": "sol-hl-spot-perp-2026-01",
    "mapping_version": "1.0.0",
    "mapping_confidence": 1.0
  },
  "metrics": {
    "basis_bps": 18.4,
    "basis_change_bounce_bps": 14.1,
    "basis_z": 1.7,
    "spot_return_bounce": 0.031,
    "perp_return_bounce": 0.046,
    "return_gap_bounce": -0.015,
    "return_gap_1h": -0.006,
    "return_gap_24h": -0.012,
    "spot_cvd_imbalance_bounce": 0.03,
    "perp_cvd_imbalance_bounce": 0.28,
    "cvd_gap_bounce": -0.25,
    "lead_edge": -0.08
  },
  "summary": "The bounce is being led by Hyperliquid perpetual buying while native spot price and taker flow lag.",
  "drivers": [
    "Perpetual return exceeded spot return by 1.5 percentage points during the bounce",
    "Perpetual taker flow was materially more buy-dominant than spot flow",
    "Perpetual premium widened by 14 basis points"
  ],
  "contradictions": [
    "Spot return remained positive over the latest hour"
  ],
  "missing": [],
  "data_quality": {
    "coverage": 0.93,
    "price_pair_coverage": 0.98,
    "spot_trade_time_coverage": 0.91,
    "perp_trade_time_coverage": 0.99,
    "spot_signed_side_coverage": 1.0,
    "perp_signed_side_coverage": 1.0,
    "quote_conversion_quality": 1.0,
    "stale_seconds": 0
  },
  "module_version": "1.0.0",
  "feature_version": "1.0.0",
  "calibration_version": "spl-hl-native-full-2026-06"
}
```

`failure_score`, `log_likelihood_ratio`, and `confidence` are distinct:

- `failure_score` is this module's directional evidence.
- `log_likelihood_ratio` is the out-of-sample calibrated odds impact.
- `confidence` describes trust in this finding.
- Final failure probability belongs to the rating engine.

### Required finding fields

The shared contract must expose at least:

```text
module_id
module_name
status
evaluated_at
subject
verdict
failure_score
reliability
freshness
confidence
calibration_status
log_likelihood_ratio
odds_multiplier
sample_size
source
metrics
summary
drivers[]
contradictions[]
missing[]
data_quality
module_version
feature_version
calibration_version
```

Recommended verdict values:

```text
bounce_failure
holding_strength
neutral
insufficient_evidence
```

## Missing, partial, stale, and failed data

Allowed statuses:

```text
available
partial
unavailable
error
```

### Status behavior

| Condition | Status | Odds impact |
| --- | --- | --- |
| Valid mapped native spot with calibrated full features | `available` | calibrated |
| Valid mapped price-only mode with its own calibration | `available` | calibrated |
| Some diagnostic features valid but active mode below full coverage | `partial` | calibrated only if partial mode explicitly supports it |
| No valid spot mapping or source | `unavailable` | neutral |
| Perpetual data missing or stale | `unavailable` | neutral |
| Mapping ambiguous | `unavailable` | neutral |
| Only unfinalized historical buckets available | `unavailable` | neutral |
| External fallback available but disabled | `unavailable` | neutral |
| Active source mode uncalibrated | `available` or `partial` | neutral |
| Internal exception or malformed payload | `error` | neutral |

### Required degradation rules

- Missing native spot may fall back externally only when configuration allows.
- Missing spot trades may degrade to the matching price-only mode.
- Missing CVD on one leg means no differential CVD feature.
- Missing setup boundary omits setup-relative features; it does not trigger
  retrospective boundary discovery.
- Stale quote conversion invalidates all affected normalized features.
- A newly listed spot pair may be displayed diagnostically, but odds remain
  neutral until history and calibration requirements are met.
- An inactive or delisted pair can be evaluated historically only when the
  point-in-time mapping and data were valid at the historical cutoff.
- A mapping confidence below the configured minimum makes the module
  unavailable.
- A source switch inside the required horizon makes that horizon unavailable.
- Collector outage and true zero-trade activity are different states and must
  be recorded separately.
- Catch internal exceptions and return `error`; do not propagate them into the
  evidence engine.

Example unavailable finding:

```json
{
  "module_id": "hyperliquid.spot_perp_leadership.v1",
  "module_name": "Spot vs Perp Leadership",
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
  "summary": "No unambiguous point-in-time spot mapping is available.",
  "drivers": [],
  "contradictions": [],
  "missing": [
    "valid_spot_mapping"
  ],
  "data_quality": {
    "coverage": 0,
    "mapping_confidence": 0
  },
  "module_version": "1.0.0",
  "feature_version": "1.0.0",
  "calibration_version": null
}
```

Unavailable, failed, or uncalibrated findings always contribute:

```text
log_likelihood_ratio = 0
odds_multiplier = 1
```

## Calibration and odds conversion

The central strategy evaluator owns outcome definitions. This module must not
define a private target or use future path information while building
features.

An initial short-setup outcome may be:

```text
failure:
    short reaches +2R before stop, invalidation, or holding-window expiry

hold:
    stop or invalidation occurs before +2R
```

The outcome, stop, fees, slippage, execution timing, invalidation rule, and
holding window must be versioned centrally.

### Calibration strata

At minimum, separate:

```text
hl_native_full
hl_native_price_only
external_full:<spot_venue>
external_price_only:<spot_venue>
```

External venues may share a pooled calibration only after out-of-sample
analysis shows comparable feature distributions and outcome relationships.
The pooled artifact must identify every included venue and time range.

Additional stratification may be required by:

- Liquidity band
- Perpetual dex
- Direct versus quote-converted pair
- Market regime
- Setup direction
- Material feed/parser version

Prefer hierarchical shrinkage to many tiny independent models.

### Walk-forward procedure

1. Detect the setup using only information available at its historical
   decision time.
2. Resolve the point-in-time perpetual/spot mapping from metadata available at
   that time.
3. Select the source using the historical source policy and collector
   availability known at that time.
4. Generate and freeze the feature snapshot with
   `close_time <= evaluation_at`.
5. Fit normalizers, score parameters, thresholds, and optional source pooling
   on the training window only.
6. Produce predictions for the next chronological validation window.
7. Estimate score-conditioned failure rates with shrinkage toward the strategy
   base rate.
8. Record out-of-sample predictions and advance the window.
9. Evaluate calibration using concatenated out-of-sample predictions only.

Use expanding or rolling chronological folds, never random train/test splits.
Purge or embargo overlapping setup/outcome windows so one price path does not
appear in both training and validation.

### Odds conversion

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

Use beta-binomial shrinkage, isotonic calibration with minimum bucket support,
or another documented conservative method.

Recommended initial safety cap:

```text
log_likelihood_ratio in [-0.60, 0.60]
```

The cap is lower than an independent-module cap because this module shares
return and flow information with other `venue-flow` evidence. The rating engine
must also enforce the correlation-group cap after module-level calibration.

If calibration is insufficient:

```text
calibration_status = "provisional"
log_likelihood_ratio = 0
odds_multiplier = 1
```

### Calibration reporting

Track at minimum:

- Number of setups and resolved outcomes
- Strategy base failure rate
- Counts by source mode and spot venue
- Brier score
- Log loss
- Expected calibration error
- Reliability table by score/probability bucket
- Failure rate by score quintile
- Odds lift versus the base strategy
- Results by liquidity band and market regime
- Results by direct versus converted quote
- Stability across walk-forward folds
- Performance before and after mapping/parser revisions
- Native versus external fallback performance
- Full versus price-only performance
- Confidence intervals for each likelihood adjustment

A useful module should show broadly monotonic out-of-sample failure rates as
`failure_score` rises. In-sample lead/lag correlation or a compelling chart is
not sufficient evidence for production odds.

## Leakage prevention

The implementation must enforce:

- Use only trades and finalized buckets with event time and close time at or
  before `evaluation_at`.
- Resolve mappings from metadata snapshots available at `evaluation_at`.
- Do not let a later token rename, canonical flag, delisting, or contract
  migration rewrite an earlier mapping.
- Freeze the selected spot venue for each historical feature snapshot.
- Do not use future venue volume to decide which external venue was historically
  preferred.
- Do not backfill a historical collector outage and then pretend the data were
  available to a live decision unless the backtest policy explicitly models
  corrected-data evaluation.
- Fit basis medians, MADs, normalizers, thresholds, weights, and calibration
  mappings on training data only.
- Compute trailing statistics from buckets preceding the evaluated bucket.
- Freeze setup-provided `bounce_start_at` and `decline_start_at`.
- Do not optimize horizon boundaries using the eventual outcome.
- Do not derive aggressor-side rules from future price response.
- Do not choose between native and external spot based on which agrees with the
  later outcome.
- Do not pool external venue calibrations after inspecting final test-period
  performance.
- Keep a final untouched evaluation period until mappings, formulas, and
  calibration choices are frozen.

Required invariance test:

> Appending arbitrary future trades, candles, metadata snapshots, mappings, or
> source-health records must not change the serialized finding for an earlier
> `evaluation_at`.

Required mapping invariance test:

> Reusing a ticker for a different token after an earlier evaluation must not
> alter the earlier token-ID-based mapping or finding.

## Tests

### Pair-mapping tests

- Exact Hyperliquid spot token-index and token-ID join
- Pair-universe/context alignment validation
- Duplicate token ticker with different token IDs
- Renamed token with stable token ID
- Same ticker reused by a different token
- Canonical and non-canonical pair handling
- HIP-3 perpetual name preservation
- Explicit `kTOKEN` or `1000TOKEN` multiplier
- Rejection of unapproved multiplier inference
- Direct quote mapping
- One-hop quote conversion
- Stablecoin depeg conversion
- Rejection of stale conversion data
- Rejection of inverse pair by default
- Non-overlapping mapping validity ranges
- Historical delisting and remapping
- Ambiguous or duplicate active mapping
- Native-to-external fallback selection
- Deterministic external venue priority

### Formula tests

- Per-token price normalization
- Underlying quantity normalization
- Common-quote notional equivalence
- Log basis and displayed basis points
- Basis change
- Prior-only robust basis z-score
- Spot and perpetual log returns
- `return_gap` sign convention
- Setup-relative decline and bounce returns
- Buyer- and seller-initiated signed notional
- CVD and normalized CVD imbalance
- `cvd_gap` sign convention
- Signed-side coverage
- Trade-time coverage
- Spot notional share
- Lead/lag indexing and sign convention
- Robust normalization and clipping
- Feature-weight renormalization by source mode

### Trade-pipeline tests

- Duplicate trade messages are idempotent
- Out-of-order trades land in the correct open bucket
- Trades arriving after bucket finalization follow the documented correction
  policy
- Reconnect does not double count trades
- Same timestamp with distinct trade IDs is preserved
- Unknown aggressor side is excluded from signed CVD
- Parser version is stored
- Zero trading is distinguishable from collector outage
- Quote conversion uses the trade timestamp
- External and Hyperliquid clocks align to UTC buckets

### Behavioral tests

Use deterministic synthetic paths:

- Perpetual price and CVD rise while spot is flat: positive failure score.
- Spot price and CVD lead while basis narrows: negative failure score.
- Both legs rise together with similar CVD: approximately neutral.
- Perpetual liquidates below stable spot and later reconverges: holding evidence
  should be limited unless spot demand is also present.
- Spot sells more aggressively than the perpetual during the decline:
  distribution is surfaced rather than mislabeled as spot confirmation.
- One short basis spike without return or CVD confirmation: limited evidence
  after robust normalization.
- External spot confirms while native spot is below liquidity threshold:
  external fallback mode is selected and labeled.
- Price features are valid but trade-side coverage is insufficient: correct
  price-only degradation.

### Missing-data tests

- Missing perpetual metadata
- Missing spot metadata
- Missing native spot pair
- External fallback disabled
- External fallback enabled but no allowlisted pair
- Missing spot prices
- Missing perpetual prices
- Missing spot trades
- Missing perpetual trades
- Incomplete current bucket
- Stale spot, perpetual, or quote conversion
- Insufficient aligned-bucket coverage
- Insufficient signed-side coverage
- Newly listed pair
- Delisted pair at current evaluation
- Source switch inside the horizon
- Malformed metadata/context array
- Malformed trade payload
- API/collector timeout represented in stored health state

### Leakage tests

- Future trades do not change an earlier finding.
- Future candles do not change an earlier finding.
- Future metadata and token renames do not change an earlier mapping.
- Future liquidity does not change historical external venue selection.
- Later source-health records do not change historical mode selection.
- Trailing basis normalization excludes the evaluated and future buckets.
- Validation features do not affect training normalizers.
- Later outcomes do not affect earlier calibration mappings.
- Setup-relative boundaries remain the originally stored boundaries.
- Final test-period results do not affect venue pooling or thresholds.

### Contract and resilience tests

- Output validates against the shared `EvidenceFinding` schema.
- `available`, `partial`, `unavailable`, and `error` states are supported.
- Disabled module is never invoked.
- Import or runtime failure does not crash the engine.
- Unavailable, error, and uncalibrated findings contribute multiplier `1`.
- Removing the module produces the same engine result as disabling it.
- A price-only fallback cannot use full-mode calibration.
- An external source cannot use native-source calibration.
- Mapping confidence affects confidence but not score direction.
- Correlation-group metadata is `venue-flow`.

### Integration tests

- Parse recorded `metaAndAssetCtxs` responses.
- Parse recorded `spotMetaAndAssetCtxs` responses.
- Resolve official exchange-facing spot names through metadata.
- Parse recorded Hyperliquid candle responses for spot and perpetuals.
- Parse recorded Hyperliquid trade WebSocket messages.
- Parse one fixture set per enabled external adapter.
- Merge REST initialization, WebSocket updates, and gap repair idempotently.
- Persist and retrieve exact point-in-time mappings and feature snapshots.
- Evaluate a complete native full-mode fixture.
- Evaluate a complete external price-only fixture.

### UI tests

- Native source badge is shown.
- External fallback venue and warning are shown.
- Mapping ambiguity never renders a directional verdict.
- Price-only mode does not display CVD as zero.
- Provisional calibration clearly states neutral odds impact.
- Basis units are labeled as basis points, not annualized yield.
- Drivers and contradictions render independently.
- Staleness and coverage are visible.
- Odds impact and confidence are not conflated.

## UI and explanation requirements

Card title:

```text
Spot vs Perp Leadership
```

Primary native presentation:

```text
Perp-led bounce; spot not confirming
Odds impact: x1.34
Confidence: 79%
Source: Hyperliquid spot ↔ Hyperliquid perp
```

External fallback presentation:

```text
Spot confirmation is based on Binance fallback data
Perpetual: Hyperliquid
Cross-venue calibration: walk-forward · 188 setups
```

Show:

- Spot venue and instrument
- Hyperliquid perpetual instrument
- Mapping confidence and any multiplier/quote conversion
- Current basis in basis points
- Basis change during the bounce
- Spot and perpetual bounce returns
- Return gap
- Spot and perpetual CVD imbalance when available
- CVD gap when available
- Lead/lag diagnostic when enabled
- Price and trade coverage
- Freshness
- Source mode
- Calibration status and sample size
- Odds impact

Recommended concise explanation:

> The perpetual gained 4.6% during the bounce versus 3.1% for spot, perpetual
> taker flow was substantially more buy-dominant, and the premium widened by 14
> basis points.

The card must expose supporting and contradictory observations. It must not
reduce the result to a red/green score or imply that perpetual leadership is
always bearish.

### Visual treatment

An optional drill-down may show synchronized small multiples:

1. Indexed spot and perpetual price
2. Basis in basis points
3. Spot and perpetual normalized CVD

Charts must:

- Share the same time axis
- Mark `decline_start_at`, `bounce_start_at`, and `evaluation_at`
- Show gaps rather than interpolating them
- Label external source changes
- Distinguish finalized data from provisional live data
- Avoid dual-axis scaling that visually exaggerates divergence

### Provisional and missing copy

Uncalibrated:

```text
Observed perpetual-led activity; not included in probability because this
source mode lacks sufficient walk-forward calibration.
```

Price-only:

```text
Price leadership is available, but trade-flow confirmation is missing.
```

Unavailable:

```text
No safe spot mapping is available for this perpetual.
```

## Implementation recommendations

Recommended files:

```text
src/qualla/evidence/modules/spot_perp_leadership.py
src/qualla/evidence/features/spot_perp_leadership.py
src/qualla/evidence/mappings/spot_perp_pairs.py
src/qualla/evidence/calibration/spot_perp_leadership.py

src/qualla/hyperliquid/spot_metadata.py
src/qualla/hyperliquid/trades.py
src/qualla/hyperliquid/prices.py
src/qualla/market_data/external_spot/base.py
src/qualla/market_data/external_spot/binance.py
src/qualla/market_data/alignment.py

tests/evidence/modules/test_spot_perp_leadership.py
tests/evidence/modules/test_spot_perp_mapping.py
tests/evidence/modules/test_spot_perp_missing_data.py
tests/evidence/modules/test_spot_perp_leakage.py
tests/evidence/integration/test_hyperliquid_spot_perp_fixtures.py
```

These are ownership recommendations, not a requirement to duplicate existing
clients. Extend shared market-data, Hyperliquid, storage, and calibration
abstractions when they already provide the required guarantees.

Recommended module interface:

```python
class SpotPerpLeadershipModule:
    module_id = "hyperliquid.spot_perp_leadership.v1"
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
context.underlying_id
context.setup_id
context.evaluation_at
context.bounce_start_at
context.decline_start_at
context.outcome_definition
context.market_data
context.instrument_mappings
context.collector_health
```

Recommended internal boundaries:

```text
collector
    -> raw immutable venue events
    -> finalized normalized buckets
    -> point-in-time pair resolver
    -> feature snapshot builder
    -> module evaluator
    -> calibration lookup
    -> EvidenceFinding
```

The evaluator performs no network I/O. Collectors and backfill jobs are
separate processes.

Recommended configuration:

```yaml
evidence:
  modules:
    spot_perp_leadership:
      enabled: true
      correlation_group: venue-flow
      primary_interval: 1m
      common_quote: USDC
      preferred_spot_source: hyperliquid
      external_spot:
        enabled: false
        venue_priority:
          - binance
        allow_price_only: true
        allow_cross_venue_cvd: true
      mapping:
        minimum_confidence: 0.80
        allow_manual_equivalence: true
        allow_inverse_pairs: false
        maximum_quote_conversion_hops: 1
      alignment:
        live_max_timestamp_skew_seconds: 2
        minimum_window_coverage: 0.80
        maximum_forward_fill_buckets: 0
      flow:
        minimum_signed_side_coverage: 0.95
        minimum_trade_time_coverage: 0.80
      horizons:
        - 15m
        - 1h
        - 6h
        - 24h
      basis:
        trailing_window: 7d
        minimum_history: 3d
      scoring:
        minimum_feature_coverage: 0.75
        maximum_log_likelihood_impact: 0.60
```

Expose the finding through:

```http
GET /api/evidence/{setup_id}
```

Optional diagnostic endpoint:

```http
GET /api/evidence/{setup_id}/modules/hyperliquid.spot_perp_leadership.v1
```

The diagnostic endpoint may expose mapping and source details but does not own
or calculate the final engine probability.

## Optional Lego-module contract

The module should be registered through capability discovery:

```python
registry.register(
    module_id="hyperliquid.spot_perp_leadership.v1",
    factory=SpotPerpLeadershipModule,
    required_capabilities={"hyperliquid_perp_prices"},
    optional_capabilities={
        "hyperliquid_spot_prices",
        "hyperliquid_spot_trades",
        "hyperliquid_perp_trades",
        "external_spot_prices",
        "external_spot_trades",
    },
)
```

Behavior:

- If the module is disabled, the registry does not instantiate it.
- If required capabilities are absent, the engine records it as unavailable or
  omits it according to the shared registry contract.
- If optional capabilities are absent, the module selects the best valid
  lower-information mode.
- Import, construction, or evaluation failure is isolated.
- No other module imports implementation details from this module.
- The rating engine accepts zero, one, or many evidence findings and always
  produces a result.

This preserves the Lego property: adding or removing spot/perp leadership must
not change setup generation or break unrelated evidence.

## Acceptance criteria

The module is ready for integration when:

- It resolves Hyperliquid spot pairs through token and pair metadata rather
  than ticker string heuristics.
- It safely handles multipliers, quote conversion, canonical identity, and
  point-in-time mapping validity.
- It calculates synchronized basis, return gaps, and differential CVD with
  documented sign conventions.
- It prefers Hyperliquid spot and uses external spot only under explicit,
  versioned fallback policy.
- Native, external, full, and price-only modes use matching calibration
  artifacts.
- It returns valid `available`, `partial`, `unavailable`, and `error`
  findings.
- Missing, failed, and uncalibrated modes always contribute neutral odds.
- Historical findings are unchanged when future market data or metadata are
  appended.
- Calibration uses chronological out-of-sample predictions with overlap
  controls.
- The `venue-flow` group prevents double counting with trade-flow evidence.
- The UI explains source, mapping, leadership metrics, contradictions, data
  quality, and calibrated odds impact.
- The evidence engine behaves identically when the module is disabled or
  absent.

## References

- [Hyperliquid Info endpoint](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint)
- [Hyperliquid spot Info endpoints](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint/spot)
- [Hyperliquid perpetuals Info endpoints](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint/perpetuals)
- [Hyperliquid WebSocket subscriptions](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/websocket/subscriptions)
- [Hyperliquid historical data](https://hyperliquid.gitbook.io/hyperliquid-docs/historical-data)
- [Official Hyperliquid Python SDK](https://github.com/hyperliquid-dex/hyperliquid-python-sdk)

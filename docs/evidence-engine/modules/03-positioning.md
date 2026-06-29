# Module 03: Hyperliquid OI, Funding, and Premium Positioning

## Status

- Module ID: `hyperliquid.positioning.v1`
- Module type: optional evidence provider
- Primary venue: Hyperliquid perpetuals
- Primary inputs: open interest, funding, premium, mark/oracle price
- Primary path: setup-defined decline followed by setup-defined relief bounce
- Correlation group: `derivatives-positioning`
- Output: one standardized `EvidenceFinding`
- Trading authority: none

This module is one correlated positioning Lego piece. Open interest, funding,
and premium are different observations of the same leveraged perpetual market
and must not be registered, calibrated, capped, or added to odds as three
independent modules.

The module may be disabled, unavailable, stale, partially populated, at an open
interest cap, or fail during evaluation without preventing setup detection,
backtesting, scanning, or rating with the remaining modules. When it cannot
produce out-of-sample calibrated evidence for the exact available-input mode,
it contributes neutral odds.

## Purpose

The module answers:

> Did leverage leave, enter, or change sides during the decline and relief
> bounce, and does current funding/premium show a crowded long, crowded short,
> or balanced market?

The trading hypothesis is conditional rather than one-directional:

- A bounce driven mainly by falling OI after shorts accumulated during the
  decline is often short covering rather than durable new demand. Once covering
  is exhausted, the bounce may fail.
- A bounce accompanied by rapidly rising OI, positive premium, and expensive
  positive funding may be a crowded long reload and can also fail.
- A decline that flushes OI, followed by a bounce with moderate OI rebuilding
  and normalized carry, can represent a healthier reset and is evidence that
  the bounce may hold.
- Persistently negative premium/funding with elevated or rebuilding OI can
  indicate crowded shorts and squeeze risk. That contradicts a bounce-failure
  thesis even when the preceding price decline was weak.
- Flat OI is not evidence of absent demand when the market is at an OI cap.

No individual metric has a universal bullish or bearish interpretation. The
module must evaluate the sequence of price, OI, funding, and premium states
together.

The module supplies evidence, not a trade decision. It must not place orders,
reject setups, alter stops, modify setup scores, or independently decide
whether a setup is valid.

## Scope and module boundary

### Included

- Point-in-time Hyperliquid perpetual asset-context snapshots
- Open-interest size and estimated notional exposure
- Realized hourly funding history
- Current context funding and premium
- Hourly historical premium returned with funding history
- Setup-defined decline and bounce OI state classification
- Long-crowding, short-crowding, deleveraging, covering, and leverage-reload
  interactions
- Current and historical OI-cap status
- Venue-, dex-, instrument-class-, and availability-mode-specific calibration

### Excluded

- User-level positions, liquidations, or wallet attribution
- Taker flow, CVD, and absorption
- Spot-versus-perpetual leadership
- Order-book imbalance and liquidation-level maps
- Cross-venue aggregate OI as a production input
- BTC/ETH relative strength
- Candle-only bounce quality
- Token unlocks and circulating-supply changes
- Direction inferred from OI alone

Predicted funding from other venues may be collected for diagnostics, but it is
out of scope for `hyperliquid.positioning.v1`. Adding cross-venue funding later
requires a new feature and calibration version; it must not silently change
this module.

## Non-negotiable invariants

1. Evaluation performs no network calls.
2. The setup engine supplies all path boundary timestamps.
3. A boundary observation is selected at or before the boundary, never after.
4. Base/contract-size OI change is primary; notional OI is diagnostic because
   price movement mechanically changes notional.
5. Current context funding is not substituted for missing realized historical
   funding.
6. Funding, premium, and OI produce one score, one calibration lookup, and one
   `log_likelihood_ratio`.
7. OI-cap intervals are censored observations, not ordinary flat-OI periods.
8. Missing-input modes require their own calibration artifacts.
9. Uncalibrated, unavailable, stale, or error findings contribute exactly
   neutral odds.
10. Historical raw rows and feature snapshots are immutable.

## Hyperliquid data collection

Collection, parsing, storage, feature extraction, calibration, and evaluation
must be separate concerns. Collectors may call Hyperliquid; the module
evaluator reads only persisted point-in-time data supplied through
`EvidenceContext`.

### Perpetual metadata and asset contexts

Use the Hyperliquid Info endpoint:

```http
POST https://api.hyperliquid.xyz/info
Content-Type: application/json

{
  "type": "metaAndAssetCtxs",
  "dex": ""
}
```

The response contains:

- A metadata object with the ordered perpetual universe
- A positionally aligned asset-context array
- Current `funding`
- Current `openInterest`
- `premium`
- `markPx`, `oraclePx`, and `midPx`
- `dayNtlVlm`, and sometimes `dayBaseVlm`
- Instrument metadata such as `name`, `szDecimals`, leverage, margin mode, and
  delisting state

The collector must join metadata and contexts by array position within the same
response. It must reject or quarantine a response when:

- The top-level shape is not the expected two-element array.
- Context count exceeds universe count.
- An array position has no instrument name.
- Numeric parsing fails for required fields.
- A response changes dex or environment unexpectedly.

Do not join a context to a separately fetched or later metadata response by
array index.

Canonical names must be retained. HIP-3 instruments remain dex-prefixed, for
example `xyz:XYZ100`. The empty string identifies the first perpetual dex.

### Collection cadence

Recommended production cadence:

```text
metaAndAssetCtxs REST checkpoint:       every 60 seconds
perpsAtOpenInterestCap checkpoint:      every 60 seconds
fundingHistory reconciliation:          every 5 minutes with overlap
metadata/dex discovery:                 every 15 minutes and on parser mismatch
collector health heartbeat:             every collection cycle
```

A 60-second asset-context cadence is the target, not an assumption that every
minute exists. Store actual observation times and calculate coverage from the
rows that were received.

The `allDexsAssetCtxs` WebSocket subscription may supplement REST checkpoints
for lower latency. WebSocket and REST rows must pass through one canonical
parser and idempotent storage path. REST remains the recovery/checkpoint path.

### Timestamp semantics

`metaAndAssetCtxs` does not provide a source event timestamp for the complete
REST response. Store:

```text
request_started_at
response_received_at
observed_at = response_received_at
```

Also store request latency. The evaluator must not manufacture an exchange
timestamp or round `observed_at` to a minute. A row is eligible only when:

```text
observed_at <= evaluation_at
```

The absence of a source timestamp is reflected in source quality and boundary
tolerances.

### Historical funding and premium

Use:

```http
POST https://api.hyperliquid.xyz/info
Content-Type: application/json

{
  "type": "fundingHistory",
  "coin": "SOL",
  "startTime": 1782259200000,
  "endTime": 1782345600000
}
```

The response includes:

```text
coin
fundingRate
premium
time
```

Funding is paid hourly. Historical rows are the finalized source for completed
funding intervals. Generic time-range Info responses are bounded, so the
collector must paginate by the last returned timestamp and use an inclusive
cursor safely:

```text
next_start_ms = last_time_ms + 1
```

The collector should query an overlapping recent window on every reconciliation
run, upsert by the source event key, and record conflicting revisions rather
than silently replacing a finalized value.

### Current versus finalized funding

Keep these concepts distinct:

- `context_funding_rate`: current funding value from an asset-context snapshot
- `context_premium`: current premium value from an asset-context snapshot
- `realized_funding_rate`: finalized hourly `fundingHistory.fundingRate`
- `realized_premium`: premium associated with the finalized hourly history row

The current context values support the live end-state and within-hour
diagnostics. They must not be copied backward into completed missing hours.

Hyperliquid computes funding from an averaged premium process and pays funding
hourly. The module should consume the published finalized rate rather than
attempt to recreate missing funding from sparse context snapshots.

Funding sign semantics:

```text
positive funding: longs pay shorts
negative funding: shorts pay longs
```

For implementation validation, Hyperliquid documents the eight-hour formula:

```text
F_8h =
    average_premium
    + clamp(
        interest_rate - average_premium,
        -0.0005,
        +0.0005
    )

hourly_payment_rate = F_8h / 8
```

The premium is sampled by the venue and averaged over the funding interval.
This formula is useful for parser sanity checks and sign interpretation, not
for synthesizing missing official history. Persist and model the source's
published hourly rate.

### OI-cap state

Use:

```http
POST https://api.hyperliquid.xyz/info
Content-Type: application/json

{
  "type": "perpsAtOpenInterestCap",
  "dex": ""
}
```

The response is the set of instruments currently at an OI cap. The collector
must write both positive and negative observations for every active instrument
in the corresponding metadata snapshot:

```text
is_at_oi_cap = true   when the coin is in the response
is_at_oi_cap = false  when the endpoint succeeded and the coin is absent
is_at_oi_cap = null   when the endpoint failed or was not collected
```

Absence from a missing response is not `false`.

For builder-deployed dexes, optional `perpDexLimits` and `perpDexs` snapshots
may record configured cap values. The binary historical cap state remains the
required input because configuration can change and because "at cap" is the
state that censors observed OI behavior.

### Historical initialization and backfill

For recent funding, use `fundingHistory` pagination.

For historical asset contexts, the official requester-pays archive may provide
`asset_ctxs` files. Archive imports must:

- Preserve the archive row timestamp and source identity.
- Use a versioned parser separate from the live REST parser when schemas differ.
- Record missing dates and corrupt files in a gap ledger.
- Never interpolate OI, funding, premium, or cap state across a gap.
- Never overwrite live-collected rows.
- Treat archive timeliness and completeness as non-guaranteed.

If historical context snapshots do not exist for a setup, the historical
finding is unavailable. Current context data cannot reconstruct past OI paths.

### Collector resilience

Collectors must implement:

- Bounded timeouts and retry with jitter
- Rate-aware scheduling
- Atomic collection cycles
- Idempotent writes
- Raw payload hashing
- Parser/schema versioning
- Gap and conflict ledgers
- Clock-skew and latency monitoring
- Per-dex health metrics
- Restart-safe cursors
- No destructive replacement of previously stored source rows

One failed coin or malformed row must not discard valid rows for other coins,
but the failed row and parser error must be observable.

## Stored data schemas

Names are recommendations. Equivalent existing storage abstractions are
acceptable if they preserve the same fields, uniqueness, and point-in-time
semantics.

Store decimal source values as decimal strings or fixed-precision decimals.
Do not route OI, funding, or prices through binary floating point before
persistence.

### `hl_perp_instrument_snapshots`

| Field | Type | Description |
| --- | --- | --- |
| `source` | string | `hyperliquid` |
| `environment` | string | `mainnet` or configured environment |
| `dex` | string | Empty string for first perp dex |
| `coin` | string | Canonical instrument name |
| `asset_index` | integer | Position in this exact metadata response |
| `observed_at` | timestamp | Response receipt time |
| `is_listed` | boolean | Listed in this metadata snapshot |
| `is_delisted` | boolean | Source delisting flag |
| `sz_decimals` | integer | Size precision |
| `max_leverage` | decimal | Maximum leverage |
| `margin_mode` | string/null | Source margin mode |
| `instrument_class` | string | `vanilla_perp`, `hyperp`, or versioned class |
| `metadata_version` | string | Normalized metadata schema version |
| `raw_payload_hash` | string | Audit/deduplication hash |
| `ingested_at` | timestamp | Local ingestion time |

Recommended key:

```text
(source, environment, dex, coin, observed_at)
```

### `hl_perp_asset_context_snapshots`

| Field | Type | Description |
| --- | --- | --- |
| `source` | string | `hyperliquid` |
| `environment` | string | Network/environment |
| `dex` | string | Perpetual dex |
| `coin` | string | Canonical instrument |
| `asset_index` | integer | Index in same-response metadata |
| `observed_at` | timestamp | Response receipt time |
| `request_started_at` | timestamp | Collection audit time |
| `response_received_at` | timestamp | Collection audit time |
| `open_interest_size` | decimal/null | Raw source `openInterest`; never assumed to be USD |
| `open_interest_oracle_notional` | decimal/null | `open_interest_size * oracle_price` |
| `open_interest_mark_notional` | decimal/null | `open_interest_size * mark_price` |
| `funding_rate_current` | decimal/null | Current context `funding` |
| `premium_current` | decimal/null | Current context `premium` |
| `mark_price` | decimal/null | Context `markPx` |
| `oracle_price` | decimal/null | Context `oraclePx` |
| `mid_price` | decimal/null | Context `midPx` |
| `day_notional_volume` | decimal/null | Context `dayNtlVlm` |
| `day_base_volume` | decimal/null | Context `dayBaseVlm` |
| `is_at_oi_cap` | boolean/null | Joined only from same-cycle cap observation |
| `collection_cycle_id` | string | Links context, metadata, and cap polls |
| `parser_version` | string | Parser/schema version |
| `raw_payload_hash` | string | Raw response hash |
| `ingested_at` | timestamp | Local ingestion time |

Recommended key:

```text
(source, environment, dex, coin, observed_at)
```

The estimated notional columns are derived conveniences. Primary OI-change
features use `open_interest_size` so that a price rise does not create a false
OI increase.

### `hl_perp_funding_history`

| Field | Type | Description |
| --- | --- | --- |
| `source` | string | `hyperliquid` |
| `environment` | string | Network/environment |
| `dex` | string | Derived from canonical coin/metadata mapping |
| `coin` | string | Canonical instrument |
| `funding_time` | timestamp | Source event time |
| `funding_rate` | decimal | Finalized hourly funding rate |
| `premium` | decimal/null | Finalized hourly premium |
| `source_time_ms` | integer | Exact source timestamp |
| `parser_version` | string | Parser/schema version |
| `raw_row_hash` | string | Source-row audit hash |
| `first_ingested_at` | timestamp | First observation |
| `last_confirmed_at` | timestamp | Latest identical reconciliation |

Recommended key:

```text
(source, environment, coin, source_time_ms)
```

Store conflicting payloads in a separate revision/conflict table. A correction
policy must be explicit and versioned before corrected data is used in
calibration.

### `hl_perp_oi_cap_snapshots`

| Field | Type | Description |
| --- | --- | --- |
| `source` | string | `hyperliquid` |
| `environment` | string | Network/environment |
| `dex` | string | Perpetual dex |
| `coin` | string | Canonical instrument |
| `observed_at` | timestamp | Response receipt time |
| `is_at_oi_cap` | boolean/null | True, false, or unknown |
| `configured_coin_cap` | decimal/null | Optional point-in-time configured cap |
| `configured_dex_total_cap` | decimal/null | Optional point-in-time dex cap |
| `collection_cycle_id` | string | Collection-cycle join key |
| `raw_payload_hash` | string | Audit hash |
| `ingested_at` | timestamp | Local ingestion time |

Recommended key:

```text
(source, environment, dex, coin, observed_at)
```

### `positioning_feature_snapshots`

| Field | Type | Description |
| --- | --- | --- |
| `setup_id` | string | Setup being evaluated |
| `module_id` | string | `hyperliquid.positioning.v1` |
| `module_version` | string | Implementation version |
| `feature_version` | string | Formula/state version |
| `calibration_mode` | string | Exact available-input/instrument mode |
| `environment` | string | Network/environment |
| `dex` | string | Perpetual dex |
| `coin` | string | Canonical instrument |
| `decline_start_at` | timestamp | Setup-supplied boundary |
| `bounce_start_at` | timestamp | Setup-supplied boundary |
| `evaluation_at` | timestamp | Exact evidence cutoff |
| `source_cutoff_at` | timestamp | Maximum source observation admitted |
| `feature_values_json` | JSON | Immutable metrics and state path |
| `availability_json` | JSON | Present/missing/censored inputs |
| `data_quality_json` | JSON | Coverage, gaps, freshness, source quality |
| `raw_score` | decimal | Joint pre-calibration failure score |
| `finding_hash` | string | Canonical serialized input/output hash |
| `created_at` | timestamp | Snapshot creation time |

Recommended key:

```text
(setup_id, module_version, feature_version, calibration_mode)
```

Decision and backtest snapshots are immutable. A parser fix, formula change, or
newly available backfill creates a new version; it does not rewrite the
historical snapshot used by a prior decision or published evaluation.

## Evaluation context and boundary alignment

Minimum context:

```python
context.setup_id
context.symbol
context.venue
context.dex
context.evaluation_at
context.decline_start_at
context.bounce_start_at
context.setup_side
context.outcome_definition
context.market_data
```

Required ordering:

```text
decline_start_at < bounce_start_at <= evaluation_at
```

For this module:

```text
decline interval = [decline_start_at, bounce_start_at]
bounce interval  = [bounce_start_at, evaluation_at]
```

The setup engine owns these timestamps. The positioning module must not search
for a more favorable swing high, decline low, OI peak, funding extreme, or
bounce start after seeing later data.

### As-of boundary selection

For each boundary, select:

```text
latest asset-context row where observed_at <= boundary
```

and require:

```text
boundary - observed_at <= boundary_tolerance
```

Recommended live defaults:

```text
target context cadence:       60 seconds
boundary tolerance:           5 minutes
maximum internal gap:         5 minutes
hard stale threshold:         10 minutes
minimum path coverage:        0.80
```

Tolerance and coverage rules are versioned. Archive data with a different
cadence must use a separately calibrated mode.

Never choose the nearest row without directionality; that can select a row
after the historical decision boundary.

### Path coverage

For a path of duration `D` and expected cadence `c`:

```text
expected_snapshots = floor(D / c) + 1
coverage = min(observed_snapshots / expected_snapshots, 1)
```

Also measure:

```text
maximum_gap_seconds
boundary_age_seconds
funding_hours_expected
funding_hours_observed
cap_status_coverage
```

Snapshot-count coverage alone is insufficient. A path with clustered rows and
one large central gap is partial or unavailable even when total count is high.

## Core formulas

All formulas use data with timestamps at or before `evaluation_at`.
Normalizers, deadbands, thresholds, and weights are fitted or frozen from the
training period only.

### Price return

Use the context mark price for synchrony with OI:

```text
price_return(a, b) = ln(mark_price[b] / mark_price[a])

decline_price_return =
    price_return(decline_start_at, bounce_start_at)

bounce_price_return =
    price_return(bounce_start_at, evaluation_at)
```

The setup engine's canonical candle path remains authoritative for setup
formation. Compare context-mark returns with the canonical setup return. If
the sign differs or divergence exceeds a versioned tolerance, downgrade to
`partial` or `unavailable`; do not silently mix the two paths.

### Open-interest change

Primary:

```text
oi_log_change(a, b) =
    ln(open_interest_size[b] / open_interest_size[a])

oi_pct_change(a, b) =
    exp(oi_log_change(a, b)) - 1

decline_oi_change =
    oi_log_change(decline_start_at, bounce_start_at)

bounce_oi_change =
    oi_log_change(bounce_start_at, evaluation_at)
```

Requirements:

- Both endpoint values are positive.
- Instrument identity and contract specification are unchanged.
- Neither endpoint is taken after its boundary.
- A contract conversion or material specification change breaks the series.

Notional change is diagnostic:

```text
oi_oracle_notional =
    open_interest_size * oracle_price

oi_mark_notional =
    open_interest_size * mark_price
```

Do not use notional OI change as the primary leverage-change feature because it
contains price return.

### OI intensity and elevation

```text
oi_to_day_volume =
    oi_oracle_notional / max(day_notional_volume, volume_floor)

oi_elevation_z =
    robust_z(
        ln(open_interest_size),
        trailing_coin_history_before_evaluation
    )
```

Recommended baseline:

```text
lookback:                  30 days
minimum history:          7 days
minimum valid snapshots:  1,000 at one-minute cadence
robust center:             median
robust scale:              1.4826 * MAD
z clip:                    [-5, 5]
```

If `day_notional_volume` is missing or below the floor, omit
`oi_to_day_volume`; do not create an extreme ratio.

### Path OI variability

Endpoint change can hide churn. Calculate:

```text
oi_path_change_i =
    ln(oi_size[i] / oi_size[i - 1])

oi_realized_variation =
    sum(abs(oi_path_change_i))

oi_directional_efficiency =
    abs(sum(oi_path_change_i))
    / max(oi_realized_variation, epsilon)
```

Low directional efficiency means the same endpoint change was reached through
substantial two-way leverage churn. Such paths receive lower reliability than
smooth accumulation, liquidation, or covering.

### Realized funding

For finalized hourly rows in a path:

```text
cumulative_funding(a, b) =
    sum(funding_rate[h] for a < funding_time[h] <= b)

mean_hourly_funding(a, b) =
    mean(funding_rate[h] for a < funding_time[h] <= b)

positive_funding_share(a, b) =
    count(funding_rate[h] > 0) / observed_hours

negative_funding_share(a, b) =
    count(funding_rate[h] < 0) / observed_hours
```

Simple annualization is display-only:

```text
funding_apr_simple =
    mean_hourly_funding * 24 * 365
```

Do not use the display APR as a model feature. It visually magnifies small
hourly values and is not a realized yearly return.

Recommended feature horizons ending at `evaluation_at`:

```text
8h, 24h, 72h
```

### Premium

For completed hourly intervals, prefer finalized `fundingHistory.premium`.
For the live incomplete interval, use time-weighted context premium:

```text
premium_twa(a, b) =
    sum(premium_i * duration_i) / sum(duration_i)
```

Each context value is held only until the next observed context row and never
across a gap longer than the configured maximum.

Calculate:

```text
mean_premium_8h
mean_premium_24h
positive_premium_share_24h
negative_premium_share_24h
premium_end
premium_change_from_bounce_start
```

Null premium is missing, not zero. This is especially important for markets
whose source context legitimately omits premium.

### Coin-relative carry normalization

Absolute funding thresholds alone do not account for instrument behavior.
Normalize using trailing data available before the setup:

```text
funding_z_h =
    robust_z(mean_hourly_funding_h, trailing_coin_distribution)

premium_z_h =
    robust_z(mean_premium_h, trailing_coin_distribution)
```

Recommended trailing distribution:

```text
lookback:             90 days
minimum history:      30 days
minimum hourly rows:  500
```

When enough data exists, retain both absolute and normalized values. A market
can be expensive in absolute terms even if that is normal for the coin.

### Joint carry pressure

Funding and premium are causally related, so this is an internal interaction,
not two independent votes:

```text
carry_pressure =
    0.60 * clipped(funding_z_8h, -3, 3)
  + 0.40 * clipped(premium_z_8h, -3, 3)
```

When only one carry component is present, do not renormalize this formula under
the full-input calibration. Use a separately named partial calibration mode or
return neutral odds.

Interpretation:

```text
carry_pressure >= +1.0   long-side crowding
carry_pressure <= -1.0   short-side crowding
-0.5 to +0.5             balanced carry
otherwise                leaning/mixed
```

Thresholds are initial defaults and must be versioned.

### OI direction deadband

Classify OI changes with a frozen threshold:

```text
oi_up    when oi_log_change > +oi_deadband
oi_down  when oi_log_change < -oi_deadband
oi_flat  otherwise
```

Recommended initial deadband:

```text
oi_deadband = ln(1.02)
```

A later volatility-scaled deadband is allowed only under a new feature version
and must be fitted on training data.

## Decline and bounce state paths

The state path is the module's central feature. It is not enough to display
that OI is up or funding is positive at `evaluation_at`.

### Decline states

Assuming the setup engine has supplied a valid decline:

| Decline state | Price path | OI path | Interpretation |
| --- | --- | --- | --- |
| `long_liquidation` | Down | Down | Leverage left while price fell; potential reset |
| `short_build` | Down | Up | New short exposure accumulated into weakness |
| `oi_stable_decline` | Down | Flat | Price fell without a decisive OI change |
| `decline_path_mismatch` | Not down | Any | Context path disagrees with setup decline |
| `decline_oi_censored` | Down | Any/flat | OI-cap state prevents ordinary inference |

The labels describe mechanics, not final verdicts. `short_build` can support
continuation or create squeeze fuel depending on the bounce and current carry.

### Bounce states

Assuming the setup engine has supplied a positive relief bounce:

| Bounce state | Price path | OI path | Interpretation |
| --- | --- | --- | --- |
| `short_covering` | Up | Down | Price rose while positions closed |
| `leverage_build` | Up | Up | New leverage entered during the bounce |
| `oi_stable_bounce` | Up | Flat | No decisive OI change |
| `bounce_path_mismatch` | Not up | Any | Context path disagrees with setup bounce |
| `bounce_oi_censored` | Up | Any/flat | OI-cap state prevents ordinary inference |

`leverage_build` does not identify the side by itself. Funding and premium
qualify whether the build is consistent with long crowding, short crowding, or
balanced participation.

### Combined state-path interpretation

| Decline → bounce | Balanced carry | Positive/crowded-long carry | Negative/crowded-short carry |
| --- | --- | --- | --- |
| `long_liquidation → leverage_build` | Constructive reset; holding evidence when rebuild is moderate | Long reload; failure evidence grows with OI/premium excess | Possible short participation or disagreement; low-confidence holding evidence |
| `long_liquidation → oi_stable_bounce` | Clean deleveraging, but limited sponsorship; neutral to mild holding evidence | Price-only premium expansion; mild failure evidence | Squeeze support after a flush; holding evidence |
| `long_liquidation → short_covering` | Continued de-risking; fragile bounce but weak directional confidence | Inconsistent inputs; reduce reliability | Covering plus remaining short pressure; squeeze contradiction |
| `short_build → short_covering` | Canonical covering bounce; failure evidence if most short OI unwinds and carry normalizes | Strong reversal/churn; failure evidence only if long crowding emerges | Shorts remain crowded; holding/squeeze evidence can dominate |
| `short_build → oi_stable_bounce` | Shorts remain; neutral until carry resolves | Possible long-vs-short leverage standoff; low reliability | Persistent crowded shorts; holding/squeeze evidence |
| `short_build → leverage_build` | Two-sided leverage expansion; ambiguous and unstable | Long crowding/reversal; failure evidence | Continued short crowding despite rising price; holding/squeeze evidence |
| `oi_stable_decline → short_covering` | Fragile bounce, but weaker evidence because prior short build was not observed | Mixed; low reliability | Short-crowding contradiction |
| `oi_stable_decline → oi_stable_bounce` | Neutral | Mild failure evidence only if premium/funding is extreme | Mild holding evidence only if short crowding is persistent |
| `oi_stable_decline → leverage_build` | Constructive participation when moderate | Crowded long build; failure evidence | Squeeze/short build; holding evidence |

This table is a feature-design prior, not a hard-coded probability table.
Historical calibration determines whether and by how much each path changes
odds.

### Short-covering exhaustion

For a `short_build → short_covering` path:

```text
decline_short_build =
    max(decline_oi_change, 0)

bounce_covering =
    max(-bounce_oi_change, 0)

covering_fraction =
    clamp(
        bounce_covering / max(decline_short_build, epsilon),
        0,
        2
    )
```

Interpretation:

- Near `0`: little of the observed short build has unwound.
- Near `1`: roughly the observed build has unwound.
- Above `1`: covering exceeded the observed decline-period build, implying
  older positions also closed or the endpoints do not capture the full path.

High `covering_fraction` plus normalized carry and falling OI supports the
"covering exhausts, bounce lacks sponsorship" failure feature. High remaining
OI elevation plus negative carry is a contradiction because squeeze fuel
remains.

### Long reload after liquidation

For `long_liquidation → leverage_build`:

```text
decline_liquidation =
    max(-decline_oi_change, 0)

bounce_rebuild =
    max(bounce_oi_change, 0)

rebuild_fraction =
    clamp(
        bounce_rebuild / max(decline_liquidation, epsilon),
        0,
        2
    )
```

Moderate rebuilding with balanced carry may be constructive. Rapid rebuilding
with positive carry, positive premium persistence, and elevated OI is a
crowded-long failure feature.

### Crowding interactions

```text
long_reload_pressure =
    max(z(bounce_oi_change), 0)
    * max(carry_pressure, 0)

short_squeeze_pressure =
    max(oi_elevation_z, 0)
    * max(-carry_pressure, 0)

covering_fragility =
    max(z(-bounce_oi_change), 0)
    * balanced_or_normalizing_carry_weight

healthy_reset =
    max(z(-decline_oi_change), 0)
    * moderate_rebuild_weight
    * balanced_carry_weight
```

Here `z(...)` uses training-period path distributions, not distributions fitted
on the setup being evaluated. The weights are bounded in `[0, 1]`.

## OI-cap censoring

An OI cap changes market mechanics: new OI may be unable to enter even when
demand exists. Therefore:

- `flat OI` while capped cannot mean "no sponsorship."
- `falling OI` while capped can show positions closing, but the counterfactual
  ability to replace them is constrained.
- `rising OI` after a cap clears may reflect delayed entry and is not directly
  comparable with uncapped paths.
- Current cap status alone cannot reconstruct historical cap status.

Define:

```text
cap_censored_decline =
    any(is_at_oi_cap == true in decline interval)

cap_censored_bounce =
    any(is_at_oi_cap == true in bounce interval)

cap_status_coverage =
    known cap observations / expected cap observations
```

If cap status is true at any point in a path, replace the ordinary OI state
with `decline_oi_censored` or `bounce_oi_censored`.

If cap status coverage is below the configured minimum, any inference relying
on flat OI or absent OI growth is unavailable. The module may return a
diagnostic `partial` finding, but it may affect odds only when a separately
calibrated `cap_unknown` or `cap_censored` mode exists.

Recommended initial production behavior:

```text
cap_censored mode without dedicated calibration: neutral odds
cap_unknown with flat-OI path:                    neutral odds
known uncapped path:                              normal calibration
```

The UI must show the cap state prominently rather than hiding it in a generic
quality score.

## Raw joint module score

OI, funding, and premium are first converted into path-aware interaction
features. They are then combined once.

Normalize continuous features using training-period robust distributions:

```text
z(x) =
    clip(
        (x - training_median)
        / max(1.4826 * training_MAD, scale_floor),
        -3,
        3
    )
```

Recommended initial components:

```text
covering_fragility_component =
    +0.25 * z(covering_fragility)

long_reload_component =
    +0.25 * z(long_reload_pressure)

positive_carry_persistence_component =
    +0.10 * z(positive_carry_persistence)

oi_elevation_with_long_carry_component =
    +0.10 * z(max(oi_elevation_z, 0) * max(carry_pressure, 0))

healthy_reset_component =
    -0.15 * z(healthy_reset)

short_squeeze_component =
    -0.25 * z(short_squeeze_pressure)

negative_carry_persistence_component =
    -0.10 * z(negative_carry_persistence)
```

Then:

```text
raw_positioning_score =
    sum(available calibrated-mode components)

failure_score =
    clamp(raw_positioning_score / score_scale, -1, 1)
```

Recommended initial:

```text
score_scale = 2.5
```

Semantics:

- `+1`: strong positioning evidence that the relief bounce fails
- `0`: neutral or internally offsetting positioning
- `-1`: strong positioning evidence that the bounce holds or squeezes higher

These weights provide a deterministic first implementation, not production
odds. They must be configuration values included in `feature_version`.

Do not renormalize full-mode weights after an input disappears. A missing
funding, premium, OI, or cap component changes the available-input mode and
requires that mode's own feature definition and calibration.

### Recommended calibration modes

```text
full_uncapped_vanilla
oi_funding_uncapped_vanilla
oi_premium_uncapped_vanilla
oi_only_uncapped_vanilla
full_cap_censored_vanilla
full_uncapped_hip3
diagnostic_unclassified
```

Initially, only `full_uncapped_vanilla` should affect production odds. Enable a
partial mode only after it independently satisfies calibration acceptance
criteria.

## Interpretation and verdict

Recommended verdict mapping:

```text
failure_score >= +0.20  -> bounce_failure
failure_score <= -0.20  -> hold_or_squeeze
otherwise               -> neutral
```

Recommended labels:

```text
Strong failure evidence
Moderate failure evidence
Neutral positioning
Moderate hold/squeeze evidence
Strong hold/squeeze evidence
```

The label is presentational. The rating engine consumes the calibrated
`log_likelihood_ratio`, not the label or raw score.

Drivers and contradictions must be path-aware. Examples:

```text
Driver:
OI fell 8.4% during the bounce after rising 11.2% during the decline,
consistent with a short-covering relief rally.

Driver:
OI rebuilt to the 92nd percentile while 8-hour funding and premium moved into
long-crowding territory.

Contradiction:
Funding remains deeply negative and OI is still elevated, leaving material
short-squeeze pressure.

Contradiction:
The decline removed 18% of open interest and the bounce rebuilt only 4% with
balanced carry, consistent with a healthier leverage reset.
```

## Standard `EvidenceFinding`

Example:

```json
{
  "module_id": "hyperliquid.positioning.v1",
  "module_name": "Hyperliquid OI / Funding / Premium Positioning",
  "correlation_group": "derivatives-positioning",
  "status": "available",
  "evaluated_at": "2026-06-24T12:00:00Z",
  "subject": "SOL",
  "verdict": "bounce_failure",
  "failure_score": 0.58,
  "reliability": 0.74,
  "freshness": 0.98,
  "confidence": 0.72,
  "calibration_status": "walk_forward_calibrated",
  "log_likelihood_ratio": 0.27,
  "odds_multiplier": 1.31,
  "sample_size": 326,
  "effective_sample_size": 241,
  "metrics": {
    "decline_state": "short_build",
    "bounce_state": "short_covering",
    "state_path": "short_build_to_short_covering",
    "decline_price_return": -0.184,
    "bounce_price_return": 0.091,
    "decline_oi_change": 0.112,
    "bounce_oi_change": -0.084,
    "covering_fraction": 0.75,
    "oi_elevation_z": 0.43,
    "oi_oracle_notional": 482000000,
    "funding_8h_sum": 0.00007,
    "funding_24h_mean": 0.000009,
    "premium_8h_mean": -0.00008,
    "carry_pressure": 0.14,
    "is_at_oi_cap": false,
    "cap_censored_decline": false,
    "cap_censored_bounce": false,
    "unadjusted_log_likelihood_ratio": 0.36
  },
  "summary": "The bounce has unwound most of the short OI added during the decline without evidence of durable new positioning.",
  "drivers": [
    "OI rose 11.2% during the decline and fell 8.4% during the bounce",
    "Approximately 75% of the observed decline-period OI build has unwound",
    "Funding and premium normalized as OI fell"
  ],
  "contradictions": [
    "Open interest remains modestly above its trailing median"
  ],
  "missing": [],
  "data_quality": {
    "context_coverage_decline": 0.96,
    "context_coverage_bounce": 0.94,
    "funding_coverage_24h": 1.0,
    "cap_status_coverage": 1.0,
    "maximum_gap_seconds": 122,
    "boundary_age_seconds": 18,
    "stale_seconds": 18,
    "calibration_mode": "full_uncapped_vanilla",
    "censored": false
  },
  "module_version": "1.0.0",
  "feature_version": "1.0.0",
  "calibration_version": "positioning-cal-2026-06"
}
```

Contract semantics:

- `failure_score` is the joint directional positioning score.
- `metrics.unadjusted_log_likelihood_ratio` is the calibrated score-bin impact
  before quality/reliability discounting.
- `log_likelihood_ratio` is the effective module impact approved for engine
  aggregation.
- `odds_multiplier = exp(log_likelihood_ratio)`.
- `confidence` describes evidence trust and coverage; it is not probability.
- `sample_size` is the raw out-of-sample calibration count.
- `effective_sample_size` discounts clustered setups from the same market event.
- Final failure probability belongs to the rating engine.

Quality/reliability discounting must happen exactly once. If the shared engine
owns the discount, the module adapter places the calibrated raw value in the
engine input and the engine writes the effective `log_likelihood_ratio`. If the
module owns it, the engine must not apply it again. The serialized finding must
always make the unadjusted and effective values distinguishable.

### Neutral partial example

```json
{
  "module_id": "hyperliquid.positioning.v1",
  "correlation_group": "derivatives-positioning",
  "status": "partial",
  "verdict": "neutral",
  "failure_score": 0.31,
  "reliability": 0.42,
  "freshness": 0.97,
  "confidence": 0.34,
  "calibration_status": "provisional",
  "log_likelihood_ratio": 0,
  "odds_multiplier": 1,
  "sample_size": 0,
  "summary": "The bounce appears to be short covering, but historical OI-cap status is incomplete and this input mode is not calibrated.",
  "missing": [
    "complete_oi_cap_history",
    "calibration:cap_unknown"
  ]
}
```

Unavailable and error findings always contain:

```text
log_likelihood_ratio = 0
odds_multiplier = 1
```

## Missing, partial, stale, and failed data

Allowed statuses:

```text
available
partial
unavailable
error
```

### Required behavior matrix

| Condition | Status | Directional diagnostics | Odds impact |
| --- | --- | --- | --- |
| No target asset-context history | `unavailable` | None | Neutral |
| Missing decline or bounce timestamp | `unavailable` | None | Neutral |
| Boundary row is after boundary | Reject row; usually `unavailable` | None | Neutral |
| Boundary row older than hard threshold | `unavailable` | Optional stale display | Neutral |
| Context coverage below hard minimum | `unavailable` | Optional | Neutral |
| Context coverage between partial and full thresholds | `partial` | Yes | Only separately calibrated partial mode |
| Funding missing, OI and premium valid | `partial` | Yes | Only `oi_premium` calibration |
| Premium missing, OI and funding valid | `partial` | Yes | Only `oi_funding` calibration |
| Funding and premium missing | `partial` or `unavailable` | OI path only | Only `oi_only` calibration |
| OI missing/non-positive at a boundary | `unavailable` | Carry only may display | Neutral |
| OI cap true during path | `partial`/censored | Yes | Only cap-censored calibration |
| OI cap history unknown and OI is flat | `partial` | Yes | Neutral by default |
| Instrument newly listed | `partial` | Raw path may display | Neutral until history/calibration minimums |
| Current funding present, finalized history absent | `partial` | Current carry only | Neutral by default |
| Null source premium | Missing, never zero | Other metrics may display | Mode-specific |
| Mark/oracle/context path disagrees with setup path | `partial` or `unavailable` | Show mismatch | Neutral by default |
| Delisted at live evaluation | `unavailable` | Historical rows remain valid | Neutral |
| Parser exception or malformed payload reaches evaluator | `error` | Error code only | Neutral |

### Freshness

Recommended:

```text
freshness = exp(-stale_seconds / freshness_half_life_seconds)
```

with:

```text
freshness_half_life_seconds = 300
hard_stale_seconds = 600
```

The finding becomes unavailable at the hard threshold. Funding-history
freshness is evaluated against the most recent completed hourly interval, not
against the one-minute context cadence.

### Coverage and reliability

Recommended data reliability inputs:

```text
context path coverage
maximum internal gap
boundary age
funding-hour coverage
premium coverage
OI-cap status coverage
metadata mapping quality
context/candle path agreement
OI directional efficiency
instrument history length
calibration effective sample size
walk-forward stability
```

A simple initial quality calculation may be:

```text
source_quality =
    geometric_mean(
        context_coverage,
        funding_coverage,
        premium_coverage,
        cap_status_coverage,
        boundary_freshness,
        mapping_quality
    )
```

Only include factors required by the active calibration mode. Apply hard
availability gates before this calculation; a geometric mean must not turn a
missing required input into a merely small positive quality value.

## Odds calibration

Outcome labels come from the central strategy evaluator. This module must not
define a private outcome or use a different stop, target, holding period, or
execution assumption.

For a short relief-bounce setup, an example central label is:

```text
bounce_failure:
    target is reached before stop/invalidation/holding-window expiry

hold_or_squeeze:
    stop or invalidation occurs before target, or the centrally defined
    non-failure outcome occurs
```

The exact outcome definition is versioned and stored with every calibration
artifact.

### Calibration unit

There is one row per setup and one joint positioning score. Do not create:

```text
one OI row + one funding row + one premium row
```

for the same setup. Doing so would triple-count one correlated market state
and inflate apparent sample size.

### Walk-forward procedure

1. Detect each setup using only data available at its decision timestamp.
2. Freeze `decline_start_at`, `bounce_start_at`, and `evaluation_at`.
3. Build the immutable positioning snapshot from rows at or before the cutoff.
4. Assign its exact calibration mode and instrument class.
5. Fit normalizers, deadbands, interactions, and score parameters on the
   training window only.
6. Generate scores for the next chronological validation window.
7. Map score/path to failure odds with shrinkage toward the strategy base rate.
8. Purge training setups whose outcome windows overlap the validation boundary.
9. Apply an embargo appropriate to the maximum outcome holding window.
10. Concatenate only out-of-sample predictions for reporting and release.

Use expanding or rolling chronological folds. Never use a random split.

### Clustered observations and effective sample size

Many coins can generate setups during the same market-wide liquidation or
squeeze. Treating them as independent overstates evidence.

Calibration reporting and uncertainty estimates must cluster by at least:

```text
market_event_bucket
evaluation_date
symbol
```

Recommended `market_event_bucket` groups setups whose evaluation times are
within a versioned interval, initially six hours. Use clustered bootstrap or a
hierarchical/binomial model to estimate confidence intervals.

`effective_sample_size` must be lower than raw `sample_size` when many examples
come from the same event cluster.

### Probability-to-odds conversion

For a calibrated score/path bucket:

```text
module_odds =
    p_failure_given_positioning
    / (1 - p_failure_given_positioning)

base_odds =
    strategy_base_failure_rate
    / (1 - strategy_base_failure_rate)

raw_odds_multiplier =
    module_odds / base_odds

raw_log_likelihood_ratio =
    ln(raw_odds_multiplier)
```

Use beta-binomial shrinkage, a hierarchical logistic model, or another
documented shrinkage method. Sparse state paths must shrink strongly toward
the base rate.

Recommended initial module cap:

```text
raw_log_likelihood_ratio in [-0.70, 0.70]
```

Recommended quality discount:

```text
effective_log_likelihood_ratio =
    clamp(
        raw_log_likelihood_ratio
        * data_quality
        * freshness
        * calibration_reliability,
        -0.70,
        0.70
    )
```

The outer rating engine then applies the shared
`derivatives-positioning` correlation-group cap. The module cap and group cap
are separate safeguards.

### Correlation-group rule

This module contributes one effective LLR to:

```text
correlation_group = derivatives-positioning
```

The engine must not additionally ingest:

- `oi_log_likelihood_ratio`
- `funding_log_likelihood_ratio`
- `premium_log_likelihood_ratio`

from this module. Internal component scores may appear in `metrics`, but their
odds impacts are non-additive diagnostics.

If another future module also belongs to `derivatives-positioning`, the engine
applies a group-level cap or a jointly calibrated group combiner before adding
the group impact to final log odds.

### Calibration acceptance gates

A mode may change production odds only when:

- It has the configured minimum effective sample size.
- Every prediction used for acceptance is out of sample.
- Brier score and log loss are no worse than the base-rate model within the
  documented tolerance.
- Score/path buckets show stable directional lift or a justified nonlinear
  relationship.
- Calibration error is within the release threshold.
- No single walk-forward fold or market event dominates the effect.
- Results are reported by liquidity band, market regime, instrument class, and
  dex where sample size permits.
- Confidence intervals exclude implausibly extreme multipliers.
- The calibration artifact matches feature version, outcome version,
  availability mode, instrument class, and source cadence.

If a gate fails:

```text
calibration_status = provisional
log_likelihood_ratio = 0
odds_multiplier = 1
```

The UI may still show the state path and observed metrics.

### Required calibration reporting

Track at minimum:

- Raw and effective sample size
- Number of symbols and market-event clusters
- Strategy base failure rate
- Failure rate by state path
- Failure rate by score quintile
- Reliability table by predicted probability
- Brier score and Brier skill score
- Log loss
- Expected calibration error
- Odds lift and confidence interval
- Results by regime and liquidity band
- Results for capped versus uncapped observations
- Results by funding/premium availability mode
- Results by vanilla perp, hyperp, and HIP-3 dex
- Walk-forward fold stability
- Sensitivity to deadband, gap, and freshness rules

## Leakage prevention

The implementation must enforce:

- Use only context rows with `observed_at <= evaluation_at`.
- Use only funding rows with `funding_time <= evaluation_at`.
- Never select a post-boundary context row because it is temporally closer.
- Do not round a post-boundary row backward into an earlier minute bucket.
- Freeze setup path boundaries before positioning features are computed.
- Do not discover the decline or bounce from future OI extrema.
- Fit robust centers, scales, deadbands, thresholds, component weights, and
  calibration mappings on training data only.
- Calculate trailing OI/funding/premium baselines ending before the evaluated
  feature interval where overlap would leak the event into its own baseline.
- Determine instrument class, listing state, dex, and cap state from
  point-in-time snapshots.
- Never use today's metadata to infer a historical instrument mapping.
- Never infer historical `is_at_oi_cap = false` from a current uncapped state.
- Never fill a historical context gap with the next observed value.
- Never copy current funding into missing finalized historical hours.
- Keep corrected/backfilled data under a new snapshot or dataset version.
- Purge overlapping outcome windows between train and validation folds.
- Fit probability calibration only on training-fold predictions.
- Keep the final holdout untouched until feature and calibration choices are
  frozen.

Required invariance:

> Appending arbitrary future asset contexts, funding rows, cap states, metadata,
> and outcomes must not change the canonical serialized finding for an earlier
> `evaluation_at`.

Required boundary test:

> If the nearest context row is one second after `bounce_start_at`, it is not
> eligible for the bounce-start boundary.

## Tests

### Parser and collector tests

- Parse first-dex `metaAndAssetCtxs`.
- Parse dex-prefixed HIP-3 contexts.
- Preserve positional metadata/context mapping within one response.
- Reject malformed top-level response shapes.
- Handle context arrays shorter than metadata arrays.
- Parse decimal strings without float-rounding persistence errors.
- Preserve null premium rather than coercing it to zero.
- Parse `fundingHistory` rows and exact millisecond timestamps.
- Paginate a response longer than the endpoint row limit.
- Reconcile overlapping funding windows idempotently.
- Detect and record conflicting funding rows.
- Parse positive and negative `perpsAtOpenInterestCap` observations.
- Store unknown cap state when the cap endpoint fails.
- Merge WebSocket supplements and REST checkpoints without duplicate rows.
- Resume collection cursors after restart.
- Record collector gaps, request latency, and parser version.

### Formula tests

- Log price return.
- Base/contract-size OI log and percentage change.
- Oracle- and mark-notional OI.
- OI-to-volume ratio and volume floor.
- Trailing robust OI elevation.
- OI path variation and directional efficiency.
- Cumulative and mean hourly funding.
- Funding sign persistence.
- Display-only funding APR.
- Time-weighted current premium with irregular intervals.
- Refusal to carry premium across an excessive gap.
- Robust funding and premium z-scores.
- Joint carry pressure.
- OI deadband classification.
- Covering fraction.
- Rebuild fraction.
- Long-reload, short-squeeze, covering-fragility, and healthy-reset interactions.
- Joint score clipping.
- `odds_multiplier = exp(log_likelihood_ratio)`.

### State-path tests

Use deterministic synthetic paths:

- Price down, OI down → `long_liquidation`.
- Price down, OI up → `short_build`.
- Price down, OI within deadband → `oi_stable_decline`.
- Price up, OI down → `short_covering`.
- Price up, OI up → `leverage_build`.
- Price up, OI within deadband → `oi_stable_bounce`.
- Setup decline disagrees with context mark path → path mismatch.
- Short build followed by covering and normalized carry → positive failure
  score.
- Short build followed by covering but persistent deeply negative carry and
  elevated OI → squeeze contradiction and lower/negative failure score.
- Long liquidation followed by moderate rebuild and balanced carry → holding
  evidence.
- Long liquidation followed by aggressive rebuild and positive carry →
  crowded-long failure evidence.
- OI flat with extreme positive premium/funding → mild failure evidence only,
  not the same score as confirmed OI build.
- Large endpoint OI change reached through heavy two-way churn → reduced
  reliability.

### OI-cap tests

- Known uncapped flat OI remains `oi_stable_*`.
- Cap true at any point makes the corresponding path censored.
- Coin absent from a successful cap response stores `false`.
- Coin absent because the cap request failed stores `null`.
- Flat OI with unknown cap history cannot use uncapped calibration.
- Falling OI while capped does not imply absence of attempted new positions.
- Cap clears during the bounce; path remains censored for that bounce.
- Current uncapped state does not rewrite a historical capped interval.
- Cap-censored mode without dedicated calibration returns neutral odds.

### Missing-data and freshness tests

- Missing target context history.
- Missing decline-start boundary row.
- Missing bounce-start boundary row.
- Missing evaluation boundary row.
- Only post-boundary rows available.
- Non-positive or null OI.
- Null mark or oracle price.
- Missing day volume.
- Missing finalized funding hours.
- Current funding available but historical funding absent.
- Missing premium on a HIP-3 instrument.
- Context coverage just above and below each threshold.
- Excessive central path gap despite adequate row count.
- Stale current context.
- Newly listed instrument with insufficient baselines.
- Delisted live instrument.
- Instrument specification changes inside the path.
- Metadata/context symbol mismatch.
- Collector timeout and malformed persisted payload.

### Leakage tests

- Appending future context rows does not change an earlier finding.
- Appending future funding rows does not change an earlier finding.
- Appending future cap snapshots does not change historical cap state.
- Appending future metadata does not change historical dex/instrument mapping.
- A row after a boundary is never selected for that boundary.
- Future setup outcomes do not alter earlier feature snapshots.
- Validation rows do not affect training robust normalization.
- Validation state frequencies do not affect training score weights.
- Overlapping outcome windows are purged.
- Finalized funding after `evaluation_at` is excluded even if it belongs to the
  same wall-clock hour.
- Backfill under a new dataset version does not mutate the original published
  finding.

### Calibration tests

- One setup creates one calibration row, not three component rows.
- Full and partial availability modes cannot share an artifact accidentally.
- Vanilla and hyperp modes cannot share an artifact accidentally.
- Calibration artifact rejects mismatched feature/outcome versions.
- Small path buckets shrink toward base odds.
- Effective sample size falls for clustered market events.
- Provisional calibration produces exact neutral odds.
- Quality and freshness discounting occurs exactly once.
- Module LLR cap is applied before the correlation-group cap.
- Odds are derived only from out-of-sample predictions.

### Contract and resilience tests

- Output validates against the shared `EvidenceFinding` schema.
- Available, partial, unavailable, and error findings serialize deterministically.
- Module exception never crashes the evidence engine.
- Disabled module is never invoked.
- Import/registry failure leaves the engine operational.
- Unavailable and error findings contribute multiplier `1`.
- Removing the module produces the same engine result as disabling it.
- OI, funding, and premium cannot register as separate odds contributors.
- Internal metric order does not change `finding_hash`.
- API serialization exposes drivers, contradictions, missing inputs, cap
  status, and calibration state.

### UI/API integration tests

- Complete evidence endpoint includes the positioning finding.
- Module diagnostic endpoint returns the same stored finding.
- UI renders failure, neutral, and hold/squeeze verdicts.
- UI renders provisional evidence without changing displayed probability.
- UI shows an OI-cap/unknown-cap warning.
- UI does not show three additive odds impacts for OI, funding, and premium.
- UI displays source freshness and maximum path gap.
- UI remains usable when the module is missing or returns `error`.

## UI and explanation requirements

Card title:

```text
Derivatives Positioning
```

Subtitle:

```text
Hyperliquid OI · Funding · Premium
```

Primary presentation:

```text
Moderate failure evidence
Short build → short covering
Odds impact: x1.31
Confidence: 72%
```

Show one path visualization:

```text
Decline                         Bounce
Price  -18.4%                  Price  +9.1%
OI     +11.2%  short build     OI     -8.4%  covering
Carry  negative → neutral      Cap    no
```

Required visible metrics:

- Decline state and OI change
- Bounce state and OI change
- Current estimated OI notional
- OI elevation percentile or z-score
- 8-hour and 24-hour funding
- Funding sign/persistence
- Premium level and direction
- Joint carry state: long crowded, balanced, short crowded, or mixed
- Covering/rebuild fraction when applicable
- OI-cap state and cap-history coverage
- Context and funding coverage
- Freshness and maximum path gap
- Calibration mode, sample size, effective sample size, and status
- Effective odds impact

The card must expose:

```text
summary
drivers[]
contradictions[]
metrics{}
missing[]
data_quality
calibration_status
sample_size
effective_sample_size
```

Do not render three independent red/green gauges or three odds multipliers.
OI, funding, and premium may be shown as component metrics inside one card, but
the user must see that they form one correlated conclusion.

### OI-cap presentation

When capped:

```text
OI cap active — OI growth is censored; positioning odds are neutral unless a
cap-specific calibration is available.
```

When cap history is unknown:

```text
OI cap history incomplete — flat OI cannot be interpreted as absent demand.
```

### Provisional presentation

When not calibrated:

```text
Observed positioning pattern; not included in probability because this data
mode lacks sufficient walk-forward calibration.
```

### Explanation examples

Failure:

> Shorts accumulated during the decline, but 75% of that OI build unwound
> during the bounce while funding normalized. The recovery looks more like
> covering than durable new positioning.

Hold/squeeze:

> OI remains elevated while funding and premium are deeply negative. Crowded
> shorts can continue to support the bounce and contradict the failure setup.

Healthy reset:

> The decline removed leverage, and the bounce rebuilt OI gradually with
> balanced carry. Positioning is healthier than a crowded long reload.

## Recommended implementation files

Recommended new files:

```text
src/qualla/evidence/modules/hyperliquid_positioning.py
src/qualla/evidence/features/positioning.py
src/qualla/evidence/calibration/positioning.py
src/qualla/evidence/storage/positioning.py

src/qualla/hyperliquid/asset_contexts.py
src/qualla/hyperliquid/funding.py
src/qualla/hyperliquid/oi_caps.py

tests/evidence/modules/test_hyperliquid_positioning.py
tests/evidence/modules/test_positioning_state_paths.py
tests/evidence/modules/test_positioning_missing_data.py
tests/evidence/modules/test_positioning_oi_cap.py
tests/evidence/modules/test_positioning_leakage.py
tests/evidence/modules/test_positioning_calibration.py
tests/hyperliquid/test_asset_context_collector.py
tests/hyperliquid/test_funding_collector.py
tests/hyperliquid/test_oi_cap_collector.py
```

Likely shared files to extend during integration:

```text
src/qualla/evidence/contracts.py
src/qualla/evidence/registry.py
src/qualla/evidence/rating.py
src/qualla/evidence/api.py
src/qualla/ui_server.py
src/qualla/hyperliquid.py
src/qualla/storage.py
```

The repository already has basic `metaAndAssetCtxs` and `fundingHistory`
parsing in `src/qualla/hyperliquid.py` and CSV funding persistence in
`src/qualla/storage.py`. Reuse or migrate those capabilities instead of
creating a second client with conflicting field semantics.

Schema migrations should be additive. Existing `data/funding/*.csv` files can
serve as import sources, but production point-in-time evaluation needs the
explicit dex, source timestamp, parser version, and audit fields defined above.

### Recommended module interface

```python
class HyperliquidPositioningModule:
    module_id = "hyperliquid.positioning.v1"
    correlation_group = "derivatives-positioning"

    def evaluate(
        self,
        context: EvidenceContext,
    ) -> EvidenceFinding:
        ...
```

Recommended evaluator flow:

```text
validate context
load persisted point-in-time rows
align as-of boundaries
measure path/funding/cap coverage
assign availability and instrument mode
classify decline state
classify bounce state
calculate joint interaction features
calculate deterministic failure score
look up matching calibration artifact
apply quality/freshness/reliability once
return one EvidenceFinding
```

### Recommended configuration

```yaml
evidence:
  modules:
    hyperliquid_positioning:
      enabled: true
      module_version: "1.0.0"
      feature_version: "1.0.0"
      correlation_group: derivatives-positioning

      context_cadence_seconds: 60
      boundary_tolerance_seconds: 300
      maximum_gap_seconds: 300
      hard_stale_seconds: 600
      freshness_half_life_seconds: 300
      minimum_context_coverage: 0.80
      minimum_cap_status_coverage: 0.90
      minimum_funding_coverage: 0.80

      oi_deadband_fraction: 0.02
      oi_baseline_days: 30
      minimum_oi_history_days: 7
      carry_baseline_days: 90
      minimum_carry_history_days: 30

      allow_oi_funding_mode: false
      allow_oi_premium_mode: false
      allow_oi_only_mode: false
      allow_cap_censored_mode: false
      allow_hip3_mode: false

      maximum_log_likelihood_impact: 0.70
      minimum_effective_calibration_samples: 200
```

Every enabled mode names its own calibration artifact. A boolean alone must
not cause a fallback mode to reuse the full-input artifact.

### API exposure

Expose through:

```http
GET /api/evidence/{setup_id}
```

Optional diagnostic endpoint:

```http
GET /api/evidence/{setup_id}/modules/hyperliquid.positioning.v1
```

Useful collector-health endpoint:

```http
GET /api/evidence/health/hyperliquid-positioning
```

The health endpoint may show latest context/funding/cap collection times and
gaps. It must not calculate setup odds.

## Operational requirements

Operators need commands or jobs for:

```text
start/restart asset-context collection
start/restart cap-state collection
backfill/reconcile funding history
import official asset-context archives
inspect collector gaps and conflicts
rebuild versioned feature snapshots
run walk-forward calibration
publish/rollback a calibration artifact
verify current module health
```

Publishing a calibration artifact should be an explicit operation with:

```text
artifact hash
feature version
outcome version
source cadence/mode
training cutoff
walk-forward report
approver/release timestamp
```

Rolling back calibration changes odds mapping, not historical raw data or
feature snapshots.

## Acceptance criteria

The module is ready for integration when:

- Asset contexts, finalized funding/premium, and OI-cap states are collected
  and persisted with point-in-time timestamps.
- The evaluator performs no external API calls.
- Setup-supplied decline and bounce boundaries are used without optimization.
- Base-size OI change is separated from price-driven notional change.
- All decline and bounce states are deterministic and tested.
- OI-cap and unknown-cap paths are treated as censored.
- Funding, premium, and OI produce one finding and one odds impact.
- Available, partial, unavailable, and error states validate against the shared
  contract.
- Missing, stale, failed, provisional, and uncalibrated modes produce neutral
  odds.
- Historical findings are unchanged when future rows are appended.
- Calibration uses purged chronological out-of-sample predictions.
- Clustered market events reduce effective sample size appropriately.
- Partial, capped, HIP-3, and full-input modes cannot share calibration
  artifacts accidentally.
- The engine behaves identically when the module is disabled or absent.
- The UI explains the state path, drivers, contradictions, cap state, data
  quality, and calibration without reading module-internal state.

## References

- [Hyperliquid perpetuals Info endpoints](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint/perpetuals)
- [Hyperliquid Info endpoint pagination](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint)
- [Hyperliquid funding mechanics](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/funding)
- [Hyperliquid WebSocket subscriptions](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/websocket/subscriptions)
- [Hyperliquid historical data](https://hyperliquid.gitbook.io/hyperliquid-docs/historical-data)
- [Hyperliquid OI-cap risk behavior](https://hyperliquid.gitbook.io/hyperliquid-docs/risks)

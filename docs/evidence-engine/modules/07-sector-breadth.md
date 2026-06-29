# Module 07: Hyperliquid Sector Residual Strength and Breadth

## Status

- Module ID: `hyperliquid.sector_breadth.v1`
- Module type: optional evidence provider
- Primary venue: Hyperliquid perpetuals
- Primary interval: `4h`
- Correlation group: `market-relative`
- Required inputs: completed target, `BTC`, `ETH`, and eligible sector-peer
  candles; point-in-time instrument snapshots; point-in-time sector taxonomy
- Optional inputs: setup bounce anchor, hierarchy fallback, secondary sector
  tags, and point-in-time notional weights
- Output: one standardized `EvidenceFinding`
- Trading authority: none

This module is an independent Lego piece. It may be disabled, unavailable,
stale, partially populated, or fail without preventing setup detection,
backtesting, scanning, or rating from the remaining evidence modules. Missing,
failed, unsupported, stale, or uncalibrated modes contribute neutral odds.

Normative terms in this document use the following meanings:

- **Must** is required for correctness, point-in-time safety, or
  interoperability.
- **Should** is the recommended initial implementation and may change only
  through versioned configuration.
- **May** is optional and must not become an undeclared dependency.

The production evaluator is pure with respect to external systems. It reads
already-collected, point-in-time market data, taxonomy rows, universe
snapshots, and calibration artifacts. It must not call Hyperliquid, a taxonomy
provider, or any other network service while evaluating a setup.

## Purpose

The module answers three related questions:

> Is the target stronger or weaker than its own sector after removing broad
> BTC/ETH market movement?

> Is the target's sector itself showing broad, healthy participation or narrow,
> fragile leadership?

> Does the target lead, participate in, or lag that sector move?

The trading hypothesis is:

- A target that remains weak after both market and sector effects are removed
  is more likely to fail after a relief bounce.
- A weak target inside a weak, narrowing sector has stronger failure evidence
  than either observation alone.
- A target that leads a market-neutral sector advance supported by many peers
  has stronger hold-or-pump evidence.
- A sector index rising because of one or two large constituents is weaker
  evidence than a rise confirmed by broad peer participation.
- A strong target in a weak sector may be an idiosyncratic survivor. That state
  is useful evidence, but it must be shown as mixed rather than silently
  treated as broad sector leadership.

This module supplies evidence, not a trade decision. It must not place orders,
reject setups, alter stops, modify setup scores, or independently decide
whether a setup is valid.

## Scope

### Included

- Effective-dated, point-in-time sector classification
- Hyperliquid perpetual universe and eligibility snapshots
- Leave-one-out sector benchmarks
- BTC/ETH market-neutral sector factors
- Target residual return after market and sector effects
- Sector advance/decline breadth
- Market-residual breadth
- Trend breadth
- Bounce participation breadth
- Breadth change and concentration diagnostics
- Target leadership and laggard states
- Missing and ambiguous classification behavior
- Immutable historical feature snapshots
- Walk-forward calibration and neutral-odds degradation

### Excluded

- General relative strength against BTC and ETH without a sector adjustment
- Funding, open interest, premium, and liquidation positioning
- Spot-versus-perpetual leadership
- Taker flow, CVD, and absorption
- Order-book liquidity and imbalance
- Token unlocks, emissions, and supply pressure
- Social sentiment or narrative popularity
- On-chain sector flows
- Automatic trade entry, exit, or position sizing

Module 01 owns broad market-relative strength. This module must measure
incremental sector information after broad market movement has been removed.
The rating engine must also cap or jointly model both modules inside the
`market-relative` correlation group.

## Sign conventions

All formulas and output fields use these conventions:

- Positive target sector residual means the target outperformed the return
  expected from both the BTC/ETH market and its sector.
- Negative target sector residual means the target lagged that expectation.
- Positive sector factor means the peer sector outperformed the BTC/ETH market.
- Breadth near `1` means most eligible peers confirm the move.
- Breadth near `0` means most eligible peers oppose the move.
- Positive `failure_score` means bounce-failure evidence.
- Negative `failure_score` means hold-or-pump evidence.
- Positive `log_likelihood_ratio` increases failure odds.
- Negative `log_likelihood_ratio` decreases failure odds.

Raw strength metrics therefore have the opposite direction from
`failure_score`. The conversion is explicit and must not be inferred from UI
color.

## High-level architecture

Collection, taxonomy management, feature extraction, calibration, and
evaluation remain separate:

```text
Hyperliquid collectors
    -> completed candles
    -> point-in-time instrument/context snapshots

taxonomy ingestion and review
    -> bitemporal sector definitions
    -> bitemporal instrument memberships

feature builder
    -> eligible historical peer cohort
    -> leave-one-out sector factor
    -> target sector residual
    -> breadth metrics
    -> immutable feature snapshot

calibration pipeline
    -> chronological out-of-sample scores
    -> shrunk score-to-odds mapping

production evaluator
    -> one EvidenceFinding
    -> neutral odds unless matching production calibration exists
```

The evaluator must receive all dependencies through `EvidenceContext` or
repository abstractions. It must not instantiate an HTTP client.

## Hyperliquid-first data sources

### Perpetual universe and contexts

Use the Hyperliquid Info endpoint:

```http
POST https://api.hyperliquid.xyz/info
Content-Type: application/json

{"type": "metaAndAssetCtxs"}
```

For the first perpetual dex, omit `dex` or use the empty string. If configured
HIP-3 perpetual dexs are supported, discover them through the official
perpetual metadata flow and request metadata and contexts separately for each
dex. A peer set must not silently mix the first perpetual dex with a HIP-3 dex.

Persist the metadata and context arrays from one response together. They are
positionally aligned within that response. Never join metadata from one
observation to contexts from another observation.

The snapshot supports:

- Canonical Hyperliquid instrument identity
- Listing and delisting state
- Per-dex universe membership
- Daily notional volume
- Mark and mid diagnostics
- Point-in-time liquidity eligibility
- Detection of universe additions and removals

Current metadata is not evidence that a coin existed, was listed, or was
liquid enough at a historical evaluation time.

### Candle history

Use `candleSnapshot` for:

- The target
- `BTC`
- `ETH`
- Every eligible sector peer needed for the feature window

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

Hyperliquid's time-range responses are bounded. The official Info endpoint
documentation, checked on 2026-06-24, states that time-range queries return at
most 500 elements or distinct blocks and should be paginated from the last
returned timestamp. The collector must implement timestamp pagination,
deduplication, no-progress detection, rate limiting, and retry behavior rather
than relying on a single request or an older hard-coded limit.

The public historical archive does not supply candles. Long calibration
history therefore requires this project's own continuous recorder or another
explicitly versioned and validated candle source. A secondary venue or candle
source must not be silently mixed with Hyperliquid-native calibration data.

### Live updates

Subscribe to candle updates and finalize rows locally:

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

An `allMids` subscription may support provisional UI diagnostics, but
calibrated findings use completed candles only.

The collector should shard subscriptions and REST backfills within current
Hyperliquid connection, subscription, message, and weighted request limits.
Rate-limit constants belong to collector configuration and operations, not
feature formulas.

### Source field normalization

Normalize Hyperliquid candles consistently with the shared market-data path:

| API field | Normalized field | Meaning |
| --- | --- | --- |
| `t` | `open_time` | Candle opening time |
| `T` | `close_time` | Candle closing time |
| `s` | `coin` | Canonical Hyperliquid coin |
| `i` | `interval` | Hyperliquid interval |
| `o` | `open` | Open price |
| `h` | `high` | High price |
| `l` | `low` | Low price |
| `c` | `close` | Close price |
| `v` | `base_volume` | Base-unit volume |
| `n` | `trade_count` | Trade count |

Numeric strings must be parsed using decimal-safe ingestion. Feature
calculation may use `float64`, but raw values must remain reconstructable.

A candle is final only when:

```text
close_time <= collector_clock - finalization_grace
```

The recommended initial `finalization_grace` is 5 seconds. Provisional rows may
be replaced as updates arrive. A correction to a finalized row must be an
audited idempotent upsert.

## Point-in-time sector taxonomy

Hyperliquid does not provide a canonical sector taxonomy suitable for this
module. Sector classification is therefore a separately governed data product,
not a property inferred from the current ticker list.

### Taxonomy requirements

The taxonomy must be:

- **Point-in-time:** historical evaluation uses only classifications known by
  the relevant cutoff.
- **Bitemporal:** it records both when a membership is economically valid and
  when the system learned or approved it.
- **Versioned:** definitions, hierarchy, mapping policy, source policy, and
  manual overrides have immutable versions.
- **Auditable:** every assignment has source, rationale, confidence, reviewer,
  and timestamps.
- **Identity-safe:** assignments attach to canonical instrument or underlying
  identity, never to an unqualified display ticker.
- **Hierarchical:** a narrow sector may have a stable parent, but parent
  fallback is explicit and separately calibrated.
- **Conservative:** unknown or ambiguous classifications remain unknown.

Do not infer a sector from:

- Ticker spelling
- Project name substring
- Current UI category
- Price correlation
- A future taxonomy revision
- The sector membership of a similarly named token

Price-derived clustering may be a research input, but using it in the same
feature that is later described as a fundamental sector creates circular and
unstable semantics. Any statistical-cluster variant must be a different module
or a new, explicitly named feature version.

### Initial controlled vocabulary

The exact coin mapping must live in data, not in code. The initial controlled
vocabulary should use stable IDs with mutable display labels:

| Stable sector ID | Initial display label |
| --- | --- |
| `major` | Majors |
| `l1` | Layer 1 / smart-contract platforms |
| `l2` | Layer 2 / scaling |
| `defi` | DeFi |
| `exchange` | Exchanges and trading infrastructure |
| `infra` | Crypto infrastructure |
| `ai_depin` | AI and DePIN |
| `gaming_nft` | Gaming, metaverse, and NFT |
| `meme` | Meme and community tokens |
| `rwa` | Real-world assets |
| `privacy_payments` | Privacy and payments |
| `other_crypto` | Other classified crypto |

This list is a bootstrap policy, not a timeless ontology. Splits, merges, and
label changes require a new taxonomy definition version. `other_crypto` is a
reviewed assignment, not a fallback for missing data.

Stablecoins, synthetic indexes, commodities, equities, forex products, and
other non-crypto HIP-3 instruments should be excluded by universe policy
rather than assigned to `other_crypto`.

### Primary and secondary memberships

The initial production feature version uses exactly one primary sector per
instrument:

```text
membership_role = "primary"
membership_weight = 1.0
```

Secondary tags may be stored and shown in diagnostics but must not affect v1
benchmark or breadth calculations.

Multi-membership scoring may be introduced later:

```text
sum(primary and secondary membership weights) = 1
```

That mode needs:

- A new feature version
- New breadth denominator semantics
- New benchmark formulas
- Separate calibration
- UI disclosure of fractional membership

The evaluator must not choose the most favorable sector for the target.

### Bitemporal membership selection

Each membership has:

```text
valid_from <= bar_close_time < valid_to
recorded_at <= knowledge_cutoff < superseded_at
```

`valid_to` and `superseded_at` may be null for open-ended rows.

For a live decision, `knowledge_cutoff` is `evaluation_at`.

For a historical replay, `knowledge_cutoff` must follow the simulation's
declared information policy:

- `historical_as_known`: only assignments recorded by the historical decision
  time
- `frozen_research_taxonomy`: a named taxonomy snapshot frozen before the
  calibration experiment begins

Production odds should use `historical_as_known` whenever sufficient history
exists. A frozen research taxonomy may bootstrap research, but it must be
labeled provisional because it can encode retrospective knowledge.

The policy is part of `taxonomy_policy_version` and must match calibration.

### Taxonomy changes

When a project changes function or the taxonomy is corrected:

- Close the old row; do not overwrite it.
- Add a new membership row with explicit valid and recorded times.
- Preserve the old source and rationale.
- Recompute only new feature versions or explicitly requested research
  snapshots.
- Never mutate a frozen historical finding.

A correction may be economically backdated through `valid_from`, but the
original `recorded_at` still prevents the correction from appearing in an
earlier historical-as-known replay.

### Taxonomy confidence

Recommended assignment confidence:

| Confidence | Meaning |
| --- | --- |
| `1.00` | Reviewed primary-source or governance-approved assignment |
| `0.90` | Reviewed high-quality reference with unambiguous product function |
| `0.75` | Reasonable but multi-purpose or transitional assignment |
| `< 0.75` | Diagnostic only; not eligible for production sector scoring |

The initial `minimum_taxonomy_confidence` should be `0.75`. The target itself
must meet the threshold. Low-confidence peers are excluded and reduce taxonomy
coverage.

### Required taxonomy storage

#### `sector_taxonomy_definitions`

| Field | Type | Description |
| --- | --- | --- |
| `taxonomy_version` | string | Immutable taxonomy definition version |
| `sector_id` | string | Stable machine ID |
| `display_name` | string | Human label |
| `parent_sector_id` | string/null | Optional hierarchy parent |
| `definition` | text | Inclusion and exclusion criteria |
| `valid_from` | timestamp | Economic validity start |
| `valid_to` | timestamp/null | Economic validity end |
| `recorded_at` | timestamp | System knowledge time |
| `superseded_at` | timestamp/null | Knowledge-version end |
| `source_policy_version` | string | Allowed source and review policy |
| `created_by` | string | Human or process actor |
| `content_hash` | string | Canonical row hash |

#### `sector_instrument_memberships`

| Field | Type | Description |
| --- | --- | --- |
| `membership_id` | string | Immutable assignment ID |
| `taxonomy_version` | string | Definition version |
| `identity_type` | string | `hyperliquid_perp`, `underlying`, or approved type |
| `dex` | string | Hyperliquid perp dex |
| `coin` | string | Canonical Hyperliquid instrument |
| `underlying_id` | string/null | Stable cross-listing identity if available |
| `sector_id` | string | Assigned stable sector |
| `membership_role` | string | `primary` or `secondary` |
| `membership_weight` | decimal | `1.0` for primary-only v1 |
| `confidence` | decimal | Assignment confidence in `[0, 1]` |
| `valid_from` | timestamp | Economic validity start |
| `valid_to` | timestamp/null | Economic validity end |
| `recorded_at` | timestamp | First system knowledge time |
| `superseded_at` | timestamp/null | Knowledge-version end |
| `source_type` | string | Primary, reviewed reference, manual override |
| `source_ref` | string | Source identifier or URL |
| `rationale` | text | Short review explanation |
| `reviewed_by` | string/null | Reviewer identity |
| `content_hash` | string | Canonical row hash |

Recommended uniqueness:

```text
(taxonomy_version, dex, coin, membership_role, valid_from, recorded_at)
```

The storage layer must reject overlapping active primary memberships for the
same `(taxonomy_version, dex, coin, valid time, knowledge time)`.

## Point-in-time eligible universe

Sector breadth is meaningful only when the denominator is reproducible.

### Initial eligibility rule

For a peer to be eligible at a bar or evaluation cutoff:

```text
same dex as target
is_listed = true
is_delisted = false
day_notional_volume >= 2_000_000 USD
taxonomy confidence >= 0.75
primary sector matches target sector
minimum completed candle history satisfied
instrument type allowed by universe policy
```

The target is excluded from its own sector benchmark and breadth denominator.
`BTC` and `ETH` are also excluded from peer breadth when they serve as the
broad market benchmark, even if the taxonomy assigns them to `major`.

The notional threshold, snapshot staleness, excluded product types, permitted
dexes, and minimum history are versioned in `universe_policy_version`.

Use the latest instrument snapshot satisfying:

```text
observed_at <= bar_open_time
bar_open_time - observed_at <= maximum_universe_snapshot_age
```

Using a snapshot at or after bar close can let the bar's realized trading
activity determine eligibility. The initial implementation therefore uses a
snapshot known by bar open. For end-of-window cohort selection, use the latest
snapshot at or before the opening time of the first scored bar.

The initial `maximum_universe_snapshot_age` should be 24 hours. A stale
snapshot makes that peer ineligible for the affected bar and lowers coverage.

### Cohort policy

The recommended v1 policy uses a frozen evaluation cohort:

1. Resolve the target's sector at `evaluation_at`.
2. Resolve peers that were eligible at the opening time of the first scored
   bar.
3. Require each peer's sector membership to be valid at every fitting and
   scored factor bar where that peer is used.
4. Drop a peer from bars outside its valid listing or membership interval.
5. Record the peer set and per-bar denominator in the feature snapshot.

This avoids a peer entering the denominator because it became liquid only
after most of the measured move. A fully dynamic per-bar cohort is a valid
future mode, but it requires a new `universe_policy_version` and calibration.

### Minimum peers and effective sample size

Initial minimums:

```text
minimum_sector_peers_for_benchmark = 4
minimum_sector_peers_for_breadth = 5
recommended_sector_peers = 8
```

A target plus four peers is a five-name sector. Smaller groups are unstable and
must not be presented as normal sector evidence.

For weighted benchmarks:

```text
effective_peer_count = 1 / sum(weight_j^2)
```

Require:

```text
effective_peer_count >= 3.0
maximum_single_peer_weight <= 0.35
```

Breadth remains one-eligible-coin/one-vote in v1 even when the return benchmark
uses capped liquidity weights.

### Parent-sector fallback

If the primary sector is too small, v1 returns unavailable rather than silently
rolling up.

An optional parent fallback may be added when:

- The taxonomy defines a stable parent.
- The fallback is enabled in configuration.
- The finding exposes both primary and effective sector.
- The feature mask and benchmark version identify the fallback.
- A matching parent-fallback calibration exists.

No calibration may be shared between primary-sector and parent-sector modes.

## Stored market and feature data

The shared `hl_market_candles` and `hl_instrument_snapshots` tables described
by module 01 should be reused. Do not create duplicate candle or current-only
universe stores for this module.

### `sector_universe_snapshots`

This optional materialized table makes historical cohort resolution auditable:

| Field | Type | Description |
| --- | --- | --- |
| `snapshot_id` | string | Immutable snapshot ID |
| `observed_at` | timestamp | Source cutoff |
| `dex` | string | Perpetual dex |
| `coin` | string | Canonical instrument |
| `sector_id` | string/null | Point-in-time primary sector |
| `taxonomy_membership_id` | string/null | Assignment used |
| `taxonomy_confidence` | decimal/null | Assignment confidence |
| `is_listed` | boolean | Listing state |
| `is_delisted` | boolean | Delisting state |
| `day_notional_volume` | decimal/null | Hyperliquid context value |
| `is_eligible` | boolean | Result under named policy |
| `ineligibility_reasons_json` | JSON | Machine-readable reasons |
| `taxonomy_policy_version` | string | Knowledge and mapping policy |
| `universe_policy_version` | string | Eligibility policy |
| `input_hash` | string | Source and configuration hash |
| `created_at` | timestamp | Materialization audit time |

### `sector_breadth_feature_snapshots`

| Field | Type | Description |
| --- | --- | --- |
| `setup_id` | string | Setup being evaluated |
| `module_version` | string | Module implementation version |
| `feature_version` | string | Formula and score version |
| `coin` | string | Target instrument |
| `dex` | string | Target perpetual dex |
| `evaluation_at` | timestamp | Exact evidence cutoff |
| `bounce_start_at` | timestamp/null | Setup-supplied anchor |
| `sector_id` | string | Primary target sector |
| `effective_sector_id` | string | Primary or explicit parent fallback |
| `taxonomy_version` | string | Definition version |
| `taxonomy_policy_version` | string | Knowledge policy |
| `taxonomy_snapshot_hash` | string | Exact membership content used |
| `universe_policy_version` | string | Eligibility policy |
| `peer_set_json` | JSON | Ordered peer identities and eligibility |
| `peer_set_hash` | string | Canonical peer cohort hash |
| `benchmark_version` | string | Market and sector benchmark mode |
| `breadth_version` | string | Breadth definitions and smoothing |
| `feature_values_json` | JSON | Immutable raw feature values |
| `feature_mask` | string | Available score feature set |
| `missing_reasons_json` | JSON | Missing reason codes |
| `raw_score` | decimal | Pre-calibration failure score |
| `data_quality` | decimal | Overall quality value |
| `finding_json` | JSON | Exact emitted finding |
| `input_hash` | string | Ordered inputs and config hash |
| `created_at` | timestamp | Audit time |

Recommended unique key:

```text
(setup_id, module_version, feature_version, evaluation_at)
```

Decision and backtest snapshots are immutable. Recalculation creates a new
version or a separate research run.

### `sector_breadth_calibrations`

| Field | Type | Description |
| --- | --- | --- |
| `calibration_version` | string | Immutable artifact ID |
| `module_version` | string | Evaluator version |
| `feature_version` | string | Formula version |
| `feature_mask` | string | Supported available feature set |
| `benchmark_version` | string | Market/sector benchmark rules |
| `breadth_version` | string | Breadth rules |
| `taxonomy_policy_version` | string | Taxonomy knowledge policy |
| `universe_policy_version` | string | Eligibility policy |
| `outcome_version` | string | Central strategy label |
| `strategy_id` | string | Supported setup family |
| `regime_scope` | string | Global or supported regime |
| `train_start` | timestamp | First training decision |
| `train_end` | timestamp | Last training decision |
| `sample_size` | integer | Labeled training setups |
| `base_failure_rate` | decimal | Shrunk training base rate |
| `normalizer_json` | JSON | Training medians, MADs, clips, order |
| `mapping_json` | JSON | Score-to-probability or score-to-LLR map |
| `metrics_json` | JSON | Out-of-sample metrics and stability |
| `artifact_hash` | string | Reproducibility hash |
| `published_at` | timestamp | Availability cutoff |

The evaluator must reject an artifact when module, feature, feature mask,
benchmark, breadth, taxonomy policy, universe policy, outcome, strategy, or
regime compatibility fails.

An exact daily taxonomy content hash is not an artifact compatibility key:
membership naturally changes as instruments list and sectors evolve. The
policy and schema versions must match, while each finding preserves its exact
taxonomy and peer-set hashes.

## Time alignment and windows

### Completed-bar cutoff

All candles must satisfy:

```text
is_final = true
close_time <= evaluation_at
```

Align target, `BTC`, `ETH`, and peers by exact interval and `close_time`. Do not
align by row number.

Do not forward-fill returns. A missing peer candle removes that peer from the
affected bar. A missing `BTC` or `ETH` benchmark candle makes the affected bar
unusable. More than one missing benchmark interval in a scored horizon makes
that horizon unavailable.

### Initial windows

For `4h` bars:

```text
residual_1d_bars = 6
residual_3d_bars = 18
trend_lookback_bars = 30
beta_window_bars = 90
minimum_beta_bars = 45
sector_beta_window_bars = 90
minimum_sector_beta_bars = 45
```

The fitting window must end before the earliest return bar included in the
longest scored horizon:

```text
fit_end < scored_window_start
```

This embargo prevents the measured move from altering its own market or sector
beta.

The setup engine owns `bounce_start_at`. This module must not search for a more
favorable bounce anchor.

## Broad market benchmark

Use the same default broad benchmark and alignment semantics as module 01:

```text
r(asset, t) = ln(close[t] / close[t - 1])

m_t =
    0.70 * r(BTC, t)
  + 0.30 * r(ETH, t)
```

Weights must be non-negative and sum to `1` within numerical tolerance. Any
change to weights, interval, fallback composition, or alignment creates a new
`benchmark_version`.

An ETH-missing BTC-only mode is not an implicit fallback. It requires a
separate benchmark version and calibration.

## Sector benchmark construction

### Leave-one-out requirement

The target must never contribute to its own sector benchmark:

```text
P(g, i, t) =
    eligible peers in sector g at t
    excluding target i
    excluding BTC and ETH benchmark instruments
```

This prevents mechanical self-correlation, especially in small sectors.

### Peer return weights

The recommended v1 sector return uses capped square-root notional weights:

```text
raw_weight_j =
    sqrt(max(lagged_day_notional_j, weight_floor))

weight_j =
    raw_weight_j / sum(raw_weight)

weight_j = min(weight_j, maximum_peer_weight)

renormalize weights to sum to 1
```

Initial parameters:

```text
weight_floor = 2_000_000 USD
maximum_peer_weight = 0.25
```

Apply the cap iteratively until all weights satisfy it after renormalization.
The notional input must come from the point-in-time snapshot selected before
the scored window. Do not use realized volume from the scored candle.

If valid notional values are unavailable, an equal-weight mode may run only
under its own `benchmark_version` and matching calibration. Do not switch
weighting modes within a finding.

### Raw sector return

For sector `g`, target `i`, and bar `t`:

```text
q_(g,-i,t) =
    sum over j in P(g, i, t) of weight_(j,t) * r_(j,t)
```

Require at least the minimum peer count and effective peer count on each bar.
Store:

- Peer count
- Effective peer count
- Maximum weight
- Weight concentration
- Missing peer count
- Peer identities and weights

### Market-neutral sector factor

The raw sector return contains broad crypto beta. Remove that effect before
using it as sector evidence.

Estimate the sector's broad-market beta from the pre-window fitting sample:

```text
beta_g =
    cov(q_(g,-i), m)
    / max(var(m), beta_epsilon)

beta_g = clamp(beta_g, 0.0, 3.0)
```

Then:

```text
s_(g,-i,t) =
    q_(g,-i,t) - beta_g * m_t
```

`s_(g,-i,t)` is the leave-one-out, market-neutral sector factor. Positive
values mean the sector peers outperformed their expected BTC/ETH move.

Use a robust covariance estimator or winsorized fitting returns if the shared
feature library provides one. The exact estimator and clip values belong in
`benchmark_version`.

### Sector factor horizons

For horizon `H` ending at `evaluation_at`:

```text
sector_factor_H =
    sum over t in H of s_(g,-i,t)
```

Expose at least:

```text
sector_factor_1d
sector_factor_3d
sector_factor_bounce
```

`sector_factor_bounce` is available only when the setup-supplied bounce anchor
and aligned completed bars exist.

## Target sector residual

### Target market residual

Estimate the target's broad-market beta using the same pre-window fitting
sample:

```text
beta_i =
    cov(r_i, m)
    / max(var(m), beta_epsilon)

beta_i = clamp(beta_i, 0.0, 3.0)

u_(i,t) =
    r_(i,t) - beta_i * m_t
```

### Target sector loading

Estimate the target's loading to its leave-one-out market-neutral sector factor
using only the pre-window fit:

```text
gamma_i =
    cov(u_i, s_(g,-i))
    / max(var(s_(g,-i)), sector_beta_epsilon)

gamma_i = clamp(gamma_i, 0.0, 3.0)
```

Then the incremental target sector residual is:

```text
epsilon_(i,t) =
    r_(i,t)
    - beta_i * m_t
    - gamma_i * s_(g,-i,t)
```

This staged orthogonalization has two important properties:

1. Broad market movement is removed before sector movement is interpreted.
2. The target is absent from the sector factor.

Do not fit `beta_i`, `beta_g`, or `gamma_i` on bars inside the measured
horizon. Do not use a regression chosen after inspecting the target outcome.

### Residual horizons

```text
sector_residual_H =
    sum over t in H of epsilon_(i,t)
```

Required metrics:

```text
sector_residual_1d
sector_residual_3d
sector_residual_bounce
```

For UI explanation only:

```text
sector_expected_return_H =
    beta_i * market_return_H
    + gamma_i * sector_factor_H

sector_residual_capture_H =
    target_return_H / sector_expected_return_H
```

Capture is unavailable when the expected return is near zero or has a sign
that makes the ratio misleading. Residual return remains the primary metric.

### Relative wealth diagnostic

Build a cumulative sector-residual wealth path:

```text
sector_relative_log_wealth_t =
    cumulative_sum(epsilon_i through t)

sector_relative_wealth_t =
    exp(sector_relative_log_wealth_t)
```

Then:

```text
sector_relative_trend =
    exp(
        EMA(sector_relative_log_wealth, 6)
        - EMA(sector_relative_log_wealth, 18)
    ) - 1

sector_relative_slope =
    OLS_slope(
        sector_relative_log_wealth over the last 18 completed bars
    )
```

The trend and slope are diagnostics in v1. They may enter a later score version
only after incremental walk-forward validation.

## Breadth measures

Breadth is calculated across eligible peers, excluding the target, BTC, and
ETH.

### Raw advance breadth

For peer `j` and horizon `H`:

```text
peer_return_(j,H) =
    sum over t in H of r_(j,t)

advance_breadth_H =
    count(peer_return_(j,H) > 0)
    / count(valid peers)
```

Also expose:

```text
decline_breadth_H =
    count(peer_return_(j,H) < 0)
    / count(valid peers)

unchanged_count_H =
    count(abs(peer_return_(j,H)) <= return_epsilon)
```

Raw advance breadth describes absolute participation but can simply reflect a
broad BTC rally.

### Market-residual breadth

Estimate each peer's market beta from the same embargoed fitting period:

```text
u_(j,t) =
    r_(j,t) - beta_j * m_t

peer_market_residual_(j,H) =
    sum over t in H of u_(j,t)

residual_breadth_H =
    count(peer_market_residual_(j,H) > 0)
    / count(valid peers)
```

This is the primary breadth family because it asks whether sector members are
beating broad market expectations.

Required metrics:

```text
residual_breadth_1d
residual_breadth_3d
```

### Bounce breadth

When `bounce_start_at` is available:

```text
bounce_breadth =
    count(peer market residual since bounce_start_at > 0)
    / count(valid peers)
```

Also expose:

```text
advance_breadth_bounce
median_peer_bounce_residual
```

The bounce anchor must come from the setup context. If it is missing, only
bounce-specific features are omitted.

### Trend breadth

For each peer with sufficient history:

```text
above_ema_20_j =
    close_j(evaluation_at) > EMA(close_j, 20 completed bars)

positive_slope_j =
    OLS_slope(log(close_j), last 18 completed bars) > 0
```

Then:

```text
above_ema_20_breadth =
    count(above_ema_20_j) / count(valid peers)

positive_slope_breadth =
    count(positive_slope_j) / count(valid peers)
```

EMA and slope use completed bars only. A peer lacking the full trend history is
excluded from that measure and lowers trend coverage.

### Breadth change

Breadth acceleration is:

```text
residual_breadth_now =
    fraction of peers with positive cumulative market residual
    over the last 6 bars

residual_breadth_prior =
    same measure for the preceding non-overlapping 6 bars

breadth_change =
    residual_breadth_now - residual_breadth_prior
```

Positive change means participation is broadening. Negative change means
participation is narrowing.

Do not compare a six-bar current window with a heavily overlapping prior
window in v1.

### Smoothed breadth for scoring

Raw fractions are preserved for explanation. The score uses beta-binomial
smoothed breadth:

```text
smoothed_breadth =
    (positive_count + alpha)
    / (valid_count + alpha + beta)
```

Initial prior:

```text
alpha = 2
beta = 2
```

The prior and minimum denominator belong in `breadth_version`. Smoothing
reduces extreme readings from small sectors but does not make a sector with too
few peers eligible.

### Breadth composite

The initial diagnostic composite is:

```text
breadth_composite =
    0.45 * smoothed(residual_breadth_3d)
  + 0.20 * smoothed(residual_breadth_1d)
  + 0.20 * smoothed(above_ema_20_breadth)
  + 0.15 * smoothed(positive_slope_breadth)
```

If a component is missing, weights may be renormalized only when at least
`0.70` of configured breadth weight is available. Record the component mask.

The composite is an interpretable feature, not a probability.

### Participation concentration

A strong sector return with weak breadth is narrow. Calculate:

```text
positive_contribution_j =
    max(weight_j * peer_market_residual_(j,H), 0)

top_two_positive_contribution_share =
    sum(two largest positive_contribution_j)
    / sum(all positive_contribution_j)
```

If the denominator is zero, the metric is unavailable.

Also calculate:

```text
peer_residual_dispersion_H =
    1.4826 * median(
        abs(peer_market_residual_(j,H) - peer_median_residual_H)
    )
```

Recommended diagnostics:

```text
top_two_contribution_share_3d
peer_residual_dispersion_3d
maximum_peer_weight
effective_peer_count
```

Concentration is diagnostic in the initial score. A later feature version may
include it after out-of-sample validation.

## Leadership and lag states

Leadership states are deterministic explanations derived from normalized
metrics. They do not replace the continuous score or calibration.

### Normalized axes

Use training-fitted robust z-scores:

```text
target_axis =
    0.40 * z(sector_residual_1d)
  + 0.60 * z(sector_residual_3d)

sector_axis =
    0.35 * z(sector_factor_1d)
  + 0.65 * z(sector_factor_3d)

breadth_axis =
    z(breadth_composite - 0.5)
```

Initial state thresholds:

```text
strong >= +0.50
weak <= -0.50
neutral otherwise
```

Thresholds are versioned and fitted or frozen before the final evaluation
period.

### Target leadership

| Condition | Target state |
| --- | --- |
| `target_axis >= +0.50` | `leader` |
| `target_axis <= -0.50` | `laggard` |
| Otherwise | `in_line` |

### Sector participation

| Sector axis | Breadth axis | Sector state |
| --- | --- | --- |
| Strong | Strong | `broad_leadership` |
| Strong | Neutral or weak | `narrow_leadership` |
| Neutral | Strong | `broadening` |
| Neutral | Neutral | `mixed` |
| Neutral | Weak | `narrowing` |
| Weak | Neutral or weak | `broad_weakness` |
| Weak | Strong | `resilient_breadth` |

`resilient_breadth` means many peers are holding relative to the market even
though the aggregate sector factor remains weak. It is not mislabeled as
strong leadership.

### Combined state

| Target state | Sector state | Combined state | Default interpretation |
| --- | --- | --- | --- |
| `leader` | `broad_leadership` | `confirmed_leader` | Strong hold/pump evidence |
| `in_line` | `broad_leadership` | `sector_participant` | Moderate hold/pump evidence |
| `laggard` | `broad_leadership` | `sector_supported_laggard` | Target-specific failure evidence |
| `leader` | `narrow_leadership` | `narrow_leader` | Mixed; leadership lacks confirmation |
| `laggard` | `narrow_leadership` | `excluded_laggard` | Failure evidence |
| `leader` | `broad_weakness` | `relative_survivor` | Mixed to holding evidence |
| `in_line` | `broad_weakness` | `sector_weak` | Moderate failure evidence |
| `laggard` | `broad_weakness` | `confirmed_laggard` | Strong failure evidence |
| Any | `mixed` | `mixed` | Continuous score governs |

The table is for explanation. Do not add an extra state bonus to the score
unless a new calibrated feature version explicitly includes it.

## Raw module score

### Robust normalization

Fit normalization on training data only:

```text
MAD_i =
    median(abs(x_i - training_median_i))

z_i =
    (x_i - training_median_i)
    / max(1.4826 * MAD_i, normalization_epsilon)

z_i = clamp(z_i, -3, 3)
```

A feature with near-zero training MAD is omitted from that calibration
artifact.

### Initial strength score

The initial score intentionally starts with target-specific residuals, then uses
sector and breadth context as confirmation. Peer context is interpreted against
the target's own residual direction: a strong sector with a lagging target is
failure-supportive, while the same strong sector with a participating target is
hold-or-pump-supportive.

```text
target_strength =
    weighted_mean_z(
        sector_residual_1d: 0.20,
        sector_residual_3d: 0.25,
        sector_residual_bounce: 0.15
    )

context_strength =
    weighted_mean_z(
        sector_factor_1d: 0.10,
        sector_factor_3d: 0.10,
        residual_breadth_3d - 0.5: 0.10,
        bounce_breadth - 0.5: 0.05,
        breadth_change: 0.05
    )

aligned_context =
    sign(target_strength) * abs(context_strength)

sector_strength_score =
    0.75 * target_strength
  + 0.25 * aligned_context
```

Convert strength to the engine direction:

```text
failure_score =
    clamp(-sector_strength_score / 3, -1, 1)
```

Semantics:

- `+1`: strong bounce-failure evidence
- `0`: neutral evidence
- `-1`: strong hold-or-pump evidence

Weights are versioned configuration. The bounce features are optional because
some setup contexts may not provide an anchor.

### Feature coverage

Do not replace missing features with zero:

```text
feature_coverage =
    sum(abs(configured_weight_i) for available features)
    / sum(abs(configured_weight_i) for all configured features)
```

When:

```text
feature_coverage >= 0.70
```

renormalize available weights:

```text
effective_weight_i =
    configured_weight_i
    / sum(configured weights of available features)
```

Because all initial strength weights are positive, this denominator is
well-defined. A future score with mixed-sign weights should normalize by sum of
absolute weights and preserve sign explicitly.

The resulting `feature_mask` must have a matching calibration artifact before
the module affects odds.

### Why the score excludes raw market relative strength

Do not include:

- Target return versus BTC alone
- Target return versus the BTC/ETH benchmark before sector adjustment
- Cross-sectional rank across the full Hyperliquid universe

Those belong to module 01. This module includes only:

- Target residual after market and sector effects
- Market-neutral sector factor
- Sector participation breadth

This boundary reduces duplicate evidence.

## Deterministic evaluation sequence

The implementation must perform these steps in order:

1. Resolve module configuration and immutable version IDs.
2. Load the target's canonical Hyperliquid identity and dex.
3. Resolve the target's point-in-time primary sector.
4. Resolve point-in-time eligible same-sector peers.
5. Exclude the target, BTC, ETH, disallowed products, stale memberships, and
   stale universe rows.
6. Load completed target, peer, BTC, and ETH candles with
   `close_time <= evaluation_at`.
7. Validate uniqueness, interval, finality, freshness, and timestamp
   alignment.
8. Freeze the scored windows and fitting embargo.
9. Construct the BTC/ETH market benchmark.
10. Construct the leave-one-out weighted sector return.
11. Fit `beta_g`, `beta_i`, peer betas, and `gamma_i` using only pre-window
    bars.
12. Compute market-neutral sector factors and target sector residuals.
13. Compute breadth, trend, change, concentration, and data-quality metrics.
14. Compute normalized features with training-fitted normalizers.
15. Calculate `failure_score` using only the available supported feature mask.
16. Classify leadership and sector states.
17. Resolve a calibration artifact matching every required version and mask.
18. Calculate bounded, quality-discounted odds impact or neutral odds.
19. Generate deterministic summary, drivers, contradictions, and missing
    reasons.
20. Persist the immutable feature snapshot, finding, peer set, and input hash.

Sorting must be canonical at every set boundary:

```text
(dex, coin, close_time)
```

Canonical JSON serialization must use stable key ordering and numeric handling
so invariance tests can compare exact findings.

## Interpretation

### Bounce-failure evidence

Failure evidence is supported by:

- Negative target sector residual over one and three days
- Negative target residual during the setup-defined bounce
- Negative market-neutral sector factor
- Residual breadth below 50%
- Falling breadth
- Weak trend breadth
- Target classified as a laggard
- Broad sector weakness
- Narrow sector leadership that excludes the target

### Hold-or-pump evidence

Holding evidence is supported by:

- Positive target sector residual
- Positive market-neutral sector factor
- Broad positive peer residuals
- Improving breadth
- Strong bounce breadth
- Target classified as a leader or healthy participant
- Broad sector leadership

### Mixed evidence

Mixed states must remain visible:

- Target leads while its sector weakens.
- Sector is strong but target lags.
- Sector factor is positive but breadth is narrow.
- Raw advance breadth is strong but market-residual breadth is weak.
- Short-term breadth improves while the three-day factor remains negative.

Recommended display labels:

```text
Strong failure evidence
Moderate failure evidence
Neutral / mixed
Moderate holding evidence
Strong holding evidence
```

Labels are presentational and versioned. The rating engine consumes calibrated
LLR, not the label.

## Missing and ambiguous classifications

### Target classification missing

If the target has no valid primary classification:

```text
status = "unavailable"
verdict = "neutral"
failure_score = 0
log_likelihood_ratio = 0
odds_multiplier = 1
missing includes "target_sector_unclassified"
```

Do not assign the target to `other_crypto` automatically.

### Target classification ambiguous

If overlapping primary memberships or equal-confidence conflicting assignments
exist:

```text
missing includes "target_sector_ambiguous"
status = "error" or "unavailable"
```

Use `error` when the condition violates storage invariants. Use `unavailable`
when ambiguity is explicitly represented in valid source data.

The evaluator must not calculate all candidate sectors and choose the strongest
or weakest result.

### Peer classification missing

Unclassified or low-confidence peers:

- Are excluded from the denominator.
- Are listed in data-quality diagnostics.
- Reduce market-wide taxonomy coverage.
- Do not make the target unavailable unless the peer minimum or coverage gate
  fails.

Calculate:

```text
sector_assignment_coverage =
    unambiguous high-confidence active primary assignments in target sector
    / all active primary assignments claiming target sector

market_wide_taxonomy_coverage =
    otherwise-eligible instruments with an unambiguous high-confidence primary sector
    / all otherwise-eligible Hyperliquid instruments
```

`sector_assignment_coverage` measures low-confidence or ambiguous records among
known assignments to the target sector. It cannot measure completely
unclassified instruments because their sector is unknown.

`market_wide_taxonomy_coverage` captures those unclassified instruments and is
the anti-selection gate. The initial production gates should require:

```text
sector_assignment_coverage >= 0.80
market_wide_taxonomy_coverage >= 0.70
```

This prevents a taxonomy that classifies only obvious winners from appearing
complete.

### Newly listed target

A newly listed target may have a valid sector but insufficient fit history. In
that case:

- Show taxonomy and peer breadth diagnostics if valid.
- Omit target beta and target residual metrics.
- Return `unavailable` unless the supported score coverage gate is met.
- Keep odds neutral without a matching partial-mask calibration.

### Newly listed peers

Peers without minimum beta history may contribute to raw advance breadth if
their horizon candles exist, but they must not contribute to residual breadth
or the market-neutral sector factor. This difference must be visible in per-
metric denominators.

## Standard `EvidenceFinding`

Example:

```json
{
  "module_id": "hyperliquid.sector_breadth.v1",
  "module_name": "Hyperliquid Sector Residual Strength and Breadth",
  "status": "available",
  "evaluated_at": "2026-06-24T12:00:00Z",
  "subject": "SOL",
  "verdict": "bounce_failure",
  "failure_score": 0.58,
  "reliability": 0.74,
  "freshness": 1.0,
  "confidence": 0.72,
  "calibration_status": "walk_forward_calibrated",
  "log_likelihood_ratio": 0.27,
  "odds_multiplier": 1.31,
  "sample_size": 241,
  "metrics": {
    "sector_id": "l1",
    "sector_name": "Layer 1 / smart-contract platforms",
    "effective_sector_id": "l1",
    "peer_count": 11,
    "effective_peer_count": 8.4,
    "beta_target_market": 1.36,
    "beta_sector_market": 1.18,
    "gamma_target_sector": 1.07,
    "target_return_3d": -0.071,
    "sector_factor_1d": -0.008,
    "sector_factor_3d": -0.026,
    "sector_factor_bounce": -0.014,
    "sector_residual_1d": -0.019,
    "sector_residual_3d": -0.044,
    "sector_residual_bounce": -0.028,
    "advance_breadth_3d": 0.36,
    "residual_breadth_1d": 0.27,
    "residual_breadth_3d": 0.18,
    "bounce_breadth": 0.27,
    "above_ema_20_breadth": 0.36,
    "positive_slope_breadth": 0.27,
    "breadth_composite": 0.31,
    "breadth_change": -0.18,
    "top_two_contribution_share_3d": 0.71,
    "target_state": "laggard",
    "sector_state": "broad_weakness",
    "combined_state": "confirmed_laggard"
  },
  "summary": "SOL is lagging its Layer 1 peers after market adjustment, while only 18% of eligible peers show positive three-day residual strength.",
  "drivers": [
    "Target underperformed its market- and sector-adjusted expectation by 4.4% over three days",
    "Only 2 of 11 eligible peers had positive three-day market residuals",
    "Sector participation narrowed by 18 percentage points"
  ],
  "contradictions": [
    "One-day raw advance breadth is stronger than three-day residual breadth"
  ],
  "missing": [],
  "data_quality": {
    "coverage": 0.91,
    "feature_coverage": 1.0,
    "alignment_quality": 0.96,
    "sector_assignment_coverage": 0.88,
    "market_wide_taxonomy_coverage": 0.82,
    "target_taxonomy_confidence": 0.90,
    "peer_coverage": 0.92,
    "peer_count": 11,
    "effective_peer_count": 8.4,
    "minimum_bar_peer_count": 10,
    "stale_seconds": 0,
    "last_complete_close_time": "2026-06-24T12:00:00Z",
    "missing_features": []
  },
  "module_version": "1.0.0",
  "feature_version": "1.0.0",
  "benchmark_version": "btc70-eth30-sector-loo-sqrtntl-v1",
  "breadth_version": "equal-count-beta22-v1",
  "taxonomy_version": "crypto-sectors-v1",
  "taxonomy_policy_version": "historical-as-known-v1",
  "universe_policy_version": "hl-perp-liquid-2m-v1",
  "feature_mask": "core-with-bounce-v1",
  "calibration_version": "sector-breadth-cal-2026-06"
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
| `confidence` | yes | Explanatory confidence in `[0, 1]` |
| `calibration_status` | yes | Artifact state |
| `log_likelihood_ratio` | yes | Effective bounded odds contribution |
| `odds_multiplier` | yes | Exactly `exp(log_likelihood_ratio)` |
| `sample_size` | yes | Matching calibration sample size or `0` |
| `metrics` | yes | Raw machine values and states |
| `summary` | yes | One deterministic sentence |
| `drivers` | yes | Zero or more supporting observations |
| `contradictions` | yes | Zero or more opposing observations |
| `missing` | yes | Machine-readable missing reason codes |
| `data_quality` | yes | Coverage, counts, freshness, gaps |
| version fields | yes | Module, feature, benchmark, breadth, taxonomy, universe, calibration |

Allowed calibration states:

```text
walk_forward_calibrated
provisional
stale_calibration
unsupported_feature_mask
not_applicable
```

`confidence`, `failure_score`, and final probability are distinct:

- `failure_score` describes module direction.
- `log_likelihood_ratio` is the calibrated odds contribution.
- `confidence` summarizes data and calibration quality.
- The final failure probability belongs to the rating engine.

### Driver selection

Build drivers from signed normalized feature contributions:

```text
contribution_i =
    effective_weight_i * z_i
```

For a positive `failure_score`, choose up to three most negative strength
contributions and phrase them as failure drivers. For a negative
`failure_score`, choose up to three strongest positive strength contributions.

Contradictions are the strongest contributions in the opposite direction.

Do not generate text from rounded UI values. Deterministic templates must use
raw persisted metrics and versioned thresholds.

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
| Module disabled or not registered | No finding or engine-standard unavailable | Neutral |
| Target classification missing | `unavailable` | Neutral |
| Ambiguous target primary sector | `unavailable` or invariant `error` | Neutral |
| Required BTC/ETH data missing | `unavailable` | Neutral |
| Fewer than minimum sector peers | `unavailable` | Neutral |
| Minimum score coverage not met | `unavailable` | Neutral |
| Core valid, optional bounce missing | `partial` | Calibrated only for matching no-bounce mask |
| Some peer bars missing but quality gates pass | `partial` | Calibrated only for matching mask/mode |
| All required features valid | `available` | Matching calibration only |
| Valid metrics, no production calibration | `available` or `partial` | Neutral |
| Stale candles or universe snapshots | `unavailable` | Neutral |
| Unexpected internal exception | `error` | Neutral |

An unavailable or failed module always returns:

```text
failure_score = 0
log_likelihood_ratio = 0
odds_multiplier = 1
```

For provisional or unsupported calibration, directional metrics and
`failure_score` may remain visible, but:

```text
log_likelihood_ratio = 0
odds_multiplier = 1
```

### Missing reason codes

Required codes include:

```text
target_sector_unclassified
target_sector_ambiguous
target_sector_low_confidence
taxonomy_snapshot_missing
taxonomy_snapshot_stale
sector_assignment_coverage_low
market_wide_taxonomy_coverage_low
taxonomy_policy_mismatch
primary_sector_too_small
parent_sector_fallback_unavailable
universe_snapshot_missing
universe_snapshot_stale
eligible_peer_count_low
effective_peer_count_low
peer_weight_concentration_high
target_history_missing
btc_history_missing
eth_history_missing
peer_history_insufficient
target_stale
benchmark_stale
peer_data_stale
unaligned_candles
duplicate_candles
unfinished_candles
minimum_market_beta_history
minimum_sector_beta_history
zero_market_variance
zero_sector_factor_variance
bounce_anchor_missing
bounce_history_missing
trend_history_insufficient
minimum_feature_coverage
unsupported_feature_mask
calibration_missing
calibration_version_mismatch
```

Unavailable metrics use JSON `null`, not synthetic zero. Human summaries must
distinguish neutral evidence from absent evidence.

### Example unavailable finding

```json
{
  "module_id": "hyperliquid.sector_breadth.v1",
  "module_name": "Hyperliquid Sector Residual Strength and Breadth",
  "status": "unavailable",
  "evaluated_at": "2026-06-24T12:00:00Z",
  "subject": "NEWCOIN",
  "verdict": "neutral",
  "failure_score": 0,
  "reliability": 0,
  "freshness": 0,
  "confidence": 0,
  "calibration_status": "not_applicable",
  "log_likelihood_ratio": 0,
  "odds_multiplier": 1,
  "sample_size": 0,
  "metrics": {
    "sector_id": null,
    "peer_count": 0
  },
  "summary": "No valid point-in-time primary sector classification is available.",
  "drivers": [],
  "contradictions": [],
  "missing": [
    "target_sector_unclassified"
  ],
  "data_quality": {
    "coverage": 0,
    "feature_coverage": 0,
    "sector_assignment_coverage": null,
    "market_wide_taxonomy_coverage": 0.82,
    "peer_count": 0,
    "missing_features": [
      "sector_factor_1d",
      "sector_factor_3d",
      "sector_residual_1d",
      "sector_residual_3d",
      "residual_breadth_3d"
    ]
  },
  "module_version": "1.0.0",
  "feature_version": "1.0.0",
  "benchmark_version": "btc70-eth30-sector-loo-sqrtntl-v1",
  "breadth_version": "equal-count-beta22-v1",
  "taxonomy_version": "crypto-sectors-v1",
  "taxonomy_policy_version": "historical-as-known-v1",
  "universe_policy_version": "hl-perp-liquid-2m-v1",
  "feature_mask": "unclassified",
  "calibration_version": null
}
```

## Data quality and confidence

### Coverage components

Calculate:

```text
peer_bar_coverage =
    observed valid peer-bars
    / expected peer-bars

alignment_quality =
    valid fully aligned scored bars
    / expected scored bars

fit_coverage =
    minimum(
        target valid fit bars / required target fit bars,
        sector valid fit bars / required sector fit bars,
        median peer valid fit bars / required peer fit bars
    )

taxonomy_quality =
    min(
        sector_assignment_coverage,
        market_wide_taxonomy_coverage
    )
    * target_taxonomy_confidence

concentration_quality =
    min(1, effective_peer_count / recommended_sector_peers)
    * min(1, 0.35 / maximum_peer_weight)
```

Initial overall data quality:

```text
data_quality =
    feature_coverage
    * alignment_quality
    * sqrt(peer_bar_coverage)
    * sqrt(fit_coverage)
    * taxonomy_quality
    * concentration_quality
```

Each factor is clipped to `[0, 1]`. The formula is versioned.

### Freshness

Freshness age is:

```text
age =
    evaluation_at - minimum(
        last target complete close,
        last BTC complete close,
        last ETH complete close,
        last required peer complete close
    )
```

Initial freshness factor:

```text
1.0                                  age <= one interval
linear decay from 1.0 to 0.0         one interval < age <= stale limit
0.0                                  age > stale limit
```

Recommended stale limit:

```text
one interval + 5 minutes
```

Universe and taxonomy staleness are separate gates and must not be hidden
inside candle freshness.

### Confidence

`confidence` should summarize:

- Data quality
- Freshness
- Target and sector beta stability
- Peer and effective peer counts
- Taxonomy confidence and coverage
- Calibration reliability
- Feature-mask support

One acceptable initial form is:

```text
confidence =
    data_quality
    * freshness
    * sqrt(beta_stability)
    * sqrt(calibration_reliability)
```

If no calibration exists, the UI may still show a data confidence diagnostic,
but the standardized `confidence` should be capped at `0.50` and odds remain
neutral. Confidence must never multiply probability directly.

## Calibration and odds conversion

### Outcome ownership

Outcome labels come from the central strategy evaluator. This module must not
define a private success label.

An initial short-setup label may be:

```text
failure:
    the short reaches +2R before stop, invalidation, or holding-window expiry

hold:
    stop or invalidation occurs before +2R
```

The exact target, stop, invalidation, execution assumptions, and holding window
are versioned by the central backtest.

### Walk-forward procedure

1. Detect each setup using only historical decision-time data.
2. Resolve the taxonomy and peer universe under the declared historical
   knowledge policy.
3. Generate and freeze the module feature snapshot at that cutoff.
4. Fit normalizers and any score parameters on training folds only.
5. Produce scores for the next chronological validation period.
6. Shrink score-conditioned failure rates toward the strategy base rate.
7. Concatenate out-of-sample predictions for calibration reporting.
8. Keep the final evaluation period untouched until formulas and thresholds
   are frozen.

Use expanding or rolling chronological folds, never random splits.

Purge training setups whose outcome windows overlap validation. Apply an
embargo at least as long as the maximum outcome holding period when adjacent
setups can share future bars.

### Correlated observations

Sector evidence has clustered samples:

- Multiple coins can share a sector.
- Multiple setups can share an evaluation timestamp.
- One market event can affect all sectors.

Calibration must:

- Keep all setups from the same event timestamp or event cluster in one fold.
- Report cluster-robust uncertainty by evaluation date and sector.
- Use block or cluster bootstrap confidence intervals.
- Prevent the same target-sector episode from appearing in training and
  validation through overlapping windows.

Random row-level cross-validation materially overstates independence and is
not allowed.

### Global and sector-specific calibration

The initial production mapping should be global across eligible sectors, with
sector identity used only for stratified reporting.

A sector-specific mapping may be published only when:

```text
sector labeled setups >= 100
sector walk-forward folds >= 4
each supported score bucket has adequate shrunk support
sector mapping improves out-of-sample calibration
mapping is hierarchically shrunk toward the global mapping
```

Do not fit an unshrunk mapping for a small meme, gaming, or other sector.

### Probability-to-odds conversion

For a calibrated score:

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

Use beta-binomial, isotonic with shrinkage, monotone splines with regularization,
or another documented conservative method. Small bins must not create extreme
odds.

Recommended initial cap:

```text
maximum_log_likelihood_impact = 0.60
```

This cap is lower than an independent-signal cap because sector breadth shares
the market-relative correlation group with module 01.

### Effective contribution

```text
quality_factor =
    data_quality * freshness

effective_reliability =
    calibration_reliability * quality_factor

log_likelihood_ratio =
    clamp(
        raw_log_likelihood_ratio * effective_reliability,
        -maximum_log_likelihood_impact,
        +maximum_log_likelihood_impact
    )

odds_multiplier =
    exp(log_likelihood_ratio)
```

Reliability may discount but never amplify the raw calibrated value.

The central engine applies correlation-group logic:

```text
market_relative_group_adjustment =
    combine_and_cap(
        relative_strength_llr,
        sector_breadth_llr
    )
```

This module must not enforce the group cap itself.

### Minimum production calibration gates

Initial recommended gates:

```text
total labeled setups >= 250
walk-forward folds >= 4
setups per reported score bucket >= 25 after shrinkage
at least 3 sectors represented in every validation fold
no fold contributes more than 50% of validation observations
out-of-sample score-to-failure relationship broadly monotonic
cluster-robust confidence interval excludes clearly harmful calibration
artifact matches all required versions and feature mask
```

If any production gate fails:

```text
calibration_status = "provisional"
log_likelihood_ratio = 0
odds_multiplier = 1
```

### Calibration reporting

Track:

- Total setups and labeled outcomes
- Failure base rate
- Brier score
- Log loss
- Expected calibration error
- Reliability table by score bucket
- Failure rate by score quintile
- Odds lift over the strategy base rate
- Stability across walk-forward folds
- Cluster-bootstrap confidence intervals
- Results by sector
- Results by peer-count band
- Results by liquidity band
- Results by taxonomy confidence band
- Results by broad market regime
- Results with and without module 01
- Incremental log loss and Brier improvement beyond module 01
- Performance of `confirmed_laggard`, `confirmed_leader`, and mixed states

Incremental value beyond module 01 is a release requirement. If sector breadth
only reproduces broad relative strength, it should remain diagnostic or receive
near-zero group weight.

## Leakage prevention

The implementation must enforce:

- Use only candles with `close_time <= evaluation_at`.
- Exclude unfinished bars.
- Resolve listings and liquidity from point-in-time Hyperliquid snapshots.
- Resolve taxonomy through valid-time and knowledge-time predicates.
- Never use a classification recorded after a historical-as-known cutoff.
- Never overwrite old memberships with current taxonomy.
- Exclude the target from its own sector benchmark and breadth denominator.
- Exclude BTC and ETH when they form the broad benchmark.
- Select peer weights from snapshots known before the scored window.
- Do not use realized scored-window volume for eligibility or weights.
- Fit market and sector betas before the longest scored horizon.
- Fit normalizers, score weights, smoothing choices, thresholds, and
  calibration mappings on training data only.
- Freeze `bounce_start_at` from the setup engine.
- Freeze peer sets and feature snapshots used for historical decisions.
- Do not backfill missing historical universe or taxonomy observations with
  future values.
- Do not choose parent fallback based on which result predicts the outcome.
- Do not choose the target's sector based on observed return correlation.
- Keep the final evaluation period untouched until the feature design is
  frozen.

### Required invariance property

> Appending arbitrary future candles, universe snapshots, taxonomy revisions,
> listings, delistings, or calibration artifacts must not change the canonical
> serialized finding for an earlier evaluation cutoff and calibration-as-of
> time.

Equality includes:

- Sector and peer identity
- Peer weights
- Metrics
- States
- Status
- Feature mask
- Failure score
- Explanation text
- Missing reasons
- Calibration selection
- LLR and odds multiplier
- Input hash

It excludes only storage audit fields not serialized into the finding.

### Required leakage fixtures

1. **Future target candle:** append an extreme target candle after the cutoff;
   historical output remains byte-identical.
2. **Future peer candle:** append extreme candles for every peer; output remains
   byte-identical.
3. **Future listing:** add a highly liquid same-sector instrument after the
   cutoff; historical peer set and breadth do not change.
4. **Future delisting:** delist a historical peer after the cutoff; historical
   membership remains.
5. **Future taxonomy revision:** reclassify the target after the cutoff;
   historical-as-known sector remains unchanged.
6. **Backdated taxonomy correction:** add a row with old `valid_from` but later
   `recorded_at`; it is excluded from the earlier historical-as-known replay.
7. **Target exclusion:** make the target dominate sector notional and verify it
   never appears in its benchmark weights.
8. **Benchmark exclusion:** classify BTC or ETH into the target sector and
   verify they remain excluded from peers.
9. **Weight embargo:** alter scored-window notional or volume and verify frozen
   peer weights do not change.
10. **Beta embargo:** alter scored-window returns and verify fitted
    `beta_i`, `beta_g`, peer betas, and `gamma_i` remain unchanged.
11. **Unfinished bar:** mutate the current unfinished bar repeatedly; calibrated
    output remains unchanged.
12. **Bounce anchor:** append later lows or highs and verify the supplied anchor
    is not reselected.
13. **Normalizer isolation:** alter validation and test feature distributions;
    training medians and MADs remain unchanged.
14. **Outcome isolation:** alter outcomes after a fold training cutoff; earlier
    artifacts remain unchanged.
15. **Calibration as-of:** publish a newer artifact after a historical
    simulation's calibration cutoff; the historical run keeps the old artifact.
16. **Pagination order:** ingest identical candles in a different page order;
    deduplicated findings remain identical.
17. **Timezone invariance:** equivalent UTC instants with different offsets
    produce identical results.
18. **Peer-order invariance:** shuffle peer input order; canonical weights,
    metrics, and JSON remain identical.

## Tests

### Taxonomy tests

- Valid-time interval selection
- Knowledge-time interval selection
- Open-ended `valid_to` and `superseded_at`
- Overlapping primary memberships rejected
- Secondary tags ignored by v1 scoring
- Low-confidence target unavailable
- Low-confidence peer excluded
- `other_crypto` not used as missing fallback
- Canonical dex-prefixed HIP-3 identity preserved
- Same ticker on different dexs remains distinct
- Parent fallback requires explicit mode and calibration
- Backdated correction does not leak into historical-as-known evaluation

### Universe tests

- Listing and delisting point-in-time selection
- Liquidity threshold uses pre-window snapshot
- Stale universe snapshot behavior
- Stablecoin and non-crypto exclusions
- Target, BTC, and ETH exclusion
- Frozen cohort behavior
- Minimum peer count
- Effective peer count
- Iterative maximum-weight cap
- Equal-weight fallback version mismatch
- Peer membership expiration inside the feature window

### Formula tests

- Log returns
- BTC/ETH benchmark weights
- Exact timestamp alignment
- Leave-one-out sector return
- Square-root notional weighting
- Sector market beta and clipping
- Market-neutral sector factor
- Target market beta
- Target sector loading
- Incremental target sector residual
- One-day, three-day, and bounce aggregation
- Advance breadth
- Residual breadth
- Bounce breadth
- EMA trend breadth
- Slope breadth
- Non-overlapping breadth change
- Beta-binomial smoothing
- Breadth composite renormalization
- Effective peer count
- Top-two contribution concentration
- MAD dispersion
- Robust z-score normalization
- Feature coverage and weight renormalization
- Failure-score direction and clipping

### Synthetic path tests

- All peers and target move exactly with BTC/ETH beta: approximately neutral.
- Sector peers outperform the market and target outperforms peers: strong
  holding evidence.
- Sector peers outperform but target lags: target becomes
  `sector_supported_laggard`.
- Sector and target both underperform: positive failure score and
  `confirmed_laggard`.
- Target outperforms while sector underperforms: `relative_survivor` with mixed
  evidence.
- Sector index rises because one large peer rallies while most peers fall:
  `narrow_leadership`.
- Raw advance breadth rises during a BTC rally but residual breadth remains
  weak: explanation distinguishes absolute from market-neutral participation.
- One outlier peer does not dominate after weight capping.
- One anomalous target candle has limited influence after robust normalization.

### Missing-data tests

- Missing target classification
- Ambiguous target classification
- Missing taxonomy snapshot
- Low market-wide taxonomy coverage
- Missing instrument snapshot
- Stale instrument snapshot
- Too few sector peers
- Missing target candles
- Missing BTC candles
- Missing ETH candles
- Missing peer candles
- Insufficient target beta history
- Insufficient sector beta history
- Zero benchmark variance
- Zero sector-factor variance
- Missing bounce anchor
- Missing trend history
- Incomplete current candle
- Duplicate candle
- Malformed Hyperliquid payload
- API timeout in collector, with evaluator isolated from the failure

### State tests

- Every target/sector state matrix cell
- Threshold boundary equality
- Narrow leadership versus broad leadership
- Resilient breadth versus broad weakness
- Driver and contradiction ordering
- Deterministic summary templates
- State changes do not add an uncalibrated score bonus

### Calibration tests

- Chronological fold construction
- Outcome-window purge
- Embargo
- Event-time group isolation
- Target-sector episode isolation
- Training-only normalizers
- Shrinkage toward base rate
- Global mapping and hierarchical sector shrinkage
- Production minimum gates
- Provisional neutral odds
- Version and feature-mask rejection
- Cluster-bootstrap reproducibility
- Incremental evaluation versus module 01
- LLR quality discount and cap
- `odds_multiplier == exp(log_likelihood_ratio)`

### Contract and resilience tests

- Output validates against shared `EvidenceFinding`.
- Available, partial, unavailable, and error findings are valid.
- Exceptions do not crash the engine.
- Disabled module is never instantiated.
- Missing module leaves the engine operational.
- Unavailable, error, stale, and uncalibrated modes contribute multiplier `1`.
- Removing the module matches disabling it.
- Missing bounce features do not discard valid core evidence.
- Unsupported parent or equal-weight fallback remains neutral.
- Correlation-group combiner caps joint market-relative evidence.

### Integration tests

- Parse recorded `metaAndAssetCtxs` responses.
- Parse paginated `candleSnapshot` responses.
- Merge REST initialization and WebSocket candles idempotently.
- Preserve canonical HIP-3 instrument names.
- Persist and retrieve bitemporal taxonomy rows.
- Persist exact peer sets and weights.
- Persist immutable feature snapshots.
- Retrieve calibration artifacts as of a historical cutoff.
- Serve the standardized finding through evidence API endpoints.

## UI and explanation requirements

Card title:

```text
Sector Strength & Breadth
```

Primary presentation:

```text
Confirmed sector laggard
Layer 1 · 18% positive residual breadth
Odds impact: x1.31
Confidence: 72%
```

Example explanation:

> SOL lagged its Layer 1 peers by 4.4% after market and sector adjustment, and
> only 2 of 11 eligible peers had positive three-day residual strength.

### Required visible content

Show:

- Primary sector name
- Target leadership state
- Sector participation state
- Combined state
- One-day and three-day target sector residual
- One-day and three-day market-neutral sector factor
- Three-day residual breadth
- Bounce breadth when available
- Breadth change
- Peer count and effective peer count
- Concentration warning when relevant
- Taxonomy confidence and coverage
- Data freshness and feature coverage
- Calibration status, sample size, and odds impact
- Supporting drivers
- Contradictions
- Missing inputs

Do not reduce the card to an unexplained red or green badge.

### UI/API field mapping

| UI element | Finding field(s) | Display rule |
| --- | --- | --- |
| Evidence label | `verdict`, `failure_score`, `metrics.combined_state` | Versioned labels |
| Sector | `metrics.sector_id`, `metrics.sector_name` | Show effective parent when fallback is used |
| Target state | `metrics.target_state` | Leader, in line, laggard |
| Sector state | `metrics.sector_state` | Broad, narrow, mixed, weak |
| Target 1d/3d residual | `metrics.sector_residual_1d`, `metrics.sector_residual_3d` | Signed percentage |
| Sector 1d/3d factor | `metrics.sector_factor_1d`, `metrics.sector_factor_3d` | Signed market-neutral percentage |
| Residual breadth | `metrics.residual_breadth_1d`, `metrics.residual_breadth_3d` | Percentage plus positive/valid counts |
| Bounce breadth | `metrics.bounce_breadth` | Hide or mark unavailable without anchor |
| Trend breadth | `metrics.above_ema_20_breadth`, `metrics.positive_slope_breadth` | Percentage |
| Breadth change | `metrics.breadth_change` | Percentage-point change |
| Peer set | `metrics.peer_count`, `metrics.effective_peer_count` | Counts with tooltip |
| Concentration | `metrics.top_two_contribution_share_3d`, `metrics.maximum_peer_weight` | Warning above versioned threshold |
| Betas | target, sector, gamma metrics | Details panel, two decimals |
| Odds impact | `odds_multiplier`, `log_likelihood_ratio` | Show x1.00 and neutral reason when unsupported |
| Confidence | `confidence` | Separate from final probability |
| Status | `status` | Available, partial, unavailable, error |
| Calibration | `calibration_status`, `sample_size` | Include walk-forward sample |
| Drivers | `drivers[]` | Up to three strongest contributions |
| Contradictions | `contradictions[]` | Up to two strongest opposing contributions |
| Missing | `missing[]` | Human labels backed by reason codes |
| Data quality | `data_quality` | Coverage, alignment, taxonomy, freshness |
| Versions | all version fields | Debug/details panel |

### Peer drill-down

An optional drill-down may show the frozen peer set:

| Peer | Weight | 3d return | 3d market residual | Included bars | Taxonomy confidence |
| --- | ---: | ---: | ---: | ---: | ---: |

The drill-down must:

- Use the exact persisted feature snapshot.
- Mark excluded peers and reasons.
- Identify target exclusion.
- Identify BTC/ETH benchmark exclusion.
- Avoid fetching a current peer list for a historical finding.

### Missing and provisional display

Unavailable classification:

```text
Sector Strength & Breadth
Unavailable · neutral odds (x1.00)
Reason: No point-in-time primary sector classification.
```

Provisional calibration:

```text
Observed sector laggard; not included in probability because walk-forward
calibration is insufficient.
```

Partial bounce context:

```text
Core sector evidence available
Bounce breadth unavailable because the setup has no frozen bounce anchor.
```

### Accessibility and formatting

- Do not rely on color alone for leader/laggard or broad/narrow states.
- Include signed values and text labels.
- Use one decimal place for percentages and two decimals for odds multipliers
  and betas.
- Do not round before scoring or persistence.
- Explain that 50% breadth is not automatically neutral after calibration.
- Explain that positive target residual means outperformance after market and
  sector adjustment.
- Keep final failure probability outside the module card header unless the
  page clearly labels it as the engine-level result.

## Implementation recommendations

### Recommended files

```text
src/qualla/evidence/contracts.py
src/qualla/evidence/registry.py
src/qualla/evidence/modules/hyperliquid_sector_breadth.py
src/qualla/evidence/features/sector_breadth.py
src/qualla/evidence/taxonomy/models.py
src/qualla/evidence/taxonomy/repository.py
src/qualla/evidence/taxonomy/validation.py
src/qualla/evidence/calibration/sector_breadth.py
src/qualla/evidence/storage.py

src/qualla/hyperliquid.py
src/qualla/storage.py
src/qualla/ui_server.py
src/qualla/ui_static/app.js
src/qualla/ui_static/styles.css

tests/evidence/taxonomy/test_sector_taxonomy.py
tests/evidence/features/test_sector_breadth_formulas.py
tests/evidence/modules/test_hyperliquid_sector_breadth.py
tests/evidence/modules/test_sector_breadth_missing_data.py
tests/evidence/modules/test_sector_breadth_leakage.py
tests/evidence/calibration/test_sector_breadth_calibration.py
tests/evidence/test_optional_module_resilience.py
```

### Repository-specific guidance

- Extend `src/qualla/hyperliquid.py` for paginated candle collection and
  point-in-time universe capture. Do not create a second Hyperliquid HTTP
  client.
- Extend `src/qualla/storage.py` or place an evidence adapter behind it. Preserve
  existing CSV workflows until an intentional migration is approved.
- Reuse the completed-candle normalization and finality rules shared with
  module 01.
- Introduce taxonomy tables or append-only files with bitemporal fields. A
  current-only YAML map is insufficient for historical production evidence.
- A reviewed YAML or CSV may seed taxonomy rows, but ingestion must generate
  immutable memberships with valid and recorded timestamps.
- Treat `hl-screener/hl_strength.py` as a research reference only. Its current
  live universe, BTC-only benchmark, cache behavior, and lack of point-in-time
  taxonomy are not production sector evidence.
- Keep final probability and correlation-group combination in the shared
  rating engine.
- Keep registry imports optional so current scanner, backtest, CLI, and UI
  continue to run without the evidence package.

### Recommended pure functions

```python
def resolve_sector_membership(
    coin: str,
    dex: str,
    valid_at: datetime,
    known_at: datetime,
    taxonomy_version: str,
) -> SectorMembership | None:
    ...


def resolve_sector_peers(
    target: InstrumentIdentity,
    sector: SectorMembership,
    window_start: datetime,
    evaluation_at: datetime,
    universe_policy: UniversePolicy,
) -> PeerCohort:
    ...


def compute_sector_factor(
    peer_returns: DataFrame,
    market_returns: Series,
    peer_weights: Series,
    fit_mask: Series,
) -> SectorFactorResult:
    ...


def compute_target_sector_residual(
    target_returns: Series,
    market_returns: Series,
    sector_factor: Series,
    fit_mask: Series,
) -> TargetResidualResult:
    ...


def compute_breadth(
    peer_returns: DataFrame,
    peer_market_residuals: DataFrame,
    peer_closes: DataFrame,
    windows: FeatureWindows,
) -> BreadthResult:
    ...
```

Functions should be deterministic and accept already-cut-off data. Network,
database, and clock access remain outside formula code.

### Recommended module interface

```python
class HyperliquidSectorBreadthModule:
    module_id = "hyperliquid.sector_breadth.v1"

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
context.evaluation_at
context.bounce_start_at
context.setup_id
context.strategy_id
context.outcome_definition
context.market_data
context.instrument_snapshots
context.taxonomy_repository
context.calibration_as_of
```

### Recommended configuration

```yaml
evidence:
  modules:
    hyperliquid_sector_breadth:
      enabled: true
      correlation_group: market-relative
      primary_interval: 4h

      market_benchmark:
        BTC: 0.70
        ETH: 0.30
        allow_partial_benchmark: false

      taxonomy:
        version: crypto-sectors-v1
        policy: historical-as-known-v1
        minimum_confidence: 0.75
        minimum_market_wide_coverage: 0.70
        allow_parent_fallback: false
        use_secondary_memberships: false

      universe:
        allowed_dexes:
          - ""
        minimum_day_notional_volume: 2000000
        maximum_snapshot_age_hours: 24
        minimum_sector_peers_for_benchmark: 4
        minimum_sector_peers_for_breadth: 5
        recommended_sector_peers: 8
        minimum_effective_peer_count: 3.0
        exclude_benchmark_coins: true
        exclude_stablecoins: true
        exclude_non_crypto_hip3: true

      sector_benchmark:
        weighting: sqrt_lagged_day_notional
        weight_floor: 2000000
        maximum_peer_weight: 0.25
        beta_clip:
          minimum: 0.0
          maximum: 3.0

      windows:
        residual_1d_bars: 6
        residual_3d_bars: 18
        trend_lookback_bars: 30
        beta_window_bars: 90
        minimum_beta_bars: 45
        sector_beta_window_bars: 90
        minimum_sector_beta_bars: 45

      breadth:
        smoothing_alpha: 2
        smoothing_beta: 2
        current_change_bars: 6
        prior_change_bars: 6
        minimum_component_coverage: 0.70

      scoring:
        minimum_feature_coverage: 0.70
        maximum_log_likelihood_impact: 0.60

      collection:
        finalization_grace_seconds: 5
        stale_grace_seconds: 300
```

### API endpoints

Expose the finding through:

```http
GET /api/evidence/{setup_id}
```

Optional diagnostic endpoint:

```http
GET /api/evidence/{setup_id}/modules/hyperliquid.sector_breadth.v1
```

Optional peer drill-down:

```http
GET /api/evidence/{setup_id}/modules/hyperliquid.sector_breadth.v1/peers
```

The peer endpoint must read the frozen feature snapshot. It must not rebuild
historical peers from current taxonomy or current Hyperliquid metadata.

No module-specific endpoint owns or calculates final engine probability.

## Optional Lego-module contract

Register through capability discovery:

```python
registry.register(
    module_id="hyperliquid.sector_breadth.v1",
    factory=HyperliquidSectorBreadthModule,
    required_capabilities={
        "hyperliquid_completed_candles",
        "hyperliquid_instrument_snapshots",
        "point_in_time_sector_taxonomy",
    },
    optional_capabilities={
        "setup_bounce_anchor",
        "taxonomy_hierarchy",
        "lagged_notional_weights",
    },
)
```

Behavior:

- If disabled, the registry does not instantiate the module.
- If required capabilities are absent, the engine records unavailable or omits
  it under the shared registry contract.
- Missing optional bounce anchor selects a supported no-bounce feature mask.
- Missing lagged notional weights may select equal-weight mode only when
  explicitly configured and calibrated.
- Missing taxonomy hierarchy disables parent fallback.
- Import, construction, and evaluation failures are isolated.
- No other module imports implementation details from this module.
- The rating engine accepts zero, one, or many findings and always produces a
  result.

Adding or removing sector breadth must not alter setup generation, market-data
collection requirements for unrelated workflows, or unrelated evidence
findings.

## Acceptance criteria

The module is ready for integration when:

- It resolves target and peer sectors through a bitemporal, point-in-time
  taxonomy.
- It never infers missing sectors from ticker names or future classifications.
- It constructs a same-dex, leave-one-out Hyperliquid sector benchmark.
- It removes BTC/ETH market movement before interpreting sector strength.
- It calculates target residual after both market and sector effects.
- It calculates breadth with explicit denominators, smoothing, and peer counts.
- It distinguishes broad leadership, narrow leadership, mixed participation,
  and broad weakness.
- It returns valid available, partial, unavailable, and error findings.
- Missing classifications, small sectors, stale data, and unsupported masks
  always produce neutral odds.
- Historical findings are unchanged when future candles, listings, taxonomy
  revisions, or calibrations are appended.
- Normalization and odds conversion use chronological out-of-sample data.
- Calibration accounts for shared sector and event clusters.
- Production calibration demonstrates incremental value beyond module 01.
- The market-relative group prevents double counting with broad relative
  strength.
- The UI exposes sector identity, peer count, breadth, target residual, states,
  contradictions, missing inputs, quality, and calibrated odds impact.
- The evidence engine behaves identically when the module is disabled or
  absent.

## References

- [Hyperliquid Info endpoint](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint)
- [Hyperliquid perpetuals Info endpoints](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint/perpetuals)
- [Hyperliquid WebSocket subscriptions](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/websocket/subscriptions)
- [Hyperliquid rate limits](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/rate-limits-and-user-limits)
- [Hyperliquid historical data](https://hyperliquid.gitbook.io/hyperliquid-docs/historical-data)
- [Official Hyperliquid Python SDK](https://github.com/hyperliquid-dex/hyperliquid-python-sdk)

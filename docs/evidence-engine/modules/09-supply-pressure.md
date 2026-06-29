# Module 09: Token Supply Pressure Evidence

## Status

- Module ID: `external.token_supply_pressure.v1`
- Module type: optional external/on-chain evidence provider
- Primary venue context: canonical Hyperliquid perpetual instrument
- Primary data families: token unlocks, token emissions, circulating supply,
  and exchange-address flows
- Correlation group: `supply`
- Required engine dependency: setup evaluation context only
- Optional capabilities: any supported supply schedule, emission, circulating
  supply, or exchange-flow dataset
- Output: one standardized `EvidenceFinding`
- Trading authority: none

This module is an independent Lego piece. It is never required for
Hyperliquid setup detection, scanning, backtesting, rating, CLI startup, API
startup, or UI startup. It may be disabled, absent, unconfigured, stale,
partially populated, rate-limited at collection time, or internally failed
without changing the behavior of the Hyperliquid-native engine.

Missing, failed, unsupported, stale, or uncalibrated supply data contributes
exactly neutral odds:

```text
log_likelihood_ratio = 0
odds_multiplier = 1
```

Normative terms in this document have these meanings:

- **Must** is required for correctness, point-in-time safety, or compatibility.
- **Should** is the recommended initial implementation and may change through
  versioned configuration.
- **May** is optional and must not become an undeclared engine dependency.

The production evaluator performs no network I/O. Provider clients, chain
indexers, address-label services, and schedule scrapers belong in collectors.
Evaluation reads only persisted, versioned, point-in-time observations and
calibration artifacts supplied through repositories or `EvidenceContext`.

## Purpose

The module answers:

> How much token supply is becoming economically transferable around the setup
> decision, how quickly is supply being created or destroyed, and are tokens
> moving toward or away from known exchange-controlled addresses?

For a short relief-bounce setup, the research hypothesis is:

- A large, imminent supply release relative to circulating supply can increase
  the amount of transferable inventory that may compete with demand.
- Persistent net issuance can create background dilution pressure even when no
  discrete unlock occurs.
- Large net flows into known exchange-controlled addresses can be consistent
  with increased near-term sell availability.
- Exchange outflows, net burns, low issuance, or a recently absorbed unlock
  can contradict a supply-pressure thesis.
- Unlocks are not sales, issuance is not necessarily liquid, and exchange
  inflows are not executed sells. The module must describe these as supply
  pressure proxies, not facts about holder intent.
- A scheduled unlock and a later exchange inflow may describe the same economic
  episode. They form one joint module conclusion and must not be added to odds
  as independent signals.

The module supplies evidence, not a trade decision. It must not:

- Place or cancel orders.
- Reject or create setups.
- Alter entry, stop, target, or position sizing.
- Change the existing setup score.
- Require a token to have a known unlock schedule.
- Treat missing external coverage as favorable or unfavorable.
- Claim that a wallet transfer proves a sale.
- Infer holder intent from recipient labels alone.

## Scope and module boundary

### Included

- Bitemporal mapping from Hyperliquid instruments to canonical token assets
- Provider-neutral scheduled unlock and vesting events
- Continuous and discrete emissions
- Burns and other negative issuance
- Point-in-time circulating-supply observations
- Actual circulating-supply changes when independently observable
- Exchange-address inflows, outflows, and net flows
- Exchange-label coverage and revision tracking
- Event timing precision, uncertainty windows, and schedule revisions
- Circulating-supply normalization
- Provider reconciliation without silent vendor coupling
- Immutable point-in-time feature snapshots
- Deterministic directional supply-pressure states
- Walk-forward calibration to the central strategy outcome
- Neutral-odds degradation for every missing or unsupported mode

### Excluded

- Hyperliquid price, candle, trade, funding, OI, premium, or order-book data
- Wallet-level behavioral profiling beyond normalized exchange-entity labels
- Named-holder or insider surveillance
- Social sentiment about an unlock
- Treasury valuation, protocol revenue, or token fundamental valuation
- Private OTC transactions
- Claims about whether recipients will sell
- Automatic discovery of vesting contracts during setup evaluation
- Reconstructing historical schedules from a provider's current API response
- Treating maximum supply or fully diluted supply as circulating supply
- Treating bridge transfers as issuance or burns without explicit semantics
- Treating exchange inflow as spot selling without execution evidence
- Cross-module probability aggregation

Hyperliquid-native evidence modules remain fully functional when this module
and all of its collectors are absent.

## Non-negotiable invariants

1. The evaluator performs no external API, RPC, explorer, or provider calls.
2. The engine must produce a rating when the module is disabled or absent.
3. Every source row has an observation or publication timestamp and a
   knowledge timestamp.
4. Historical evaluation uses only facts known by `evaluation_at`.
5. Later provider revisions never overwrite historical-as-known rows.
6. Missing values remain `null`; they are never converted to zero.
7. An unlock is not automatically a circulating-supply increase.
8. A circulating-supply increase is not automatically an exchange inflow.
9. An exchange inflow is not automatically a sale.
10. Unlock, emission, and exchange-flow components produce one score, one
    calibration lookup, and one odds contribution.
11. Every availability mode has its own feature mask and calibration
    compatibility key.
12. A provider or provider cohort change cannot silently reuse an incompatible
    calibration artifact.
13. Supply normalization never substitutes maximum supply, total supply, or
    fully diluted supply for circulating supply.
14. Wrapped, bridged, migrated, rebased, and redenominated assets require
    explicit identity and unit policies.
15. Unavailable, error, stale, provisional, and unsupported findings always
    produce neutral odds.
16. Historical raw observations and production feature snapshots are
    immutable.
17. Collector failure is isolated from evaluation and from all
    Hyperliquid-native workflows.

## Sign conventions

All metrics and output fields use these conventions:

- Positive unlock ratios mean more potentially transferable supply.
- Positive net issuance means supply creation exceeds burns.
- Positive exchange net flow means inflows to known exchange entities exceed
  outflows from those entities.
- Positive `failure_score` means evidence supporting bounce failure.
- Negative `failure_score` means evidence supporting hold, squeeze, or pump.
- Positive `log_likelihood_ratio` increases bounce-failure odds.
- Negative `log_likelihood_ratio` decreases bounce-failure odds.

Provider-native signs must be normalized at ingestion. The evaluator must not
guess whether a provider's `netflow` means inflow minus outflow or the reverse.

## Conceptual model

The module separates three economic stages:

```text
scheduled release
    -> tokens become contractually transferable or leave a lock

net issuance
    -> token units are created or destroyed

exchange flow
    -> existing transferable tokens move into or out of known exchange custody
```

These stages can overlap, but they are not interchangeable:

- A vesting release can move from a locked allocation to an unlocked treasury
  while remaining outside provider-defined circulating supply.
- Staking emissions can increase circulating supply without appearing as a
  named unlock.
- Exchange inflows can involve old circulating inventory unrelated to current
  issuance.
- Internal exchange wallet reshuffles can create gross flows without changing
  economically available inventory.

The implementation must preserve raw stage-specific metrics and derive one
joint state only after quality, identity, timing, and overlap checks.

## High-level architecture

```text
provider adapters / chain indexers / reviewed imports
    -> immutable provider observations
    -> canonical token identity mapping
    -> normalized supply events, supply snapshots, and flow buckets
    -> reconciliation and quality ledgers

feature builder
    -> select observations known at evaluation_at
    -> resolve circulating-supply denominator
    -> allocate uncertain events into horizons
    -> calculate unlock, emission, and exchange-flow features
    -> assign feature mask and supply-pressure state
    -> persist immutable feature snapshot

calibration pipeline
    -> chronological out-of-sample setup rows
    -> event- and asset-clustered evaluation
    -> shrunk score/state-to-odds mapping

production evaluator
    -> load frozen point-in-time features
    -> select matching calibration artifact
    -> emit one EvidenceFinding
    -> neutral odds when no exact supported artifact exists
```

Collection, normalization, reconciliation, feature extraction, calibration,
and evaluation are separate concerns. No provider-specific response object may
cross into formula code.

## Canonical token identity

Supply data is token-specific while the setup subject is a Hyperliquid
instrument. A bitemporal identity map is therefore mandatory.

### Identity requirements

The canonical asset identity should include:

```text
asset_id
canonical_symbol
chain_id
contract_address or native_asset_id
unit_scale
token_generation
```

Ticker equality is insufficient. The implementation must account for:

- Multiple unrelated tokens sharing a symbol.
- Hyperliquid instruments whose displayed coin differs from the spot token
  symbol.
- Native assets and ERC-20-style contract assets.
- Token migrations and contract replacements.
- Redenominations such as 1 old token becoming N new tokens.
- Wrapped and bridged representations.
- Rebasing or elastic-supply tokens.
- Perpetual indices that do not correspond to one transferable token.
- HIP-3 or non-crypto instruments with no meaningful token supply.

### `token_identity_mappings`

| Field | Type | Description |
| --- | --- | --- |
| `mapping_id` | string | Immutable mapping row ID |
| `venue` | string | `hyperliquid` for this module's subject mapping |
| `dex` | string | Hyperliquid perpetual dex |
| `instrument` | string | Canonical Hyperliquid instrument |
| `asset_id` | string | Internal canonical token asset ID |
| `chain_id` | string/null | Canonical chain namespace |
| `contract_address` | string/null | Checksummed or canonicalized address |
| `native_asset_id` | string/null | Native-asset identifier when no contract |
| `mapping_kind` | string | `direct`, `native`, `wrapped`, `bridged`, `index`, `synthetic`, or `unsupported` |
| `unit_multiplier` | decimal | Instrument units to canonical token units |
| `valid_from` | timestamp | Economic validity start |
| `valid_to` | timestamp/null | Economic validity end |
| `recorded_at` | timestamp | When the system learned the mapping |
| `superseded_at` | timestamp/null | Knowledge-time end |
| `mapping_confidence` | decimal | Reviewed confidence in `[0, 1]` |
| `mapping_source` | string | Reviewed source or import lineage |
| `mapping_policy_version` | string | Mapping semantics |
| `created_at` | timestamp | Storage audit time |

Historical-as-known resolution must satisfy:

```text
valid_from <= evaluation_at
and (valid_to is null or evaluation_at < valid_to)
and recorded_at <= evaluation_at
and (superseded_at is null or evaluation_at < superseded_at)
```

If more than one active mapping survives, the module returns
`token_mapping_ambiguous`. It must not pick the highest-current-confidence row
after inspecting the outcome.

### Wrapped and bridged assets

Initial production policy should use the canonical economic token supply, not
the supply of one wrapped representation, only when:

- The perpetual economically tracks the canonical token.
- The bridge representation is fully backed one-for-one.
- Bridge mint/burn flows can be identified and excluded from economic issuance.
- Unit conversion is deterministic at the evaluation cutoff.

Otherwise the mapping is unsupported and odds remain neutral.

### Migrations and redenominations

For a token migration:

- Close the old mapping at its valid-time cutoff.
- Open a new mapping with a declared conversion ratio.
- Convert historical amounts only inside an explicitly versioned research
  dataset; never rewrite raw provider values.
- Start a new supply-continuity segment when conversion is uncertain.
- Reject calibration artifacts that span incompatible unit policies unless
  the artifact explicitly supports the migration.

## Provider-neutral ingestion contract

### Adapter boundary

Each provider adapter converts provider-native records into canonical models.
Adapters may differ in authentication, pagination, response shape, and
terminology, but they must emit the same semantic contracts.

Recommended protocol:

```python
class SupplyProviderAdapter(Protocol):
    provider_id: str
    adapter_version: str

    def normalize_supply_snapshots(
        self,
        payload: bytes,
        observation: ProviderObservation,
    ) -> Iterable[CanonicalSupplySnapshot]:
        ...

    def normalize_supply_events(
        self,
        payload: bytes,
        observation: ProviderObservation,
    ) -> Iterable[CanonicalSupplyEvent]:
        ...

    def normalize_emissions(
        self,
        payload: bytes,
        observation: ProviderObservation,
    ) -> Iterable[CanonicalEmissionObservation]:
        ...

    def normalize_exchange_flows(
        self,
        payload: bytes,
        observation: ProviderObservation,
    ) -> Iterable[CanonicalExchangeFlowBucket]:
        ...
```

Formula and evaluator code must depend on canonical models, never adapter
classes.

### `provider_observations`

This table records the source envelope for every import or collection attempt.

| Field | Type | Description |
| --- | --- | --- |
| `observation_id` | string | Immutable collection/import ID |
| `provider_id` | string | Stable configured provider key |
| `dataset_kind` | string | `supply`, `unlock`, `emission`, `exchange_flow`, `labels`, or `mapping` |
| `requested_at` | timestamp/null | Request start for network collectors |
| `received_at` | timestamp/null | Complete response receipt time |
| `provider_published_at` | timestamp/null | Provider-declared publication time |
| `imported_at` | timestamp | Storage knowledge timestamp |
| `effective_as_of` | timestamp/null | Provider-declared data cutoff |
| `request_cursor` | string/null | Pagination or checkpoint cursor |
| `http_status` | integer/null | Collector diagnostic only |
| `collection_status` | string | `success`, `partial`, `rate_limited`, `timeout`, `auth_error`, `parse_error`, or `provider_error` |
| `adapter_version` | string | Parser/adapter semantics |
| `schema_fingerprint` | string | Provider response-shape fingerprint |
| `payload_hash` | string/null | Immutable raw payload hash |
| `row_count` | integer | Canonical rows produced |
| `warning_codes_json` | JSON | Parser and quality warnings |
| `created_at` | timestamp | Audit time |

Failed observations are useful for health monitoring but do not create
synthetic zero-valued canonical rows.

### Knowledge time

For normalized rows:

```text
known_at =
    max(
        provider_published_at when trustworthy,
        received_at,
        imported_at for reviewed offline imports
    )
```

The exact rule is versioned by `knowledge_time_policy_version`.

A provider's source event timestamp is not automatically the system's
knowledge timestamp. A record describing an event on Monday but first
published on Wednesday was not available to a Monday decision.

### Provider cohort

`source_cohort_version` identifies the exact provider set, precedence rules,
and reconciliation policy used to construct features. Examples:

```text
schedule-provider-a-only-v1
schedule-consensus-a-b-supply-c-v1
onchain-indexer-x-labels-y-v2
```

Names above are conceptual, not required literal values. The important
contract is:

- Adding a provider changes the cohort version.
- Removing a provider changes the cohort version.
- Changing precedence or consensus tolerances changes the cohort version.
- An artifact calibrated for one cohort cannot silently apply to another.

## Canonical storage schemas

### `token_supply_snapshots`

| Field | Type | Description |
| --- | --- | --- |
| `snapshot_id` | string | Immutable row ID |
| `asset_id` | string | Canonical token asset |
| `provider_id` | string | Source provider |
| `provider_asset_id` | string | Provider-native asset key |
| `supply_time` | timestamp | Economic/source timestamp |
| `known_at` | timestamp | Earliest allowed decision-time use |
| `observed_at` | timestamp | Collection or import observation time |
| `circulating_supply` | decimal/null | Provider-defined circulating units |
| `total_supply` | decimal/null | Total units if supplied |
| `maximum_supply` | decimal/null | Maximum units if supplied |
| `burned_supply` | decimal/null | Cumulative burned units if supplied |
| `staked_supply` | decimal/null | Staked units if supplied |
| `locked_supply` | decimal/null | Locked units if supplied |
| `supply_definition` | string | Provider definition key |
| `supply_method` | string | `reported`, `onchain_derived`, `reconstructed`, or `estimated` |
| `chain_height` | integer/null | Finalized chain height when applicable |
| `chain_block_hash` | string/null | Reorg audit value |
| `confidence` | decimal | Source confidence in `[0, 1]` |
| `is_final` | boolean | Finality under source policy |
| `observation_id` | string | Source envelope |
| `adapter_version` | string | Adapter semantics |
| `raw_record_hash` | string | Canonical source-record hash |
| `created_at` | timestamp | Audit time |

Do not collapse multiple provider definitions into one current-only supply
row. `supply_definition` and `supply_method` are calibration and quality
inputs.

### `token_supply_events`

This schema represents discrete or bounded release events.

| Field | Type | Description |
| --- | --- | --- |
| `event_revision_id` | string | Immutable revision row ID |
| `canonical_event_id` | string | Stable event identity across revisions/providers |
| `asset_id` | string | Canonical token asset |
| `provider_id` | string | Source provider |
| `provider_event_id` | string/null | Provider-native event key |
| `event_kind` | string | Controlled vocabulary below |
| `event_status` | string | `announced`, `scheduled`, `confirmed`, `in_progress`, `completed`, `canceled`, or `unknown` |
| `recipient_category` | string | Controlled category or `unknown` |
| `amount_tokens` | decimal/null | Canonical token units |
| `amount_lower_tokens` | decimal/null | Lower estimate |
| `amount_upper_tokens` | decimal/null | Upper estimate |
| `event_time_start` | timestamp | Earliest event time |
| `event_time_end` | timestamp | Latest event time |
| `time_precision` | string | `block`, `second`, `hour`, `day`, `week`, `month`, `quarter`, or `unknown` |
| `time_semantics` | string | `instant`, `window`, `linear`, `step`, or `recurring` |
| `source_event_at` | timestamp/null | Exact source time when provided |
| `known_at` | timestamp | Earliest allowed decision-time use |
| `valid_from` | timestamp | Schedule revision validity start |
| `valid_to` | timestamp/null | Revision validity end |
| `schedule_confidence` | decimal | Timing confidence |
| `amount_confidence` | decimal | Amount confidence |
| `circulation_effect` | string | `adds_circulating`, `potentially_adds`, `no_direct_add`, `removes_circulating`, or `unknown` |
| `vesting_contract` | string/null | Canonical contract/address reference |
| `transaction_hash` | string/null | Realization proof when applicable |
| `chain_height` | integer/null | Finalized realization height |
| `parent_event_id` | string/null | Parent schedule or tranche |
| `revision_reason` | string/null | Delay, amount change, cancellation, correction |
| `observation_id` | string | Source envelope |
| `adapter_version` | string | Adapter semantics |
| `raw_record_hash` | string | Source-record hash |
| `created_at` | timestamp | Audit time |

Controlled initial `event_kind` values:

```text
vesting_unlock
cliff_unlock
linear_vesting_release
treasury_release
ecosystem_distribution
airdrop_distribution
staking_reward_release
mining_reward_release
team_allocation_release
investor_allocation_release
foundation_allocation_release
burn
mint
token_migration
bridge_mint
bridge_burn
other
unknown
```

The controlled vocabulary describes mechanics, not intent. Recipient category
must not directly imply a sell probability unless a versioned,
out-of-sample-calibrated model supports that feature.

### `token_emission_observations`

This schema represents continuous, periodic, or interval issuance and burns.

| Field | Type | Description |
| --- | --- | --- |
| `emission_id` | string | Immutable row ID |
| `asset_id` | string | Canonical token asset |
| `provider_id` | string | Source provider |
| `interval_start` | timestamp | Inclusive economic start |
| `interval_end` | timestamp | Exclusive economic end |
| `known_at` | timestamp | Earliest allowed decision-time use |
| `emission_kind` | string | `staking`, `mining`, `liquidity_incentive`, `treasury`, `protocol_mint`, `burn`, `rebase`, or `other` |
| `gross_issued_tokens` | decimal/null | Units created/distributed |
| `gross_burned_tokens` | decimal/null | Units destroyed |
| `net_issued_tokens` | decimal/null | Issued minus burned |
| `rate_tokens_per_second` | decimal/null | Continuous-rate representation |
| `rate_semantics` | string | `observed`, `scheduled`, `estimated`, or `reconstructed` |
| `is_final` | boolean | Finalized under chain/source policy |
| `chain_height_start` | integer/null | Optional chain boundary |
| `chain_height_end` | integer/null | Optional chain boundary |
| `coverage_seconds` | integer | Valid observed duration |
| `expected_seconds` | integer | Expected duration |
| `confidence` | decimal | Quality in `[0, 1]` |
| `observation_id` | string | Source envelope |
| `adapter_version` | string | Adapter semantics |
| `raw_record_hash` | string | Source-record hash |
| `created_at` | timestamp | Audit time |

Scheduled emission and realized emission must remain distinguishable. A
scheduled inflation rate is not substituted for missing realized issuance
without changing the feature mask.

### `exchange_entities`

| Field | Type | Description |
| --- | --- | --- |
| `entity_revision_id` | string | Immutable label revision |
| `entity_id` | string | Canonical exchange entity |
| `entity_name` | string | Human-readable exchange label |
| `entity_type` | string | `centralized_exchange`, `broker`, `custodian`, `dex_router`, or `unknown` |
| `provider_id` | string | Label source |
| `valid_from` | timestamp | Economic label validity |
| `valid_to` | timestamp/null | Economic validity end |
| `known_at` | timestamp | Knowledge timestamp |
| `confidence` | decimal | Label confidence |
| `label_policy_version` | string | Label semantics |
| `created_at` | timestamp | Audit time |

Only configured entity types count as exchange flow. Initial production policy
should include reviewed centralized-exchange deposit, hot, and omnibus
entities, while excluding:

- DEX routers.
- Bridges.
- Burn addresses.
- Staking contracts.
- Token treasury wallets.
- Unknown custodians.
- Market-maker wallets unless clearly exchange-controlled.

### `exchange_address_labels`

| Field | Type | Description |
| --- | --- | --- |
| `label_revision_id` | string | Immutable address-label revision |
| `chain_id` | string | Chain namespace |
| `address` | string | Canonical address |
| `entity_id` | string | Canonical exchange entity |
| `address_role` | string | `deposit`, `hot`, `cold`, `omnibus`, or `unknown` |
| `provider_id` | string | Label source |
| `valid_from` | timestamp | Economic validity start |
| `valid_to` | timestamp/null | Economic validity end |
| `known_at` | timestamp | Earliest allowed use |
| `confidence` | decimal | Label confidence |
| `label_policy_version` | string | Label semantics |
| `created_at` | timestamp | Audit time |

Historical replay must not use an address label first learned after the
historical evaluation cutoff unless the selected knowledge policy explicitly
permits a separate omniscient research mode. Omniscient mode is never a
production calibration mode.

### `token_exchange_flow_buckets`

| Field | Type | Description |
| --- | --- | --- |
| `flow_bucket_id` | string | Immutable bucket ID |
| `asset_id` | string | Canonical token asset |
| `provider_id` | string | Flow or indexer source |
| `chain_id` | string | Chain namespace |
| `bucket_start` | timestamp | Inclusive UTC start |
| `bucket_end` | timestamp | Exclusive UTC end |
| `known_at` | timestamp | Earliest allowed decision-time use |
| `inflow_tokens` | decimal/null | External-to-exchange token flow |
| `outflow_tokens` | decimal/null | Exchange-to-external token flow |
| `netflow_tokens` | decimal/null | Inflow minus outflow |
| `internal_flow_tokens` | decimal/null | Detected exchange-internal movement |
| `bridge_flow_tokens` | decimal/null | Detected bridge movement |
| `mint_flow_tokens` | decimal/null | Detected mint-origin flow |
| `burn_flow_tokens` | decimal/null | Detected burn-destination flow |
| `unique_inflow_senders` | integer/null | Distinct external senders |
| `unique_outflow_receivers` | integer/null | Distinct external receivers |
| `entity_count` | integer | Covered exchange entities |
| `address_count` | integer | Covered labeled addresses |
| `label_coverage` | decimal | Estimated covered exchange activity |
| `transfer_coverage` | decimal | Indexed/finalized transfer coverage |
| `chain_finality` | decimal | Finality quality in `[0, 1]` |
| `maximum_reorg_depth` | integer/null | Source diagnostic |
| `flow_method` | string | `provider_aggregate`, `transfer_derived`, or `hybrid` |
| `label_policy_version` | string | Address-label semantics |
| `is_final` | boolean | Bucket finality |
| `observation_id` | string | Source envelope |
| `adapter_version` | string | Adapter semantics |
| `raw_record_hash` | string | Canonical record hash |
| `created_at` | timestamp | Audit time |

The canonical sign is always:

```text
netflow_tokens = inflow_tokens - outflow_tokens
```

Internal exchange transfers must be removed when detectable. A provider that
cannot distinguish internal transfers uses a different `flow_method`,
feature mask, and calibration artifact.

### `supply_pressure_feature_snapshots`

| Field | Type | Description |
| --- | --- | --- |
| `setup_id` | string | Setup being evaluated |
| `module_version` | string | Evaluator implementation version |
| `feature_version` | string | Formula and score version |
| `asset_id` | string | Canonical token asset |
| `instrument` | string | Hyperliquid subject |
| `dex` | string | Hyperliquid dex |
| `evaluation_at` | timestamp | Exact decision cutoff |
| `mapping_id` | string | Identity mapping used |
| `source_cohort_version` | string | Provider/reconciliation cohort |
| `knowledge_time_policy_version` | string | Historical-known policy |
| `supply_policy_version` | string | Circulating denominator policy |
| `event_timing_policy_version` | string | Event allocation semantics |
| `flow_policy_version` | string | Exchange-flow semantics |
| `feature_values_json` | JSON | Immutable raw and normalized features |
| `event_refs_json` | JSON | Ordered event revision IDs used |
| `source_refs_json` | JSON | Ordered source snapshot/bucket IDs |
| `feature_mask` | string | Exact available-input mode |
| `pressure_state` | string | Deterministic state |
| `missing_reasons_json` | JSON | Machine-readable reason codes |
| `raw_score` | decimal | Pre-calibration directional score |
| `data_quality` | decimal | Overall quality value |
| `finding_json` | JSON | Exact emitted finding |
| `input_hash` | string | Ordered inputs and configuration hash |
| `created_at` | timestamp | Audit time |

Recommended unique key:

```text
(setup_id, module_version, feature_version, evaluation_at)
```

Production and backtest snapshots are immutable. A rebuild creates a new
feature version or research run; it never overwrites the historical decision
record.

### `supply_pressure_calibrations`

| Field | Type | Description |
| --- | --- | --- |
| `calibration_version` | string | Immutable artifact ID |
| `module_version` | string | Evaluator compatibility |
| `feature_version` | string | Formula compatibility |
| `feature_mask` | string | Supported data-family mode |
| `source_cohort_version` | string | Provider cohort compatibility |
| `knowledge_time_policy_version` | string | Historical knowledge policy |
| `mapping_policy_version` | string | Asset identity policy |
| `supply_policy_version` | string | Denominator semantics |
| `event_timing_policy_version` | string | Event allocation semantics |
| `flow_policy_version` | string | Flow and label semantics |
| `outcome_version` | string | Central strategy outcome |
| `strategy_id` | string | Supported setup family |
| `regime_scope` | string | Global or supported regime |
| `train_start` | timestamp | First training setup |
| `train_end` | timestamp | Last training setup |
| `sample_size` | integer | Raw labeled setup count |
| `effective_sample_size` | decimal | Cluster-adjusted support |
| `asset_count` | integer | Unique canonical assets |
| `event_cluster_count` | integer | Unique supply-event clusters |
| `base_failure_rate` | decimal | Shrunk training base rate |
| `normalizer_json` | JSON | Training-only transforms |
| `mapping_json` | JSON | Score/state-to-probability or LLR map |
| `metrics_json` | JSON | Out-of-sample metrics and stability |
| `artifact_hash` | string | Reproducibility hash |
| `published_at` | timestamp | Artifact availability cutoff |
| `expires_at` | timestamp/null | Optional operational review cutoff |

The evaluator rejects an artifact when any compatibility key differs or when
`published_at > calibration_as_of`.

## Event timing semantics

Supply events are especially vulnerable to timing leakage and false precision.
The implementation must preserve both event time and knowledge time.

### Four distinct timestamps

For each event revision, distinguish:

```text
event_time_start / event_time_end
    when the release may economically occur

source_event_at
    provider-native exact timestamp, when one exists

known_at
    when this schedule revision became usable by the system

valid_from / valid_to
    when this revision superseded other schedule revisions
```

No one timestamp may substitute for all four.

### Timing precision

Normalize source precision as follows:

| Provider precision | Canonical interval |
| --- | --- |
| Exact finalized block | Block timestamp to block timestamp plus one block policy interval |
| Exact timestamp | `[timestamp, timestamp + epsilon)` |
| Hour | Full UTC hour unless source timezone is explicit |
| Day | Full source-calendar day converted to UTC |
| Week | Full declared week |
| Month | Full calendar month |
| Quarter | Full calendar quarter |
| Unknown | Unscorable timing; retain diagnostics only |

Do not place a monthly event at midnight on the first day or at the month's
midpoint. The UI must show a window, and horizon allocation must distribute
the amount according to `time_semantics`.

### Event allocation into a horizon

For decision time `t` and horizon `H`, define:

```text
horizon = (t, t + H]
event_window = [event_time_start, event_time_end)
```

For `instant` or `step` events:

```text
timing_overlap_weight =
    1 if source_event_at is inside horizon
    otherwise overlap_duration(event_window, horizon)
              / duration(event_window)
```

For `linear` events:

```text
timing_overlap_weight =
    overlap_duration(event_window, horizon)
    / duration(event_window)
```

For recurring events, materialize deterministic child intervals or integrate
the declared rate. Do not count the parent schedule and child tranches
simultaneously.

The expected amount in a horizon is:

```text
event_amount_for_horizon =
    canonical_amount
    * timing_overlap_weight
    * status_weight
    * circulation_weight
```

Initial `status_weight` should be a conservative, versioned policy:

```text
confirmed or in_progress   1.00
scheduled                  1.00
announced                  diagnostic unless separately calibrated
completed                  0.00 for upcoming; eligible for recent-realized features
canceled                   0.00
unknown                    diagnostic only
```

Do not tune status weights on the full dataset. A future learned probability
of realization must be fit only on training data and versioned separately.

Initial `circulation_weight` policy:

```text
adds_circulating        1.00
potentially_adds        1.00, labeled as potential rather than realized
no_direct_add           0.00 for scored unlock pressure
removes_circulating     0.00 here; represent through burn/net-issuance features
unknown                 diagnostic only
```

If only lower and upper amount bounds are available, do not invent a precise
point estimate. Persist and expose both:

```text
unlock_ratio_lower_H
unlock_ratio_upper_H
```

Initial production scoring should use a declared conservative bound or a
separately calibrated interval transform. The selected amount policy belongs
to `event_timing_policy_version` or a dedicated compatible version key.

### Upcoming and recent windows

Recommended raw windows:

```text
upcoming: 1d, 3d, 7d, 14d, 30d, 90d
recent realized: 1d, 7d, 30d
emission: 1d, 7d, 30d, 90d, annualized
exchange flow: 1d, 3d, 7d, 30d
```

These are raw research features, not all mandatory scoring inputs. Feature
selection and score weights require walk-forward validation.

### Schedule revisions

If an event is delayed, resized, split, merged, or canceled:

- Preserve the old revision.
- Create a new immutable revision.
- Set the new revision's `known_at` to when the change became known.
- Resolve the latest revision known at `evaluation_at`.
- Preserve the canonical event identity where confidence is sufficient.
- Record split/merge lineage through parent IDs.

A backdated provider correction with a later `known_at` must not alter an
earlier historical finding.

### Realized versus scheduled events

An event may have:

- A schedule revision.
- An observed vesting-contract release.
- A circulating-supply change.
- An exchange flow.

These are linked diagnostics, not automatic duplicates. The feature builder
must explicitly identify overlap:

```text
scheduled_release_amount
realized_release_amount
circulating_supply_delta
exchange_inflow_after_release
```

Only one scheduled amount enters the unlock aggregate. Realization confidence
can replace schedule confidence after the event, but it must not add the same
amount twice.

### Chain finality and reorgs

For chain-derived realization or flow rows:

- Use only finalized blocks under a versioned finality policy.
- Persist block height and block hash.
- Quarantine rows invalidated by a reorg.
- Rebuild affected buckets under a new observation and input hash.
- Never expose an unfinalized event as completed production evidence.

## Circulating-supply normalization

Raw token amounts are not comparable across assets. Primary normalization is
against point-in-time circulating supply.

### Denominator selection

For a setup evaluated at `t`, choose the latest eligible supply snapshot:

```text
supply_time <= t
known_at <= t
is_final = true, when chain-derived
age <= configured hard staleness
mapping and units compatible with the setup asset
```

If multiple providers are eligible, use the configured reconciliation policy.
Do not select the provider whose denominator makes the signal strongest.

### Core ratios

For decision-time circulating supply `C_t`:

```text
upcoming_unlock_ratio_H =
    sum(event_amount_for_horizon_H) / C_t

recent_realized_unlock_ratio_H =
    sum(realized_release_amount in trailing H) / C_pre_event

net_issuance_ratio_H =
    sum(net_issued_tokens in trailing H) / C_start_of_window

exchange_inflow_ratio_H =
    sum(inflow_tokens in trailing H) / C_t

exchange_outflow_ratio_H =
    sum(outflow_tokens in trailing H) / C_t

exchange_netflow_ratio_H =
    sum(inflow_tokens - outflow_tokens in trailing H) / C_t
```

Use decimal arithmetic at ingestion and persistence boundaries. Vectorized
feature computation may use `float64` with tested tolerances.

### Why the denominator is frozen at decision time

For upcoming events, `C_t` is the supply known at the decision cutoff. Using a
future post-unlock denominator leaks the event's realization and mechanically
reduces the apparent unlock ratio.

For recent realized events and issuance, a pre-window or pre-event denominator
is preferable because it measures the proportional change from the supply
base that existed before the event.

The exact denominator policy is stored in `supply_policy_version`.

### Denominator quality modes

Initial modes:

```text
reported_circulating
onchain_derived_circulating
reconstructed_circulating
estimated_circulating
missing_circulating
```

Recommended production policy:

- `reported_circulating` and reviewed `onchain_derived_circulating` may be
  eligible for calibrated odds.
- `reconstructed_circulating` requires its own feature mask and calibration.
- `estimated_circulating` is diagnostic by default.
- `missing_circulating` cannot use amount-normalized production evidence.

Total supply, maximum supply, and fully diluted supply are never fallback
denominators for the primary score.

### Supply continuity checks

Reject or segment a supply series when:

- Circulating supply is non-positive.
- Units jump by a likely power-of-ten scale error.
- A migration or redenomination lacks a conversion row.
- A rebase is not represented by a compatible policy.
- The provider changes supply definition without a new version.
- A single snapshot implies an implausible discontinuity not matched by mint,
  burn, migration, or provider correction evidence.

An implausible supply jump is a quality error, not evidence of extreme
issuance.

### Provider disagreement

For eligible providers `i`, calculate:

```text
relative_spread =
    (max(C_i) - min(C_i))
    / median(C_i)
```

Initial policy:

- Below the warning tolerance, choose the configured primary or reviewed
  consensus value.
- Above the warning tolerance but below the hard tolerance, mark supply quality
  partial and expose disagreement.
- Above the hard tolerance, normalized features are unavailable.

Do not average incompatible definitions merely to reduce disagreement.

### Optional liquidity normalization

The module may expose:

```text
unlock_to_trailing_spot_volume
netflow_to_trailing_spot_volume
```

only when a point-in-time, venue-defined spot-volume dataset is available and
separately calibrated. It is not required for v1 and must not create a
Hyperliquid market-data dependency. Circulating-supply normalization remains
the mandatory primary scale for scored v1 modes.

## Unlock and release features

### Event inclusion

An event is eligible when:

- Asset identity matches the resolved canonical token.
- The revision was known at `evaluation_at`.
- Event status is eligible under the timing policy.
- Amount and units are valid.
- Timing precision is supported.
- The event is not a bridge-accounting duplicate.
- The event is not a parent row already represented by materialized children.
- It is not canceled under the latest known revision.

### Raw unlock metrics

Recommended metrics:

```text
next_unlock_window_start
next_unlock_window_end
next_unlock_time_precision
next_unlock_amount_tokens
next_unlock_ratio
upcoming_unlock_ratio_1d
upcoming_unlock_ratio_3d
upcoming_unlock_ratio_7d
upcoming_unlock_ratio_14d
upcoming_unlock_ratio_30d
upcoming_unlock_ratio_90d
recent_realized_unlock_ratio_7d
recent_realized_unlock_ratio_30d
scheduled_event_count_30d
confirmed_event_count_30d
event_amount_confidence
event_timing_confidence
schedule_revision_age_seconds
```

Recipient-category amounts may be stored as diagnostics:

```text
team_unlock_ratio_30d
investor_unlock_ratio_30d
ecosystem_unlock_ratio_30d
treasury_unlock_ratio_30d
unknown_recipient_unlock_ratio_30d
```

Initial scoring should not assign aggressive recipient-specific sell weights.
If recipient categories prove incrementally useful out of sample, publish a
new feature version and calibration.

### Unlock concentration

A single cliff and a smooth vesting schedule with the same 30-day amount can
have different near-term effects. Expose:

```text
largest_event_share_30d =
    largest eligible event amount in 30d
    / total eligible event amount in 30d

unlock_concentration_7d_30d =
    upcoming_unlock_ratio_7d
    / max(upcoming_unlock_ratio_30d, epsilon)
```

Do not infer timing concentration from a monthly event with unknown day-level
precision.

### Actual circulating impact

When both schedule and circulating-supply snapshots are available:

```text
realization_ratio =
    observed_positive_circulating_delta_near_event
    / scheduled_release_amount
```

This is diagnostic because circulating supply definitions may lag or exclude
newly unlocked tokens. It must not be used to retrospectively alter the
pre-event finding.

## Emission features

### Net issuance

For each interval:

```text
net_issued_tokens =
    gross_issued_tokens - gross_burned_tokens
```

If a provider reports only net issuance, preserve gross fields as `null`. Do
not reconstruct gross issuance or burns without a declared method.

### Raw emission metrics

Recommended metrics:

```text
gross_issuance_ratio_7d
gross_issuance_ratio_30d
gross_burn_ratio_7d
gross_burn_ratio_30d
net_issuance_ratio_7d
net_issuance_ratio_30d
net_issuance_ratio_90d
annualized_net_inflation_rate
issuance_acceleration_7d_vs_30d
emission_coverage
emission_method
```

Annualized net inflation:

```text
annualized_net_inflation_rate =
    net_issued_tokens_observed
    / circulating_supply_at_window_start
    * seconds_per_year
    / observed_coverage_seconds
```

Do not annualize a very short or low-coverage interval. Require a configured
minimum duration and coverage.

### Scheduled versus realized emission

Feature masks must distinguish:

```text
realized_emission
scheduled_emission
mixed_emission
```

Scheduled emission can support upcoming-pressure diagnostics, but it cannot
reuse realized-emission calibration.

### Burns and rebases

- Burns enter as negative issuance only when the token units are irreversibly
  removed under the configured policy.
- Transfers to an unlabeled or revocable wallet are not burns.
- Rebases require a separate unit/supply policy because holder balances change
  mechanically.
- Bridge burns paired with bridge mints are excluded from economic net issuance
  when they represent representation movement rather than supply destruction.

## Exchange-flow features

### Economic boundary

Exchange flows are custody-boundary transfers:

```text
inflow:
    external controlled/unknown address -> included exchange entity

outflow:
    included exchange entity -> external controlled/unknown address
```

Excluded:

- Transfers between addresses of the same included exchange entity.
- Transfers between included exchange entities when configured as interexchange
  rather than external flow.
- Bridge movements.
- Mint or burn operations unless separately labeled.
- Token-contract bookkeeping transfers.
- Spam, dust, and zero-value transfers under a versioned filter.

### Raw flow metrics

Recommended metrics:

```text
exchange_inflow_ratio_1d
exchange_inflow_ratio_3d
exchange_inflow_ratio_7d
exchange_outflow_ratio_1d
exchange_outflow_ratio_3d
exchange_outflow_ratio_7d
exchange_netflow_ratio_1d
exchange_netflow_ratio_3d
exchange_netflow_ratio_7d
exchange_netflow_ratio_30d
netflow_acceleration_1d_vs_7d
inflow_sender_count_1d
exchange_entity_count
exchange_label_coverage
transfer_coverage
internal_transfer_share
```

### Baseline normalization

In addition to circulating-supply ratios, calculate robust trailing context:

```text
flow_z_H =
    robust_z(
        exchange_netflow_ratio_H,
        trailing same-asset history ending before scored interval
    )
```

The trailing center and scale must:

- End before the scored flow window.
- Be fit from observations known by the setup cutoff.
- Use training-fold-only population transforms when cross-asset pooling is
  involved.
- Fall back to `null`, not zero, when history is insufficient.

### Label coverage

An exchange-flow bucket is not fully comparable when address coverage changes.
The feature builder must expose:

```text
label_coverage
address_count
entity_count
newly_labeled_address_count
removed_label_count
```

If a large historical wallet is first labeled today, a historical-as-known
backtest must not revise old flow buckets to include it. A separate omniscient
research dataset may measure label bias but cannot calibrate production odds.

### Internal-transfer risk

If a source provides aggregate exchange inflow/outflow but cannot remove
internal exchange transfers:

- Set `flow_method = provider_aggregate`.
- Reduce flow quality according to validated source behavior.
- Use a distinct feature mask.
- Do not combine it with transfer-derived calibration.

## Reconciliation and duplicate control

### General rule

Multiple providers can describe the same event or bucket. The system must
avoid both double counting and false precision.

### Event identity

Candidate event records may be linked when all available fields agree within
versioned tolerances:

```text
asset_id
event kind family
time-window overlap
amount similarity
recipient category compatibility
vesting contract or transaction identity
parent schedule lineage
```

The reconciliation result stores:

```text
canonical_event_id
member event_revision_ids
selected amount policy
selected timing policy
agreement score
conflict codes
```

Conflicting rows remain visible. Do not add both amounts.

### Source precedence

Precedence may consider:

- Direct finalized chain observation.
- Reviewed official schedule publication.
- Reviewed structured third-party schedule.
- Estimated or inferred schedule.

Precedence must be configured before outcome inspection and versioned in
`source_cohort_version`. "Official" does not remove the need for knowledge-time
and revision tracking.

### Consensus policy

An optional consensus amount may use a weighted median only when:

- Units and event identity match.
- Definitions are compatible.
- Amount spread is below a configured threshold.
- Provider observations are independently sourced enough to justify
  consensus.

Do not treat many providers copying the same upstream record as independent
confirmation.

### Flow reconciliation

Exchange-flow rows from two providers must not be summed unless they represent
explicitly disjoint chains or entity sets. Initial policy should select one
flow cohort per asset and feature mask.

## Feature masks and operating modes

Each finding names an exact `feature_mask`. Recommended initial masks:

```text
unlock_emission_flow_full_v1
unlock_emission_v1
unlock_flow_v1
emission_flow_v1
unlock_only_v1
emission_only_v1
flow_only_transfer_derived_v1
flow_only_provider_aggregate_v1
diagnostic_unnormalized_v1
unavailable_v1
```

Additional distinctions may be required for:

```text
reported versus reconstructed circulating supply
scheduled versus realized emission
exact versus coarse unlock timing
historical-as-known versus omniscient research labels
single-provider versus reconciled source cohort
```

Rules:

- Full mode cannot use a partial-mode calibration.
- Flow-only provider aggregate cannot use transfer-derived calibration.
- Reconstructed supply cannot use reported-supply calibration.
- Coarse monthly schedules cannot use exact-timestamp calibration unless the
  artifact explicitly supports both.
- Omniscient research data can never use or produce production calibration.
- A feature mask is semantic, not just a list of non-null columns.

## Supply-pressure states

State classification is deterministic and versioned. Thresholds below are
research defaults to be fitted or validated chronologically; they are not
universal market truths.

### Component states

Unlock state:

```text
no_material_known_unlock
diffuse_upcoming_unlock
concentrated_upcoming_unlock
imminent_large_unlock
recent_unlock_realized
unlock_timing_uncertain
unlock_unknown
```

Emission state:

```text
net_deflationary
low_net_issuance
persistent_net_issuance
accelerating_net_issuance
emission_unknown
```

Exchange-flow state:

```text
strong_net_outflow
moderate_net_outflow
balanced_flow
moderate_net_inflow
strong_net_inflow
flow_coverage_low
flow_unknown
```

### Joint pressure states

Recommended joint states:

```text
acute_supply_pressure
building_supply_pressure
persistent_dilution
exchange_inflow_pressure
recent_release_absorption
low_supply_pressure
supply_supportive
mixed_supply_evidence
insufficient_supply_evidence
```

Interpretation examples:

- `acute_supply_pressure`: a material near-term release and/or issuance event
  coincides with unusually strong, high-quality exchange net inflow.
- `building_supply_pressure`: a meaningful upcoming release or accelerating
  issuance exists without confirming exchange flow.
- `persistent_dilution`: net issuance is high relative to supply across longer
  windows, while no single event dominates.
- `exchange_inflow_pressure`: net inflow is unusually positive with no
  attributable unlock or emission event.
- `recent_release_absorption`: a recent release occurred, but exchange flow is
  neutral or negative and no large near-term release remains.
- `low_supply_pressure`: no material known release, low issuance, and balanced
  flow under adequate coverage.
- `supply_supportive`: net burns or strong exchange outflows provide calibrated
  contradictory evidence.
- `mixed_supply_evidence`: components point in opposing directions.
- `insufficient_supply_evidence`: no supported feature mask passes quality
  gates.

The phrase "absorption" is a proxy label. It must not imply that market demand
caused the outflow pattern unless a separate data source establishes that.

## Raw module score

The module emits one directional `failure_score` in `[-1, 1]`.

### Robust feature transforms

For each selected metric:

```text
z_i =
    clip(
        (x_i - training_median_i)
        / max(training_MAD_i * 1.4826, epsilon_i),
        -z_clip_i,
        +z_clip_i
    )
```

All medians, MADs, clips, missing indicators, transforms, and weights belong to
the matching calibration/feature artifact and are fit on training data only.

Heavy-tailed ratios should use a versioned transform such as:

```text
signed_log_ratio(x, scale) =
    sign(x) * log1p(abs(x) / scale)
```

before robust normalization.

### Component scores

One acceptable initial research form is:

```text
unlock_pressure =
    weighted_mean(
        z(upcoming_unlock_ratio_7d),
        z(upcoming_unlock_ratio_30d),
        z(unlock_concentration_7d_30d),
        z(recent_realized_unlock_ratio_7d)
    )

emission_pressure =
    weighted_mean(
        z(net_issuance_ratio_30d),
        z(annualized_net_inflation_rate),
        z(issuance_acceleration_7d_vs_30d)
    )

flow_pressure =
    weighted_mean(
        z(exchange_netflow_ratio_1d),
        z(exchange_netflow_ratio_7d),
        z(netflow_acceleration_1d_vs_7d)
    )
```

Unavailable components are excluded only under an explicit feature mask. A
missing component must not be assigned zero as though it were economically
neutral.

### Joint score

```text
raw_joint =
    weighted_mean_over_available_families(
        unlock_pressure,
        emission_pressure,
        flow_pressure
    )
    + calibrated_interaction_terms

failure_score =
    tanh(raw_joint)
```

Possible interaction terms for research:

```text
large upcoming unlock * positive exchange netflow
recent realized unlock * positive exchange netflow
high net issuance * positive exchange netflow
large upcoming unlock * strong exchange outflow
```

Interactions must not be manually awarded large bonuses. They require
training-only fitting and out-of-sample incremental evidence.

### Avoiding double counting

The raw score must not add:

```text
scheduled unlock amount
+ observed mint amount for the same release
+ circulating-supply delta for the same release
+ exchange inflow caused by the same release
```

as four independent supply creation facts.

Instead:

- The release amount measures potential new transferability.
- Issuance measures actual supply creation when distinct.
- Circulating delta measures denominator/economic availability.
- Exchange flow measures custody movement.
- Joint interaction captures confirmation without treating the stages as
  independent evidence.

### Directional verdict

Recommended deterministic mapping:

```text
failure_score >= +failure_threshold    bounce_failure
failure_score <= -support_threshold    hold_or_pump
otherwise                              neutral
```

Thresholds are versioned and do not themselves change production odds.
Only a matching walk-forward calibration artifact may produce non-neutral
`log_likelihood_ratio`.

## Deterministic evaluation sequence

For each setup:

1. Validate `setup_id`, `instrument`, `dex`, `evaluation_at`, `strategy_id`,
   and `calibration_as_of`.
2. Resolve the point-in-time Hyperliquid-to-token mapping.
3. Reject unsupported synthetic, ambiguous, or low-confidence mappings.
4. Load provider observations with `known_at <= evaluation_at`.
5. Resolve the configured source cohort and reconciliation policy.
6. Select the point-in-time circulating-supply denominator.
7. Validate supply continuity, units, staleness, and provider disagreement.
8. Resolve the latest known revision of every candidate supply event.
9. Deduplicate parent/child and cross-provider event representations.
10. Allocate eligible event amounts into upcoming and recent windows.
11. Load and aggregate eligible emission intervals without overlap.
12. Load finalized exchange-flow buckets ending at or before
    `evaluation_at`.
13. Exclude internal, bridge, mint, and burn flows under the selected policy.
14. Calculate raw amount, ratio, timing, coverage, and baseline features.
15. Assign family quality values and the exact feature mask.
16. Assign component and joint supply-pressure states.
17. Calculate the deterministic pre-calibration `failure_score`.
18. Persist or load the immutable feature snapshot and input hash.
19. Select a calibration artifact matching every compatibility key and
    available by `calibration_as_of`.
20. Apply data quality, freshness, and calibration reliability once.
21. Build deterministic drivers, contradictions, missing reasons, and summary.
22. Return one `EvidenceFinding`.

Any unexpected exception is caught at the module boundary and becomes an
`error` finding with neutral odds.

## Standard `EvidenceFinding`

Example full-mode finding:

```json
{
  "module_id": "external.token_supply_pressure.v1",
  "module_name": "Token Supply Pressure",
  "status": "available",
  "evaluated_at": "2026-06-24T12:00:00Z",
  "subject": "TOKEN",
  "verdict": "bounce_failure",
  "failure_score": 0.64,
  "reliability": 0.76,
  "freshness": 0.91,
  "confidence": 0.69,
  "calibration_status": "walk_forward_calibrated",
  "log_likelihood_ratio": 0.25,
  "odds_multiplier": 1.28,
  "sample_size": 286,
  "effective_sample_size": 151.4,
  "source": {
    "source_cohort_version": "supply-cohort-v1",
    "knowledge_time_policy_version": "historical-as-known-v1",
    "provider_count": 3,
    "supply_method": "reported",
    "flow_method": "transfer_derived"
  },
  "asset_mapping": {
    "asset_id": "eip155:1/erc20:0xexample",
    "chain_id": "eip155:1",
    "contract_address": "0xexample",
    "mapping_kind": "direct",
    "mapping_confidence": 1.0
  },
  "metrics": {
    "pressure_state": "acute_supply_pressure",
    "circulating_supply": 812000000,
    "circulating_supply_as_of": "2026-06-24T00:00:00Z",
    "next_unlock_window_start": "2026-06-27T00:00:00Z",
    "next_unlock_window_end": "2026-06-28T00:00:00Z",
    "next_unlock_time_precision": "day",
    "next_unlock_amount_tokens": 24360000,
    "next_unlock_ratio": 0.03,
    "upcoming_unlock_ratio_7d": 0.03,
    "upcoming_unlock_ratio_30d": 0.041,
    "recent_realized_unlock_ratio_30d": 0.006,
    "net_issuance_ratio_30d": 0.0042,
    "annualized_net_inflation_rate": 0.052,
    "exchange_inflow_ratio_1d": 0.0081,
    "exchange_outflow_ratio_1d": 0.0027,
    "exchange_netflow_ratio_1d": 0.0054,
    "exchange_netflow_ratio_7d": 0.0092,
    "flow_z_1d": 2.3,
    "exchange_entity_count": 11,
    "exchange_label_coverage": 0.87,
    "unlock_state": "imminent_large_unlock",
    "emission_state": "persistent_net_issuance",
    "exchange_flow_state": "strong_net_inflow"
  },
  "events": [
    {
      "canonical_event_id": "token-2026-06-27-cliff-1",
      "event_kind": "cliff_unlock",
      "event_status": "confirmed",
      "recipient_category": "investor",
      "window_start": "2026-06-27T00:00:00Z",
      "window_end": "2026-06-28T00:00:00Z",
      "time_precision": "day",
      "amount_tokens": 24360000,
      "ratio_of_circulating": 0.03,
      "schedule_confidence": 0.94
    }
  ],
  "summary": "A confirmed daily-window release equal to 3.0% of circulating supply is due within seven days while exchange net inflow is unusually positive.",
  "drivers": [
    "The next confirmed release equals 3.0% of decision-time circulating supply",
    "One-day exchange net inflow equals 0.54% of circulating supply and is 2.3 robust deviations above baseline",
    "Thirty-day net issuance equals 0.42% of starting circulating supply"
  ],
  "contradictions": [
    "The 30-day unlock schedule is concentrated in one event rather than persistent daily issuance"
  ],
  "missing": [],
  "data_quality": {
    "coverage": 0.88,
    "identity_quality": 1.0,
    "supply_quality": 0.93,
    "schedule_quality": 0.90,
    "emission_quality": 0.84,
    "flow_quality": 0.82,
    "event_timing_confidence": 0.94,
    "event_amount_confidence": 0.92,
    "exchange_label_coverage": 0.87,
    "transfer_coverage": 0.96,
    "supply_stale_seconds": 43200,
    "schedule_stale_seconds": 21600,
    "flow_stale_seconds": 3600,
    "missing_features": []
  },
  "module_version": "1.0.0",
  "feature_version": "1.0.0",
  "mapping_policy_version": "hl-token-identity-v1",
  "source_cohort_version": "supply-cohort-v1",
  "knowledge_time_policy_version": "historical-as-known-v1",
  "supply_policy_version": "circulating-asof-v1",
  "event_timing_policy_version": "bounded-window-v1",
  "flow_policy_version": "exchange-boundary-v1",
  "state_version": "supply-state-v1",
  "feature_mask": "unlock_emission_flow_full_v1",
  "calibration_version": "supply-full-2026-06"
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
| `failure_score` | yes | Directional score in `[-1, 1]` |
| `reliability` | yes | Calibration reliability in `[0, 1]` |
| `freshness` | yes | Combined freshness factor in `[0, 1]` |
| `confidence` | yes | Explanatory confidence in `[0, 1]` |
| `calibration_status` | yes | Shared calibration state |
| `log_likelihood_ratio` | yes | Effective bounded odds contribution |
| `odds_multiplier` | yes | Exactly `exp(log_likelihood_ratio)` |
| `sample_size` | yes | Raw matching calibration sample size or `0` |
| `effective_sample_size` | yes | Cluster-adjusted support or `0` |
| `source` | yes | Cohort, knowledge policy, methods, provider count |
| `asset_mapping` | yes | Canonical identity provenance or null-safe diagnostic object |
| `metrics` | yes | Raw machine values and states |
| `events` | yes | Bounded ordered event summaries; may be empty |
| `summary` | yes | One deterministic sentence |
| `drivers` | yes | Zero or more supporting observations |
| `contradictions` | yes | Zero or more opposing observations |
| `missing` | yes | Machine-readable reason codes |
| `data_quality` | yes | Family coverage, freshness, and provenance quality |
| version fields | yes | Exact mapping/source/timing/flow/state/calibration semantics |

Allowed calibration states:

```text
walk_forward_calibrated
provisional
stale_calibration
unsupported_feature_mask
source_cohort_mismatch
not_applicable
```

`failure_score`, `confidence`, and final engine probability are distinct:

- `failure_score` is the module's directional diagnostic.
- `log_likelihood_ratio` is the calibrated odds contribution.
- `confidence` summarizes evidence and calibration quality.
- Final failure probability belongs to the central rating engine.

### Driver and contradiction selection

Build explanation candidates from signed, normalized feature contributions:

```text
contribution_i =
    effective_feature_weight_i * transformed_feature_i
```

For positive `failure_score`, select up to three strongest positive supply
contributions as drivers and up to two negative contributions as
contradictions. Reverse the selection for negative `failure_score`.

Event text must preserve timing precision:

- Exact event: "due at 14:00 UTC".
- Day precision: "due during June 27 UTC".
- Month precision: "scheduled during July; exact date unavailable".

Do not generate exact countdowns for coarse event windows. Do not generate text
from rounded UI values; use persisted raw metrics and deterministic templates.

## Evidence states and degradation behavior

### Allowed statuses

```text
available
partial
unavailable
error
```

Status describes data availability, not whether the finding changes odds.

### Status matrix

| Condition | Status | Directional diagnostics | Odds impact |
| --- | --- | --- | --- |
| Full valid families and exact calibration | `available` | full | calibrated |
| Valid supported partial mask and exact calibration | `partial` | supported subset | calibrated |
| Valid metrics but no matching artifact | `available` or `partial` | yes | neutral |
| Unlock schedule valid; emission/flow absent | `partial` | unlock only | unlock-only calibration or neutral |
| Flow valid; supply denominator valid; schedules absent | `partial` | flow only | flow-only calibration or neutral |
| Only unnormalized amounts available | `partial` | diagnostics | neutral by default |
| Token mapping missing or ambiguous | `unavailable` | safe context only | neutral |
| Circulating denominator missing for scored modes | `unavailable` or diagnostic `partial` | unnormalized only | neutral |
| Every configured provider stale | `unavailable` | last-known metadata may be shown | neutral |
| Provider collector currently down but stored data fresh | normal status | yes | normal matching calibration |
| Provider collector currently down and stored data stale | `unavailable` or `partial` | non-stale families only | matching reduced mask or neutral |
| Provider disagreement exceeds hard tolerance | `unavailable` or reduced mask | conflicts visible | neutral for affected family |
| Unexpected evaluator exception | `error` | safe context only | neutral |

For `unavailable` and `error`:

```text
failure_score = 0
reliability = 0
log_likelihood_ratio = 0
odds_multiplier = 1
sample_size = 0
effective_sample_size = 0
```

For provisional, stale-calibration, source-mismatch, or unsupported-feature
findings, a directional `failure_score` may remain visible, but:

```text
log_likelihood_ratio = 0
odds_multiplier = 1
```

### Missing reason codes

Identity:

```text
token_mapping_missing
token_mapping_ambiguous
token_mapping_low_confidence
token_mapping_unsupported
token_migration_unresolved
token_units_incompatible
```

Supply:

```text
circulating_supply_missing
circulating_supply_stale
circulating_supply_nonpositive
circulating_supply_definition_unsupported
circulating_supply_reconstructed
supply_provider_disagreement
supply_continuity_break
supply_scale_anomaly
```

Events and emissions:

```text
unlock_schedule_missing
unlock_schedule_stale
unlock_amount_missing
unlock_timing_unknown
unlock_revision_conflict
unlock_event_duplicate_unresolved
unlock_parent_child_overlap
emission_data_missing
emission_data_stale
emission_coverage_low
emission_method_unsupported
emission_interval_overlap
burn_semantics_unsupported
```

Exchange flow:

```text
exchange_flow_missing
exchange_flow_stale
exchange_flow_coverage_low
exchange_label_coverage_low
exchange_labels_stale
exchange_flow_internal_transfer_risk
exchange_flow_reorg_unresolved
exchange_flow_method_unsupported
exchange_entity_set_empty
```

Provider and calibration:

```text
provider_not_configured
provider_auth_unavailable
provider_rate_limited
provider_timeout
provider_parse_error
provider_schema_changed
provider_observation_stale
source_cohort_unsupported
unsupported_feature_mask
calibration_missing
calibration_version_mismatch
calibration_not_available_as_of
calibration_stale
```

Collector health reason codes may appear in diagnostics, but evaluation state
is based on persisted data freshness, not the success of the latest request
alone.

### Example unavailable finding

```json
{
  "module_id": "external.token_supply_pressure.v1",
  "module_name": "Token Supply Pressure",
  "status": "unavailable",
  "evaluated_at": "2026-06-24T12:00:00Z",
  "subject": "UNKNOWN",
  "verdict": "insufficient_evidence",
  "failure_score": 0,
  "reliability": 0,
  "freshness": 0,
  "confidence": 0,
  "calibration_status": "not_applicable",
  "log_likelihood_ratio": 0,
  "odds_multiplier": 1,
  "sample_size": 0,
  "effective_sample_size": 0,
  "source": {
    "source_cohort_version": null,
    "knowledge_time_policy_version": "historical-as-known-v1",
    "provider_count": 0,
    "supply_method": null,
    "flow_method": null
  },
  "asset_mapping": {
    "asset_id": null,
    "mapping_kind": null,
    "mapping_confidence": 0
  },
  "metrics": {
    "pressure_state": "insufficient_supply_evidence",
    "circulating_supply": null,
    "upcoming_unlock_ratio_30d": null,
    "net_issuance_ratio_30d": null,
    "exchange_netflow_ratio_7d": null
  },
  "events": [],
  "summary": "No unambiguous point-in-time token mapping is available for this Hyperliquid instrument.",
  "drivers": [],
  "contradictions": [],
  "missing": [
    "token_mapping_missing"
  ],
  "data_quality": {
    "coverage": 0,
    "identity_quality": 0,
    "supply_quality": 0,
    "schedule_quality": 0,
    "emission_quality": 0,
    "flow_quality": 0,
    "missing_features": [
      "circulating_supply",
      "upcoming_unlock_ratio_30d",
      "net_issuance_ratio_30d",
      "exchange_netflow_ratio_7d"
    ]
  },
  "module_version": "1.0.0",
  "feature_version": "1.0.0",
  "mapping_policy_version": "hl-token-identity-v1",
  "source_cohort_version": null,
  "knowledge_time_policy_version": "historical-as-known-v1",
  "supply_policy_version": "circulating-asof-v1",
  "event_timing_policy_version": "bounded-window-v1",
  "flow_policy_version": "exchange-boundary-v1",
  "state_version": "supply-state-v1",
  "feature_mask": "unavailable_v1",
  "calibration_version": null
}
```

Unavailable metrics are JSON `null`, never synthetic zero. The UI must
distinguish "no known material unlock under adequate coverage" from "unlock
schedule unavailable."

## Staleness and provider-outage behavior

Freshness is family-specific. A single global `updated_at` is insufficient.

### Supply freshness

Recommended initial policy:

```text
soft_stale_after = 24 hours
hard_stale_after = 72 hours
```

These are research defaults. Fast-rebase or high-emission assets may require
shorter limits; slowly changing official supply reports may require a
source-specific mode and calibration.

### Schedule freshness

Schedule staleness depends on both last verification and event proximity.
Recommended initial policy:

```text
event within 7 days:
    soft stale after 24 hours
    hard stale after 72 hours

event within 30 days:
    soft stale after 3 days
    hard stale after 7 days

no event within 30 days:
    soft stale after 7 days
    hard stale after 30 days
```

The evaluator must not conclude "no upcoming unlock" from a stale schedule.

### Emission freshness

For daily realized emission:

```text
soft stale after 2 expected intervals
hard stale after 4 expected intervals
```

Scheduled emission uses schedule freshness and a distinct feature mode.

### Exchange-flow freshness

For hourly buckets:

```text
soft stale after 2 hours plus finality grace
hard stale after 6 hours plus finality grace
```

For daily buckets, thresholds scale with the bucket cadence. A partially
complete current bucket is excluded unless a dedicated partial-bucket mode is
calibrated.

### Freshness factors

For family `f`:

```text
freshness_f = 1                              age <= soft limit
freshness_f = linear decay from 1 to 0       soft < age <= hard
freshness_f = 0                              age > hard limit
```

The feature mask excludes a family at hard staleness. Overall freshness is the
quality-weighted geometric mean over families used by that exact mask.

### Provider outage

Collector outage behavior:

- No live provider call occurs during evaluation.
- Fresh persisted data remains usable.
- A failed latest request does not invalidate a still-fresh prior observation.
- Once hard staleness is crossed, the affected family drops from the mask.
- If no supported family remains, return `unavailable`.
- Collector exceptions never propagate into the scanner or rating engine.
- Missing credentials should disable the collector cleanly; they must not
  prevent application startup.

### Provider removal

If a provider is removed:

- Historical raw rows and findings remain readable.
- New evaluations use a new source cohort.
- Existing calibration is not reused unless explicitly compatible.
- The UI may show historical provider lineage from persisted findings without
  requiring the provider package or credentials.

## Data quality and confidence

### Family quality

Identity quality:

```text
identity_quality =
    mapping_confidence
    * unit_continuity_quality
```

Supply quality:

```text
supply_quality =
    source_confidence
    * definition_compatibility
    * continuity_quality
    * disagreement_quality
```

Schedule quality:

```text
schedule_quality =
    event_coverage
    * amount_confidence
    * timing_confidence
    * revision_consistency
    * deduplication_quality
```

Emission quality:

```text
emission_quality =
    interval_coverage
    * finality_quality
    * method_quality
    * nonoverlap_quality
```

Flow quality:

```text
flow_quality =
    transfer_coverage
    * label_coverage
    * chain_finality
    * internal_transfer_filter_quality
    * entity_set_stability
```

Each factor is clipped to `[0, 1]`.

### Overall data quality

For the selected feature mask:

```text
data_quality =
    identity_quality
    * supply_quality
    * geometric_mean(
        quality of each included family
    )
```

Do not include missing families in a full-mode average. Missing families must
select a different feature mask.

### Reliability

Calibration reliability should consider:

```text
effective sample size
unique asset count
unique event-cluster count
walk-forward fold stability
calibration error
provider-cohort stability
feature-mask support
time since artifact publication
```

`reliability` is in `[0, 1]` and cannot exceed the artifact's published
reliability.

### Confidence

One acceptable initial form:

```text
confidence =
    data_quality
    * freshness
    * sqrt(calibration_reliability)
```

If no calibration exists, directional diagnostics may still have a separate
data-quality display, but standardized `confidence` should be capped at `0.50`.
Confidence never directly changes the final engine probability.

## Calibration and odds conversion

### Outcome ownership

Outcome labels come from the central strategy evaluator. This module must not
define a private target, stop, holding period, invalidation, or execution
assumption.

For a short relief-bounce setup, an example central label is:

```text
bounce_failure:
    target is reached before stop, invalidation, or holding-window expiry

hold_or_squeeze:
    stop or invalidation occurs before target, or the central non-failure
    outcome occurs
```

The exact outcome version is stored with every calibration artifact.

### Calibration unit

There is one calibration row per setup, not one row per event or component.

Incorrect:

```text
setup A + unlock row
setup A + emission row
setup A + flow row
```

Correct:

```text
setup A + one frozen joint supply feature snapshot
```

This prevents three correlated views of one supply episode from inflating
sample size.

### Point-in-time dataset requirement

Production calibration requires historical-as-known source data:

- Schedule revisions with `known_at`.
- Supply snapshots with source and knowledge timestamps.
- Emission observations available by the setup cutoff.
- Historical address labels and flow buckets under the declared label policy.
- Provider cohort and adapter versions.

If only a provider's current reconstructed history is available, the data may
support exploratory research but not production probability. A current API
showing that an event "was scheduled" in the past does not prove the schedule
was known, unchanged, or available at the historical decision time.

### Walk-forward procedure

1. Detect setups using only central strategy decision-time data.
2. Freeze each setup's `evaluation_at` and `calibration_as_of`.
3. Resolve token identity using historical-as-known mappings.
4. Build and freeze one supply-pressure feature snapshot using only rows known
   at the cutoff.
5. Assign exact source cohort, feature mask, timing policy, supply policy, and
   flow policy.
6. Fit transforms, thresholds, feature selection, interactions, and score
   weights on training folds only.
7. Generate predictions for the next chronological validation period.
8. Purge training setups whose outcome windows overlap validation.
9. Embargo adjacent event windows and repeated setups around the same release.
10. Shrink state/score-conditioned failure rates toward the strategy base rate.
11. Concatenate out-of-sample predictions for reporting.
12. Keep a final chronological holdout untouched until the feature design and
    release gates are frozen.

Random row-level train/test splits are not allowed.

### Event and asset clustering

Supply observations are highly clustered:

- Many setups can occur around one unlock.
- One token can produce repeated setups during the same vesting program.
- Market-wide events can affect multiple high-emission assets.
- Provider coverage can cluster by asset popularity and market capitalization.

Calibration must cluster or group by at least:

```text
canonical asset
canonical event or vesting program
evaluation-date or market-event bucket
```

All setups linked to the same material release episode should remain in the
same fold where practical. Report:

```text
raw setup count
effective setup count
unique assets
unique release events
unique vesting programs
unique evaluation-date clusters
```

Use block bootstrap, cluster bootstrap, hierarchical logistic models, or
another documented method that does not treat repeated setup rows as
independent.

### Coverage and selection bias

External supply data often covers larger or more popular assets better. Release
evaluation must report:

- Covered versus uncovered Hyperliquid setups.
- Coverage by market capitalization and liquidity band.
- Coverage by token age, chain, and sector.
- Outcome rate for covered versus uncovered setups.
- Provider availability by calendar period.
- Survivorship from delisted or migrated tokens.

Do not infer module value from a covered-only sample without reporting how
coverage selection changes the setup population.

### Calibration strata

At minimum, calibration compatibility separates:

```text
feature mask
source cohort
knowledge-time policy
supply denominator method
event timing precision/mode
exchange-flow method
strategy and outcome version
```

Stratify reporting, and only split production artifacts when support permits,
by:

```text
market-cap/liquidity band
token age
chain family
unlock-size band
event-time precision
broad market regime
```

Do not publish tiny chain-, sector-, or recipient-specific mappings without
hierarchical shrinkage and adequate out-of-sample support.

### Score-to-odds conversion

For a calibrated score or state:

```text
module_odds =
    p_failure_given_supply_state
    / (1 - p_failure_given_supply_state)

base_odds =
    strategy_base_failure_rate
    / (1 - strategy_base_failure_rate)

raw_odds_multiplier =
    module_odds / base_odds

raw_log_likelihood_ratio =
    ln(raw_odds_multiplier)
```

Use beta-binomial shrinkage, regularized logistic regression, hierarchical
models, isotonic calibration with minimum-bin support, or another documented
conservative method.

Recommended initial module cap:

```text
maximum_log_likelihood_impact = 0.60
```

Supply events can appear compelling but are sparse and clustered. The initial
cap should be conservative.

### Effective contribution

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

Quality and reliability may discount but never amplify the raw calibrated
impact.

### Correlation-group rule

This module contributes one LLR to:

```text
correlation_group = supply
```

The rating engine must not separately ingest:

```text
unlock_llr
emission_llr
exchange_flow_llr
```

If future modules also belong to `supply`, the central engine applies a
group-level cap or joint combiner.

Supply pressure may correlate with:

- Overhead supply after a release.
- Trade-flow selling after exchange inflows.
- Positioning changes around a known unlock.

Those modules remain separate because they observe different market stages,
but the combined calibration and correlation analysis must report incremental
value and avoid assuming independence.

### Minimum production gates

Recommended initial gates for one feature-mask/source-cohort artifact:

```text
raw labeled setups >= 250
effective labeled setups >= 120
unique assets >= 30
material event clusters >= 30 for event-bearing modes
walk-forward folds >= 4
no one asset contributes more than 15% of effective support
no one event contributes more than 10% of effective support
out-of-sample Brier and log loss are not materially worse than base rate
calibration error is within release tolerance
effect direction is stable across folds or explicitly modeled as nonlinear
provider cohort is stable across validation periods
artifact matches every compatibility key
```

These are starting research gates, not guarantees of validity.

If a gate fails:

```text
calibration_status = "provisional"
log_likelihood_ratio = 0
odds_multiplier = 1
```

### Required calibration reporting

Track:

- Raw and effective sample size.
- Unique assets, chains, events, and event clusters.
- Covered and uncovered setup populations.
- Strategy base failure rate.
- Failure rate by pressure state.
- Failure rate by score quintile.
- Reliability table by predicted probability.
- Brier score and Brier skill score.
- Log loss.
- Expected calibration error.
- Odds lift with cluster-robust confidence intervals.
- Walk-forward fold stability.
- Results by feature mask and source cohort.
- Results by supply denominator method.
- Results by exact versus coarse event timing.
- Results by unlock-size and event-distance bands.
- Results by exchange-label coverage band.
- Results by market-cap, liquidity, token-age, chain, and regime bands.
- Results with unlock-only, emission-only, flow-only, and full modes.
- Incremental value of flow beyond scheduled releases.
- Incremental value beyond price-structure and trade-flow evidence.
- Sensitivity to provider disagreement and stale-data thresholds.
- Performance before and after provider methodology changes.

## Leakage prevention

The implementation must enforce:

- Resolve token identity with `valid_at` and `known_at` predicates.
- Use only provider rows with `known_at <= evaluation_at`.
- Use only chain events finalized and known by `evaluation_at`.
- Never use a schedule revision first published after the setup cutoff.
- Never use a provider's current schedule to reconstruct historical knowledge.
- Never overwrite delayed, resized, canceled, or completed event revisions.
- Never place coarse monthly events on a convenient exact date.
- Never use post-event circulating supply to normalize a pre-event prediction.
- Never use future supply snapshots to fill historical gaps.
- Never use a future address label in historical-as-known flow.
- Never rebuild old exchange-flow buckets with today's larger label set for
  production calibration.
- Never use exchange flows after `evaluation_at`.
- Exclude partial current flow buckets unless the exact mode is calibrated.
- Never use post-boundary chain blocks because they are temporally closer.
- Freeze event deduplication and reconciliation under the evaluation-time
  source cohort.
- Freeze event IDs and schedule revisions used by each feature snapshot.
- Fit baseline centers, MADs, thresholds, weights, interactions, and
  calibration mappings on training folds only.
- End same-asset trailing baselines before the scored feature window.
- Purge overlapping outcome and event influence windows.
- Keep linked setups around one material event in compatible chronological
  groups.
- Resolve calibration artifacts by `calibration_as_of`.
- Never select provider, denominator, event timing, or feature mask according
  to which predicts the realized outcome best for that row.
- Keep final holdout data untouched until design and thresholds are frozen.

### Required invariance property

> Appending arbitrary future schedule revisions, supply snapshots, mints,
> burns, chain transfers, address labels, token mappings, provider responses,
> outcomes, or calibration artifacts must not change the canonical serialized
> finding for an earlier `evaluation_at` and `calibration_as_of`.

Equality includes:

- Asset mapping.
- Selected provider cohort.
- Selected supply denominator.
- Event revisions and timing allocation.
- Emission intervals.
- Exchange-flow buckets and label set.
- Metrics and states.
- Feature mask.
- Missing reasons.
- Failure score.
- Explanation text.
- Calibration selection.
- LLR and odds multiplier.
- Input hash.

Only storage audit timestamps excluded from serialized findings may differ.

### Required leakage fixtures

1. **Future schedule revision:** delay a known unlock after the cutoff; the
   earlier finding remains byte-identical.
2. **Backdated schedule correction:** add an old valid date with later
   `known_at`; historical-as-known replay excludes it.
3. **Future event cancellation:** cancel the event after evaluation; earlier
   pressure remains unchanged.
4. **Future exact timestamp:** replace a month-level window with a later-known
   exact date; earlier horizon allocation remains unchanged.
5. **Future supply snapshot:** append post-unlock circulating supply; the
   pre-event denominator does not change.
6. **Future supply-definition change:** provider changes methodology; earlier
   rows retain their definition and source version.
7. **Future mint:** append a large mint after cutoff; historical issuance is
   unchanged.
8. **Future burn:** append a large burn after cutoff; historical issuance is
   unchanged.
9. **Future exchange transfer:** append a large deposit after cutoff;
   historical flow remains unchanged.
10. **Future address label:** label the sender as an exchange after cutoff;
    historical-as-known flow remains unchanged.
11. **Future entity merge:** merge two exchange entities after cutoff; old
    internal-transfer classification remains unchanged.
12. **Chain reorg:** replace an unfinalized block; production features use only
    finalized rows.
13. **Post-boundary nearest row:** a supply or flow row one second after the
    cutoff is ineligible.
14. **Partial bucket mutation:** mutate the open current bucket repeatedly;
    finalized historical output remains unchanged.
15. **Parent-child duplication:** materialize child tranches and verify the
    parent amount is not also counted.
16. **Cross-provider duplication:** add a second provider's copy of the same
    event and verify total amount is unchanged.
17. **Provider disagreement:** add a conflicting amount and verify configured
    conflict behavior, not outcome-dependent selection.
18. **Migration:** add a later token migration and verify pre-migration units
    and mapping remain unchanged.
19. **Normalizer isolation:** alter validation/test feature distributions;
    training transforms remain unchanged.
20. **Outcome isolation:** alter later outcome labels; earlier calibration
    artifacts remain unchanged.
21. **Calibration as-of:** publish a newer artifact after the historical
    calibration cutoff; old selection remains.
22. **Provider order invariance:** shuffle provider input order; canonical
    reconciliation and hashes remain identical.
23. **Event order invariance:** shuffle event rows; horizon sums and finding
    serialization remain identical.
24. **Timezone invariance:** equivalent instants with different offsets produce
    identical results.

## Tests

### Adapter contract tests

- Every adapter emits canonical decimal units.
- Provider-native netflow signs normalize to inflow minus outflow.
- Unknown numeric values remain `null`.
- Scientific notation and very large supplies parse safely.
- Provider timestamps normalize to UTC without losing source precision.
- Day/month precision remains a window, not an invented instant.
- Provider event status maps to the controlled vocabulary.
- Unknown provider status remains `unknown`.
- Adapter version and schema fingerprint are persisted.
- Malformed response sections are quarantined without dropping valid unrelated
  sections.
- Pagination is idempotent.
- Overlapping collection windows deduplicate by source-record identity.
- Provider schema change produces an explicit parse or fingerprint warning.

### Identity tests

- Exact native-token mapping.
- Wrapped one-to-one mapping under supported policy.
- Ambiguous ticker does not resolve by symbol alone.
- Mapping valid-time boundary is correct.
- Mapping knowledge-time boundary is correct.
- Contract migration closes and opens the correct mappings.
- Redenomination conversion preserves canonical units.
- Unsupported index or synthetic instrument returns neutral unavailable.
- Low-confidence mapping cannot change odds.

### Event timing tests

- Exact timestamp on horizon boundary follows declared open/closed semantics.
- Daily event allocates across the full day.
- Monthly event allocates proportionally across horizon overlap.
- Linear vesting integrates by overlap duration.
- Step event counts once.
- Recurring parent and child rows do not double count.
- Canceled latest-known revision contributes zero.
- Later-known cancellation does not alter earlier replay.
- Completed event leaves upcoming windows and enters recent-realized features.
- Unknown timing is diagnostic only.
- Leap day, month end, daylight-saving offsets, and UTC conversion are tested.
- Empty and zero-duration windows are rejected.

### Supply normalization tests

- Upcoming unlock ratio uses decision-time circulating supply.
- Recent issuance ratio uses start-of-window supply.
- Post-event denominator cannot reduce pre-event ratio.
- Total and maximum supply are never fallback denominators.
- Non-positive circulating supply is rejected.
- Provider disagreement warning and hard thresholds work.
- Supply scale anomaly is detected.
- Migration conversion preserves ratios.
- Rebase mode cannot use ordinary supply calibration.
- Decimal persistence round-trips without material precision loss.

### Emission tests

- Net issuance equals gross issued minus gross burned.
- Missing gross values remain null when only net is reported.
- Overlapping emission intervals are rejected or deterministically reconciled.
- Continuous rates integrate exactly over partial windows.
- Annualization requires minimum duration and coverage.
- Bridge mint/burn pairs are excluded under economic-supply policy.
- True burns reduce net issuance.
- Scheduled and realized emission select different masks.

### Exchange-flow tests

- External-to-exchange transfer is inflow.
- Exchange-to-external transfer is outflow.
- Same-entity exchange transfer is internal and excluded.
- Interexchange transfer follows configured semantics.
- Bridge, mint, burn, dust, and zero-value filters work.
- Flow buckets are half-open and nonoverlapping.
- Finality policy excludes unfinalized transfers.
- Reorg invalidation removes affected derived buckets.
- Label knowledge time changes only eligible future evaluations.
- Label coverage and transfer coverage calculate correctly.
- Provider aggregate and transfer-derived modes cannot share calibration.
- Trailing baseline ends before the scored flow window.

### Reconciliation tests

- Same event from two providers counts once.
- Similar but distinct tranches remain separate.
- Parent and child schedules cannot both count.
- Conflicting amounts trigger policy-defined selection or unavailability.
- Weighted consensus is order-invariant.
- Copied upstream providers do not inflate independence.
- Two flow providers are selected, not summed, unless chain/entity sets are
  explicitly disjoint.
- Source cohort change changes compatibility and input hash.

### State and score tests

- Large near-term release plus strong inflow becomes
  `acute_supply_pressure`.
- High issuance without discrete unlock becomes `persistent_dilution`.
- Strong inflow without release becomes `exchange_inflow_pressure`.
- Recent release plus net outflow becomes `recent_release_absorption`.
- Net burns plus strong outflow can become `supply_supportive`.
- Opposing families become `mixed_supply_evidence`.
- Missing family selects the correct partial feature mask.
- Missing is never treated as zero.
- `failure_score` remains within `[-1, 1]`.
- Driver and contradiction ordering is deterministic.
- Rounding does not affect scoring or hashes.

### Missing, stale, and provider-failure tests

- No providers configured.
- Credentials absent.
- Latest request rate-limited while prior data remains fresh.
- Provider timeout while prior data is hard stale.
- Schedule fresh but flow stale.
- Flow fresh but supply denominator stale.
- Supply denominator missing.
- Schedule unavailable under otherwise valid flow-only mode.
- Hard-stale family drops from feature mask.
- No matching partial calibration produces neutral odds.
- Parse error is isolated from engine startup.
- Adapter import error is isolated from scanner and UI.
- Evaluator exception returns `error` and neutral odds.

### Calibration tests

- One setup produces one calibration row.
- Random split helper is not used.
- Walk-forward folds are chronological.
- Outcome overlap purge is enforced.
- Event-window embargo is enforced.
- Same release episode does not cross train and validation improperly.
- Training-only normalizers are reused unchanged in validation.
- Effective sample size falls under clustered repeated events.
- Artifact lookup matches every compatibility key.
- Future artifact is rejected by `calibration_as_of`.
- Provisional artifact returns exact neutral odds.
- Quality and reliability only discount raw LLR.
- LLR cap is applied.
- `odds_multiplier == exp(log_likelihood_ratio)` within tolerance.
- Covered/uncovered population reports are generated.

### Leakage tests

Implement every required fixture in the leakage section and compare canonical
serialized findings byte-for-byte where specified.

### Contract and resilience tests

- Finding validates against the shared `EvidenceFinding` schema.
- All four statuses validate.
- All calibration states validate.
- `metrics`, `events`, `drivers`, `contradictions`, and `missing` are always
  present.
- Null metrics serialize as JSON null.
- Disabled module produces no startup or rating failure.
- Missing package/adapter produces no startup or rating failure.
- Registry accepts zero evidence modules.
- Rating with this module disabled equals rating from the same other findings.
- Removing the module cannot alter setup generation.
- Evaluation performs no network calls.

### Integration tests

- Reviewed provider fixtures normalize into canonical tables.
- Historical setup replay selects the expected mapping, event revision, supply
  denominator, emission intervals, and flow buckets.
- Feature snapshot hash is stable across process restarts.
- Persisted finding round-trips without semantic change.
- API returns the same persisted finding used by the rating engine.
- Collector health failure does not block evidence API responses.
- A source cohort migration leaves old findings readable.

### UI tests

- Full, partial, unavailable, error, stale, and provisional cards render.
- Coarse event timing renders a date window, not a false countdown.
- Missing schedule does not display `0% unlock`.
- Missing flow does not display zero netflow.
- Odds impact shows `x1.00` with a neutral reason when uncalibrated.
- Exchange inflow copy says "inflow" or "sell availability proxy," not "sold."
- Unlock copy says "release" or "potentially transferable," not "dump."
- Confidence remains separate from final failure probability.
- Screen-reader text includes state, amount, timing precision, and status.

## UI and explanation requirements

Card title:

```text
Token Supply Pressure
```

Example primary presentation:

```text
Acute supply pressure
3.0% unlock within 7d · strong exchange net inflow
Odds impact: x1.28
Confidence: 69%
```

### Required visible content

Show:

- Joint pressure state.
- Status and feature mode.
- Decision-time circulating supply and as-of timestamp.
- Next material event amount and percentage of circulating supply.
- Event time or event window with precision.
- Seven- and 30-day upcoming release ratios when available.
- Seven- or 30-day net issuance and annualized rate when valid.
- One- and seven-day exchange netflow ratios when available.
- Exchange-flow direction and baseline deviation.
- Supply, schedule, emission, and flow freshness separately.
- Mapping confidence.
- Exchange-label and transfer coverage.
- Provider/source cohort in details.
- Calibration status, sample size, effective sample size, and odds impact.
- Drivers, contradictions, and missing inputs.

Do not reduce the card to a red/green "unlock risk" badge.

### UI/API field mapping

| UI element | Finding field(s) | Display rule |
| --- | --- | --- |
| Evidence label | `verdict`, `metrics.pressure_state` | Versioned human label |
| Status | `status`, `feature_mask` | Full, partial, unavailable, error |
| Circulating supply | `metrics.circulating_supply`, `metrics.circulating_supply_as_of` | Compact units plus timestamp |
| Next release | `events[0]`, next-unlock metrics | Amount and percent of circulating |
| Event timing | window and precision fields | Exact timestamp only when source is exact |
| Upcoming supply | 7d/30d unlock ratios | Percentage; null is unavailable |
| Emission | net issuance and annualized rate | Label scheduled versus realized |
| Exchange flow | 1d/7d netflow and z-score | Signed percentage and direction |
| Flow coverage | label/entity/transfer metrics | Warning below thresholds |
| Odds impact | `odds_multiplier`, `log_likelihood_ratio` | Show x1.00 and reason when neutral |
| Confidence | `confidence` | Separate from engine probability |
| Calibration | status, raw/effective samples | Include walk-forward label |
| Drivers | `drivers[]` | Up to three |
| Contradictions | `contradictions[]` | Up to two |
| Missing | `missing[]` | Human labels backed by codes |
| Freshness | family stale seconds | Separate family timestamps |
| Provenance | `source`, `asset_mapping`, version fields | Details/debug panel |

### Event timeline

An optional timeline may show:

- Recent realized releases.
- Current evaluation cutoff.
- Upcoming scheduled event windows.
- Emission-rate intervals.

Requirements:

- Use the frozen feature snapshot.
- Render uncertainty as a span, not a point.
- Distinguish scheduled from realized.
- Distinguish amount confidence from timing precision.
- Do not fetch a provider's current schedule for a historical card.
- Bound the timeline to a configured historical and future horizon.

### Exchange-flow chart

An optional chart may show finalized flow buckets:

- Inflow above zero.
- Outflow below zero or as a separate series.
- Netflow overlay.
- Label-coverage warnings.
- Evaluation cutoff.

The chart must exclude post-cutoff data in decision view. A separately labeled
post-outcome review mode may show later data but must not alter the persisted
finding.

### Explanation copy

Failure-supporting example:

> A confirmed release equal to 3.0% of decision-time circulating supply is due
> during June 27 UTC. Exchange net inflow is also elevated, increasing the
> amount of token inventory potentially available near exchanges.

Contradictory example:

> A recent release has not been accompanied by net exchange inflow; seven-day
> flow is negative and no other material event is known within 30 days.

Unavailable example:

```text
Token Supply Pressure
Unavailable · neutral odds (x1.00)
Reason: No point-in-time token mapping is available.
```

Provisional example:

```text
Observed supply pressure; not included in probability because this exact
provider and feature mode lacks sufficient walk-forward calibration.
```

### Language constraints

The UI must not say:

```text
insiders will dump
tokens were sold
unlock guarantees dilution
exchange inflow guarantees selling
no unlocks
```

unless the underlying field proves the exact statement. Prefer:

```text
scheduled release
potentially transferable supply
net issuance
exchange inflow
sell-availability proxy
no material known release under current coverage
```

### Accessibility and formatting

- Do not rely on color alone.
- Include signed values and text labels.
- Use one or two decimals for percentages according to magnitude.
- Use two decimals for odds multipliers.
- Show UTC explicitly for exact timestamps.
- Show date ranges for coarse timing.
- Expose tooltips explaining circulating-supply denominator and flow caveats.
- Do not round before scoring, persistence, calibration lookup, or hashing.
- Keep final engine failure probability outside the module card header unless
  clearly labeled as the combined engine result.

## Implementation recommendations

### Recommended files

```text
src/qualla/evidence/modules/token_supply_pressure.py
src/qualla/evidence/features/supply_pressure.py
src/qualla/evidence/features/supply_event_timing.py
src/qualla/evidence/features/exchange_flows.py
src/qualla/evidence/calibration/supply_pressure.py
src/qualla/evidence/storage/supply_pressure.py

src/qualla/external_supply/contracts.py
src/qualla/external_supply/identity.py
src/qualla/external_supply/reconciliation.py
src/qualla/external_supply/collectors.py
src/qualla/external_supply/adapters/base.py
src/qualla/external_supply/adapters/<provider>.py

tests/evidence/modules/test_token_supply_pressure.py
tests/evidence/modules/test_supply_pressure_missing_data.py
tests/evidence/modules/test_supply_pressure_states.py
tests/evidence/modules/test_supply_pressure_leakage.py
tests/evidence/features/test_supply_event_timing.py
tests/evidence/features/test_supply_normalization.py
tests/evidence/features/test_exchange_flows.py
tests/evidence/calibration/test_supply_pressure_calibration.py
tests/external_supply/test_adapter_contract.py
tests/external_supply/test_reconciliation.py
tests/evidence/integration/test_supply_pressure_fixtures.py
```

Likely shared files to extend during integration:

```text
src/qualla/evidence/contracts.py
src/qualla/evidence/registry.py
src/qualla/evidence/rating.py
src/qualla/evidence/api.py
src/qualla/evidence/storage.py
src/qualla/ui_server.py
src/qualla/ui_static/app.js
src/qualla/ui_static/styles.css
src/qualla/storage.py
```

These are recommendations, not authorization to duplicate existing clients,
storage abstractions, or shared evidence contracts.

### Repository-specific guidance

- Keep all provider packages optional imports.
- Do not add provider credentials to the required application configuration.
- Do not modify `src/qualla/hyperliquid.py` to call supply providers.
- Keep collector scheduling separate from Hyperliquid collection.
- Extend shared storage additively or place this module behind an evidence
  repository.
- Preserve existing CSV, scanner, backtest, and UI behavior when evidence is
  disabled.
- Do not calculate production supply evidence in `src/qualla/ui_server.py`.
  The UI server should serialize persisted findings.
- Do not use `data/raw/market_caps_latest.csv` as a historical circulating
  supply source. A current-only file cannot support point-in-time evaluation.
- Keep final probability and correlation-group combination in the shared
  rating engine.

### Recommended typed models

```python
@dataclass(frozen=True)
class TokenIdentity:
    asset_id: str
    chain_id: str | None
    contract_address: str | None
    native_asset_id: str | None
    unit_multiplier: Decimal
    mapping_kind: str
    mapping_confidence: float
    mapping_id: str


@dataclass(frozen=True)
class CanonicalSupplyEvent:
    event_revision_id: str
    canonical_event_id: str
    asset_id: str
    event_kind: str
    event_status: str
    amount_tokens: Decimal | None
    amount_lower_tokens: Decimal | None
    amount_upper_tokens: Decimal | None
    event_time_start: datetime
    event_time_end: datetime
    time_precision: str
    time_semantics: str
    known_at: datetime
    schedule_confidence: float
    amount_confidence: float
    circulation_effect: str


@dataclass(frozen=True)
class CirculatingSupplyPoint:
    asset_id: str
    supply_time: datetime
    known_at: datetime
    circulating_supply: Decimal
    supply_definition: str
    supply_method: str
    provider_id: str
    confidence: float


@dataclass(frozen=True)
class ExchangeFlowBucket:
    asset_id: str
    bucket_start: datetime
    bucket_end: datetime
    known_at: datetime
    inflow_tokens: Decimal
    outflow_tokens: Decimal
    netflow_tokens: Decimal
    label_coverage: float
    transfer_coverage: float
    flow_method: str
    is_final: bool
```

### Recommended pure functions

```python
def resolve_token_identity(
    instrument: str,
    dex: str,
    valid_at: datetime,
    known_at: datetime,
    mapping_policy_version: str,
) -> TokenIdentity | None:
    ...


def select_circulating_supply(
    snapshots: Sequence[CanonicalSupplySnapshot],
    evaluation_at: datetime,
    policy: SupplyPolicy,
) -> CirculatingSupplySelection:
    ...


def allocate_event_to_horizon(
    event: CanonicalSupplyEvent,
    evaluation_at: datetime,
    horizon: timedelta,
    policy: EventTimingPolicy,
) -> Decimal:
    ...


def aggregate_emissions(
    observations: Sequence[CanonicalEmissionObservation],
    window_start: datetime,
    window_end: datetime,
) -> EmissionAggregate:
    ...


def aggregate_exchange_flows(
    buckets: Sequence[ExchangeFlowBucket],
    window_start: datetime,
    window_end: datetime,
    policy: FlowPolicy,
) -> ExchangeFlowAggregate:
    ...


def build_supply_pressure_features(
    identity: TokenIdentity,
    supply: CirculatingSupplySelection,
    events: Sequence[CanonicalSupplyEvent],
    emissions: Sequence[CanonicalEmissionObservation],
    flows: Sequence[ExchangeFlowBucket],
    context: SupplyFeatureContext,
) -> SupplyPressureFeatures:
    ...
```

Pure functions accept already-cut-off data. Network, database, environment,
credential, and wall-clock access remain outside formula code.

### Recommended module interface

```python
class TokenSupplyPressureModule:
    module_id = "external.token_supply_pressure.v1"
    correlation_group = "supply"

    def evaluate(
        self,
        context: EvidenceContext,
    ) -> EvidenceFinding:
        ...
```

Minimum context:

```python
context.setup_id
context.symbol
context.dex
context.evaluation_at
context.strategy_id
context.outcome_definition
context.calibration_as_of
context.token_identity_repository
context.supply_repository
context.calibration_repository
```

Repositories may be absent. Absence returns an unavailable or omitted module
under the shared registry contract.

### Recommended configuration

```yaml
evidence:
  modules:
    token_supply_pressure:
      enabled: false
      module_version: "1.0.0"
      feature_version: "1.0.0"
      correlation_group: supply

      identity:
        mapping_policy_version: hl-token-identity-v1
        minimum_mapping_confidence: 0.90
        allow_wrapped_one_to_one: true
        allow_synthetic_or_index: false
        allow_rebase_assets: false

      sources:
        source_cohort_version: supply-cohort-v1
        knowledge_time_policy_version: historical-as-known-v1
        allow_offline_reviewed_imports: true
        require_raw_payload_hash: true

      supply:
        policy_version: circulating-asof-v1
        allowed_methods:
          - reported
          - onchain_derived
        maximum_age_hours: 72
        soft_stale_hours: 24
        disagreement_warning_fraction: 0.05
        disagreement_hard_fraction: 0.15
        maximum_scale_jump_fraction: 0.50

      events:
        timing_policy_version: bounded-window-v1
        horizons_days: [1, 3, 7, 14, 30, 90]
        include_announced_in_score: false
        include_unknown_timing_in_score: false
        maximum_events_in_finding: 5
        dedup_amount_tolerance_fraction: 0.05
        dedup_window_overlap_minimum: 0.50

      emissions:
        realized_enabled: true
        scheduled_enabled: false
        minimum_coverage: 0.80
        minimum_annualization_days: 7

      exchange_flows:
        enabled: false
        flow_policy_version: exchange-boundary-v1
        included_entity_types:
          - centralized_exchange
        minimum_label_coverage: 0.70
        minimum_transfer_coverage: 0.90
        minimum_chain_finality: 1.0
        exclude_internal_transfers: true
        exclude_bridge_flows: true
        exclude_mint_burn_flows: true
        hourly_soft_stale_seconds: 7200
        hourly_hard_stale_seconds: 21600

      scoring:
        minimum_family_quality: 0.60
        minimum_overall_quality: 0.55
        maximum_log_likelihood_impact: 0.60

      calibration:
        minimum_raw_samples: 250
        minimum_effective_samples: 120
        minimum_unique_assets: 30
        minimum_event_clusters: 30
        minimum_walk_forward_folds: 4
```

The module should default to disabled because external credentials, licensing,
coverage, and historical point-in-time quality cannot be assumed.

Every setting that changes source inclusion, identity, denominator, event
timing, label semantics, feature masks, or scoring requires a version and
calibration compatibility review.

### Capability registration

```python
registry.register(
    module_id="external.token_supply_pressure.v1",
    factory=TokenSupplyPressureModule,
    correlation_group="supply",
    required_capabilities={
        "setup_evaluation_context",
    },
    optional_capabilities={
        "token_identity_mapping",
        "circulating_supply_snapshots",
        "token_supply_events",
        "token_emission_observations",
        "exchange_flow_buckets",
        "supply_pressure_calibration",
    },
)
```

The only required capability is the ordinary setup evaluation context. Missing
external capabilities do not prevent engine construction.

### API exposure

Expose through the shared endpoint:

```http
GET /api/evidence/{setup_id}
```

Optional diagnostic endpoint:

```http
GET /api/evidence/{setup_id}/modules/external.token_supply_pressure.v1
```

Optional event timeline:

```http
GET /api/evidence/{setup_id}/modules/external.token_supply_pressure.v1/events
```

Optional frozen flow chart:

```http
GET /api/evidence/{setup_id}/modules/external.token_supply_pressure.v1/flows
```

Collector health:

```http
GET /api/evidence/health/token-supply
```

Health may expose:

- Provider configuration presence without secrets.
- Latest successful observation by dataset.
- Latest failure class.
- Row counts.
- Staleness.
- Parser/schema fingerprint changes.
- Reconciliation conflicts.
- Chain/indexer lag.

It must not calculate setup odds.

### Performance recommendations

- Persist raw payloads by content hash where licensing permits.
- Normalize decimals once at ingestion.
- Materialize nonoverlapping daily/hourly emission and flow buckets.
- Index canonical rows by `(asset_id, economic_time, known_at)`.
- Index event revisions by `(asset_id, canonical_event_id, known_at)`.
- Precompute event-window overlap coefficients for common horizons.
- Cache only immutable, version-keyed feature snapshots.
- Bound finding event summaries while retaining full references in storage.
- Hash ordered source IDs rather than embedding raw transfers in feature
  snapshots.
- Reconcile incrementally but preserve a straightforward reference
  implementation for golden equivalence tests.

Performance optimizations must preserve exact output equivalence.

### Security and licensing

- Provider credentials come from optional secret configuration and never enter
  findings, logs, hashes, or UI payloads.
- Raw licensed provider payloads must not be exposed through public APIs unless
  permitted.
- Persist normalized facts and provenance according to provider terms.
- Sanitize provider error bodies before logging.
- Rate limits are collector concerns and never trigger synchronous retries from
  evaluation.
- Do not execute provider-supplied scripts or HTML.
- Treat reviewed offline imports as untrusted data requiring schema validation.

## Operational requirements

Operators need explicit commands or jobs for:

```text
validate token identity mappings
collect or import supply snapshots
collect or import unlock schedules
collect or import emissions
collect or derive exchange flows
refresh exchange address labels
inspect provider and schema health
inspect event reconciliation conflicts
inspect supply-definition disagreement
repair or quarantine chain reorg buckets
build immutable feature snapshots
run point-in-time coverage reports
run walk-forward calibration
publish or roll back calibration artifacts
verify module health
```

Every historical rebuild requires explicit:

```text
mapping_policy_version
source_cohort_version
knowledge_time_policy_version
supply_policy_version
event_timing_policy_version
flow_policy_version
feature_version
```

There must be no unversioned "recompute latest and overwrite history" command.

Publishing a calibration artifact should require:

```text
artifact hash
all compatibility versions
training cutoff
provider cohort manifest
coverage report
walk-forward report
cluster definitions
release approval and timestamp
```

Rolling back calibration changes odds mapping, not raw provider rows or
historical feature snapshots.

## Optional Lego-module contract

Behavior:

- If disabled, the registry does not instantiate the module.
- If the module package is absent, the engine continues normally.
- If no provider is configured, the collector is not started.
- If external repositories are absent, the module returns unavailable or is
  omitted according to the shared registry policy.
- If one family is absent, a supported partial mode may run.
- If the exact partial mode lacks calibration, odds remain neutral.
- Import, construction, collection, parsing, and evaluation failures are
  isolated.
- No Hyperliquid-native module imports this module's implementation details.
- No setup generator depends on this module.
- The rating engine accepts zero, one, or many findings and always produces a
  result.
- Adding or removing this module cannot alter unrelated evidence findings.

## Acceptance criteria

The module is ready for integration when:

- It is disabled by default and the entire application works without it.
- Evaluation performs no external network or chain calls.
- Hyperliquid instruments resolve through bitemporal canonical token mappings.
- Ambiguous, synthetic, migrated, or unit-incompatible mappings degrade
  safely.
- Provider adapters emit provider-neutral immutable schemas.
- Schedule event time, knowledge time, precision, status, and revisions remain
  distinct.
- Coarse event timing never becomes a false exact timestamp.
- Circulating-supply normalization uses a point-in-time eligible denominator.
- Total, maximum, and fully diluted supply never substitute for circulating
  supply.
- Unlocks, emissions, circulating changes, and exchange flows remain distinct
  economic stages.
- Cross-provider and parent/child duplicates are not double counted.
- Exchange flow excludes internal and bridge transfers under explicit policy.
- Missing is never interpreted as zero.
- Full and partial feature masks cannot share incompatible calibration.
- Available, partial, unavailable, and error findings validate against the
  shared contract.
- Missing, stale, failed, provisional, and unsupported modes contribute
  neutral odds.
- Historical findings are unchanged when future schedules, labels, transfers,
  supplies, outcomes, or calibration artifacts are appended.
- Walk-forward calibration uses purging, embargo, shrinkage, coverage analysis,
  and event/asset clustering.
- The module produces one supply-group LLR rather than independent unlock,
  emission, and flow odds.
- The UI explains timing precision, denominator, source mode, coverage,
  caveats, drivers, contradictions, calibration, and neutral reasons.
- Existing scanner, backtest, CLI, API, and UI behavior is unchanged when the
  module is disabled, unconfigured, or unavailable.

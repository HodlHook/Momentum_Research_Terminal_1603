# Evidence Engine Architecture

## Status and authority

This document freezes the shared integration contract for evidence-engine
contract major version `v1`.

The module specifications continue to own module-specific collection,
feature, scoring, missing-data, and calibration details. This document owns
the shared Python contracts, canonical enums, rating math, correlation policy,
registry behavior, version compatibility, persistence boundaries, CLI/API
boundaries, and repository file layout. When a module specification uses a
different shared field name or verdict synonym, this document takes
precedence.

The evidence engine is optional. With evidence disabled, absent, unavailable,
stale, or broken, existing setup detection, scans, backtests, reports, and UI
behavior remain unchanged.

## Architectural invariants

1. Setup detection and `setup_score` remain upstream inputs. Evidence cannot
   create, reject, mutate, rank, enter, size, stop, or exit a setup.
2. A production evaluation performs no network I/O and does not start
   collectors, backfills, migrations, or calibration jobs.
3. Collectors, normalized storage, feature snapshots, calibration, module
   evaluation, rating, and presentation are separate layers.
4. Every enabled and applicable registry entry yields exactly one
   `EvidenceFinding`, including missing-capability, import, construction, and
   evaluation failures.
5. Disabled or inapplicable modules are not instantiated and are not counted
   as eligible checks.
6. Missing, unavailable, error, unsupported, stale-calibration, and
   provisional findings contribute exactly neutral odds.
7. Historical inputs and feature snapshots are bounded by
   `evaluation_at`; live-as-known inputs are additionally bounded by
   `feature_freeze_at`.
8. Feature snapshots and published calibration artifacts are immutable.
   Corrections create a new revision or semantic version.
9. Quality and reliability attenuation is applied exactly once by shared
   finding finalization. Modules expose the unadjusted calibrated LLR.
10. Module caps are applied before correlation-group caps. Group caps are
    applied before the global evidence cap.
11. Probability and confidence are different outputs. Confidence never enters
    log odds.
12. The final rating remains available from the calibrated strategy base rate
    even when zero modules contribute.

## Layer boundaries

```text
existing setup detector / backtest
    -> SetupEvidenceAdapter
    -> immutable EvidenceContext
    -> deterministic registry execution
    -> one EvidenceFinding per enabled/applicable module
    -> shared finding finalization
    -> correlation-group combiner
    -> EvidenceRating
    -> persisted JSON
    -> CLI / read-only HTTP API / UI
```

Collectors write normalized point-in-time data independently:

```text
Hyperliquid and optional external collectors
    -> validation, deduplication, coverage and gap ledgers
    -> normalized operational storage
    -> immutable feature snapshot builders
    -> calibration datasets and artifacts
```

Formula code receives already-cut-off data and must not read the clock,
environment, network, or mutable global state.

## Canonical Python contracts

The contracts live in `src/qualla/evidence/contracts.py`. They use frozen
dataclasses, UTC-aware `datetime`, `Decimal` at identity/persistence
boundaries, tuples instead of mutable lists, and read-only mappings.

Python 3.10 compatibility is required.

### Shared enums

```python
from enum import Enum


class FindingStatus(str, Enum):
    AVAILABLE = "available"
    PARTIAL = "partial"
    UNAVAILABLE = "unavailable"
    ERROR = "error"


class EvidenceVerdict(str, Enum):
    BOUNCE_FAILURE = "bounce_failure"
    HOLD_OR_PUMP = "hold_or_pump"
    NEUTRAL = "neutral"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"


class CalibrationStatus(str, Enum):
    WALK_FORWARD_CALIBRATED = "walk_forward_calibrated"
    PROVISIONAL = "provisional"
    STALE_CALIBRATION = "stale_calibration"
    UNSUPPORTED_FEATURE_MASK = "unsupported_feature_mask"
    NOT_APPLICABLE = "not_applicable"


class DataMode(str, Enum):
    LIVE_AS_KNOWN = "live_as_known"
    EVENT_TIME_COMPLETE = "event_time_complete"
    RECONCILED_RESEARCH = "reconciled_research"


class RatingStatus(str, Enum):
    AVAILABLE = "available"
    UNAVAILABLE = "unavailable"
    ERROR = "error"


class ProbabilityMode(str, Enum):
    EVIDENCE_ADJUSTED = "evidence_adjusted"
    BASE_ONLY = "base_only"
    PROVISIONAL = "provisional"
    NOT_AVAILABLE = "not_available"
```

Module-specific states such as `hold_or_squeeze`, `hold_or_extend`,
`holding_strength`, `confirmed_laggard`, or `failed_reclaim` belong in
`metrics`, not in the canonical verdict enum. Their canonical verdict is
`hold_or_pump`.

Verdict rules are:

```text
status in {unavailable, error}                         -> insufficient_evidence
failure_score >= +0.20                                -> bounce_failure
failure_score <= -0.20                                -> hold_or_pump
otherwise                                             -> neutral
```

Modules may use stronger presentational thresholds for labels, but serialized
verdicts follow this rule.

### Repository protocols

`EvidenceContext` contains interfaces, not concrete pandas frames for every
possible input. Protocol methods must enforce cutoffs in their query
signatures.

```python
class MarketDataRepository(Protocol):
    def candles(self, query: CandleQuery) -> CandleSlice: ...
    def trades(self, query: TradeQuery) -> TradeSlice: ...
    def price_buckets(self, query: PriceBucketQuery) -> PriceBucketSlice: ...
    def asset_contexts(self, query: AssetContextQuery) -> AssetContextSlice: ...
    def funding(self, query: FundingQuery) -> FundingSlice: ...
    def oi_caps(self, query: OiCapQuery) -> OiCapSlice: ...


class InstrumentRepository(Protocol):
    def resolve(self, query: InstrumentQuery) -> InstrumentIdentity | None: ...
    def snapshot(self, query: InstrumentSnapshotQuery) -> InstrumentSnapshotSlice: ...


class TaxonomyRepository(Protocol):
    def membership(self, query: TaxonomyQuery) -> SectorMembership | None: ...
    def peers(self, query: SectorPeerQuery) -> PeerCohort: ...


class CalibrationRepository(Protocol):
    def base_rate(self, query: BaseRateQuery) -> BaseRateArtifact | None: ...
    def module_artifact(self, query: CalibrationQuery) -> CalibrationArtifact | None: ...


class CollectorHealthRepository(Protocol):
    def capabilities(self, at: datetime) -> frozenset[str]: ...
    def health(self, source_id: str, at: datetime) -> SourceHealth | None: ...
```

All returned slices include source identity, coverage, gap information,
parser/source versions, the applied event-time cutoff, and the applied
availability-time cutoff. Repositories never silently forward-fill or switch
sources.

### `EvidenceContext`

```python
@dataclass(frozen=True)
class EvidenceContext:
    schema_version: str

    setup_id: str
    strategy_id: str
    strategy_version: str
    setup_side: Literal["long", "short"]
    setup_score: float | None

    symbol: str
    underlying_id: str | None
    venue: str
    dex: str

    setup_interval: str
    analysis_interval: str | None
    market_regime: str

    evaluation_at: datetime
    feature_freeze_at: datetime
    calibration_as_of: datetime
    data_mode: DataMode

    decline_start_at: datetime | None
    bounce_start_at: datetime | None
    bounce_anchor_price: Decimal | None
    bounce_anchor_kind: str | None

    break_level: Decimal | None
    break_level_known_at: datetime | None
    structure_anchors: tuple["StructureAnchorRef", ...]

    outcome_version: str
    outcome_definition: "OutcomeDefinition"

    capabilities: frozenset[str]
    market_data: MarketDataRepository
    instruments: InstrumentRepository
    taxonomy: TaxonomyRepository | None
    calibrations: CalibrationRepository
    collector_health: CollectorHealthRepository | None

    metadata: Mapping[str, JSONValue]
```

Context rules:

- `schema_version` is `evidence-context/v1`.
- All datetimes are timezone-aware UTC. Naive datetimes are rejected.
- `feature_freeze_at >= evaluation_at`. In historical
  `event_time_complete` mode they may be equal.
- `calibration_as_of <= feature_freeze_at`.
- When both boundaries exist:
  `decline_start_at < bounce_start_at <= evaluation_at`.
- Repositories may return only rows with event/close/known time at or before
  `evaluation_at`.
- In `live_as_known`, contributing rows additionally satisfy
  `available_at <= feature_freeze_at`.
- A module may use only context fields and repository methods declared by its
  registry descriptor.
- `metadata` is explanatory only. Undeclared metadata keys cannot affect a
  feature or calibration selection.

The initial `LateBearCandidate` adapter maps:

```text
symbol                 <- candidate.coin
setup_side             <- "short"
evaluation_at          <- candidate.signal_time
bounce_start_at        <- candidate.local_low_time
bounce_anchor_price    <- candidate.local_low
bounce_anchor_kind     <- "setup_low"
break_level            <- candidate.clean_trigger when semantically applicable
setup_score            <- candidate.setup_score
```

The adapter, not an evidence module, owns those mappings and their version.
`pullback_high` and `pullback_high_time` are diagnostics and must not replace
an as-of feature calculation.

### `EvidenceFinding`

```python
@dataclass(frozen=True)
class EvidenceFinding:
    schema_version: str

    module_id: str
    module_name: str
    correlation_group: str
    status: FindingStatus

    evaluated_at: datetime
    subject: str
    verdict: EvidenceVerdict
    failure_score: float

    calibration_status: CalibrationStatus
    reliability: float
    freshness: float
    confidence: float

    raw_log_likelihood_ratio: float
    log_likelihood_ratio: float
    odds_multiplier: float

    sample_size: int
    effective_sample_size: float

    source: Mapping[str, JSONValue]
    window: Mapping[str, JSONValue]
    metrics: Mapping[str, JSONValue]
    data_quality: Mapping[str, JSONValue]

    summary: str
    drivers: tuple[str, ...]
    contradictions: tuple[str, ...]
    missing: tuple[str, ...]

    module_version: str
    feature_version: str
    feature_mask: str
    calibration_version: str | None
    versions: Mapping[str, str]

    snapshot_id: str | None
    input_hash: str | None
    error_code: str | None
    trace_id: str | None
```

Finding rules:

- `schema_version` is `evidence-finding/v1`.
- `failure_score`, `reliability`, `freshness`, and `confidence` are finite.
- `failure_score` is clamped to `[-1, 1]`; quality fields are clamped to
  `[0, 1]`.
- `data_quality` always contains a top-level numeric `score` in `[0, 1]`.
- Missing metrics are JSON `null`, never fabricated zeroes.
- `drivers`, `contradictions`, and `missing` are always present.
- `raw_log_likelihood_ratio` is the matching artifact's unadjusted,
  base-rate-relative LLR before data/freshness/reliability attenuation.
- `log_likelihood_ratio` is the shared-policy, module-capped effective LLR.
- `odds_multiplier` is recomputed as
  `exp(log_likelihood_ratio)` and is never trusted from module input.
- `sample_size` and `effective_sample_size` are zero without a matching
  calibration.
- `unavailable` and `error` findings have `failure_score = 0`,
  `confidence = 0`, effective LLR `0`, and odds multiplier `1`.
- An `error` finding exposes a stable `error_code` and opaque `trace_id`, not a
  stack trace or raw source payload.
- A provisional finding may have a directional score and verdict, but its
  effective LLR is zero.
- `source`, `window`, `metrics`, and module-specific version keys remain open
  JSON objects so modules do not force unrelated fields into the shared
  dataclass.

Shared finding finalization computes:

```text
q = data_quality["score"]

contribution_allowed =
    status in {available, partial}
    and calibration_status == walk_forward_calibrated
    and calibration artifact is compatible and released

if contribution_allowed:
    effective_llr =
        clamp(
            raw_log_likelihood_ratio * q * freshness * reliability,
            -module_cap,
            +module_cap
        )
else:
    effective_llr = 0

if status in {unavailable, error}:
    finding_confidence = 0
elif calibration_status == walk_forward_calibrated:
    finding_confidence = clamp(q * freshness * reliability, 0, 1)
elif calibration_status == provisional:
    finding_confidence = clamp(q * freshness * 0.50, 0, 0.50)
else:
    finding_confidence = 0
```

Confidence does not attenuate odds separately; its components already appear
in the effective-LLR formula.

### Module protocol

```python
@runtime_checkable
class EvidenceModule(Protocol):
    module_id: ClassVar[str]
    module_version: ClassVar[str]

    def evaluate(self, context: EvidenceContext) -> EvidenceFinding:
        ...
```

Modules are stateless evaluators. Constructor arguments may contain immutable
configuration and repository facades, but not an HTTP client, WebSocket,
mutable clock, or background worker.

An implementation must:

1. Validate context and declared capabilities.
2. Read already-persisted data with explicit cutoffs.
3. Produce or load one immutable feature snapshot.
4. Select an exact compatible calibration artifact.
5. Return one finding through the shared finalization function.

It must not import another module implementation or return multiple additive
findings for internal feature families.

### `EvidenceRating`

```python
@dataclass(frozen=True)
class EvidenceRating:
    schema_version: str
    rating_id: str

    setup_id: str
    strategy_id: str
    strategy_version: str
    subject: str
    evaluated_at: datetime

    status: RatingStatus
    probability_mode: ProbabilityMode
    verdict: EvidenceVerdict

    base_failure_probability: float | None
    failure_probability: float | None
    base_log_odds: float | None
    evidence_log_likelihood_ratio: float
    final_log_odds: float | None

    confidence: int

    checks_eligible: int
    checks_available: int
    checks_calibrated: int
    checks_contributing: int

    group_adjustments: Mapping[str, float]
    findings: tuple[EvidenceFinding, ...]

    expected_r: float | None
    probability_3r: float | None
    stop_first_probability: float | None

    base_calibration_version: str | None
    base_calibration_reliability: float
    rating_policy_version: str
    registry_version: str
    outcome_version: str

    summary: str
    missing: tuple[str, ...]
    created_at: datetime
```

`expected_r`, `probability_3r`, and `stop_first_probability` come only from a
separately released central outcome model with matching strategy and outcome
versions. They are never inferred from `failure_probability`.

## Registry behavior

The registry lives in `src/qualla/evidence/registry.py` and contains explicit
`ModuleDescriptor` records:

```python
@dataclass(frozen=True)
class ModuleDescriptor:
    module_id: str
    module_name: str
    import_path: str
    factory_name: str
    correlation_group: str
    required_capabilities: frozenset[str]
    optional_capabilities: frozenset[str]
    default_enabled: bool
    module_cap: float
    priority: int
    applicable_sides: frozenset[str]
    applicable_venues: frozenset[str]
```

Registry rules:

- Built-ins are registered explicitly. Version 1 does not scan arbitrary
  Python entry points or import every file in a package.
- Imports and construction are lazy and occur only for enabled, applicable
  descriptors.
- Descriptor order is deterministic: `(priority, module_id)`.
- Duplicate `module_id` is a registry configuration error.
- Unknown configured module IDs are an evidence-boundary configuration error;
  they do not break legacy commands that do not initialize evidence.
- A disabled descriptor is omitted from findings and eligible-check counts.
- An enabled but inapplicable descriptor is omitted and recorded in registry
  diagnostics.
- Missing required capabilities produce a synthetic `unavailable` finding
  listing `capability:<name>` reason codes.
- Missing optional capabilities are passed to the module so it can select a
  separately versioned lower-information mode.
- Import or construction failure produces a synthetic `error` finding.
- Evaluation exceptions are caught per module and produce a synthetic `error`
  finding. Later modules still run.
- Exactly one finding is returned for each enabled and applicable descriptor.
- Registry execution is sequential in v1 for deterministic behavior. Future
  parallel execution may be added only if canonical output ordering and
  repository snapshot isolation remain identical.
- The registry never creates storage tables or starts collectors.

Current built-in descriptors:

| Module ID | Correlation group | Module cap |
| --- | --- | ---: |
| `hyperliquid.relative_strength.v1` | `market-relative` | 0.70 |
| `hyperliquid.trade_flow_cvd.v1` | `venue-flow` | 0.70 |
| `hyperliquid.positioning.v1` | `derivatives-positioning` | 0.70 |
| `hyperliquid.spot_perp_leadership.v1` | `venue-flow` | 0.60 |
| `hyperliquid.bounce_quality.v1` | `price-structure` | 0.60 |
| `hyperliquid.overhead_supply.v1` | `price-structure` | 0.70 |
| `hyperliquid.sector_breadth.v1` | `market-relative` | 0.60 |

Reserved phase-later descriptors are disabled until their specifications and
contracts are implemented:

| Reserved module ID | Correlation group | Module cap |
| --- | --- | ---: |
| `hyperliquid.participation_health.v1` | `participation` | 0.60 |
| `token.supply_pressure.v1` | `supply` | 0.50 |
| `hyperliquid.orderbook_liquidity.v1` | `microstructure` | 0.50 |

## Correlation groups and caps

Correlation policy is `rating-policy-v1`.

| Group | Members in current plan | Group cap |
| --- | --- | ---: |
| `market-relative` | relative strength, sector breadth | 0.80 |
| `venue-flow` | trade flow/CVD, spot-perp leadership | 0.75 |
| `derivatives-positioning` | joint OI/funding/premium positioning | 0.70 |
| `price-structure` | bounce quality, overhead supply | 0.80 |
| `participation` | participation health | 0.60 |
| `supply` | token supply pressure | 0.50 |
| `microstructure` | order-book liquidity/imbalance | 0.50 |

The v1 combiner is deliberately simple and auditable:

```text
module_adjustment_i =
    shared_finalized_finding.log_likelihood_ratio

group_raw_g =
    sum(module_adjustment_i for module i in group g)

group_adjustment_g =
    clamp(group_raw_g, -group_cap_g, +group_cap_g)

total_group_adjustment =
    sum(group_adjustment_g)

evidence_log_likelihood_ratio =
    clamp(total_group_adjustment, -1.50, +1.50)
```

Opposing evidence in one group cancels before the cap. Internal module
components are never submitted as separate adjustments. A future learned
group combiner requires a new rating-policy version and out-of-sample
calibration; it cannot silently replace this sum-and-cap policy.

## Probability calculation

The base probability comes from one released, walk-forward base-rate artifact
matching:

```text
strategy_id
strategy_version
setup_side
outcome_version
data_mode
regime_scope
```

The artifact must be published at or before `calibration_as_of`. A
regime-specific miss may use a global artifact only when the artifact
explicitly declares that fallback. The setup score is not a base probability.

For numerical safety:

```text
p0 = clamp(base_failure_probability, 0.000001, 0.999999)
base_log_odds = ln(p0 / (1 - p0))

final_log_odds =
    base_log_odds + evidence_log_likelihood_ratio

failure_probability =
    1 / (1 + exp(-final_log_odds))
```

Probability modes:

- `evidence_adjusted`: a released base artifact exists and at least one
  calibrated module has a nonzero effective contribution.
- `base_only`: a released base artifact exists, but no module contributes.
  This includes all-missing, all-provisional, all-neutral, and all-disabled
  cases.
- `provisional`: only a non-production research base artifact exists.
  `failure_probability` is `null` in the standard response.
- `not_available`: no compatible base artifact exists.

No provisional module score is combined into the production probability. The
default API and UI do not expose a provisional combined probability. A
research CLI may emit one only under an explicit `--research` flag and must
label it non-production.

The rating verdict compares evidence-adjusted odds with base odds:

```text
evidence_log_likelihood_ratio >= +0.20   -> bounce_failure
evidence_log_likelihood_ratio <= -0.20   -> hold_or_pump
otherwise                               -> neutral
```

When the production probability is unavailable, the verdict is
`insufficient_evidence`.

## Confidence calculation

Confidence describes how much trustworthy, fresh, independently grouped, and
calibrated evidence supports the displayed probability. It is not a success
probability and is not used in probability math.

For every enabled and applicable module:

```text
availability_credit =
    1.00 for available
    0.75 for partial
    0.00 for unavailable or error

data_credit =
    data_quality.score * freshness
    for available or partial, else 0

calibration_credit =
    reliability
    only for walk_forward_calibrated, else 0
```

Aggregate components:

```text
coverage_score =
    sum(availability_credit) / checks_eligible

data_score =
    sum(data_credit) / checks_eligible

calibration_score =
    (
        base_calibration_reliability
        + sum(calibration_credit)
    )
    / (1 + checks_eligible)

available_credit =
    sum(availability_credit)

independent_credit =
    sum(
        min(1, sum(availability_credit for modules in group))
        for each correlation group
    )

independence_score =
    independent_credit / available_credit
    when available_credit > 0, else 0
```

With one or more eligible modules:

```text
confidence_0_to_1 =
    clamp(
        0.25 * base_calibration_reliability
      + 0.20 * coverage_score
      + 0.20 * data_score
      + 0.25 * calibration_score
      + 0.10 * independence_score,
        0,
        1
    )

confidence = round(100 * confidence_0_to_1)
```

With zero enabled/applicable modules:

```text
confidence = round(100 * base_calibration_reliability)
```

If no production base artifact exists, rating confidence is `0`. Module cards
may still show their own capped provisional finding confidence.

The rating exposes:

```text
checks_eligible
checks_available       status is available or partial
checks_calibrated      available/partial and walk-forward calibrated
checks_contributing    effective LLR is nonzero
```

## Calibration and provisional rules

A module artifact may affect production odds only when:

1. Its predictions used for release are chronological and out of sample.
2. Overlapping outcome windows are purged and the declared embargo is applied.
3. Required raw/effective sample, fold, monotonicity, stability, and
   calibration gates in the module specification pass.
4. Its publication status is `production`.
5. It is not revoked.
6. `published_at <= calibration_as_of`.
7. Every declared compatibility dimension matches exactly.

Compatibility dimensions include, when applicable:

```text
contract major
module_id and module_version
feature_version and feature_mask
normalizer_version
source_version and source_mode
aggregate/parser/mapping versions
benchmark/breadth/taxonomy/universe versions
anchor/profile/level/state policy versions
strategy_id and strategy_version
setup side and analysis interval
outcome_version
data_mode
instrument/dex scope
regime scope
```

There is no implicit cross-mode, cross-source, cross-interval, or partial-mask
fallback. Artifact lookup chooses the newest `published_at` among exact
compatible production artifacts. More than one artifact with the same
compatibility key and publication time is an integrity error.

The following states are neutral:

- no artifact;
- provisional artifact;
- stale artifact;
- unsupported feature mask;
- version mismatch;
- artifact published after `calibration_as_of`;
- revoked artifact;
- failed release gate.

Rolling back changes the active artifact pointer. It never rewrites historical
features, findings, or ratings.

## Versioning

Version fields have distinct meanings:

| Field | Meaning |
| --- | --- |
| `schema_version` | Serialized context/finding/rating shape |
| `module_id` | Stable registry identity with contract major suffix |
| `module_version` | Evaluator implementation semantics |
| `feature_version` | Formula, feature order, and score-affecting configuration |
| `feature_mask` | Exact scored family/input availability mode |
| `source_version` | Source and normalization semantics |
| `normalizer_version` | Training-fitted transforms |
| `calibration_version` | Immutable published artifact ID |
| `outcome_version` | Target/stop/expiry/cost/collision label definition |
| `strategy_version` | Setup detector and strategy configuration |
| `rating_policy_version` | Module attenuation, caps, group combiner, confidence math |
| `registry_version` | Descriptor set, ordering, and capability declarations |

Rules:

- Breaking shared contract changes create `evidence-*/v2` schemas and `.v2`
  module IDs where needed.
- Formula, sign, window, source-selection, fallback, feature-weight, or
  availability changes require a new `feature_version`.
- Threshold changes that can alter status, score, feature mask, or explanation
  selection are feature-version changes.
- Parser corrections require a new parser/source version and immutable
  corrected rows or partitions.
- Calibration retraining always creates a new `calibration_version`, even when
  feature semantics are unchanged.
- Human copy-only changes do not require a feature version unless deterministic
  serialized summaries are part of golden/invariance tests.
- Database migrations are additive in contract major v1.

Canonical hashes use UTF-8 JSON with sorted keys, UTC `Z` timestamps, no NaN or
Infinity, decimal values serialized as normalized strings at persistence
boundaries, and canonical ordering of all source identities.

## Storage architecture

The existing CSV workflow remains intact:

```text
data/raw/
data/candles/<interval>/*.csv
data/funding/*.csv
```

Evidence code reads those files through a legacy adapter during migration. It
does not change their schema or make evidence a dependency of existing
commands.

### Operational control store

The evidence control plane uses:

```text
data/evidence/evidence.sqlite3
```

SQLite runs with WAL mode, foreign keys enabled, busy timeout, and additive
schema migrations. It is authoritative for:

- source/instrument snapshots;
- funding, OI-cap, collector-session, coverage, gap, conflict, and partition
  manifests;
- one-minute aggregates and bounded candle/context data;
- setup evidence contexts;
- immutable feature-snapshot envelopes;
- calibration artifact metadata and active release pointers;
- canonical findings and ratings;
- registry/evaluation run audit records;
- taxonomy definitions and bitemporal memberships.

Canonical SQLite timestamps are epoch-millisecond integers. JSON/API timestamps
are UTC ISO-8601 strings. Source decimals are persisted as text or fixed
precision, never first converted through binary float.

### High-volume data lake

When trade or L2 collectors are enabled, long-retention raw events live in
append-only partitioned Parquet:

```text
data/evidence/lake/<dataset>/
    source=<source>/
    network=<network>/
    dex=<dex>/
    date=<YYYY-MM-DD>/
    shard=<n>/
```

SQLite stores partition manifests, row counts, min/max event and availability
times, hashes, parser versions, coverage, dedupe/conflict state, and publish
status. Writers create a temporary partition, validate it, then atomically
publish it. Aggregators read only published partitions.

Phase 2 candle-native modules do not require Parquet. Enabling trade/L2
collectors adds the analytical-storage dependency deliberately; it is not
required by the current base package.

### Common immutable tables

Shared tables use generic envelopes while module-specific tables may hold
query-optimized fields:

```text
evidence_contexts
evidence_feature_snapshots
calibration_artifacts
calibration_releases
evidence_findings
evidence_ratings
evidence_group_adjustments
evidence_evaluation_runs
```

Required snapshot identity:

```text
(setup_id, module_id, module_version, feature_version,
 feature_mask, evaluation_at_ms, data_mode, revision)
```

Required rating identity:

```text
(setup_id, evaluation_at_ms, rating_policy_version,
 base_calibration_version, registry_version)
```

Published decision snapshots are never updated in place. A corrected research
rebuild increments `revision` and uses a distinct `data_mode` or source
version. The original live-as-known snapshot remains available.

`created_at`, trace IDs, and other storage audit fields are excluded from the
canonical decision hash. They are not excluded from ordinary API
serialization.

Deletion or compaction must not make a published calibration or persisted
rating irreproducible.

## CLI boundaries

The existing `qualla` commands remain unchanged. Evidence commands are added
through a lazily imported nested namespace so an evidence import failure cannot
break legacy parser construction:

```text
qualla evidence show --setup-id SETUP_ID
qualla evidence rate --setup-id SETUP_ID [--persist]
qualla evidence snapshot --module MODULE_ID --start ... --end ...
qualla evidence calibrate --module MODULE_ID --as-of ...
qualla evidence publish-calibration --artifact ARTIFACT_ID
qualla evidence rollback-calibration --module MODULE_ID --to ARTIFACT_ID
qualla evidence health
qualla evidence audit-gaps [--source SOURCE] [--symbol SYMBOL]
```

Collector processes remain operational commands and do not run inside
`evidence rate`:

```text
qualla collect-hl-contexts
qualla collect-hl-trades
qualla aggregate-hl-trades
qualla collect-hl-spot
qualla collect-hl-books
qualla backfill-hl-market-data
```

Boundary rules:

- `rate` and `show` perform no network I/O.
- `rate` evaluates one already-persisted setup context.
- `snapshot` builds immutable historical feature rows but does not publish a
  calibration.
- `calibrate` writes a candidate artifact and report only.
- `publish-calibration` and `rollback-calibration` are explicit state changes
  with artifact hash, approver, and timestamp.
- Collector commands never calculate setup probability.
- Research-only provisional probability requires `--research` and is not
  persisted as a production rating.

## HTTP API boundaries

The existing `src/qualla/ui_server.py` remains the HTTP process. Evidence
routes are additive and read persisted results:

```http
GET /api/evidence/{setup_id}
GET /api/evidence/{setup_id}/modules/{module_id}
GET /api/evidence/{setup_id}/modules/{module_id}/chart
GET /api/evidence/{setup_id}/modules/{module_id}/peers
GET /api/evidence/health
GET /api/evidence/health/{source_id}
```

Rules:

- `GET /api/evidence/{setup_id}` returns one serialized `EvidenceRating`,
  including the complete finding ledger and group adjustments.
- Module routes return persisted module diagnostics only and never calculate
  final probability.
- Chart and peer routes read the frozen snapshot and enforce
  `evaluation_at`; they do not rebuild from current data.
- Health routes expose bounded operational metadata, not raw trades, wallet
  addresses, secrets, or stack traces.
- The API process does not call Hyperliquid or an external venue.
- The API does not publish calibration artifacts or trigger backfills.
- Unknown setup/module returns `404`; malformed input returns `400`; missing
  evidence storage returns `503`; an unavailable rating is a successful `200`
  with `status = unavailable`.
- Responses include `schema_version`; clients must ignore unknown additive
  fields within contract major v1.
- Existing endpoints and payloads are not changed.

The standard rating response never labels confidence, path efficiency,
breadth, rank, or module score as probability.

## Implementation file map

The current repository uses flat `src/qualla/hyperliquid.py` and
`src/qualla/storage.py` modules. Contract v1 does not convert either into a
same-named package because that would create import collisions and unnecessary
risk to existing commands.

### Shared evidence package

```text
src/qualla/evidence/__init__.py
src/qualla/evidence/contracts.py
src/qualla/evidence/queries.py
src/qualla/evidence/repositories.py
src/qualla/evidence/context.py
src/qualla/evidence/registry.py
src/qualla/evidence/policies.py
src/qualla/evidence/rating.py
src/qualla/evidence/storage.py
src/qualla/evidence/api.py
src/qualla/evidence/cli.py
src/qualla/evidence/serialization.py
src/qualla/evidence/hashing.py
```

Responsibilities:

- `contracts.py`: frozen dataclasses, enums, and module protocol.
- `queries.py`: cutoff-bearing repository query/result types.
- `repositories.py`: protocols and concrete SQLite/legacy adapters.
- `context.py`: setup adapters, including late-bear mapping.
- `registry.py`: descriptors, lazy imports, capability resolution, isolation.
- `policies.py`: `rating-policy-v1`, caps, finding finalization, confidence.
- `rating.py`: base-rate lookup, group combination, `EvidenceRating`.
- `storage.py`: SQLite schema/migrations and immutable envelopes.
- `api.py`: pure serializers/read services used by `ui_server.py`.
- `cli.py`: lazy argparse registration and application-service calls.
- `serialization.py` and `hashing.py`: canonical JSON and input/artifact hashes.

### Current modules and feature code

```text
src/qualla/evidence/modules/hyperliquid_relative_strength.py
src/qualla/evidence/modules/hyperliquid_trade_flow_cvd.py
src/qualla/evidence/modules/hyperliquid_positioning.py
src/qualla/evidence/modules/hyperliquid_spot_perp_leadership.py
src/qualla/evidence/modules/hyperliquid_bounce_quality.py
src/qualla/evidence/modules/hyperliquid_overhead_supply.py
src/qualla/evidence/modules/hyperliquid_sector_breadth.py

src/qualla/evidence/features/relative_strength.py
src/qualla/evidence/features/trade_flow.py
src/qualla/evidence/features/absorption.py
src/qualla/evidence/features/positioning.py
src/qualla/evidence/features/spot_perp_leadership.py
src/qualla/evidence/features/bounce_quality.py
src/qualla/evidence/features/candle_geometry.py
src/qualla/evidence/features/anchored_vwap.py
src/qualla/evidence/features/volume_profile.py
src/qualla/evidence/features/price_structure.py
src/qualla/evidence/features/reclaim_states.py
src/qualla/evidence/features/sector_breadth.py
```

### Calibration and taxonomy

```text
src/qualla/evidence/calibration/base_rate.py
src/qualla/evidence/calibration/common.py
src/qualla/evidence/calibration/relative_strength.py
src/qualla/evidence/calibration/trade_flow.py
src/qualla/evidence/calibration/positioning.py
src/qualla/evidence/calibration/spot_perp_leadership.py
src/qualla/evidence/calibration/bounce_quality.py
src/qualla/evidence/calibration/overhead_supply.py
src/qualla/evidence/calibration/sector_breadth.py

src/qualla/evidence/taxonomy/models.py
src/qualla/evidence/taxonomy/repository.py
src/qualla/evidence/taxonomy/validation.py
```

### Shared collection and normalized market data

Keep the existing REST client and parsers in `src/qualla/hyperliquid.py`,
extending them additively for explicit dex, interval, close time, finality,
parser version, and pagination.

New high-volume/shared collectors use names that do not collide with that
module:

```text
src/qualla/hl_collectors/__init__.py
src/qualla/hl_collectors/common.py
src/qualla/hl_collectors/asset_contexts.py
src/qualla/hl_collectors/funding.py
src/qualla/hl_collectors/oi_caps.py
src/qualla/hl_collectors/trades_ws.py
src/qualla/hl_collectors/trade_parser.py
src/qualla/hl_collectors/trade_backfill.py
src/qualla/hl_collectors/spot.py
src/qualla/hl_collectors/books.py

src/qualla/market_data/__init__.py
src/qualla/market_data/models.py
src/qualla/market_data/alignment.py
src/qualla/market_data/coverage.py
src/qualla/market_data/aggregates.py
src/qualla/market_data/parquet_store.py
src/qualla/market_data/external_spot.py
```

There is one normalized Hyperliquid trade recorder shared by trade flow,
spot/perp leadership, and overhead supply. There is one completed-candle
normalization path shared by relative strength, bounce quality, overhead
supply, and sector breadth.

### Existing files extended additively

```text
src/qualla/hyperliquid.py
src/qualla/storage.py
src/qualla/cli.py
src/qualla/ui_server.py
src/qualla/ui_static/app.js
src/qualla/ui_static/index.html
src/qualla/ui_static/styles.css
```

- `src/qualla/storage.py` keeps current CSV functions and may expose a lazy
  evidence-store factory; existing signatures do not change.
- `src/qualla/cli.py` lazily asks `qualla.evidence.cli` to register the nested
  evidence namespace.
- `src/qualla/ui_server.py` delegates evidence serialization to
  `qualla.evidence.api`; it does not compute features or probability.
- `src/qualla/late_bear.py`, `src/qualla/signals.py`, and
  `src/qualla/backtest.py` are not modified to depend on evidence. Adapters
  import their public dataclasses/functions from the evidence side.

### Tests

```text
tests/evidence/test_contracts.py
tests/evidence/test_registry.py
tests/evidence/test_rating.py
tests/evidence/test_correlation_caps.py
tests/evidence/test_probability_confidence_separation.py
tests/evidence/test_optional_module_resilience.py
tests/evidence/test_storage_immutability.py
tests/evidence/test_version_compatibility.py
tests/evidence/test_api_contract.py
tests/evidence/test_cli_boundaries.py

tests/evidence/modules/
tests/evidence/features/
tests/evidence/calibration/
tests/evidence/taxonomy/
tests/evidence/integration/
tests/hl_collectors/
tests/market_data/
```

Required shared integration tests prove:

- zero enabled modules returns the calibrated base rate;
- one missing, erroring, or uncalibrated module returns neutral odds;
- an enabled missing-capability module remains visible in the ledger;
- module failures do not prevent later modules or the final rating;
- quality discounting occurs once;
- module, group, and global caps apply in order;
- correlated same-sign findings cannot exceed their group budget;
- opposite findings cancel before the group cap;
- probability is unchanged when only provisional findings are added;
- confidence changes independently of probability;
- future rows and future calibration publications cannot change a historical
  canonical finding or rating;
- disabling or removing evidence preserves existing scanner/backtest output.

## Integration sequence

1. Add contracts, canonical serialization, registry, rating policy, and
   SQLite control store with fake modules.
2. Add the late-bear context adapter without modifying setup detection.
3. Integrate candle-native relative strength, bounce quality, overhead-supply
   proxy, and sector breadth in provisional mode.
4. Generate immutable historical snapshots and release the strategy base-rate
   artifact.
5. Add collectors and shared normalized storage for trades, contexts, spot,
   and books.
6. Add positioning, trade-flow, and spot/perp modules.
7. Run purged walk-forward calibration and explicitly publish artifacts.
8. Add read-only API/UI presentation after persisted contracts pass golden
   serialization and leakage tests.

At every stage, evidence can be disabled and the existing Qualla workflows
continue to operate.

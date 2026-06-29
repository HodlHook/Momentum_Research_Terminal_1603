# Hyperliquid Evidence and Rating Engine — Implementation Plan

## Objective

Build a Hyperliquid-first, modular evidence system that estimates whether a
relief bounce will fail or hold. Existing scanners and backtests must continue
to work when every evidence module is disabled, unavailable, stale, or broken.

The engine has two distinct outputs:

- **Failure probability** — a calibrated estimate derived from strategy base
  odds plus available module likelihood adjustments.
- **Confidence** — the amount, freshness, quality, independence, and
  calibration strength of the evidence used.

No uncalibrated module may change the displayed production probability.

## Non-negotiable architecture

1. Every module implements one shared `EvidenceModule` contract.
2. Every module returns one `EvidenceFinding`.
3. Missing and failed modules contribute neutral odds.
4. Modules do not call external APIs during evaluation.
5. Collection, storage, feature extraction, calibration, and evaluation remain
   separate concerns.
6. Historical features are immutable and bounded by the setup evaluation time.
7. Correlated modules share capped evidence budgets.
8. The existing setup score remains separate from evidence probability.
9. The UI always exposes drivers, contradictions, missing inputs, data quality,
   calibration state, and sample size.

## Evidence modules

| # | Module | Primary source | Correlation group |
|---|---|---|---|
| 1 | Relative strength versus BTC/ETH | Hyperliquid candles | market-relative |
| 2 | Trade flow, CVD, and absorption | Hyperliquid trades | venue-flow |
| 3 | OI, funding, and premium positioning | Hyperliquid contexts/funding | derivatives-positioning |
| 4 | Spot-versus-perp leadership | Hyperliquid spot/perp | venue-flow |
| 5 | Bounce quality and efficiency | Hyperliquid candles | price-structure |
| 6 | Anchored VWAP and overhead supply | Hyperliquid candles/trades | price-structure |
| 7 | Sector residual strength and breadth | Hyperliquid universe/candles | market-relative |
| 8 | Participation health | Hyperliquid volume/trades | participation |
| 9 | Token supply pressure | Optional external/on-chain | supply |
| 10 | Order-book liquidity and imbalance | Hyperliquid L2/BBO | microstructure |

## Delivery phases

### Phase 1 — Specifications and contracts

- Persist one implementation document per module.
- Freeze shared context, finding, calibration, and rating schemas.
- Define module registry, capability discovery, correlation groups, and
  graceful-degradation behavior.
- Define SQLite/partitioned storage boundaries and versioning.

### Phase 2 — Candle-native foundation

Implement modules that work immediately with existing local data:

- Relative strength.
- Bounce quality.
- Anchored VWAP/overhead-supply proxies.
- Sector breadth.
- Participation health.

Implement the rating engine in provisional mode. Directional findings may be
shown, but probability remains at the strategy base rate until calibration
artifacts exist.

### Phase 3 — Hyperliquid collectors

- Trade WebSocket recorder and one-minute aggregation.
- Periodic asset-context/OI snapshots and funding reconciliation.
- L2/BBO recorder and depth aggregation.
- Hyperliquid spot metadata, pair mapping, prices, and trades.
- Collector health, gap ledgers, idempotent writes, and backfill commands.

### Phase 4 — Historical evaluation and calibration

- Generate point-in-time feature snapshots for historical setups.
- Define outcomes centrally: target-before-stop, stop-before-target, 3R reach,
  expected R, MFE, and MAE.
- Use chronological walk-forward evaluation with purging for overlapping
  outcome windows.
- Fit shrunk module likelihood ratios.
- Fit a conservative combined model with correlation-group caps.
- Publish Brier score, log loss, calibration error, lift, confidence intervals,
  and sample counts.

### Phase 5 — API and UI

- Add evidence endpoints without changing existing endpoints.
- Add a dedicated Evidence view to the Qualla terminal.
- Display probability and confidence separately.
- Display all module findings, odds impact, contradictions, missing data,
  freshness, source, and calibration quality.
- Add historical reliability and similar-setup views.

### Phase 6 — Verification and operations

- Unit tests for every formula and state classifier.
- Contract and missing-module tests.
- Leakage tests proving future rows cannot change historical findings.
- Collector reconnect, deduplication, and gap tests.
- API and UI tests.
- Operational documentation for collectors, backfills, calibration, and
  starting the UI.

## Rating design

Let `p0` be the walk-forward base failure rate for the selected strategy and
market regime.

```text
base_log_odds = log(p0 / (1 - p0))

final_log_odds =
    base_log_odds
    + sum(capped_group_log_likelihood_adjustments)

failure_probability =
    1 / (1 + exp(-final_log_odds))
```

Each module contributes one calibrated log-likelihood adjustment. Contribution
is multiplied by data quality, freshness, and calibration reliability.
Uncalibrated or unavailable modules contribute exactly zero.

Confidence is computed separately from:

- Available checks versus eligible checks.
- Data coverage and freshness.
- Mapping/source quality.
- Calibration sample size and out-of-sample quality.
- Independence after correlation-group discounting.

## Initial user-facing output

```text
Bounce failure probability   63%
Confidence                   71 / 100
Checks available             8 / 10
Expected R                   +0.48R
Probability of 3R            18%
Stop-first probability       37%
Calibration                  Walk-forward · 312 trades
```

## Agent ownership model

- One specification/implementation owner per evidence module.
- One integration architect owns shared contracts and wiring.
- One calibration owner owns point-in-time datasets and odds conversion.
- One UI/UX owner changes only UI/API presentation files after contracts are
  frozen.
- The main agent reviews, integrates, tests, and resolves contract mismatches.

## Completion criteria

The project is complete when:

- Existing strategy behavior is unchanged with evidence disabled.
- Every module can independently return available, partial, unavailable, or
  error.
- Missing modules never prevent a rating from being produced.
- Production probabilities are based only on out-of-sample calibration.
- Probability and confidence are never conflated.
- Every displayed conclusion is traceable to raw metrics and data quality.
- Future data cannot alter historical feature snapshots.
- The terminal provides a clear per-setup evidence ledger.

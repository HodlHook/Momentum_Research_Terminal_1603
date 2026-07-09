# Production calibration operations

The Evidence page publishes a probability only when the exact strategy,
side, outcome, data mode, interval, regime, and module versions resolve to an
explicitly approved release pointer. A candidate artifact, a
`publication_status` field, or a successful fit is not sufficient.

## Outcome contract

For `bounce-failure-target-before-stop-20d/v1`, a positive outcome means the
setup target was reached before the stop. A stop or time exit is negative.
`evaluation_at` is the end of the completed signal candle and `outcome_at` is
the end of the exit candle. Outcomes after the calibration `--as-of` timestamp
are excluded.

The input trade file must come from a point-in-time universe and an unchanged,
versioned strategy configuration. Reconstructing history from only today's
listed instruments introduces survivorship bias and is not releasable as
`live_as_known`.

## Build and validate

```bash
qualla evidence build-outcomes \
  --trades reports/production/trades.csv \
  --output reports/production/outcomes.csv \
  --side short \
  --market-regime bear \
  --outcome-version bounce-failure-target-before-stop-20d/v1 \
  --maximum-horizon-bars 20

qualla evidence calibrate \
  --database data/evidence/evidence.sqlite3 \
  --dataset reports/production/outcomes.csv \
  --module base \
  --artifact-id live-scan-short-bear-base-20d-YYYYMMDD/v1 \
  --as-of YYYY-MM-DDT00:00:00Z \
  --strategy live_scan \
  --strategy-version live_scan \
  --side short \
  --outcome-version bounce-failure-target-before-stop-20d/v1 \
  --data-mode live_as_known \
  --analysis-interval 1d \
  --market-regime bear

qualla evidence calibration-status \
  --database data/evidence/evidence.sqlite3
```

The status must say `release_eligible: true`. Production gates require:

- at least 250 total and effective observations;
- at least 200 out-of-sample predictions and three usable folds;
- expected calibration error at or below 0.10;
- log loss below the 50/50 forecast;
- a finite Brier score;
- for modules, positive top-risk lift and Brier improvement over their base.

Do not weaken a gate to publish a specific candidate. Fix the dataset,
outcome contract, regime segmentation, or model, then create a new immutable
artifact ID and validate it again.

## Publish and roll back

```bash
qualla evidence publish-calibration \
  --database data/evidence/evidence.sqlite3 \
  --artifact live-scan-short-bear-base-20d-YYYYMMDD/v1 \
  --approver NAME

qualla evidence rollback-calibration \
  --database data/evidence/evidence.sqlite3 \
  --module base \
  --to PREVIOUS_ARTIFACT_ID \
  --approver NAME
```

Publishing and rollback append immutable release records. They do not rewrite
artifacts. The runtime verifies the selected artifact hash against the active
release pointer.

After publishing, refresh the Evidence ratings so new records use the released
artifact. Existing research-bootstrap records remain fail-closed at the API
boundary and cannot display their old percentages.

## Ongoing controls

Run `qualla evidence audit-gaps` before calibration and monitor source health
continuously. Rebuild a candidate on a fixed schedule and after any strategy,
feature, outcome, interval, or regime-definition change. Compare its
out-of-sample report with the active release; publish only through the same
gates. Roll back immediately if post-release calibration or source coverage
degrades.

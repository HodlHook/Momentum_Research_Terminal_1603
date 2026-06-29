# Module 05: Hyperliquid Bounce Quality and Efficiency

## Status

- Specification status: implementation-ready
- Module type: optional evidence provider
- Primary venue: Hyperliquid perpetuals
- Primary source: Hyperliquid OHLCV candles
- External data required: none
- Network I/O during evaluation: forbidden
- Correlation group: `price-structure`
- Primary path: setup-defined decline followed by an upward relief bounce
- Output: one standardized `EvidenceFinding`

This module is an independent Lego piece. It may be disabled, absent,
unavailable, stale, or internally failed without changing setup detection,
backtesting, scanning, or rating from the remaining evidence modules. When it
cannot produce calibrated evidence for the exact available feature mode, it
contributes neutral odds:

```text
log_likelihood_ratio = 0
odds_multiplier = 1
```

The first implementation is Hyperliquid candle-native. It must not require
trades, CVD, order-book data, open interest, funding, spot mapping, or external
venue candles. Those inputs belong to other evidence modules.

## Purpose

The module answers:

> Given the setup-owned bounce anchor and all completed Hyperliquid candles
> available at the evaluation cutoff, did price recover quickly and cleanly,
> or did the bounce consume time and volume while repeatedly rejecting,
> churning, losing reclaimed levels, and giving back progress?

The central hypothesis is:

- A durable bounce tends to make meaningful price progress with a relatively
  direct path, retain its gains, close well within candles, and reclaim nearby
  trend levels.
- A fragile bounce tends to advance slowly, travel a noisy path, require
  unusually high relative volume for limited progress, close poorly, print
  upper-wick rejection, fail moving-average reclaims, and retrace a large
  fraction of its excursion.

These are probabilistic observations, not deterministic chart rules. A fast,
efficient bounce can still fail, and an inefficient bounce can squeeze higher.
The module supplies evidence, not a trade decision, causal claim, setup score,
entry trigger, stop, target, or order.

## Scope and module boundary

### Included

- Deterministic construction of a setup-relative bounce window
- Bounce duration in completed bars and elapsed wall-clock time
- Endpoint and peak price progress
- Duration-adjusted progress
- Close-to-close path efficiency
- Peak-path efficiency
- Relative candle volume consumed per unit of price progress
- Terminal and window close location
- Upper-wick and rejection diagnostics
- Moving-average reclaim attempts, confirmations, and failures
- Pullback depth and retained bounce progress
- Pre-bounce trend and volatility normalization
- A versioned raw directional score
- Point-in-time feature snapshots
- Walk-forward score-to-odds calibration
- Standardized finding, missing-data, UI, and test contracts

### Excluded

- Taker-side volume, CVD, absorption, or trade signing
- Spot-versus-perpetual leadership
- Open interest, funding, premium, or liquidations
- Anchored VWAP and explicit overhead-supply estimation
- Order-book imbalance or available depth
- Market-relative or sector-relative strength
- Setup detection or retrospective selection of the bounce low
- Post-evaluation outcome candles
- Intrabar event ordering not observable from OHLCV

Volume in this module means candle base volume or a candle-derived notional
proxy. It does not identify buyers or sellers. High volume with poor progress
is described as high effort per price progress, not as distribution,
absorption, or aggressive selling.

Moving-average reclaim behavior is included because it is directly observable
from target candles. Module 06 may separately model anchored VWAP and overhead
supply. Both modules belong to `price-structure`; the central rating engine
must cap or jointly model their correlated contribution.

## Non-negotiable invariants

1. `bounce_start_at`, `evaluation_at`, and any explicit anchor price are owned
   by the setup engine and are immutable module inputs.
2. The module never searches backward or forward for the "best" bounce low.
3. Every source candle used for scoring is final and has
   `close_time <= evaluation_at`.
4. The evaluator performs no Hyperliquid or other network request.
5. Candle gaps are surfaced; they are never silently forward-filled.
6. OHLC does not reveal whether a candle's high occurred before or after its
   low. The implementation must not invent that order.
7. Raw features, normalizers, score weights, feature masks, and calibration
   artifacts are versioned.
8. Missing metrics are `null`, not fabricated zeros.
9. Unavailable, failed, uncalibrated, stale-calibration, and mismatched modes
   contribute exactly neutral odds.
10. Future candles cannot alter a previously frozen finding.
11. The existing late-bear `setup_score` remains separate from this module's
    `failure_score`.
12. The final failure probability belongs to the rating engine, not this
    module.

## Hyperliquid candle source

### Collection

Use the Hyperliquid Info endpoint `candleSnapshot` request through the existing
`HyperliquidClient.candle_snapshot` and `normalize_candles` path. The current
repository parser maps:

| Hyperliquid field | Normalized field | Use |
| --- | --- | --- |
| `s` | `coin` | Canonical instrument |
| `i` | `interval` | Stored by request context |
| `t` | `open_time` / current `time` | Candle opening time |
| `T` | `close_time` / current `end_time` | Candle closing time |
| `o` | `open` | Open price |
| `h` | `high` | High price |
| `l` | `low` | Low price |
| `c` | `close` | Close price |
| `v` | `base_volume` / current `volume` | Base-asset volume |
| `n` | `trade_count` / current `trades` | Optional diagnostic |

Collectors may call Hyperliquid. The evidence evaluator receives normalized
local candles through `EvidenceContext.market_data`.

Hyperliquid candle responses are bounded. Historical initialization must
backfill enough data for:

- The complete bounce window
- The longest enabled moving average
- The pre-bounce volatility and trend baseline
- The volume baseline
- A gap-detection buffer

Do not assume one response contains enough history for a newly enabled
interval or a long moving average.

### Recommended interval policy

The module supports one declared `analysis_interval` per finding and
calibration artifact.

Recommended initial modes:

```text
1d setup with 1d analysis    available immediately from current repository data
4h setup with 4h analysis    preferred when a 4h collector is maintained
1h setup with 1h analysis    optional higher-resolution mode
```

Do not calculate a score from one interval and apply a calibration fitted for
another interval. A multi-resolution version may be added later, but it must
have explicit alignment rules, feature definitions, and its own calibration.

For the existing late-bear strategy, the first implementation should use the
same `1d` candles as setup detection. A later 4h implementation is not a
drop-in substitution because duration, wick, path, MA, and volume-efficiency
distributions change with bar size.

### Candle validation

Every included row must satisfy:

```text
open > 0
high > 0
low > 0
close > 0
high >= max(open, close)
low <= min(open, close)
base_volume >= 0, when volume is present
open_time < close_time
is_final = true
close_time <= evaluation_at
```

Required preprocessing:

- Parse all timestamps as UTC.
- Sort by `(open_time, close_time)`.
- Reject duplicate canonical keys rather than choosing a row in the feature
  layer.
- Verify the expected interval spacing.
- Keep zero-volume candles distinct from missing volume.
- Keep a source/parser version and raw-input hash.
- Exclude the currently open candle even when it appears in a REST response or
  WebSocket cache.

The current CSV storage uses `time`, `end_time`, `volume`, and `trades`.
Evidence-facing storage may rename those fields, but it must preserve their
values and finality semantics.

## Evaluation context and bounce-window inputs

### Required context

The setup adapter supplies:

| Field | Required | Description |
| --- | --- | --- |
| `setup_id` | yes | Stable setup identifier |
| `strategy_id` | yes | Strategy/setup family |
| `symbol` | yes | Canonical Hyperliquid coin |
| `evaluation_at` | yes | Exact UTC evidence cutoff |
| `bounce_start_at` | yes | Frozen setup-owned bounce boundary |
| `bounce_anchor_price` | preferred | Frozen price at the setup-owned bounce low |
| `bounce_anchor_kind` | yes | For example `setup_low` or `anchor_candle_low` |
| `decline_start_at` | optional | Frozen start of the preceding decline |
| `analysis_interval` | yes | Candle interval for this feature version |
| `setup_interval` | yes | Interval used by setup detection |
| `outcome_definition` | yes | Central versioned outcome |
| `calibration_as_of` | yes | Artifact publication cutoff |
| `market_data` | yes | Local point-in-time candle access |

For the current `LateBearCandidate`, the adapter maps:

```text
bounce_start_at      <- local_low_time
bounce_anchor_price  <- local_low
evaluation_at        <- signal_time or another explicitly frozen decision time
strategy_id          <- late_bear variant and configuration version
```

`pullback_high` and `pullback_high_time` may be retained as setup diagnostics,
but the module should independently recompute its as-of peak from the frozen
window so the feature snapshot is reproducible from context and candles.

### Anchor-price precedence

Use this precedence:

1. A valid setup-supplied `bounce_anchor_price`.
2. The low of the uniquely selected anchor candle under a versioned
   `anchor_candle_low` policy.
3. Otherwise, the module is unavailable with `bounce_anchor_price_missing`.

An explicit setup price must be finite, positive, and compatible with the
anchor candle:

```text
anchor_candle.low - tolerance
    <= bounce_anchor_price
    <= anchor_candle.high + tolerance
```

Tolerance is a versioned decimal/tick-rounding allowance, not a percentage
large enough to hide mismatched setup and market data.

### Anchor-candle selection

The adapter should preferably supply the exact candle key used by setup
detection. If it supplies only `bounce_start_at`, select deterministically:

1. If `bounce_start_at` equals a candle `open_time`, select that candle.
2. Otherwise select the unique candle satisfying:

   ```text
   open_time <= bounce_start_at <= close_time
   ```

3. If no unique candle exists, return unavailable.

Store:

```text
anchor_open_time
anchor_close_time
anchor_price
anchor_kind
anchor_policy_version
```

### Candle-native intrabar-order rule

An OHLC candle cannot prove whether its low occurred before its high. Therefore:

- The anchor candle may provide the frozen anchor low.
- By default, the anchor candle's high, close-to-close path, wick, and volume
  are excluded from bounce-window metrics.
- The measurement window begins with the first completed candle whose
  `open_time > anchor_close_time`, or whose `open_time == anchor_close_time`
  under the repository's interval convention.
- If the setup explicitly defines `bounce_start_at` as a completed candle
  boundary and the anchor price is that boundary close, the first subsequent
  candle is still the first measurement candle.

This conservative rule prevents the module from treating an anchor candle high
as a post-low bounce when the high may have occurred first.

A future lower-timeframe mode may resolve the sequence using completed
Hyperliquid child candles. It must be a separate feature version and must not
infer intrabar order from the parent candle.

### Effective window

Define:

```text
a = frozen anchor
B = ordered completed measurement candles after a and at or before evaluation_at
T = last candle in B
N = number of candles in B
P0 = bounce_anchor_price
CT = close of T
```

All included candles satisfy:

```text
candle.close_time <= evaluation_at
```

If the evaluation occurs before the first post-anchor candle closes, the
finding is unavailable or partial-diagnostic according to the shared contract;
it must not use the live candle.

Recommended minimums:

```text
minimum_core_bars = 3
recommended_full_bars = 5
maximum_bounce_bars = strategy-specific and versioned
```

The module does not extend the window to obtain a preferred bar count. If the
setup remains evaluable after `maximum_bounce_bars`, either:

- use the full setup-defined window and calibrate duration accordingly, or
- apply a predeclared truncation policy and version it.

Never choose the truncation based on the later outcome.

### Gap and coverage semantics

Let `expected_bars` be the count implied by the interval between the first
measurement candle and `evaluation_at`. Let `observed_bars` be valid completed
candles.

```text
window_coverage =
    clamp(observed_bars / expected_bars, 0, 1)
```

Rules:

- A gap that touches the endpoint invalidates terminal features.
- A gap before the detected peak invalidates exact path and peak-duration
  features.
- A gap after the peak invalidates exact pullback-path features.
- Sparse but otherwise valid diagnostic metrics may be returned as `partial`.
- Do not compress time by pretending adjacent stored rows were adjacent bars.
- Wall-clock duration remains the true elapsed time even when bars are missing.

## Common notation and numerical rules

For measurement candles `i = 1..N`:

```text
Oi, Hi, Li, Ci, Vi = open, high, low, close, base volume
Ri = Hi - Li
Pi = (Hi + Li + Ci) / 3
Qi = Vi * Pi
```

`Qi` is a candle-derived notional proxy used only for within-instrument
normalization. It is not an executable traded notional guarantee.

Use natural logarithms for return-like features:

```text
log_return(x, y) = ln(x / y)
```

Use guarded denominators:

```text
safe_divide(numerator, denominator, epsilon)
```

Do not replace undefined ratios with zero. Emit `null` and a reason code unless
the formula explicitly defines a bounded fallback.

Do not round before scoring, persistence, hashing, or calibration lookup.

## Pre-bounce normalization state

All normalization state is computed from candles ending before the measurement
window. The default baseline ends at the anchor candle's predecessor.

### True range and robust volatility

For baseline candle `j`:

```text
TRj =
    max(
        Hj - Lj,
        abs(Hj - Cj-1),
        abs(Lj - Cj-1)
    )

TR_pct_j = TRj / Cj-1
```

Recommended robust scale:

```text
atr_pct_pre =
    median(TR_pct over trailing volatility_window)
```

Also retain the conventional simple or Wilder ATR when useful for UI
comparison, but use one declared formula per feature version.

Recommended defaults:

```text
volatility_window = 20 bars
minimum_volatility_bars = 15
volatility_floor = interval- and price-precision-aware epsilon
```

### Return dispersion

```text
rj = ln(Cj / Cj-1)

return_scale_pre =
    max(
        1.4826 * median(abs(rj - median(r))),
        atr_pct_pre * scale_conversion,
        normalization_floor
    )
```

`scale_conversion` is versioned. Do not estimate it from the validation or
test period.

### Pre-bounce trend

Fit an ordinary least-squares line to trailing log closes:

```text
log(Cj) = intercept + slope_per_bar * j + error_j

trend_slope_atr =
    slope_per_bar / max(atr_pct_pre, volatility_floor)
```

Recommended defaults:

```text
trend_window = 20 bars
minimum_trend_bars = 15
```

Also store:

```text
pretrend_return
pretrend_r_squared
ma10_slope_atr
ma20_slope_atr
```

Trend is primarily a calibration and explanation context. Do not simply award
failure evidence because the preceding trend was down; the setup detector
already selects a bearish context. The module should measure how efficiently
the bounce behaves conditional on that context.

### Training-fitted conditional normalization

Raw feature distributions vary by:

- Analysis interval
- Bounce age
- Pre-bounce volatility
- Pre-bounce trend strength
- Strategy variant
- Liquidity band

Production normalizers should therefore be fitted on training data only,
using either:

1. Robust median/MAD statistics within sufficiently populated strata; or
2. A regularized training-only model that residualizes a feature against
   duration, volatility, trend, and strategy.

Recommended stratum keys:

```text
strategy_id
analysis_interval
duration_bucket
volatility_bucket
trend_bucket
feature_mask
```

Sparse strata must shrink toward broader parent strata. They must not generate
unstable independent calibrations.

## Bounce duration and progress

### Duration

```text
bounce_bars = N

bounce_elapsed_seconds =
    T.close_time - anchor_close_time
```

Because Hyperliquid trades continuously, bar count is the primary duration
measure. Wall-clock duration remains useful for gap detection and UI.

### Peak selection

Define the post-anchor peak:

```text
Hstar = max(Hi for i in B)
peak_index = earliest i whose Hi == Hstar
```

Earliest-tie selection is mandatory for deterministic duration and pullback
metrics.

```text
bars_to_peak = peak_index
bars_since_peak = N - peak_index
```

### Price progress

```text
close_progress_log = ln(CT / P0)
peak_progress_log = ln(Hstar / P0)

close_progress_pct = CT / P0 - 1
peak_progress_pct = Hstar / P0 - 1
```

Volatility-normalized:

```text
close_progress_atr =
    close_progress_log / max(atr_pct_pre, volatility_floor)

peak_progress_atr =
    peak_progress_log / max(atr_pct_pre, volatility_floor)
```

Duration-adjusted:

```text
close_progress_per_bar_atr =
    close_progress_log
    / max(N * atr_pct_pre, volatility_floor)

peak_progress_per_bar_atr =
    peak_progress_log
    / max(bars_to_peak * atr_pct_pre, volatility_floor)

close_progress_sqrt_time =
    close_progress_log
    / max(sqrt(N) * return_scale_pre, normalization_floor)
```

The per-bar measure captures speed; the square-root-time measure is a
statistical surprise diagnostic. Neither is assumed to be linearly predictive
without calibration.

### Duration interpretation

Potential failure evidence:

- Many bars for little volatility-adjusted close progress
- A peak reached early followed by many bars without a new high
- Positive peak progress but flat or negative terminal progress

Potential holding evidence:

- Meaningful progress in few bars
- Continued peak advancement near the evaluation cutoff
- Strong terminal progress after controlling for volatility

Duration by itself is not directional. A slow grind may be healthy if path
efficiency and close retention are high. Scoring uses duration together with
progress.

## Path efficiency

### Close-path construction

Create path points:

```text
X0 = ln(P0)
Xi = ln(Ci), i = 1..N
```

Total close-path variation:

```text
close_path_length =
    sum(abs(Xi - Xi-1), i = 1..N)
```

Net upward close progress:

```text
net_up_close_progress =
    max(XN - X0, 0)
```

### Terminal path efficiency

```text
path_efficiency_close =
    net_up_close_progress
    / max(close_path_length, path_epsilon)
```

Range:

```text
0 <= path_efficiency_close <= 1
```

Interpretation:

- `1`: every close-to-close movement contributed to upward endpoint progress.
- Near `0`: the path churned, reversed, or ended near/below the anchor.

If `close_path_length` is effectively zero, the metric is undefined rather
than perfect. Emit `flat_path`.

### Signed endpoint efficiency

For diagnostics:

```text
signed_path_efficiency =
    (XN - X0)
    / max(close_path_length, path_epsilon)
```

Range:

```text
-1 <= signed_path_efficiency <= 1
```

Negative values mean the endpoint closed below the anchor despite the
setup-defined bounce context.

### Peak-path efficiency

Construct the completed close path only through the candle before the peak
candle, then connect that prior close directly to the observed peak high:

```text
peak_path_length =
    sum(abs(Xi - Xi-1), i = 1..peak_index-1)
    + abs(ln(Hstar) - Xpeak_index-1)

path_efficiency_peak =
    max(ln(Hstar / P0), 0)
    / max(peak_path_length, path_epsilon)
```

For `peak_index == 1`, `Xpeak_index-1` is `X0`, the anchor log price. This is a
candle-native lower bound on path length to first touching the peak. It avoids
placing the peak candle's close before its high, which OHLC cannot establish.

### Monotonicity diagnostics

```text
up_close_fraction =
    count(Ci > Ci-1) / count(valid close transitions)

new_high_fraction =
    count(Hi > max(H1..Hi-1)) / N

down_reversal_fraction =
    count(Ci < Ci-1 after a prior positive transition)
    / count(valid transitions)
```

These metrics may aid explanations and research. They should not enter the
initial score until they show incremental walk-forward value beyond path
efficiency and pullback depth.

## Volume per price progress

### Baseline volume

Use pre-bounce candle-derived notional:

```text
Qj = Vj * (Hj + Lj + Cj) / 3

baseline_notional =
    median(Qj over trailing volume_window before the anchor)
```

Recommended defaults:

```text
volume_window = 20 bars
minimum_volume_baseline_bars = 15
```

Each bounce candle receives relative volume:

```text
relative_volume_i =
    Qi / max(baseline_notional, volume_floor)
```

Store:

```text
relative_volume_sum = sum(relative_volume_i)
relative_volume_mean = mean(relative_volume_i)
relative_volume_peak = max(relative_volume_i)
```

Using a within-instrument baseline avoids comparing raw token units across
coins. Calibration may additionally condition on liquidity band.

### Effort per terminal progress

```text
volume_per_atr_close_progress =
    relative_volume_sum
    / max(max(close_progress_atr, 0), progress_floor_atr)
```

Recommended initial floor:

```text
progress_floor_atr = 0.25
```

Also store a censored flag:

```text
close_progress_censored =
    close_progress_atr <= progress_floor_atr
```

The floor prevents numerical explosion; it does not convert no progress into
valid positive progress.

### Effort per peak progress

```text
relative_volume_to_peak =
    sum(relative_volume_i for i <= peak_index)

volume_per_atr_peak_progress =
    relative_volume_to_peak
    / max(max(peak_progress_atr, 0), progress_floor_atr)
```

Comparing terminal and peak effort helps distinguish:

- Expensive ascent followed by giveback
- Efficient ascent with a late pullback
- No meaningful ascent despite heavy activity

### Volume-progress interpretation

Potential failure evidence:

- Large relative-volume sum with little terminal ATR progress
- High peak effort followed by poor retained progress
- Heavy recent volume on low-close, upper-wick candles

Potential holding evidence:

- Meaningful progress with ordinary relative volume
- High relative volume accompanied by strong close retention and good closes

The initial score should use the robustly normalized
`log1p(volume_per_atr_close_progress)` and optionally the peak variant. Avoid
double-counting both unless calibration proves incremental value.

### Missing or unreliable volume

- Missing volume on any core window candle invalidates volume features.
- Zero volume is valid only if collector health confirms the candle is genuine.
- A zero or near-zero baseline makes volume features unavailable.
- Volume-unit/parser changes require a feature-version or source-version
  boundary.
- Missing volume does not invalidate price-only core features.

## Close location

### Per-candle close location value

For nonzero range:

```text
CLV_i =
    (Ci - Li) / (Hi - Li)
```

Range:

```text
0 = close at low
0.5 = close at midpoint
1 = close at high
```

If `Hi == Li`, `CLV_i` is undefined. Record `zero_range_candle` and exclude it
from close-location aggregates.

### Window aggregates

```text
terminal_clv = CLV_N

mean_clv =
    mean(CLV_i)

volume_weighted_clv =
    sum(CLV_i * relative_volume_i)
    / sum(relative_volume_i)

recent_clv =
    mean(CLV_i over the last min(recent_window, N) valid candles)

upper_half_close_fraction =
    count(CLV_i >= 0.5) / count(valid CLV_i)
```

Recommended:

```text
recent_window = 3 bars
```

When volume is unavailable, `volume_weighted_clv` is missing while the other
CLV metrics remain valid.

### Close-location interpretation

Potential failure evidence:

- Terminal close near the low
- Recent closes deteriorating toward candle lows
- Low volume-weighted CLV during high relative-volume candles

Potential holding evidence:

- Repeated closes near candle highs
- Strong terminal CLV
- High-volume candles retaining closes in their upper ranges

Use continuous metrics for scoring. Fixed labels such as "close near low" are
UI thresholds fitted or versioned separately.

## Wick and rejection evidence

### Candle geometry

For candle `i`:

```text
body_high_i = max(Oi, Ci)
body_low_i = min(Oi, Ci)

upper_wick_i = Hi - body_high_i
lower_wick_i = body_low_i - Li
body_i = abs(Ci - Oi)
range_i = Hi - Li
```

For positive range:

```text
upper_wick_fraction_i = upper_wick_i / range_i
lower_wick_fraction_i = lower_wick_i / range_i
body_fraction_i = body_i / range_i

rejection_balance_i =
    upper_wick_fraction_i - lower_wick_fraction_i
```

Positive `rejection_balance` means more upper than lower wick. It does not
prove seller initiation.

### Window rejection metrics

```text
mean_upper_wick_fraction =
    mean(upper_wick_fraction_i)

recent_upper_wick_fraction =
    mean(last recent_window valid upper_wick_fraction_i)

volume_weighted_rejection_balance =
    sum(rejection_balance_i * relative_volume_i)
    / sum(relative_volume_i)

upper_rejection_fraction =
    count(
        upper_wick_fraction_i >= rejection_threshold
        and CLV_i < 0.5
    )
    / count(valid range candles)
```

`rejection_threshold` is used for event counts and explanations only. The
initial recommended value is `0.40`, but it must be versioned and not treated
as a universal law.

### Peak-candle rejection

Let `p` be `peak_index`:

```text
peak_upper_wick_fraction =
    upper_wick_fraction_p

peak_close_off_high =
    (Hstar - Cp) / max(Hstar - Lp, range_epsilon)

peak_close_drawdown_pct =
    Hstar / Cp - 1
```

Because intrabar order is unknown, the feature means "the candle containing
the window high closed well below that high," not "price rallied to the high
and then sold off" unless lower-timeframe data proves that sequence.

### Rejection interpretation

Potential failure evidence:

- Repeated upper-dominant wicks
- Window-high candle closing far below its high
- Upper wicks concentrated on high relative-volume candles
- Deteriorating close location after rejection

Potential holding evidence:

- Small upper wicks and strong closes
- Lower-wick dominance while endpoint progress remains positive
- A peak candle that closes near its high

Do not score wick fraction without range and close-location context. Small-body
doji candles can otherwise dominate the narrative.

## Moving-average reclaim failures

### Moving-average definitions

The initial implementation uses simple moving averages on completed closes:

```text
MA_w(i) = mean(close over the trailing w completed candles including i)
```

Recommended windows for the current daily late-bear strategy:

```text
10, 20, 50
```

MA100 and MA200 may be shown diagnostically when history exists, but including
them in the score requires incremental calibration evidence. The setup already
uses a broad bearish MA stack; blindly rescoring the same stack would double
count setup selection.

Moving-average windows, type, and price input are part of `feature_version`.
EMA and SMA results cannot share calibration.

### Eligible overhead MA

At the anchor predecessor, an MA is an eligible reclaim level when:

```text
anchor_reference_close < MA_w(anchor_predecessor)
```

If price was already above the MA before the bounce, that MA is not an
overhead reclaim target for this window.

### Intrabar reclaim attempt

For eligible MA `w` and candle `i`:

```text
attempt_w_i =
    Hi >= MA_w(i)
```

An immediate rejection is:

```text
intrabar_failure_w_i =
    Hi >= MA_w(i)
    and Ci < MA_w(i)
```

This is safely observable from one completed candle without asserting whether
the high occurred before every other event in the candle.

### Close reclaim and confirmation

```text
close_reclaim_w_i =
    Ci >= MA_w(i)
```

A reclaim is confirmed only after:

```text
confirmation_bars consecutive completed closes >= MA_w
```

Recommended:

```text
confirmation_bars = 2
```

If the evaluation cutoff occurs before confirmation is possible, the state is
`pending_reclaim`, not a failure.

### Failed close reclaim

A failed close reclaim occurs when:

1. Price closes above the MA.
2. Before confirmation, a completed candle closes below the MA.

```text
failed_close_reclaim_w = true
```

After confirmation, a later close below is a `lost_reclaim`, a distinct state:

```text
lost_reclaim_w = true
```

The state machine per MA is:

```text
not_attempted
intrabar_failed
pending_reclaim
confirmed_reclaim
failed_close_reclaim
lost_reclaim
```

When multiple events occur, retain event counts and the terminal state.

### MA distance and slope

At evaluation:

```text
distance_to_ma_w_atr =
    ln(CT / MA_w(T))
    / max(atr_pct_pre, volatility_floor)

ma_slope_w_atr =
    slope(MA_w over ma_slope_window)
    / max(anchor_reference_price * atr_pct_pre, price_floor)
```

Distance below a falling MA after failed attempts is stronger structural
failure evidence than a tiny miss around a flat MA. Calibration should model
the continuous distance and slope instead of relying only on event counts.

### MA aggregate metrics

```text
eligible_ma_count
attempted_ma_count
intrabar_failure_count
failed_close_reclaim_count
confirmed_reclaim_count
lost_reclaim_count

ma_attempt_fraction =
    attempted_ma_count / eligible_ma_count

ma_failure_fraction =
    (
        intrabar_failure_count
        + failed_close_reclaim_count
        + lost_reclaim_count
    )
    / max(attempted_ma_count, 1)

ma_confirmed_fraction =
    confirmed_reclaim_count / eligible_ma_count
```

One MA may generate multiple intrabar failures. Cap per-MA event influence or
use unique-MA fractions so a long window does not mechanically create a larger
score.

### MA interpretation

Potential failure evidence:

- Multiple eligible MAs attempted but not reclaimed
- A close reclaim that fails before confirmation
- A confirmed reclaim that is subsequently lost
- Price ending materially below falling 10/20/50-day MAs

Potential holding evidence:

- Confirmed reclaim of nearby eligible MAs
- Reclaimed MAs retained through evaluation
- Price ending above the reclaimed MA with positive slope or improving
  distance

No MA attempt is not automatically failure evidence. The bounce may simply be
too young. Duration and normalized progress must provide context.

## Pullback depth and retained progress

### Terminal pullback depth

Use log distances:

```text
peak_excursion =
    max(ln(Hstar / P0), 0)

terminal_giveback =
    ln(Hstar / CT)

terminal_pullback_depth =
    terminal_giveback
    / max(peak_excursion, excursion_floor)
```

Interpretation:

```text
0      closes at the peak
0.5    gives back half the log excursion
1      closes back at the anchor
>1     closes below the anchor
<0     impossible when Hstar is the window high, barring invalid data
```

When `peak_excursion` is below `excursion_floor`, the ratio is censored and
reported with `insufficient_peak_excursion`.

### Retained progress

```text
retained_progress =
    1 - terminal_pullback_depth
```

Do not clip the persisted raw value. UI may display a bounded percentage and
separately state when price closed below the anchor.

### Post-peak drawdown

Let:

```text
Lpost = min(Li for i >= peak_index)
```

Then:

```text
max_post_peak_pullback_depth =
    ln(Hstar / Lpost)
    / max(peak_excursion, excursion_floor)

post_peak_drawdown_atr =
    ln(Hstar / Lpost)
    / max(atr_pct_pre, volatility_floor)
```

This captures intrawindow damage even if the terminal close later recovers.

### Recent retracement velocity

```text
giveback_per_bar_atr =
    ln(Hstar / CT)
    / max(bars_since_peak * atr_pct_pre, volatility_floor)
```

If `bars_since_peak == 0`, the value is `0` because the peak occurs in the
terminal candle, but peak-candle rejection remains separately observable.

### Pullback interpretation

Potential failure evidence:

- Large terminal giveback
- Price closes at or below the anchor
- Deep post-peak low
- Rapid giveback after a slow ascent

Potential holding evidence:

- High retained progress
- Shallow post-peak pullback
- New high in the terminal candle

Pullback depth and path efficiency are correlated. They are separate
subfeatures for explanation, but their combined score weight must be bounded.

## Derived feature families

The implementation should expose raw metrics and build one directional
subscore per family.

### Duration-efficiency family

Recommended primary input:

```text
duration_efficiency_failure =
    -z(close_progress_per_bar_atr)
```

Optional diagnostics:

```text
-z(close_progress_sqrt_time)
z(bars_since_peak conditional on N)
```

### Path family

```text
path_failure =
    z(1 - path_efficiency_close)
```

If terminal progress is negative, signed path efficiency may strengthen the
failure direction within calibrated clipping.

### Volume-progress family

```text
volume_progress_failure =
    z(log1p(volume_per_atr_close_progress))
```

This family is missing in price-only mode.

### Close-location family

```text
close_location_failure =
    weighted_mean(
        z(0.5 - terminal_clv),
        z(0.5 - recent_clv),
        z(0.5 - volume_weighted_clv), when available
    )
```

### Rejection family

```text
rejection_failure =
    weighted_mean(
        z(recent_upper_wick_fraction),
        z(volume_weighted_rejection_balance), when available,
        z(peak_close_off_high)
    )
```

### MA-reclaim family

```text
ma_reclaim_failure =
    weighted_mean(
        z(ma_failure_fraction),
        z(-ma_confirmed_fraction),
        z(-nearest_overhead_ma_distance_atr)
    )
```

Only eligible, historically computable MAs participate.

### Pullback family

```text
pullback_failure =
    weighted_mean(
        z(terminal_pullback_depth),
        z(max_post_peak_pullback_depth),
        z(giveback_per_bar_atr)
    )
```

Clip or robustly transform heavy-tailed pullback ratios before combination.

## Raw module score

### Robust normalization

For each included family feature, use training-only normalizers:

```text
MAD_i =
    median(abs(x_i - training_median_i))

z_i =
    (x_i - training_median_i)
    / max(1.4826 * MAD_i, normalization_epsilon)

z_i = clamp(z_i, -3, 3)
```

A near-zero training MAD makes that feature unsupported in the artifact. Do
not allow a tiny denominator to create extreme evidence.

### Initial deterministic weights

Recommended initial family weights:

```text
failure_latent =
    0.10 * duration_efficiency_failure
  + 0.20 * path_failure
  + 0.10 * volume_progress_failure
  + 0.15 * close_location_failure
  + 0.10 * rejection_failure
  + 0.15 * ma_reclaim_failure
  + 0.20 * pullback_failure
```

Convert to the shared direction:

```text
failure_score =
    tanh(failure_latent / score_scale)
```

Recommended initial:

```text
score_scale = 2.0
```

Semantics:

- `+1`: strong candle-structure evidence the relief bounce fails
- `0`: neutral, balanced, or contradictory evidence
- `-1`: strong candle-structure evidence the bounce holds or extends

Weights and scale are versioned configuration. They are starting hypotheses,
not production odds.

### Feature coverage and renormalization

Compute weight-aware coverage:

```text
feature_coverage =
    sum(abs(configured family weights for available families))
    / sum(abs(all configured family weights))
```

Recommended:

```text
minimum_feature_coverage = 0.70
```

If coverage is sufficient, renormalize available family weights to their
original total absolute weight. If it is insufficient, the module is
unavailable for scoring, although diagnostics may still be returned.

Missing volume or MA families must not be inserted as zero. Every distinct set
of scored families has a stable `feature_mask`.

Recommended masks:

```text
full-v1
price-ma-v1
price-volume-v1
price-core-v1
insufficient-v1
```

Only a matching calibration artifact may change odds.

### Contradictory evidence

The module must preserve opposing observations. Examples:

- Poor path efficiency but confirmed MA reclaim
- High effort per progress but strong terminal close and retention
- Deep intrawindow pullback but a new high in the terminal candle
- Several upper wicks but increasing close progress per bar

Do not collapse contradictions into missing data. They reduce directional
score magnitude naturally and remain visible in `contradictions`.

### Deterministic evaluation sequence

1. Resolve configuration and version IDs.
2. Load locally stored target candles as of `evaluation_at`.
3. Validate finality, uniqueness, OHLC invariants, interval spacing, and
   freshness.
4. Resolve the frozen anchor candle and anchor price.
5. Exclude the anchor candle from the measurement path under the declared
   intrabar-order policy.
6. Build the effective bounce window and pre-bounce baseline.
7. Compute raw duration, path, volume, close-location, wick, MA, pullback,
   trend, and volatility metrics.
8. Mark missing families and derive the exact feature mask.
9. Apply training-fitted normalizers and calculate `failure_score`.
10. Resolve a point-in-time calibration artifact matching strategy, interval,
    versions, feature mask, and outcome.
11. Produce calibrated or neutral odds.
12. Build deterministic summary, drivers, contradictions, and missing codes.
13. Persist the immutable feature snapshot, finding JSON, and input hash.

## Interpretation and verdict

Recommended presentational thresholds:

```text
failure_score >= +0.60    strong bounce-failure evidence
+0.25 to +0.60            moderate bounce-failure evidence
-0.25 to +0.25            neutral or contradictory
-0.60 to -0.25            moderate holding evidence
failure_score <= -0.60    strong holding evidence
```

Thresholds are versioned UI labels. The rating engine consumes calibrated LLR,
not the label.

### Typical bounce-failure drivers

- Low volatility-adjusted progress per bar
- Low path efficiency
- High relative volume consumed per ATR of progress
- Terminal and recent closes near candle lows
- Repeated upper-wick rejection
- Failed 10/20/50MA reclaim attempts
- Large terminal giveback from the post-anchor high
- Long time since the peak without renewed progress

### Typical holding or extension drivers

- Fast ATR-normalized progress
- Direct close path
- Ordinary volume for substantial progress
- Strong closes near candle highs
- Confirmed and retained MA reclaims
- Shallow pullback and high retained progress
- New high near the evaluation cutoff

### Neutral states

- Too few post-anchor completed candles
- Strong path but deep recent rejection
- Efficient price progress but expensive relative volume
- Good close retention but no MA history
- No decisive movement after volatility normalization

## Standard `EvidenceFinding`

Example full finding:

```json
{
  "module_id": "hyperliquid.bounce_quality.v1",
  "module_name": "Bounce Quality and Efficiency",
  "status": "available",
  "evaluated_at": "2026-06-24T00:00:00Z",
  "subject": "SOL",
  "verdict": "bounce_failure",
  "failure_score": 0.62,
  "reliability": 0.79,
  "freshness": 1.0,
  "confidence": 0.77,
  "calibration_status": "walk_forward_calibrated",
  "log_likelihood_ratio": 0.27,
  "odds_multiplier": 1.31,
  "sample_size": 268,
  "source": {
    "venue": "hyperliquid",
    "instrument": "SOL",
    "interval": "1d",
    "source_mode": "candle_full",
    "anchor_kind": "setup_low",
    "anchor_policy_version": "exclude-anchor-candle-v1"
  },
  "window": {
    "bounce_start_at": "2026-06-15T00:00:00Z",
    "anchor_open_time": "2026-06-15T00:00:00Z",
    "anchor_close_time": "2026-06-15T23:59:59.999000Z",
    "anchor_price": 118.4,
    "first_measurement_open_time": "2026-06-16T00:00:00Z",
    "last_complete_close_time": "2026-06-23T23:59:59.999000Z",
    "bounce_bars": 8,
    "expected_bars": 8,
    "observed_bars": 8
  },
  "metrics": {
    "atr_pct_pre": 0.061,
    "trend_slope_atr": -0.18,
    "close_progress_pct": 0.074,
    "peak_progress_pct": 0.151,
    "close_progress_atr": 1.18,
    "close_progress_per_bar_atr": 0.147,
    "bars_to_peak": 4,
    "bars_since_peak": 4,
    "path_efficiency_close": 0.31,
    "path_efficiency_peak": 0.56,
    "relative_volume_sum": 10.8,
    "volume_per_atr_close_progress": 9.15,
    "terminal_clv": 0.24,
    "recent_clv": 0.31,
    "volume_weighted_clv": 0.36,
    "recent_upper_wick_fraction": 0.43,
    "volume_weighted_rejection_balance": 0.22,
    "peak_close_off_high": 0.71,
    "eligible_ma_count": 3,
    "attempted_ma_count": 2,
    "ma_failure_fraction": 1.0,
    "ma_confirmed_fraction": 0.0,
    "terminal_pullback_depth": 0.51,
    "max_post_peak_pullback_depth": 0.67,
    "retained_progress": 0.49
  },
  "summary": "The bounce used substantial time and relative volume for limited retained progress, with poor closes and failed moving-average reclaims.",
  "drivers": [
    "Only 49% of the peak bounce excursion was retained at the evaluation close",
    "The close path was 31% efficient after volatility normalization",
    "Two eligible moving averages were attempted and neither was confirmed"
  ],
  "contradictions": [
    "The bounce still closed 1.2 pre-bounce ATRs above its anchor"
  ],
  "missing": [],
  "data_quality": {
    "coverage": 1.0,
    "feature_coverage": 1.0,
    "completed_bars": 8,
    "baseline_bars": 50,
    "gap_count": 0,
    "zero_range_bars": 0,
    "stale_seconds": 0,
    "last_complete_close_time": "2026-06-23T23:59:59.999000Z"
  },
  "module_version": "1.0.0",
  "feature_version": "bq-1d-sma-v1",
  "feature_mask": "full-v1",
  "normalizer_version": "bq-norm-2026-06",
  "calibration_version": "bq-cal-2026-06"
}
```

### Required finding fields

The shared contract must expose:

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
window
metrics
summary
drivers[]
contradictions[]
missing[]
data_quality
module_version
feature_version
feature_mask
normalizer_version
calibration_version
```

Recommended verdicts:

```text
bounce_failure
hold_or_extend
neutral
insufficient_evidence
```

`failure_score`, `log_likelihood_ratio`, and `confidence` are distinct:

- `failure_score` is this module's directional candle-structure evidence.
- `log_likelihood_ratio` is its bounded out-of-sample calibrated odds impact.
- `confidence` summarizes data quality and calibration support.
- Final probability belongs to the rating engine.

Raw machine metrics remain unrounded. Examples may be rounded for readability.

## Missing, partial, stale, and failed data

Allowed statuses:

```text
available
partial
unavailable
error
```

### Status behavior

| Condition | Status | Directional metrics | Odds impact |
| --- | --- | --- | --- |
| Full valid candle, baseline, volume, and MA features | `available` | yes | calibrated only for `full-v1` |
| Valid price core, missing volume | `partial` | yes | calibrated only for matching price mask |
| Valid price core, insufficient MA history | `partial` | yes | calibrated only for matching mask |
| Fewer than minimum post-anchor bars | `unavailable` | optional diagnostics | neutral |
| Missing or invalid anchor | `unavailable` | none | neutral |
| Endpoint candle stale or missing | `unavailable` | optional diagnostics | neutral |
| Gap invalidates core path | `unavailable` | partial diagnostics | neutral |
| Feature mask has no matching calibration | `available` or `partial` | yes | neutral |
| Valid features but calibration is provisional | `available` or `partial` | yes | neutral |
| Internal exception | `error` | safe context only | neutral |

### Required degradation rules

- Missing volume omits only volume-dependent metrics and volume-weighted
  aggregates.
- Missing MA history omits only affected MA windows.
- A long MA may be omitted while shorter MAs remain valid.
- Missing `decline_start_at` does not block bounce-only features.
- Missing pretrend history may degrade trend-conditioned normalization only
  when a compatible fallback normalizer exists.
- Missing volatility scale invalidates all ATR-normalized features and normally
  makes the module unavailable.
- A zero-range candle is excluded from CLV/wick aggregates but may remain in
  path and duration features if its close is valid.
- A candle gap that changes the exact path invalidates path-derived scoring.
- A pending MA reclaim is neutral for that MA, not a failure.
- A newly listed coin may produce diagnostics but cannot use an artifact that
  requires unavailable baseline history.
- The evaluator catches exceptions and returns `error`.

### Missing reason codes

At minimum:

```text
target_candles_missing
target_candles_stale
bounce_start_missing
bounce_anchor_price_missing
bounce_anchor_candle_missing
bounce_anchor_ambiguous
bounce_anchor_price_mismatch
evaluation_before_bounce
no_completed_post_anchor_candle
minimum_bounce_bars
duplicate_candles
invalid_ohlc
candle_gap
endpoint_gap
incomplete_current_candle
volatility_history_missing
volatility_scale_zero
trend_history_missing
volume_missing
volume_baseline_missing
volume_baseline_zero
ma10_history_missing
ma20_history_missing
ma50_history_missing
zero_range_candle
flat_path
insufficient_peak_excursion
minimum_feature_coverage
unsupported_feature_mask
normalizer_missing
normalizer_version_mismatch
calibration_missing
calibration_version_mismatch
calibration_stale
```

Do not use the same code for a neutral observed value and absent data.

### Unavailable example

```json
{
  "module_id": "hyperliquid.bounce_quality.v1",
  "module_name": "Bounce Quality and Efficiency",
  "status": "unavailable",
  "evaluated_at": "2026-06-24T00:00:00Z",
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
  "metrics": {},
  "summary": "No completed post-anchor Hyperliquid candle is available at the evaluation cutoff.",
  "drivers": [],
  "contradictions": [],
  "missing": [
    "no_completed_post_anchor_candle"
  ],
  "data_quality": {
    "coverage": 0,
    "completed_bars": 0,
    "stale_seconds": 0
  },
  "module_version": "1.0.0",
  "feature_version": "bq-1d-sma-v1",
  "feature_mask": "insufficient-v1",
  "normalizer_version": null,
  "calibration_version": null
}
```

Every unavailable, error, unsupported, or uncalibrated result contributes:

```text
log_likelihood_ratio = 0
odds_multiplier = 1
```

## Data quality, freshness, and confidence

Recommended components:

```text
window_coverage
baseline_coverage
feature_coverage
finality_quality
anchor_quality
volume_quality
ma_history_quality
freshness_factor
calibration_reliability
```

Example:

```text
data_quality =
    geometric_mean(
        window_coverage,
        baseline_coverage,
        finality_quality,
        anchor_quality
    )

confidence =
    clamp(
        data_quality
        * feature_coverage
        * freshness_factor
        * calibration_reliability,
        0,
        1
    )
```

The exact formula is shared/versioned policy. Confidence may discount a
calibrated contribution but may never:

- Change its sign
- Amplify it above the raw calibrated value
- Create nonzero odds for an uncalibrated finding
- Be displayed as probability

Freshness uses the latest completed candle:

```text
stale_seconds =
    evaluation_at - last_complete_close_time
```

For a historical evaluation exactly at a completed candle boundary, freshness
is `1`. For live evaluation, the allowed lag is one analysis interval plus a
small finalization grace. A stale endpoint makes terminal bounce-quality
evidence unavailable.

## Calibration and odds conversion

### Outcome ownership

Outcome labels are produced by the central strategy evaluator. This module
must not define or optimize a private target.

An initial late-bear short outcome may be:

```text
bounce_failure:
    short reaches the versioned target before stop/invalidation/expiry

hold_or_extend:
    stop or invalidation occurs before the target
```

Target, stop, same-bar collision policy, costs, entry timing, holding window,
and unresolved labels are part of `outcome_version`.

### Calibration unit

One observation is one frozen setup at one decision cutoff:

```text
(setup_id, evaluation_at, module_version, feature_version, feature_mask)
```

Do not create multiple training rows from successive daily evaluations of the
same setup unless the strategy genuinely makes separate decisions and the
calibration accounts for clustered dependence.

### Walk-forward procedure

1. Detect historical setups using only data available at each setup cutoff.
2. Freeze anchor, context, candles, feature mask, and finding inputs.
3. Fit feature normalizers and any score parameters on the training fold only.
4. Generate scores for the next chronological validation fold.
5. Purge training observations whose outcome windows overlap validation.
6. Embargo adjacent periods by at least the maximum outcome holding window
   when shared future candles can affect labels.
7. Fit score-to-failure mappings using only prior out-of-sample predictions or
   a nested training procedure.
8. Concatenate untouched validation predictions for reporting.
9. Publish an immutable artifact with exact version and as-of metadata.

Random train/test splits are forbidden.

### Calibration strata

At minimum, artifacts match:

```text
module_version
feature_version
feature_mask
strategy_id
analysis_interval
anchor_policy_version
outcome_version
normalizer_version
```

Potential reporting or pooled-model strata:

```text
market regime
pre-bounce volatility band
pre-bounce trend band
liquidity band
bounce-age bucket
late-bear entry mode
late-bear stop model
```

Do not publish independent sparse strata merely because their in-sample rates
look different. Use hierarchical shrinkage or a regularized pooled model.

### Score-to-odds mapping

For a calibrated score:

```text
module_odds =
    p_failure_given_score
    / (1 - p_failure_given_score)

base_odds =
    strategy_base_failure_rate
    / (1 - strategy_base_failure_rate)

raw_odds_multiplier =
    module_odds / base_odds

raw_log_likelihood_ratio =
    ln(raw_odds_multiplier)
```

Use beta-binomial bin shrinkage, isotonic calibration with minimum-bin support,
or another documented conservative method. A regularized logistic model may
map family subscores directly, but all reported predictions must remain
out-of-sample.

Recommended safety cap:

```text
raw_log_likelihood_ratio in [-0.60, +0.60]
```

This module overlaps structurally with anchored VWAP/overhead supply. The
central `price-structure` group cap may be tighter than the individual module
cap.

### Effective contribution

```text
quality_factor =
    window_coverage
    * feature_coverage
    * freshness_factor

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

An artifact that fails any compatibility or release gate remains provisional:

```text
calibration_status = "provisional"
log_likelihood_ratio = 0
odds_multiplier = 1
```

### Minimum production gates

Recommended initial gates:

```text
total resolved setups >= 200
walk-forward folds >= 4
effective independent setups >= 120 after clustering
each displayed score bucket >= 25 after shrinkage
no fold supplies more than 50% of validation observations
out-of-sample score/failure relationship broadly monotonic
incremental value beyond setup_score is demonstrated
artifact matches all active versions and feature mask
```

The incremental-value gate is important because the current late-bear setup
already uses bounce size, MA position, and failure below MA10. Calibration
must show that path, close, wick, volume efficiency, and pullback details add
information beyond the detector's existing fields.

### Required reporting

- Setup count and resolved outcome count
- Effective sample size after same-coin/setup clustering
- Strategy base failure rate
- Brier score
- Log loss
- Expected calibration error
- Reliability table by score/probability bucket
- Failure rate by `failure_score` quintile
- Odds lift versus strategy base rate
- Incremental performance versus setup score alone
- Results by feature mask
- Results by interval
- Results by bounce-age bucket
- Results by trend and volatility bands
- Results by liquidity band
- Results by strategy/entry/stop variant
- Fold-to-fold coefficient or mapping stability
- Confidence intervals for LLR buckets
- Performance before and after parser/feature revisions

No production claim should be based on a compelling handful of chart examples
or in-sample feature importance.

## Leakage prevention

The implementation must enforce:

- Use only final candles with `close_time <= evaluation_at`.
- Exclude the live candle even when its current OHLC appears complete.
- Freeze setup-provided `bounce_start_at` and anchor price.
- Never move the anchor to the later lowest low.
- Never choose a more favorable local low after seeing the completed bounce.
- Exclude the anchor candle from post-low path metrics unless a separate,
  explicit boundary-close feature version allows it.
- Select the post-anchor peak only from candles available by `evaluation_at`.
- Use the earliest tie for equal peak highs.
- Compute ATR, volume baselines, trend, and normalizers from data ending before
  the measurement window.
- Calculate moving averages point-in-time from completed historical closes.
- Do not use later confirmation candles to label a reclaim as failed or
  confirmed at an earlier cutoff.
- Keep a reclaim pending when confirmation has not yet occurred.
- Fit all medians, MADs, thresholds, strata, score weights, and calibration
  mappings on training data only.
- Do not select feature families after inspecting the final test period.
- Do not use future liquidity or listing history to decide historical
  eligibility.
- Do not backfill an outage and represent the corrected data as live-available
  unless the backtest policy explicitly models revised-data evaluation.
- Resolve the calibration artifact by `calibration_as_of`; a later artifact
  cannot rewrite an earlier simulation.
- Freeze serialized feature snapshots used for historical decisions.

Required invariance:

> Appending arbitrary future candles after `evaluation_at` must not change the
> canonical serialized finding, selected calibration artifact, feature mask,
> explanations, or input hash for the earlier evaluation.

### Required leakage fixtures

1. **Future candle append:** append extreme highs, lows, volume, and MA crosses
   after the cutoff; earlier finding remains byte-identical.
2. **Future lower low:** append a lower low after evaluation; anchor and window
   remain unchanged.
3. **Future higher high:** append a higher high after evaluation; historical
   peak, pullback, and duration remain unchanged.
4. **Unfinished candle mutation:** repeatedly alter live OHLCV; calibrated
   finding remains unchanged.
5. **Anchor immutability:** alter later candles so another low looks visually
   preferable; stored anchor remains fixed.
6. **Anchor-candle order:** create an anchor candle whose high and low are both
   extreme; verify its high and volume do not enter the measurement window.
7. **MA confirmation cutoff:** a close above MA at evaluation stays pending
   even if future candles later confirm or fail it.
8. **Peak tie determinism:** equal highs use the earliest occurrence in every
   row order.
9. **Baseline isolation:** validation/test candles do not change training ATR,
   volume baselines, medians, MADs, clips, or strata.
10. **Outcome isolation:** later labels do not change an earlier calibration
    artifact.
11. **Calibration as-of:** a newer artifact published later is not selected in
    an earlier simulation.
12. **Pagination/order invariance:** identical candles in different source
    order produce the same normalized window and finding.
13. **Timezone invariance:** equivalent UTC instants expressed with different
    offsets produce identical cutoffs.
14. **Gap awareness:** inserting a missing timestamp changes status/coverage,
    not the observed prices' assumed adjacency.

## Tests

### Candle and window tests

- Parse recorded Hyperliquid `candleSnapshot` rows.
- Preserve canonical HIP-3 instrument names.
- Map `t`, `T`, OHLC, volume, and trade count exactly.
- Reject invalid OHLC geometry.
- Reject duplicate candle keys.
- Exclude incomplete current candle.
- Select the setup-owned anchor candle deterministically.
- Validate setup anchor price against candle range.
- Exclude anchor-candle high, volume, wick, and close path.
- Select the first post-anchor completed candle.
- Use earliest peak-high tie.
- Count expected and observed bars correctly.
- Distinguish endpoint gap from interior gap.
- Preserve true zero volume separately from missing volume.

### Duration and progress formula tests

- Completed bar count
- Wall-clock duration
- Bars to peak
- Bars since peak
- Close and peak log progress
- ATR-normalized progress
- Per-bar progress
- Square-root-time progress
- Negative terminal progress
- Zero/near-zero volatility guard

### Path-efficiency tests

- Strictly rising closes produce efficiency near `1`.
- Equal endpoint with a large round trip produces efficiency near `0`.
- Endpoint below anchor produces negative signed efficiency.
- Flat path emits `flat_path`.
- Peak-path append uses peak high once.
- A large anchor-candle high does not affect path efficiency.
- Gapped bars invalidate exact path scoring.

### Volume-progress tests

- Candle-derived notional proxy
- Trailing median baseline
- Relative-volume sum and mean
- Volume per terminal ATR progress
- Volume per peak ATR progress
- Progress-floor censoring
- Zero baseline handling
- Missing volume degradation
- Base-volume scale change detected by feature/source version
- Same price path with more relative volume produces more failure-oriented
  effort, all else equal

### Close-location tests

- Close at low gives CLV `0`.
- Close at midpoint gives CLV `0.5`.
- Close at high gives CLV `1`.
- Zero-range candle is excluded.
- Terminal, recent, mean, and upper-half metrics
- Volume-weighted CLV
- Missing volume does not remove unweighted CLV

### Wick and rejection tests

- Upper/lower wick and body fractions
- Rejection-balance sign
- Peak-candle close-off-high
- Upper-rejection event count
- Volume-weighted rejection
- Doji and zero-range handling
- Lower-wick-dominant candles oppose failure evidence
- Peak candle wording does not assert intrabar sequence

### Moving-average tests

- Point-in-time SMA10/20/50 calculation
- Eligible overhead-MA selection
- Intrabar attempt and failure
- Close reclaim
- Two-close confirmation
- Pending reclaim at cutoff
- Failed reclaim before confirmation
- Lost reclaim after confirmation
- Multiple attempts capped per MA
- MA distance in ATR units
- MA slope calculation
- Insufficient long-MA history degrades only that MA
- EMA/SMA calibration mismatch rejected

### Pullback tests

- Close at peak gives depth `0`.
- Close halfway in log space gives expected depth.
- Close at anchor gives depth `1`.
- Close below anchor gives depth above `1`.
- Insufficient peak excursion is censored.
- Maximum post-peak pullback
- Giveback velocity
- Terminal new high has zero bars-since-peak giveback velocity

### Trend and volatility normalization tests

- True-range gap handling
- Robust ATR calculation
- Return MAD scale
- OLS pretrend slope
- Baseline ends before the measurement window
- Same raw move in higher volatility yields less normalized progress
- Validation distribution cannot change training normalizers
- Sparse conditional strata shrink to declared parent

### Behavioral tests

Use deterministic synthetic paths:

- Fast monotonic rise, good closes, confirmed MAs, shallow pullback: holding
  evidence.
- Slow choppy rise, heavy relative volume, poor closes, upper wicks, failed
  MAs, deep giveback: failure evidence.
- Efficient rise with one late upper wick: limited failure evidence.
- Choppy path that finishes at a new high: path weakness and retention strength
  appear as contradictions.
- High volume with strong progress: volume alone does not force failure.
- No MA attempt in a young bounce: neutral MA family.
- Confirmed MA reclaim despite mediocre path: holding contradiction.
- Deep post-peak low followed by recovery: terminal retention and intrawindow
  damage are both preserved.
- Price closes below anchor: strong failure direction without numerical
  overflow.

### Missing-data and freshness tests

- Missing target candles
- Missing bounce start
- Missing anchor price with no valid fallback
- Ambiguous anchor candle
- Evaluation before bounce
- No completed post-anchor candle
- Too few bounce bars
- Missing endpoint
- Interior candle gap
- Stale latest completed candle
- Missing volatility baseline
- Missing trend baseline
- Missing volume baseline
- Missing MA10/20/50 history
- Newly listed coin
- Malformed Hyperliquid payload
- Storage read failure
- Internal evaluator exception

### Calibration tests

- Exact version and feature-mask matching
- Different intervals cannot share an artifact
- Anchor-policy mismatch rejected
- SMA/EMA feature-version mismatch rejected
- Provisional artifact yields neutral odds
- Stale artifact yields neutral odds
- Odds multiplier equals `exp(LLR)`
- LLR safety cap
- Reliability can attenuate but not amplify
- Purged chronological folds
- Embargo around overlapping outcome windows
- Same-coin/setup cluster-aware effective sample size
- Incremental model comparison against setup score alone
- Monotonicity/reporting gate

### Leakage tests

- Every fixture listed in the leakage section
- Canonical finding JSON is unchanged after future append
- Pending MA state is unchanged by future confirmation/failure
- Future lower low does not move the anchor
- Future high does not change historical pullback
- Future calibration publication does not alter historical selection

### Contract and resilience tests

- Output validates against shared `EvidenceFinding`.
- `available`, `partial`, `unavailable`, and `error` are supported.
- Disabled module is never instantiated.
- Import, construction, or evaluation failure is isolated.
- Unavailable/error/uncalibrated findings return multiplier `1`.
- Removing the module is equivalent to disabling it.
- Correlation group is `price-structure`.
- Missing volume does not silently become zero.
- Unsupported feature mask cannot use full calibration.
- Setup score and evidence failure score remain separate fields.

### Integration tests

- Read current `data/candles/1d/*.csv` schema.
- Evaluate a recorded late-bear candidate using `local_low` and
  `local_low_time`.
- Persist and reload an immutable bounce-quality feature snapshot.
- Merge REST initialization and later candle updates idempotently.
- Return the module finding in the complete evidence endpoint.
- Render available, partial, provisional, unavailable, and error UI states.

### UI tests

- Duration and progress units are correct for the interval.
- Path efficiency renders as a percentage, not probability.
- Volume effort is labeled relative and candle-derived.
- CLV tooltip explains `0` low and `1` high.
- Wick copy does not claim seller aggression.
- Pending MA reclaim is not shown as failed.
- Confirmed and lost reclaims are visually distinct.
- Pullback depth above 100% clearly means close below anchor.
- Drivers and contradictions render independently.
- Missing volume/MA inputs do not render as zero.
- Odds impact and confidence are separate.
- Provisional evidence clearly shows neutral probability impact.
- Charts omit or visibly mark gaps and exclude the live candle.

## UI and explanation requirements

Card title:

```text
Bounce Quality & Efficiency
```

Primary failure presentation:

```text
Inefficient bounce; gains are being rejected
Odds impact: x1.31
Confidence: 77%
Source: Hyperliquid 1d candles
```

Primary holding presentation:

```text
Efficient bounce; progress is being retained
Odds impact: x0.78
Confidence: 74%
Source: Hyperliquid 1d candles
```

### Required summary metrics

Show:

- Bounce duration in bars and elapsed time
- Close and peak progress in percent and pre-bounce ATR units
- Bars to peak and bars since peak
- Path efficiency
- Relative volume per ATR of terminal progress, when available
- Terminal and recent close location
- Upper-wick/rejection summary
- MA10/20/50 reclaim states, when eligible
- Terminal pullback depth and retained progress
- Pre-bounce ATR and trend context
- Candle coverage, gaps, and latest completed close
- Feature mask
- Calibration status and sample size
- Odds impact

### Recommended concise explanation

> The bounce reached 2.5 pre-bounce ATRs at its peak but retained only 49% of
> that excursion. Its close path was 31% efficient, recent candles closed low
> in their ranges, and two moving-average reclaim attempts failed.

The explanation must distinguish:

- Observed price structure
- Missing inputs
- Calibration status
- Odds impact

It must not say that high candle volume proves distribution or that an upper
wick proves aggressive selling.

### Driver selection

Drivers are selected deterministically from the largest positive normalized
family contributions, maximum three.

Contradictions are selected from the largest negative normalized family
contributions, maximum two.

Do not select explanation text from raw absolute values alone. A 10% bounce
may be large for one coin and ordinary for another after volatility
normalization.

### Optional drill-down chart

Recommended chart layers:

1. Candlesticks for the bounce window
2. MA10, MA20, and MA50 when available
3. Anchor marker and horizontal anchor price
4. Peak marker
5. Evaluation cutoff
6. Relative volume bars
7. Per-candle CLV or rejection markers

Chart rules:

- Mark the anchor candle separately and state that it is excluded from path
  metrics.
- Never plot future candles in a historical finding.
- Show gaps rather than interpolating them.
- Do not plot the live candle as if finalized.
- Use the same candle interval as the finding.
- Tooltips expose exact UTC open and close times.
- MA reclaim state changes should be event markers, not implied from color
  alone.

### UI/API field mapping

| UI element | Finding field(s) | Display rule |
| --- | --- | --- |
| Evidence label | `verdict`, `failure_score` | Versioned thresholds |
| Odds impact | `odds_multiplier`, `log_likelihood_ratio` | `x1.00` plus reason when neutral |
| Confidence | `confidence` | Separate percentage |
| Status | `status` | Available, partial, unavailable, error |
| Source | `source` | Venue, instrument, interval, mode |
| Duration | `window.bounce_bars`, elapsed metric | Bars primary |
| Progress | close/peak progress metrics | Percent plus ATR |
| Path efficiency | `metrics.path_efficiency_close` | Percentage, not probability |
| Volume effort | volume-progress metrics | Show only when available |
| Close location | terminal/recent/weighted CLV | Scale from low to high |
| Rejection | wick/rejection metrics | Neutral candle-geometry language |
| MA states | MA state map and aggregate metrics | Pending/failed/confirmed/lost |
| Pullback | depth and retained progress | Explain values above 100% |
| Trend/vol | `atr_pct_pre`, `trend_slope_atr` | Context, not verdict |
| Missing | `missing[]` | Human labels backed by codes |
| Data quality | `data_quality` | Coverage, gaps, last close |
| Calibration | status/version/sample | Walk-forward badge |
| Versions | version fields | Details/debug panel |

### Provisional and missing copy

Uncalibrated:

```text
Observed inefficient bounce structure; not included in probability because
this feature mode lacks sufficient walk-forward calibration.
```

Price-only partial:

```text
Price-path evidence is available, but candle volume efficiency is missing.
```

Insufficient MA history:

```text
Bounce path is available; moving-average reclaim evidence is incomplete.
```

Unavailable:

```text
No completed post-anchor Hyperliquid candle is available at this cutoff.
```

## Stored data recommendations

Reuse the shared `hl_market_candles` schema described by the evidence engine.
Add immutable module snapshots.

### `bounce_quality_feature_snapshots`

| Field | Type | Description |
| --- | --- | --- |
| `setup_id` | string | Evaluated setup |
| `module_version` | string | Module implementation |
| `feature_version` | string | Exact formulas |
| `feature_mask` | string | Available scored families |
| `strategy_id` | string | Setup family/configuration |
| `coin` | string | Canonical Hyperliquid instrument |
| `analysis_interval` | string | Candle interval |
| `evaluation_at` | timestamp | Exact cutoff |
| `bounce_start_at` | timestamp | Frozen setup boundary |
| `anchor_candle_key` | string/JSON | Exact source candle |
| `anchor_price` | decimal | Frozen anchor |
| `anchor_policy_version` | string | Intrabar-order policy |
| `window_start` | timestamp | First measurement candle |
| `window_end` | timestamp | Last completed candle |
| `normalizer_version` | string/null | Training-fitted normalizer |
| `feature_values_json` | JSON | Raw and normalized metrics |
| `raw_score` | decimal | Directional score |
| `data_quality_json` | JSON | Coverage and gap state |
| `finding_json` | JSON | Exact emitted finding |
| `input_hash` | string | Ordered candles, context, and config hash |
| `created_at` | timestamp | Audit timestamp |

Recommended unique key:

```text
(setup_id, module_version, feature_version, evaluation_at)
```

Snapshots used for decisions/backtests are immutable. A recomputation with new
features creates a new version.

### `bounce_quality_calibrations`

| Field | Type | Description |
| --- | --- | --- |
| `calibration_version` | string | Immutable artifact ID |
| `module_version` | string | Module version |
| `feature_version` | string | Formula version |
| `feature_mask` | string | Supported families |
| `normalizer_version` | string | Exact training normalizers |
| `strategy_id` | string | Supported setup family |
| `analysis_interval` | string | Supported candle interval |
| `anchor_policy_version` | string | Supported anchor rule |
| `outcome_version` | string | Central label definition |
| `train_start` | timestamp | First training cutoff |
| `train_end` | timestamp | Last training cutoff |
| `publication_at` | timestamp | Artifact availability |
| `sample_size` | integer | Labeled setups |
| `effective_sample_size` | decimal | Cluster-adjusted support |
| `base_failure_rate` | decimal | Training base rate |
| `normalizer_json` | JSON | Medians, MADs, strata, clips |
| `model_json` | JSON | Score/feature-to-odds mapping |
| `metrics_json` | JSON | Out-of-sample metrics |
| `artifact_hash` | string | Integrity hash |

## Implementation recommendations

### Recommended files

```text
src/qualla/evidence/contracts.py
src/qualla/evidence/registry.py
src/qualla/evidence/modules/hyperliquid_bounce_quality.py
src/qualla/evidence/features/bounce_quality.py
src/qualla/evidence/features/candle_geometry.py
src/qualla/evidence/calibration/bounce_quality.py
src/qualla/evidence/storage.py

src/qualla/hyperliquid.py
src/qualla/storage.py
src/qualla/late_bear.py
src/qualla/ui_server.py
src/qualla/ui_static/app.js
src/qualla/ui_static/styles.css

tests/evidence/modules/test_hyperliquid_bounce_quality.py
tests/evidence/features/test_bounce_quality_formulas.py
tests/evidence/modules/test_bounce_quality_missing_data.py
tests/evidence/modules/test_bounce_quality_leakage.py
tests/evidence/calibration/test_bounce_quality_calibration.py
tests/evidence/integration/test_bounce_quality_late_bear.py
tests/evidence/test_optional_module_resilience.py
```

These are recommendations, not authorization to duplicate shared code.

### Repository-specific guidance

- Extend `src/qualla/hyperliquid.py` and its existing `normalize_candles`
  function for explicit `interval`, `is_final`, parser version, and canonical
  storage fields instead of creating another Hyperliquid HTTP client.
- Extend `src/qualla/storage.py` or place evidence storage behind a compatible
  adapter. Preserve current CSV workflows until a deliberate migration.
- Reuse `src/qualla/signals.py::prepare_ohlcv` validation concepts, but do not
  mutate setup detection behavior while introducing evidence.
- Reuse the current late-bear setup's `local_low_time` and `local_low` as the
  frozen anchor through an adapter.
- Do not import private `_with_indicators`, `_pullback_failed_below_mas`, or
  `_score` functions from `src/qualla/late_bear.py` into the evidence module.
  Move shared indicator math to a neutral feature utility or implement a
  versioned evidence-specific calculation with tests.
- Do not reuse the current late-bear `bounce_score` as evidence. It scores
  proximity to an 18% bounce and does not measure path efficiency, close
  quality, volume effort, wick rejection, or retained progress.
- Preserve setup `setup_score` unchanged. Add evidence alongside it.
- Add API presentation through `src/qualla/ui_server.py`; final probability
  calculation remains in the shared rating engine.
- Keep evidence imports optional so the existing CLI, scanner, backtests, and
  UI work when the package is absent or disabled.

### Recommended module interface

```python
class HyperliquidBounceQualityModule:
    module_id = "hyperliquid.bounce_quality.v1"
    correlation_group = "price-structure"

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
context.strategy_id
context.evaluation_at
context.bounce_start_at
context.bounce_anchor_price
context.bounce_anchor_kind
context.decline_start_at
context.analysis_interval
context.outcome_definition
context.market_data
context.calibration_as_of
```

### Recommended internal boundaries

```text
Hyperliquid collector
    -> normalized final candle storage
    -> setup-to-evidence context adapter
    -> bounce-window resolver
    -> candle feature extractor
    -> training-fitted normalizer
    -> module evaluator
    -> calibration lookup
    -> EvidenceFinding
```

Each layer should be testable without network access.

Suggested pure functions:

```python
resolve_bounce_window(...)
validate_candle_frame(...)
compute_prebounce_scale(...)
compute_duration_progress(...)
compute_path_efficiency(...)
compute_volume_progress(...)
compute_close_location(...)
compute_wick_rejection(...)
classify_ma_reclaims(...)
compute_pullback_depth(...)
build_bounce_quality_score(...)
build_bounce_quality_explanation(...)
```

Pure feature functions should accept immutable frames/config and return typed
results plus missing reason codes.

### Recommended configuration

```yaml
evidence:
  modules:
    hyperliquid_bounce_quality:
      enabled: true
      correlation_group: price-structure
      analysis_interval: 1d
      anchor_policy: exclude-anchor-candle-v1
      minimum_core_bars: 3
      recommended_full_bars: 5
      maximum_bounce_bars: null
      finalization_grace_seconds: 5
      stale_grace_seconds: 300

      volatility:
        window: 20
        minimum_bars: 15
        estimator: median_true_range_pct

      trend:
        window: 20
        minimum_bars: 15
        estimator: log_close_ols

      volume:
        enabled: true
        baseline_window: 20
        minimum_baseline_bars: 15
        progress_floor_atr: 0.25

      close_location:
        recent_window: 3

      rejection:
        recent_window: 3
        event_upper_wick_fraction: 0.40

      moving_averages:
        type: sma
        windows: [10, 20, 50]
        confirmation_bars: 2
        slope_window: 3

      scoring:
        minimum_feature_coverage: 0.70
        score_scale: 2.0
        family_weights:
          duration_efficiency: 0.10
          path: 0.20
          volume_progress: 0.10
          close_location: 0.15
          rejection: 0.10
          ma_reclaim: 0.15
          pullback: 0.20
        maximum_log_likelihood_impact: 0.60
```

All score-affecting configuration contributes to `feature_version` or an
immutable configuration hash.

### API exposure

Expose through the complete response:

```http
GET /api/evidence/{setup_id}
```

Optional diagnostic endpoint:

```http
GET /api/evidence/{setup_id}/modules/hyperliquid.bounce_quality.v1
```

The diagnostic response may include per-candle geometry and MA event states.
It does not own final probability.

## Optional Lego-module contract

Register through capability discovery:

```python
registry.register(
    module_id="hyperliquid.bounce_quality.v1",
    factory=HyperliquidBounceQualityModule,
    correlation_group="price-structure",
    required_capabilities={
        "hyperliquid_final_candles",
        "setup_bounce_anchor",
    },
    optional_capabilities={
        "candle_volume",
        "long_ma_history",
        "decline_boundary",
    },
)
```

Behavior:

- If disabled, the registry does not instantiate it.
- If required capabilities are absent, the engine records unavailable or omits
  it according to the shared registry policy.
- If candle volume is absent, select a compatible price-only feature mask.
- If long-MA history is absent, omit unsupported MA windows.
- Import, construction, and evaluation failures are isolated.
- No other module imports implementation details from this module.
- The module does not mutate setup candidates or candle storage.
- The rating engine accepts zero, one, or many findings.
- Removing the module produces the same setup list and base strategy result as
  disabling it.

This preserves the Lego property: bounce-quality evidence can be added or
removed without changing setup generation, execution simulation, or unrelated
evidence.

## Acceptance criteria

The module is ready for integration when:

- It consumes only locally stored, completed Hyperliquid candles.
- It uses a frozen setup-owned bounce anchor and never searches for a better
  low.
- It explicitly avoids unsupported anchor-candle intrabar ordering.
- It computes duration, path efficiency, volume per progress, close location,
  wick/rejection, MA reclaim, pullback, and trend/volatility normalization with
  tested formulas.
- It supports valid full and partial feature masks.
- Missing metrics are null with machine-readable reason codes.
- It returns valid `available`, `partial`, `unavailable`, and `error` findings.
- Missing, failed, mismatched, stale, and uncalibrated states always contribute
  neutral odds.
- Historical findings are unchanged when future candles are appended.
- MA reclaim state is evaluated only with candles available at the cutoff.
- Calibration is chronological, purged, embargoed, and out-of-sample.
- Calibration demonstrates incremental value beyond the existing setup score.
- The `price-structure` group prevents double counting with anchored
  VWAP/overhead-supply evidence.
- The UI explains supporting evidence, contradictions, missing data, candle
  coverage, and calibrated odds impact.
- Existing scanner, backtest, CLI, and UI behavior is unchanged when the module
  is disabled or absent.

## References

- [Hyperliquid Info endpoint](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint)
- [Hyperliquid perpetuals Info endpoints](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint/perpetuals)
- [Hyperliquid WebSocket subscriptions](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/websocket/subscriptions)
- [Hyperliquid historical data](https://hyperliquid.gitbook.io/hyperliquid-docs/historical-data)
- [Official Hyperliquid Python SDK](https://github.com/hyperliquid-dex/hyperliquid-python-sdk)

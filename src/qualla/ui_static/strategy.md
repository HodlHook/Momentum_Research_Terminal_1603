# The strategy is a sequence, not a signal

The terminal looks for a simple market behavior: a forceful move, a controlled pause, and a clear level where the next move either proves itself or fails. The original research described that behavior on the long side. This project translated it into crypto-perpetual data, mirrored it for shorts, and then tested which variations deserved to survive.

> The edge is not “price crossed a line.” It is momentum, structure, market context, and asymmetric risk arriving at the same place.

## What the scanner actually sees

Every candidate begins with the same structural grammar:

- A first leg of at least 12% completed in roughly 3–7 daily candles.
- A 6–14 candle consolidation after that impulse.
- Repeated contact with a horizontal decision level.
- Price occupancy in the strong half of the range for longs, or the weak half for shorts.
- A 10-day / 20-day moving-average relationship that agrees with direction.
- Enough average daily range and liquidity to make the opportunity tradable.

The live row keeps the raw ingredients visible: first-leg return, base duration, touches, occupancy, ADR, recent returns, funding, liquidity, trigger, stop, target, and risk/reward. The setup score summarizes detection quality; it does not replace those facts.

## Where the starting hypothesis came from

The source study consolidated 2,578 stocks, including 963 successful breakouts and 615 failed breakouts from 2017–2022. It found that the best breakouts tended to share a strong first leg, controlled consolidation near resistance, a visible “front line,” favorable regime, and enough volatility.

That study is the hypothesis generator—not crypto proof. The codebase re-tests the mechanics on separate Hyperliquid and Binance-futures histories with explicit fees, slippage, funding assumptions, chronological evaluation, and venue-aware data boundaries.

## The original long

The long setup follows Qullamaggie’s momentum logic:

1. Price moves hard enough to establish genuine momentum.
2. It pauses without giving back the move.
3. Closes remain concentrated near resistance.
4. Resistance is touched often enough to become a visible trigger.
5. The trade is taken only when price proves the next leg.

The target begins with momentum symmetry: the first leg provides a rough expectation for the next leg. The stop belongs to the setup’s invalidation, not to an arbitrary percentage.

## Why the short side emerged

The breakdown is the long setup’s mirror image: a fast decline, a weak consolidation near support, and a clean support failure. But the research produced a second short idea as well.

Some coins remain structurally weak after the broad market stops falling. They bounce because BTC bounces, fail to recover relative strength, and roll back through a short moving average. That is the late-bear relief-rally failure: short the coin-specific failure while the market provides the contrast.

This distinction matters. “Everything is dumping” is not the same edge as “BTC recovered and this coin still cannot stand up.”

## What survived testing

The project keeps separate strategy buckets because they have different payoff shapes:

- **Original short bear** is a higher-win-rate, smaller-winner tactical short.
- **Home-run weak bear** accepts a lower hit rate to preserve large runner outcomes.
- **Strict 10MA failure** adds relative weakness, bounce shape, and risk constraints before taking an earlier failure entry.
- **Raw 10MA failure** remains a control, not a promoted strategy; an unfiltered moving-average failure was not sufficient by itself.

The most important loss-control finding was uncomfortable and useful: aggressive breakeven rules can make the loss column look better while destroying the right tail. Better filters and better entries often preserve more expectancy than choking a potential home run.

No variant becomes a scanner rule merely because it wins in one sample. It must improve its own baseline, keep enough trades, survive rolling walk-forward evaluation, avoid excessive dependence on one outlier, and have a daily execution rule that can actually be followed.

## Setup score is not evidence probability

The setup detector and the evidence engine answer different questions.

**Setup score:** How cleanly does this chart match the encoded pattern?

**Evidence rating:** Given this setup, do independent market observations lean toward failure or continuation, and how trustworthy is that lean?

The evidence engine reads relative strength, trade flow, positioning, spot/perp leadership, bounce quality, overhead supply, sector breadth, participation, supply pressure, and order-book liquidity. Missing or uncalibrated modules contribute neutral odds. Correlated modules share capped evidence budgets. Probability and confidence remain separate.

That separation prevents a clean-looking chart from being mistaken for calibrated odds.

## The daily decision process

The home view is deliberately a triage desk:

1. **Detect:** Read the raw setup and its trigger, invalidation, target, and tradability.
2. **Compare:** Use the Hyperliquid screener to see whether the coin is a leader, a bear-market holder, or a broken rally relative to BTC.
3. **Challenge:** Read the evidence summary, its strongest drivers, contradictions, missing inputs, and confidence.
4. **Inspect:** Open the chart and verify the level geometry rather than trusting a score in isolation.
5. **Size:** Risk from the invalidation distance and liquidity constraints; never from conviction language alone.

The result can still be “no trade.” The terminal is a decision instrument, not an obligation machine.

## Risk boundaries

- This is research and decision support, not autonomous execution.
- Hyperliquid provides the live venue view; Binance futures expands historical samples without pretending execution is identical.
- Backtests include conservative assumptions, but candle data cannot reproduce every intrabar path or fill.
- Funding, liquidity, and market-cap inputs may be missing or stale and are labeled accordingly.
- Current terminal metrics are the operational authority. Figures in research documents are dated snapshots of a particular run.
- Production probability requires point-in-time, out-of-sample calibration. Provisional rankings must not be read as certainty.

## What remains deliberately unproven

The project is strongest where the data is explicit and weakest where historical reconstruction is impossible. Order-book state and trade-flow history cannot be recreated before collectors were running. Sector taxonomy and spot/perp mapping still need point-in-time coverage. News, social buzz, and token-supply catalysts remain a planned layer.

Those gaps stay visible. A missing input is not silently converted into bearish or bullish evidence.

## Source trail

The narrative is curated from `README.md`, `Qullamaggie Breakout Research.md`, `loss_control_testing_plan.md`, and `docs/evidence-engine/`. The terminal, generated reports, and walk-forward artifacts remain the source of truth for current results.

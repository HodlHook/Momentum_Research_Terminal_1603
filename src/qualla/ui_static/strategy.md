# What I tested, what the data rejected, what survived

I built this terminal because I do not trust my own conviction without data behind it. It takes one trading idea — momentum structure in crypto perps — and forces every version of it through the same trial: code it, test it against its own baseline, expand the sample, and throw it out if it only works in one slice of data or one regime.

This page is the record of that process, and the failures come first, because they are the most useful part. Anyone can show a curve that went up. The part worth reading is what got removed, why, and what the removal cost.

1R = the distance from entry to invalidation. Risk per trade is a fixed fraction of the book, set from invalidation and nothing else.

The test universe: 191 Binance futures assets, 200,817 daily bars, 2019-09-08 to 2026-06-19. Live trading happens on Hyperliquid; the Binance history exists to make the sample large enough to be honest. They are not the same venue, and I do not pretend execution transfers perfectly. All figures are net of an assumed 5 bps fee per side plus 5 bps adverse slippage on entry and exit; funding is not modeled in the large Binance study.

The research leans short because the strongest tested behavior was weak coins failing to recover while BTC stabilizes. It is not short-only — a clean long with real relative strength still gets shown — but the data pushed toward the short side and I followed the data, not my preference.

## The rules the research obeys

Every result on this page had to clear the same bar before I was allowed to believe it.

- A good number on a small sample is a hypothesis, not a result. It earns nothing until the sample expands.
- Correlated trades do not count as independent evidence. On an average signal day this system fires about 3.4 shorts on the same theme; they are closer to one bet than four.
- If a filter improves the number, I have to be able to say which part of the filter is doing the work. "More filters until it looks good" is curve fitting with extra steps.
- Calibration is chronological walk-forward with purged overlapping outcomes. Random train/test splits leak regime information and make everything look smarter than it is.
- If something fails the bar, it comes out of the terminal — not into a footnote, not behind a toggle. Removed means removed.

> If a result only survives when I don't look too closely, it isn't a result.

## What the data rejected

**The original short — a mirrored breakout.** Fast decline, weak consolidation at support, breakdown. In the small sample it looked like a business: 185 trades, 55.1% win rate, +0.183R expectancy, 1.60 profit factor. Expanded to the full universe it went flat: 1,186 trades, +0.004R, 1.01 profit factor. That was not an edge decaying. That was a small sample being nice to me.

**Raw 10MA failure.** 970 trades, 27.7% win rate, -0.092R expectancy, 0.84 profit factor. A moving-average break, on its own, is nothing. Rejected as a standalone, kept as a control so the filtered version has something honest to be compared against.

**Breakeven after +1R.** On home-run style shorts, moving the stop to breakeven once the trade showed +1R felt like discipline. The data disagreed: expectancy dropped from +0.704R to +0.504R and the average win fell from +2.869R to +1.875R. The stop at invalidation is never negotiable — but protecting open profit early was just paying for comfort with the right tail. The rule made the equity curve easier to look at and the strategy worse to trade, and the comfortable version lost.

## The best number I ever deleted

This one deserves its own section, because it is the closest I came to fooling myself with my own spreadsheet.

Shorting weak alts only when BTC held its 50-day moving average looked like a real regime edge: +0.50R expectancy above the average versus +0.01R below it, a +0.49R gap, permutation p effectively zero. I wanted to keep it. It was already wired into the terminal.

The problem was the counting. Those 1,380 trades were not 1,380 independent bets — the same-day clusters meant the sample was voting multiple times with one opinion. Collapsed to one observation per day with a month-block bootstrap, the gap shrank to +0.36R with a 95% confidence interval of [-0.04, +0.76]. The lower bound touches zero.

Then the year-by-year view finished it. The effect was carried by 2023, 2024 and 2026 — and in 2025, the largest recent year with 533 trades, it was absent: +0.36R above the average, +0.34R below. A regime filter that disappears for an entire year is not a gate I can size real risk on.

I removed it from the terminal on 2026-07-03. My honest read is that a small effect exists, maybe +0.2R to +0.35R in some bull phases — real in direction, too unstable to trade. The first analysis was not wrong about the sign. It was wrong because I let correlated trades testify as independent witnesses. Deleting it stung, which in my experience is a decent sign it was the right call.

## The engine that refuses to publish

The terminal has an Evidence layer that was designed to output calibrated failure probabilities for every live setup. It has a hard release gate: chronological walk-forward calibration with purging, and the model's log-loss has to beat a coin flip.

My own features cannot pass it. The best module came in at 0.6947 log-loss against the 0.6931 coin-flip line. The feature-to-outcome correlations run between -0.065 and +0.059 — noise. On this dataset, the bounce-failure outcomes are statistically indistinguishable from a coin flip.

So the terminal shows no probabilities. The Evidence panel presents descriptive context only — what each module actually observed — with no score, no verdict, no percentage.

I could have loosened the gate and shipped the numbers. They would have looked professional, and nobody would have checked — except I would have been the one trading on decoration. The gate stays. If a probability ever appears on that panel, it will be because it earned its way through, not because the page looked empty without it.

## What survived — held loosely

**Home-run weak bear.** 116 trades, 40.5% win rate, +0.704R expectancy, +2.869R average win, +3.205R median win, 2.54 profit factor. It loses roughly six trades in ten and makes its living on the right tail. Everything about managing it follows from that shape — which is exactly why the breakeven rule above could not stay.

**Strict filtered 10MA failure.** BTC's 20-day return stable or positive, the coin deeply weak over 90 days, a contained bounce, then failure back under the 10MA. 67 trades, 53.7% win rate, +1.164R expectancy, 3.77 profit factor. The filters that matter are regime and relative weakness — "BTC bounced and this coin still cannot stand up" is a different fact from "everything is dumping." But 67 trades across seven years is not a career; it is a lead I treat with respect, not a number I lean on.

**The pilot entry.** Half size at trigger, full size only if the trade confirms with +1R within 3 bars. On the strict bucket this lifted expectancy from +1.164R to +1.265R, cut the average loss from -0.907R to -0.637R, and raised the profit factor from 3.77 to 5.29. The lesson generalizes: the durable improvements came from taking less risk before confirmation, not from protecting profit after it. Better entries beat cleverer exits.

## The two layers the chart cannot show

Chart structure is close to a commodity. Every trader on the venue sees the same breakdown, the same failed bounce, the same level. The differentiated information in this terminal is who is on the other side of the trade — and that lives in two layers price cannot show by itself.

**Smart Money flow.** For every live setup, the terminal collects the recent Hyperliquid trades of labeled wallets — consistently profitable or institutionally managed operators. It separates their buying from their selling, totals the notional on each side, counts distinct wallets, and keeps execution price and time where known. If a weak coin is being sold by strong operators into a failed bounce, the short thesis has independent support. If those same wallets are buying the level aggressively, that alone is a reason to slow down or pass. It is not a copy signal — labeled coverage is incomplete, a large trader may be hedging elsewhere, and one 24-hour window is not a portfolio — which is exactly why it informs the decision instead of commanding it.

**Positioning.** The engine ranks the live candidates cohort-style, the way COT reports rank futures positioning: open interest against volume, funding persistence, long/short skew, and how leveraged the book is. On top of that it builds the maps — where the fuel is (crowded positions that must unwind), where the walls are (liquidation clusters), where the pain is (the levels that put the most positions underwater), and where positions are being defended. Then it models the mechanics: cascade ladders that estimate how one liquidation level feeds the next, stop-sweep scenarios, cross-margin contagion stress across correlated books, and a volatility-scaled impact model for what a given flow should do to price. Every scenario is graded afterward against what actually happened, so the engine is forced to keep score on itself.

This matters exactly where the tested setups live. A weak coin pressing support is a nomination. The same coin pressing support with crowded longs and stacked liquidations just below it is a thesis — the market has fuel for the move. And the same read can veto the trade: if the short side is already the crowd, squeeze risk is the biggest enemy on the position, and no clean chart fixes that.

The ledger is public; readability is not. The work in these two layers is knowing which activity matters, organizing it around the setup, and recognizing accumulation, distribution, or crowding before it becomes obvious in price. One honest caveat, because this page holds everything to the same standard: these layers have not yet been through the backtest trial the setups went through. That is the next research block — same bar, same walk-forward, same willingness to remove what fails. Until then, they carry the most weight in the discretionary read precisely because they are the part nobody else at the screen is looking at.

## The daily sequence

The terminal exists to make every idea walk the same path before it can touch capital.

1. The scanner measures structure: first-leg size, base duration, level touches, range position, moving-average relationship, ADR, liquidity, trigger, invalidation, target, reward-to-risk. Its score answers one question — how closely does this chart match the tested pattern — and nothing else. It nominates. It never decides.
2. Market Screener checks behavior on today's Hyperliquid tape: pressure versus BTC, funding, liquidity, and whether the coin trades like a leader, a laggard, or a failed bounce. For shorts, the question is not "is it down" but "is BTC steady while this coin still cannot recover."
3. Then come the two questions that carry the most weight in the read: Smart Money shows whether proven operators are buying or selling the same instrument, and Positioning shows how the crowd is arranged around it — fuel, walls, pain, and the forced flow a move would trigger.
4. Evidence lays out its module-by-module observations as plain context — no probabilities, for the reason above — a structured list of what agrees and what contradicts.
5. Last comes the manual chart read, and size is set from invalidation, nowhere else.

The most common output of the whole sequence is "no trade." That is not the terminal failing. That is the terminal working.

## What I don't know yet

- Whether the strict 10MA edge survives the next regime. 67 trades is thin, and I have already watched one regime filter evaporate in 2025.
- Whether Smart Money flow and positioning reads add measurable expectancy, or only feel like they do. That is the next research block: same bar, same walk-forward, same willingness to delete.
- How much the Binance-history results degrade under real Hyperliquid execution — fills, funding, and liquidity are not identical, and I have not quantified the gap.
- Whether the current no-signal verdict from the Evidence engine is a feature problem or a truth about these setups. It may simply be that bounce failures at this timeframe are close to a coin flip, and the edge has to come from elsewhere in the stack.

I keep this list on the page on purpose. The previous version of this page was more confident. It was also wrong in two places this one had to correct.

## Why it looks like this

I built this because I do not want to trade from vibes, and because I know exactly what I would do without it: fall in love with a clean chart and argue with the exits.

The terminal is a journal that argues back. Every idea passes the same sequence, every claimed edge has to survive expansion and honest counting, and everything that fails comes out — the regime gate is gone, the probabilities are unpublished, the flat variants are demoted to controls. The survivors are traded with the humility their sample sizes deserve.

This page is not meant to prove I have an edge. It is meant to show what I do when I find out I don't.

## How each page is used

The terminal has seven views. This is the job of each one, in the order they get used on a live candidate.

1. **Setups** — the day starts here. Each card is one nominated chart with its structure measurements: trigger, invalidation, target, liquidity, reward-to-risk, and the setup score. The score means "matches the tested pattern" and nothing more. Cards are candidates, not trades.
2. **Market Screener** — the tape check. Relative pressure versus BTC, funding, liquidity, and how the coin is behaving: leader, laggard, bear-market holder, broken rally, failed bounce. For a short, this is where "BTC is steady and this coin still cannot recover" gets confirmed or denied.
3. **On-chain Analysis** — the Smart Money layer. Buy and sell notional from labeled wallets in the same perp, distinct wallet counts, execution prices where known. It is read for agreement or contradiction with the setup direction: strong operators selling into the failed bounce supports the short; strong operators buying the level is a reason to pass.
4. **Positioning** — the crowd layer. The cohort ranking plus the maps: where the fuel is, where the liquidation walls are, where the pain sits, and the cascade scenarios a trigger would set off. It answers whether the move has forced flow behind it — or whether the short side is already the crowd and the squeeze is the real risk.
5. **Evidence Ratings** — the referee. Module-by-module descriptive reads: Smart Money flow, relative strength, overhead supply, sector breadth, bounce quality. No probabilities, for the reasons above. It is used as a structured list of what agrees and what contradicts before capital is committed.
6. **Trade Charts** — the audit trail. Full price history with every backtested trade marked in place: entries, exits, and the levels each setup keyed off. It serves two jobs: verifying the historical variants behave the way their statistics claim, and reading a live candidate with its own tested history visible on the chart.
7. **Playbook** — this page. The rules, the record, and the reasons, written down where I have to look at them.

The sequence ends the same way every time: chart read by hand, size from invalidation, and "no trade" accepted as a good day's work.

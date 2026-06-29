# Qullamaggie Breakout Research
## Quantitative Framework for Scanner, AI Models and Trading Bot Development

---

# Executive Summary

This document consolidates findings from multiple deep-dive studies based on the Qullamaggie breakout methodology.

The research analyzed:

- 2,578 stocks
- 963 successful breakouts
- 615 failed breakouts ("breakdowns")
- 6 years of market data (2017–2022)
- Daily and intraday data
- Sector and market regime analysis
- Biotech-specific analysis

The goal is to transform the discretionary Qullamaggie breakout methodology into a systematic framework suitable for:

- Stock scanners
- Quantitative research
- Machine learning models
- Automated trading systems
- Portfolio management systems

---

# Core Principle

A breakout is not simply a stock making new highs.

A breakout is:

> A stock that experienced strong momentum, entered controlled consolidation, maintained relative strength, and then breaks through a clearly defined resistance level.

The edge comes from:

- Momentum persistence
- Institutional accumulation
- Favorable market conditions
- Sector strength
- Risk management

---

# Statistical Foundation

## Universe Studied

Criteria:

- Stock price > $3
- Average daily volume > 100,000 shares
- No ETFs
- No biotech stocks (main dataset)
- January 2017 – December 2022

Total universe:

- 2,578 stocks

Breakouts identified:

- 963

Breakdowns identified:

- 615

---

# Market Cap Findings

## Breakouts by Market Cap

### Below $10 Billion

- 837 breakouts

### Above $10 Billion

- 126 breakouts

Result:

Large-cap stocks produce significantly fewer breakouts.

There were approximately:

- 63% fewer breakouts above $10B market cap

---

## Preferred Market Cap Range

Ideal:

- $1B – $10B

Acceptable:

- $300M – $10B

Probability decreases as market capitalization increases.

---

# Market Regime Analysis

## Most Important Filter

The market regime is more important than individual stock selection.

---

## Successful Breakout Environment

### Bullish Market

Most favorable environment.

Characteristics:

- SPY trending higher
- SPY 10-day MA above 20-day MA
- Frequent breakout clusters

---

### Sideways Market

Acceptable environment.

Breakouts still occur regularly.

---

### Bear Market

Least favorable environment.

Only:

- 8.3% of successful breakouts occurred during downtrending markets

---

## Market Filter Rule

Avoid aggressive breakout trading when:

- SPY is in a downtrend
- SPY 10-day MA is below 20-day MA

In severe corrections:

- Stop trading breakouts entirely

---

# Breakout Clustering

One of the strongest findings.

Breakouts do not occur randomly.

They appear in clusters.

---

## Market Clusters

Examples:

- Early 2021
- Energy sector in 2022

Multiple breakouts occur within a short time window.

---

## Sector Clusters

When one stock breaks out:

- Scan related stocks immediately.

Sector momentum frequently creates multiple breakout candidates simultaneously.

---

## Trading Implication

Track:

- Breakouts per sector
- Breakouts per week
- Breakouts per market regime

These metrics can serve as market health indicators.

---

# Ideal Breakout Structure

---

## Phase 1: First Leg

### Duration

Most common:

- 3–7 trading days

Observed in:

- 72% of successful breakouts

---

### Magnitude

Minimum:

- 12%

Preferred:

- 20%+
- 30%+
- 50%+

The stronger the first leg, the better.

---

## First Leg Rule

Minimum requirement:

- +12% move
- Completed within 7 trading days

---

# Phase 2: Consolidation

After the first leg, the stock enters consolidation.

---

## Typical Duration

Most common:

- 7–12 trading days

Can extend longer.

---

## Characteristics

- Tight range
- Volatility contraction
- Price remains near highs
- Controlled pullbacks

---

## Consolidation Rule

Minimum:

- 6 trading days

Preferred:

- 7–12 trading days

---

# Front Line Concept

One of the most important discoveries.

---

## Definition

The Front Line is:

- Horizontal resistance
- Upper boundary of consolidation

Present in:

- 89% of successful breakouts

---

## Importance

The breakout occurs when price crosses this level.

This is the key trigger level.

---

## Trading Rule

Identify:

- At least 2 resistance touches
- Clearly visible horizontal resistance

This becomes the breakout trigger.

---

# Moving Average Structure

A common characteristic across successful breakouts:

10-day moving average remains above 20-day moving average.

---

## Interpretation

Indicates:

- Momentum remains intact
- Buyers remain in control

---

## Rule

Reject setups where:

10MA < 20MA

during consolidation.

---

# ADR (Average Daily Range)

ADR is a critical volatility filter.

---

## Findings

Below 4% ADR:

- Significantly more failures

Above 4% ADR:

- Much better breakout performance

---

## Preferred ADR

Minimum:

- 4%

Ideal:

- 4.5–5%+

---

## Rule

Require:

ADR ≥ 4%

---

# Breakout Timing

## Liftoff Candle

Definition:

The 30-minute candle that breaks through the Front Line.

---

## Distribution

### First 30 Minutes

54.3%

### First Hour

69%

### Before Noon

86%

### Afternoon

Very rare

---

## Implication

Most breakout opportunities occur:

09:30 – 11:30 EST

---

# Entry Strategy

Ideal entry:

- During the Liftoff Candle
- As resistance is crossed

---

## Stop Placement

Most logical stop:

- Low of Liftoff Candle

Advantages:

- Tight risk
- Early participation
- Favorable reward/risk ratio

---

# Volume Analysis

A surprising finding.

---

## Daily Volume Spike

Present:

67%

Absent:

33%

---

## Intraday Volume Spike

Present:

52%

Absent:

48%

---

## Conclusion

Volume is helpful.

Volume is NOT required.

Many successful breakouts occur without obvious volume expansion.

---

# Price Alerts vs Volume Scanners

Because volume misses many breakouts:

Price alerts are more important.

---

## Recommendation

Create alerts:

- At Front Line resistance

Do not rely solely on:

- Relative volume scanners

---

# Expected Breakout Performance

## Breakout Move

76% of successful breakouts generated:

16%+ gains

---

## Profit Expectation

Reasonable target:

16–25%

---

# Momentum Symmetry

One of the most interesting findings.

---

## Observation

First Leg ≈ Breakout Leg

Measured symmetry:

~106%

---

## Example

If first leg:

+20%

Expected breakout move:

~20%

---

## Trading Implication

Projected target:

Target ≈ First Leg Magnitude

---

# Failure Analysis

615 failed setups were studied.

---

## Main Causes

### Market Pressure

53%

Largest cause.

---

### Stock Momentum Loss

33%

Stock loses momentum despite market strength.

---

### Earnings

10.9%

Major source of failure.

---

### Unexpected News

2–3%

Rare but severe.

---

# Earnings Risk

One of the strongest conclusions.

---

## Observation

Earnings damage setups more often than they help.

---

## Recommendation

Avoid new positions:

Within 5 trading days of earnings

---

# Strength vs Weakness Model

Potentially the highest-value concept for AI models.

---

## Strength

Price spends most of its time:

Near resistance

Upper half of consolidation

---

## Weakness

Price spends most of its time:

Near support

Lower half of consolidation

---

## Interpretation

Stocks that continually pressure resistance are more likely to break out.

Stocks that continually drift toward support are more likely to fail.

---

# Strength Score Concept

Potential AI feature.

Measure:

- Time spent in upper third of range
- Number of resistance tests
- Distance from resistance
- Relative position in consolidation

Higher score:

Higher breakout probability.

---

# Breakdown Structure

Mirror image of breakout.

---

## Sequence

1. First leg
2. Consolidation
3. Support failure
4. Waterfall Candle

---

## Waterfall Candle

Equivalent of Liftoff Candle.

Represents:

- Lowest risk short entry

---

## Timing

58% occur within first trading hour.

Very similar behavior to breakouts.

---

# SPY Correlation

Successful breakouts:

- 61.9% in rising markets
- 29.8% in sideways markets
- 8.3% in falling markets

---

# SPY Moving Average Observation

When breakouts occurred:

10MA > 20MA

Approximately:

80% of the time

This is one of the strongest environment filters.

---

# Biotech Findings

Biotech was analyzed separately.

---

## Results

Breakouts:

130

Breakdowns:

133

---

## Characteristics

- Very high ADR
- Small market caps
- Faster price movement
- Higher volatility

---

## Similarities

Despite biotech reputation:

Failure causes were almost identical.

Breakout mechanics remained consistent.

---

# Biotech Risk

Major trial failures can create:

- 50%
- 60%
- 70%
- 80%

overnight losses.

Risk management becomes critical.

---

# Most Important Features For A Trading Bot

## Tier 1 – Essential

1. Market regime filter
2. SPY 10MA > 20MA
3. First leg ≥ 12%
4. Consolidation 7–12 days
5. Front Line detection
6. ADR > 4%
7. Earnings filter
8. Sector momentum

---

## Tier 2 – Strong Edge

9. Strength/Weakness score
10. Breakout cluster score
11. Relative strength vs SPY
12. Relative strength vs sector
13. Market cap preference

---

## Tier 3 – Advanced

14. Liftoff Candle detection
15. Institutional volume tower detection
16. Leading vs lagging breakout classification
17. ML breakout probability model

---

# Final Quantitative Blueprint

A high-probability breakout candidate typically exhibits:

| Metric | Preferred Value |
|----------|----------|
| Market Cap | $1B–10B |
| ADR | >4% |
| First Leg | ≥12% |
| First Leg Duration | 3–7 days |
| Consolidation | 7–12 days |
| 10MA vs 20MA | 10MA > 20MA |
| Position | Near resistance |
| Resistance | Horizontal |
| Earnings | Not imminent |
| SPY | Bullish or sideways |
| Sector | Strong |
| Entry | Liftoff Candle |
| Expected Move | 16%+ |
| Stop | Below Liftoff Candle |

---

# Key Conclusion

The research strongly suggests that breakout success is driven primarily by:

1. Market regime
2. Sector momentum
3. Setup strength during consolidation

These factors appear to explain more of the outcome than:

- Volume
- Traditional indicators
- Chart pattern names

The consolidation itself contains the highest concentration of predictive information.

Understanding and quantifying the behavior inside consolidation is likely the greatest source of edge for discretionary traders, systematic traders, and machine-learning models.
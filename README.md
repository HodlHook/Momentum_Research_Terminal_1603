# Hyperliquid Qullamaggie Edge MVP

Research-only Python harness for testing Qullamaggie-style momentum breakouts and mirrored breakdown shorts on Hyperliquid perpetuals.

This is not a live trading bot. It collects market data, detects setup candidates, backtests them with fees/slippage/funding assumptions, and writes repeatable reports.

## Install

```bash
python3 -m pip install -e ".[dev]"
```

## Commands

```bash
qualla universe
qualla enrich-market-caps
qualla collect --interval 1d --coins all
qualla collect-binance --market futures --data-dir data/binance_futures --coins hyperliquid --interval 1d --days 2500
qualla backtest --side both
qualla scan --side both
```

Run the research terminal locally:

```bash
qualla ui
```

Authentication is optional on localhost and mandatory when binding to a public
interface. The first deploy uses one shared firm password with signed,
expiring sessions:

```bash
export QUALLA_AUTH_PASSWORD="replace-with-a-long-firm-password"
export QUALLA_SESSION_SECRET="replace-with-a-separate-random-secret"
export QUALLA_COOKIE_SECURE=1
qualla ui --host 0.0.0.0 --port 8765
```

`QUALLA_SESSION_TTL_HOURS` defaults to 12. Keep `QUALLA_COOKIE_SECURE=1` behind
the deployment host’s HTTPS proxy.

## MCP Server

The read-only MCP server exposes the same setup, chart, screener, evidence, and
strategy functions used by the terminal:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
.venv/bin/qualla-mcp
```

Available tools:

- `get_todays_setups`
- `get_coin_context`
- `get_screener_read`
- `get_evidence_rating`
- `get_chart_levels`
- `get_strategy_overview`

The `qualla://strategy` resource returns the curated strategy Markdown.
Responses use versioned `qualla-context.<payload>/v1` schemas. MCP reads the current
on-disk snapshot and never triggers a live refresh, which keeps the stdio
protocol clean and makes tool calls deterministic.

## Trading Helper

The Helper tab uses Claude Opus 4.8 by default and keeps the API key on the
server:

```bash
export ANTHROPIC_API_KEY="..."
export QUALLA_CHAT_MODEL="claude-opus-4-8"
export QUALLA_CHAT_MAX_TOKENS=2400
qualla ui
```

Each turn preloads the curated strategy Markdown and current setup snapshot.
Claude can call the same six read-only Qualla functions exposed through MCP.
Without `ANTHROPIC_API_KEY`, the page remains visible but its composer is
disabled and `/api/chat` fails closed with HTTP 503.

## Production

The deploy-ready path uses the included Dockerfile and Render Blueprint:

```bash
docker build -t qualla-terminal .
```

See [DEPLOYMENT.md](DEPLOYMENT.md) for the exact secret, persistent-disk,
HTTPS, and refresh-schedule setup.

Useful options:

```bash
qualla collect --interval 1d --coins BTC,ETH,SOL --days 730 --with-funding
qualla backtest --side long --stop-model consolidation --target-model symmetry
qualla backtest --side long --exit-model home_run --partial-r 2 --partial-fraction 0.5 --trail-ma 10 --max-hold-bars 120
qualla backtest --side long --exit-model home_run --min-long-30d-return 25 --min-adr-pct 4
qualla scan --side both --min-adr-pct 4 --min-long-30d-return 25 --max-short-30d-return 0 --min-risk-reward 1.2
qualla late-bear-scan --coins available --account-equity 10000 --risk-pct 0.5
qualla late-bear-backtest --coins available --target-r 2 --max-hold-bars 60
qualla late-bear-backtest --coins available --enter-on ma10_fail --stop-model ma20_reclaim --target-r 2 --max-hold-bars 60
qualla late-bear-backtest --coins available --exit-model runner --partial-r 2 --partial-fraction 0.5 --trail-ma 10 --max-hold-bars 180
qualla late-bear-optimize --coins available --reports-dir reports/late_bear_optimization
qualla late-bear-optimize --base-trades-path reports/late_bear_optimization/optimization_base_trades.csv --market-filters any,relative_weak_btc,btc_ret20_ge_0 --trail-mas 10,20 --reports-dir reports/late_bear_optimization_relative
qualla late-bear-optimize --data-dir data/binance_futures --coins available --trail-mas 10 --market-filters any,relative_weak_btc,btc_ret20_ge_0 --reports-dir reports/binance_futures_late_bear_optimize_10ma
qualla scan --side short --include-invalid
```

## Data And Limits

- Universe and current liquidity/funding context come from Hyperliquid `metaAndAssetCtxs`.
- Candles come from Hyperliquid `candleSnapshot`.
- Hyperliquid currently returns only the most recent 5000 candles per `candleSnapshot` request, so deeper backtests require an external historical candle source or locally accumulated data.
- Funding history is collected only when `--with-funding` is used. If historical funding is missing, backtests fall back to the latest collected context funding rate and mark the report funding source as `latest_context`.
- Market caps can be enriched with `qualla enrich-market-caps`, which uses CoinGecko `/coins/markets`. Free CoinGecko access may rate-limit; market-cap filters are optional and missing caps are reported as `unknown`.
- For more reliable market-cap enrichment, set `COINGECKO_API_KEY` in your shell. The client will automatically use CoinGecko's Pro API root and send the key in the `x-cg-pro-api-key` header.
- Larger-sample crypto history can be collected from Binance public spot/futures klines with `qualla collect-binance`. Keep it in a separate data directory such as `data/binance_futures` so it does not mix with Hyperliquid-native candles.

## Reports

Backtests write:

- `reports/backtest_summary.csv`
- `reports/trades.csv`

Scans write:

- `reports/current_candidates.csv`
- `reports/current_candidates.md`

## Signal Defaults

Long setup:

- first leg up at least 12% in 3-7 daily candles
- 6-14 candle consolidation
- closes spend most of consolidation in upper half of range
- 10-period MA above 20-period MA
- horizontal resistance has at least two touches

Short setup:

- first leg down at least 12% in 3-7 daily candles
- 6-14 candle consolidation
- closes spend most of consolidation in lower half of range
- 10-period MA below 20-period MA
- horizontal support has at least two touches

Qullamaggie-style research additions:

- `adr_pct` is the 20-session average of `high / low - 1`; CLI defaults to `--min-adr-pct 4`.
- `ret_7d`, `ret_30d`, and `ret_90d` are written to candidates/trades.
- `--exit-model home_run` sells a configurable partial at `--partial-r`, moves the stop to breakeven, and trails the remainder with `--trail-ma`.
- Backtest summaries include `avg_win_r`, `avg_loss_r`, `max_r`, `p95_r`, `wins_ge_3r`, `wins_ge_5r`, `wins_ge_10r`, `avg_mfe_r`, and `p95_mfe_r`.
- `qualla late-bear-scan` finds permanent-bear relief-rally failure shorts. It classifies candidates as `watchlist`, `triggered_aggressive`, or `triggered_clean`, then writes trigger, stop, 2R/3R targets, and max notional sizing caps based on account risk, daily notional volume, and open interest.
- `qualla late-bear-backtest` simulates those late-bear shorts conservatively: signal after daily close, entry only on a later trigger break, stop-first assumption if stop and target hit on the same candle.
- `--enter-on ma10_fail --stop-model ma20_reclaim` tests the earlier entry variant: short the next daily open after a failed bounce closes back below 10MA, then invalidate if price touches/reclaims the current 20MA.
- `--exit-model runner` is the Qullamaggie-style late-bear exit: cover a configurable partial at `--partial-r`, move the remaining stop to breakeven, then cover the rest when price closes back above `--trail-ma` for shorts.
- `qualla late-bear-optimize` builds MA10-failure runner trades, applies a predeclared filter grid, writes train/test rankings, and runs rolling walk-forward selection. A static holdout pass is not enough; the walk-forward report is the harder proof gate.
- `--base-trades-path` reuses an existing optimizer base-trade CSV so new filters can be tested quickly without rebuilding all MA-trail backtests.
- Market filters include `relative_weak_btc` and `btc_ret20_ge_0`, which test whether the coin is weak while BTC is firm instead of only shorting when the whole market is already weak.
- Binance collection is for research sample expansion only. Execution assumptions still need to be validated separately on the actual venue you trade.

The point of v0 is to prove or reject edge before adding more discretion, model complexity, or execution vehicles.

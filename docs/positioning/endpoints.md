# Positioning Intelligence — verified provider endpoints

Verified against live docs on 2026-07-06 (docs.coinmarketman.com, docs.nansen.ai).
Re-verify before extending: both sites publish `llms.txt` indexes and support
`?ask=<question>` dynamic queries on any `.md` page.

## HyperTracker

- Base: `https://ht-api.coinmarketman.com`
- Auth: `Authorization: Bearer <token>` (key: `HYPERTRACKER_API_KEY` env or `hypertrackerAPIkey.md`)
- Free tier: **100 requests/day** (no per-minute limit documented for free tier).
  Rate-limit headers: `X-RateLimit-Limit/Remaining/Reset`; 429 body has `retry_after`.

| Purpose | Endpoint | Notes |
|---|---|---|
| Cohort legend (pin once) | `GET /api/external/segments` | 16 segments; `category` is `size` or PnL |
| Cohort exposure per coin | `GET /api/external/exports/coins/{coin}/segment-metrics` | also `-24h`, `-7d`, `-30d`; ~7d of 12h snapshots per segment: `positionCount(Long)`, `totalPositionValue(Long)`, `bias`, `timestamp`. 302 → pre-signed S3 URL (expires ~120 s, follow redirects) |
| OI/position time series | `GET /api/external/position-metrics/coin/{coin}?start=&end=` | `totalPositionValue(Long)`, counts, `totalUnrealizedPnl`, `totalFunding` |
| Size buckets + near-liq | `GET /api/external/exports/coins/{coin}/position-breakdown-by-size` | per bucket: `totalPositionValue(Long)`, `valueCloseToLiquidation`, `bias` |
| Liquidation clusters | `GET /api/external/exports/coins/{coin}/liquidation-heatmap` | price bins: `priceBinStart/End`, `liquidationValue`, `positionsCount`, `mostImpactedSegment` |
| Market-wide cohort heatmap | `GET /api/external/positions/heatmap?openedWithin=24h` | shared, 1/day |
| Market-wide OI snapshot | `GET /api/external/positions/coins` | shared, 1/day; `totalValue`, `count(Long/Short)` per coin |
| Orders snapshot (map walls) | `GET /api/external/orders/5m-snapshots/coins/{coin}/download` | returns `{"downloadUrl": ...}`; the S3 file is **raw gzip** (`application/gzip`, no Content-Encoding — gunzip manually). Rows: `triggerPx`, `sz` (0 = unsized full-position TP/SL), `side` A/B, `reduceOnly`, `orderType` |
| Open positions (entry basis) | `GET /api/external/positions/open/coin/{coin}` | ONE call for the full book: `entryPrice`, `value`, `side`, `liquidationPrice`, `profile_sizeSegmentId`, `profile_perpPnlSegmentId` per position |
| Data freshness | `GET /api/external/state/summary` | processing status |

HT aggregates refresh roughly every 15–20 min; do not poll faster.

## Nansen

- Base: `https://api.nansen.ai/api/v1`, header `apiKey`, POST JSON.
- Credit-based; response headers `X-Nansen-Credits-Used/Remaining`.

| Purpose | Endpoint | Notes |
|---|---|---|
| SM perp stance per coin | `POST /perp-screener` | `{"date": {from,to}, "filters": {"token_symbol": X, "trader_type": "sm"}}` → `net_position_change`, `current_smart_money_position_longs_usd`/`shorts_usd` (shorts negative), counts, funding, OI |
| SM perp trades detail | `POST /smart-money/perp-trades` | already implemented in `qualla.nansen` |
| SM spot netflow (Phase 2) | `POST /smart-money/netflow` | `chains` required; `filters.token_address` accepts address **or symbol** |
| Address labels (identity) | `POST /profiler/address/labels` | `{address, chain}`; `chain: "all"` searches every compatible chain; rows are `{label, category}` |
| Related wallets (identity) | `POST /profiler/address/related-wallets` | rows: `{address, address_label, relation, ...}` — fresh wallet funded by labeled fund = smart in disguise |
| Perp PnL leaderboard (weekly) | `POST /tgm/perp-pnl-leaderboard` | `{token_symbol, date{from,to}}`; sort by `pnl_usd_realised` DESC; rows carry `trader_address(_label)`, pnl fields |

## Hyperliquid native (free)

- `POST https://api.hyperliquid.xyz/info`
- `{"type":"metaAndAssetCtxs"}` — OI, funding, mark, premium for all coins (1 call)
- `{"type":"fundingHistory","coin":..,"startTime":..}` — funding percentile context
- `{"type":"clearinghouseState","user":<HLP vault>}` — HLP net position per coin
  (vault addresses in positioning config; default HLP `0xdfc24b077bc1425ad1dea75bcb6f8158e10df303`)

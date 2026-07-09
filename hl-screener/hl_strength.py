#!/usr/bin/env python3
"""
hl_strength.py — Hyperliquid perp relative-strength screener vs BTC.

Pulls every perp on Hyperliquid, aligns each coin's history to BTC, and ranks
them by how they behave relative to BTC across up-moves and down-moves:

  - Leaders        : hold up in BTC drawdowns AND participate in BTC recoveries
  - Broken/laggards: do NOT recover when BTC recovers (the group you asked about)
  - Bid-in-bear    : still being accumulated (relatively) on the perp side while
                     BTC is weak — relative strength + sticky OI/volume + funding

NOTE ON SEMANTICS: Hyperliquid is perps. Open interest / funding = leveraged
positioning, not spot accumulation. The "bid-in-bear" score is a perp-conviction
proxy, not on-chain accumulation. Cross-check with spot holder flows for the latter.

Only the official indexer serves meta+ctxs / candles / funding, so we hit
api.hyperliquid.xyz/info directly. No API key needed (read-only public data).

Usage:
    python3 hl_strength.py                      # defaults: 120d daily, min $2M vol
    python3 hl_strength.py --days 90 --interval 1d --min-vol 5e6
    python3 hl_strength.py --interval 4h --days 45 --top 40
    python3 hl_strength.py --no-funding         # skip per-coin funding pull (faster)

Outputs:
    ./hl_out/hl_strength_<interval>_<ts>.csv     full ranked table
    console: top leaders, broken laggards, bid-in-bear, summary buckets
"""

from __future__ import annotations
import argparse, json, math, os, sys, time, pickle, hashlib
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import requests

INFO_URL = "https://api.hyperliquid.xyz/info"
BENCH = "BTC"
CACHE_DIR = ".hl_cache"
OUT_DIR = "hl_out"

# Coins that are not really tradable momentum names — skip from ranking.
SKIP = {"USDC", "USDT", "USDE", "DAI", "USDH"}

MS_PER = {"1d": 86_400_000, "4h": 14_400_000, "1h": 3_600_000,
          "15m": 900_000, "5m": 300_000, "1m": 60_000}


# ----------------------------------------------------------------------------
# HTTP
# ----------------------------------------------------------------------------
def _post(payload: dict, retries: int = 5, backoff: float = 1.5):
    """POST to the info endpoint with exponential backoff on 429/5xx/timeouts."""
    last = None
    for i in range(retries):
        try:
            r = requests.post(INFO_URL, json=payload, timeout=30,
                              headers={"Content-Type": "application/json"})
            if r.status_code == 200:
                return r.json()
            if r.status_code in (429, 500, 502, 503, 504):
                last = f"HTTP {r.status_code}"
                time.sleep(backoff ** i + 0.25)
                continue
            r.raise_for_status()
        except (requests.RequestException, ValueError) as e:
            last = str(e)
            time.sleep(backoff ** i + 0.25)
    raise RuntimeError(f"info POST failed after {retries} tries: {last} | {payload.get('type')}")


def _cache_path(key: str) -> str:
    h = hashlib.md5(key.encode()).hexdigest()[:16]
    return os.path.join(CACHE_DIR, f"{h}.pkl")


def _cached(key: str, ttl: float, fn):
    """Disk-cache fetch results so re-runs/iteration are fast."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    p = _cache_path(key)
    if os.path.exists(p) and (time.time() - os.path.getmtime(p)) < ttl:
        try:
            with open(p, "rb") as f:
                return pickle.load(f)
        except Exception:
            pass
    val = fn()
    try:
        with open(p, "wb") as f:
            pickle.dump(val, f)
    except Exception:
        pass
    return val


# ----------------------------------------------------------------------------
# Data pulls
# ----------------------------------------------------------------------------
def get_universe() -> pd.DataFrame:
    """meta + per-asset live context (OI, funding, 24h vol, mark/prevDay)."""
    meta, ctxs = _post({"type": "metaAndAssetCtxs"})
    rows = []
    for u, c in zip(meta["universe"], ctxs):
        name = u["name"]
        mark = float(c.get("markPx") or "nan")
        oi = float(c.get("openInterest") or 0.0)          # in base units
        vol = float(c.get("dayNtlVlm") or 0.0)            # 24h notional USD
        rows.append({
            "coin": name,
            "delisted": bool(u.get("isDelisted", False)),
            "maxLev": u.get("maxLeverage"),
            "mark": mark,
            "funding": float(c.get("funding") or 0.0),    # current hourly funding
            "oi_usd": oi * mark if mark == mark else 0.0,
            "day_vol_usd": vol,
        })
    df = pd.DataFrame(rows)
    df = df[~df["delisted"]].copy()
    return df


def get_candles(coin: str, interval: str, start_ms: int, end_ms: int,
                cache_ttl: float) -> pd.DataFrame:
    """Daily/intraday OHLCV. HL caps ~5000 candles/req, so page if needed."""
    step = MS_PER[interval]
    max_span = step * 4900
    key = f"candles|{coin}|{interval}|{start_ms}|{end_ms}"

    def _fetch():
        out = []
        cur = start_ms
        while cur < end_ms:
            chunk_end = min(cur + max_span, end_ms)
            data = _post({"type": "candleSnapshot",
                          "req": {"coin": coin, "interval": interval,
                                  "startTime": cur, "endTime": chunk_end}})
            if not data:
                break
            out.extend(data)
            last_t = data[-1]["t"]
            if last_t <= cur:
                break
            cur = last_t + step
            time.sleep(0.05)  # be polite
        return out

    raw = _cached(key, cache_ttl, _fetch)
    if not raw:
        return pd.DataFrame()
    df = pd.DataFrame(raw)
    df = df[["t", "o", "h", "l", "c", "v"]].astype(
        {"t": "int64", "o": float, "h": float, "l": float, "c": float, "v": float})
    df = df.drop_duplicates(subset="t").sort_values("t")
    df["dt"] = pd.to_datetime(df["t"], unit="ms", utc=True)
    return df.set_index("dt")


def get_funding_mean(coin: str, start_ms: int, end_ms: int, cache_ttl: float):
    """Mean hourly funding over window. Persistent + = paid-up longs (conviction
    on the perp side, but also crowding/squeeze risk)."""
    key = f"funding|{coin}|{start_ms}|{end_ms}"

    def _fetch():
        return _post({"type": "fundingHistory", "coin": coin,
                      "startTime": start_ms, "endTime": end_ms})

    raw = _cached(key, cache_ttl, _fetch)
    if not raw:
        return np.nan, np.nan
    rates = [float(x["fundingRate"]) for x in raw if "fundingRate" in x]
    if not rates:
        return np.nan, np.nan
    return float(np.mean(rates)), float(np.median(rates))


# ----------------------------------------------------------------------------
# Binance backend (alternative price source — implements the "decouple the
# universe from the price source" idea). Public market-data host, no API key.
# Gives spot price-based relative strength across the full liquid universe.
# NOTE: spot has no OI/funding, so BidInBear falls back to a volume-only proxy.
# For OI/funding on a CEX you'd add Binance USD-M futures (fapi) endpoints
# /futures/data/openInterestHist and /fundingRate — same pattern, different host.
# ----------------------------------------------------------------------------
BINANCE = "https://data-api.binance.vision"      # public, no-auth market data
QUOTE = "USDT"

# HL ticker -> Binance base symbol fixups (k-prefixed meme units, renames).
BINANCE_FIX = {
    "kPEPE": "PEPE", "kSHIB": "SHIB", "kBONK": "BONK", "kFLOKI": "FLOKI",
    "kLUNC": "LUNC", "kDOGS": "DOGS", "kNEIRO": "NEIRO", "1000PEPE": "PEPE",
}


def _binance_get(path: str, params: dict, retries: int = 5, backoff: float = 1.5):
    last = None
    for i in range(retries):
        try:
            r = requests.get(f"{BINANCE}{path}", params=params, timeout=30)
            if r.status_code == 200:
                return r.json()
            if r.status_code in (418, 429, 500, 502, 503, 504):
                last = f"HTTP {r.status_code}"
                time.sleep(backoff ** i + 0.3)
                continue
            return None                          # 400 = symbol not listed; skip
        except (requests.RequestException, ValueError) as e:
            last = str(e)
            time.sleep(backoff ** i + 0.3)
    raise RuntimeError(f"binance GET failed: {last} | {path}")


def binance_universe():
    """All actively-trading *USDT spot pairs, with 24h quote volume for the
    liquidity filter. Returns DataFrame[coin, mark, day_vol_usd]."""
    info = _binance_get("/api/v3/exchangeInfo", {"permissions": "SPOT"})
    syms = {s["symbol"] for s in info["symbols"]
            if s.get("quoteAsset") == QUOTE and s.get("status") == "TRADING"}
    tick = _binance_get("/api/v3/ticker/24hr", {})    # all symbols
    rows = []
    for t in tick:
        s = t["symbol"]
        if s not in syms or not s.endswith(QUOTE):
            continue
        base = s[: -len(QUOTE)]
        rows.append({"coin": base, "mark": float(t["lastPrice"]),
                     "funding": np.nan, "oi_usd": np.nan,
                     "day_vol_usd": float(t["quoteVolume"]), "delisted": False,
                     "maxLev": np.nan})
    return pd.DataFrame(rows)


def binance_candles(coin: str, interval: str, start_ms: int, end_ms: int,
                    cache_ttl: float) -> pd.DataFrame:
    sym = BINANCE_FIX.get(coin, coin) + QUOTE
    step = MS_PER[interval]
    key = f"bcandles|{sym}|{interval}|{start_ms}|{end_ms}"

    def _fetch():
        out, cur = [], start_ms
        while cur < end_ms:
            data = _binance_get("/api/v3/klines",
                                {"symbol": sym, "interval": interval,
                                 "startTime": cur, "endTime": end_ms, "limit": 1000})
            if not data:
                break
            out.extend(data)
            last_t = data[-1][0]
            if last_t <= cur:
                break
            cur = last_t + step
            time.sleep(0.05)
        return out

    raw = _cached(key, cache_ttl, _fetch)
    if not raw:
        return pd.DataFrame()
    df = pd.DataFrame(raw).iloc[:, :6]
    df.columns = ["t", "o", "h", "l", "c", "v"]
    df = df.astype({"t": "int64", "o": float, "h": float, "l": float,
                    "c": float, "v": float})
    df = df.drop_duplicates(subset="t").sort_values("t")
    df["dt"] = pd.to_datetime(df["t"], unit="ms", utc=True)
    return df.set_index("dt")


# ----------------------------------------------------------------------------
# Metric helpers
# ----------------------------------------------------------------------------
def _slope_per_period(y: np.ndarray) -> float:
    """OLS slope of y vs index (per period). Used on log(coin/btc)."""
    n = len(y)
    if n < 5 or np.any(~np.isfinite(y)):
        return np.nan
    x = np.arange(n)
    xm, ym = x.mean(), y.mean()
    denom = ((x - xm) ** 2).sum()
    if denom == 0:
        return np.nan
    return float(((x - xm) * (y - ym)).sum() / denom)


def capture(rc: np.ndarray, rb: np.ndarray, sign: int) -> float:
    """Up (sign=+1) / down (sign=-1) capture: mean coin ret / mean BTC ret on
    days where BTC moved that direction. >1 up = outperforms rallies;
    <1 (or <0) down = resists / inverts drawdowns."""
    mask = (rb > 0) if sign > 0 else (rb < 0)
    if mask.sum() < 3:
        return np.nan
    mb = rb[mask].mean()
    if mb == 0:
        return np.nan
    return float(rc[mask].mean() / mb)


def directional_beta(rc: np.ndarray, rb: np.ndarray, sign: int) -> float:
    mask = (rb > 0) if sign > 0 else (rb < 0)
    if mask.sum() < 5:
        return np.nan
    x, y = rb[mask], rc[mask]
    vx = x.var()
    if vx == 0:
        return np.nan
    return float(np.cov(x, y)[0, 1] / vx)


def btc_recovery_legs(btc_close: pd.Series, dd_thresh: float = 0.10):
    """Detect BTC drawdown episodes (peak->trough >= dd_thresh) and return the
    recovery legs (trough -> recovery end). Recovery end = next new peak or last
    bar. Returns list of (trough_idx_pos, end_idx_pos)."""
    c = btc_close.values
    n = len(c)
    peak = c[0]
    peak_i = 0
    legs = []
    i = 1
    in_dd = False
    trough = c[0]
    trough_i = 0
    while i < n:
        if c[i] > peak:
            # new peak -> close any open recovery leg here
            if in_dd:
                legs.append((trough_i, i))
                in_dd = False
            peak = c[i]; peak_i = i
            trough = c[i]; trough_i = i
        else:
            dd = c[i] / peak - 1.0
            if dd <= -dd_thresh:
                in_dd = True
            if c[i] < trough:
                trough = c[i]; trough_i = i
        i += 1
    if in_dd:                      # still recovering at series end
        legs.append((trough_i, n - 1))
    return legs


def recovery_participation(coin_close: pd.Series, btc_close: pd.Series, legs):
    """Across BTC recovery legs, how much did the coin recover vs BTC.
       >1 leads recoveries, 0..1 lags, <0 = FELL while BTC recovered (broken)."""
    if not legs:
        return np.nan
    cc, bc = coin_close.values, btc_close.values
    num, den = 0.0, 0.0
    for t, e in legs:
        if e <= t:
            continue
        b_ret = bc[e] / bc[t] - 1.0
        c_ret = cc[e] / cc[t] - 1.0
        if b_ret <= 0:
            continue
        num += c_ret * b_ret     # weight by size of BTC recovery
        den += b_ret * b_ret
    if den == 0:
        return np.nan
    return float(num / den)


def max_drawdown(close: pd.Series) -> float:
    c = close.values
    peak = np.maximum.accumulate(c)
    return float((c / peak - 1.0).min())


def current_drawdown(close: pd.Series) -> float:
    c = close.values
    return float(c[-1] / c.max() - 1.0)


# ----------------------------------------------------------------------------
# Core
# ----------------------------------------------------------------------------
def build(args):
    now_ms = int(time.time() * 1000)
    start_ms = now_ms - args.days * 86_400_000
    cache_ttl = 1800 if args.interval in ("1d", "4h") else 600

    binance_src = (args.source == "binance")
    candle_fn = binance_candles if binance_src else get_candles
    if binance_src:
        args.no_funding = True   # spot: no funding/OI available

    print(f"[*] universe ({args.source}) …", file=sys.stderr)
    uni = binance_universe() if binance_src else get_universe()
    uni = uni[~uni["coin"].isin(SKIP)].copy()
    # liquidity filter
    uni = uni[uni["day_vol_usd"] >= args.min_vol].copy()
    coins = uni["coin"].tolist()
    if BENCH not in coins:
        coins = [BENCH] + coins
    print(f"[*] {len(coins)} coins pass ${args.min_vol:,.0f} 24h-vol filter",
          file=sys.stderr)

    # BTC first (benchmark)
    print(f"[*] candles ({args.interval}, {args.days}d) …", file=sys.stderr)
    btc = candle_fn(BENCH, args.interval, start_ms, now_ms, cache_ttl)
    if btc.empty:
        sys.exit("BTC candles empty — aborting.")
    btc_close = btc["c"]
    legs = btc_recovery_legs(btc_close, args.dd_thresh)

    closes = {}
    vols = {}
    for k, coin in enumerate(coins):
        try:
            df = (btc if coin == BENCH else
                  candle_fn(coin, args.interval, start_ms, now_ms, cache_ttl))
        except Exception as e:
            print(f"    ! {coin}: {e}", file=sys.stderr); continue
        if df.empty or len(df) < 20:
            continue
        closes[coin] = df["c"]
        vols[coin] = df["v"]
        if (k + 1) % 25 == 0:
            print(f"    .. {k+1}/{len(coins)}", file=sys.stderr)

    # align everything to BTC's timeline
    px = pd.DataFrame(closes).reindex(btc_close.index).dropna(how="all")
    px = px.ffill().dropna(axis=1)          # drop coins w/o full overlap
    rets = np.log(px / px.shift(1)).dropna(how="all")
    rb = rets[BENCH].values

    funding_map = {}
    if not args.no_funding:
        print(f"[*] funding history …", file=sys.stderr)
        for k, coin in enumerate(px.columns):
            if coin == BENCH:
                continue
            try:
                fm, fmed = get_funding_mean(coin, start_ms, now_ms, cache_ttl)
                funding_map[coin] = fm
            except Exception:
                funding_map[coin] = np.nan
            if (k + 1) % 25 == 0:
                print(f"    .. funding {k+1}/{len(px.columns)}", file=sys.stderr)

    # per-coin metrics
    out = []
    btc_close_aln = px[BENCH]
    half = len(vols.get(BENCH, pd.Series(dtype=float))) // 2
    for coin in px.columns:
        if coin == BENCH:
            continue
        rc = rets[coin].values
        cc = px[coin]
        up_cap = capture(rc, rb, +1)
        dn_cap = capture(rc, rb, -1)
        spread = (up_cap - dn_cap) if (up_cap == up_cap and dn_cap == dn_cap) else np.nan
        ub = directional_beta(rc, rb, +1)
        db = directional_beta(rc, rb, -1)
        beta_asym = (ub - db) if (ub == ub and db == db) else np.nan
        rs = np.log((cc / btc_close_aln)).values
        rs_slope = _slope_per_period(rs)
        rs_chg = float(rs[-1] - rs[0])           # total RS line change (log)
        rec_part = recovery_participation(cc, btc_close_aln, legs)
        # resilience: mean coin return on BTC-down periods
        dn_mask = rb < 0
        resilience = float(rc[dn_mask].mean()) if dn_mask.sum() >= 3 else np.nan
        corr = float(np.corrcoef(rc, rb)[0, 1]) if len(rc) > 5 else np.nan
        cur_dd = current_drawdown(cc)
        # volume trend: recent half vs earlier half (rising participation)
        v = vols.get(coin)
        vol_trend = np.nan
        if v is not None and len(v) >= 8:
            vv = v.reindex(px.index).ffill().values
            h = len(vv) // 2
            e_, l_ = vv[:h].mean(), vv[h:].mean()
            vol_trend = float(l_ / e_ - 1.0) if e_ > 0 else np.nan

        row = uni[uni["coin"] == coin]
        oi_usd = float(row["oi_usd"].iloc[0]) if len(row) else np.nan
        day_vol = float(row["day_vol_usd"].iloc[0]) if len(row) else np.nan
        cur_funding = float(row["funding"].iloc[0]) if len(row) else np.nan
        oi_to_vol = (oi_usd / day_vol) if (day_vol and day_vol > 0) else np.nan

        out.append(dict(
            coin=coin, up_cap=up_cap, dn_cap=dn_cap, capture_spread=spread,
            up_beta=ub, dn_beta=db, beta_asym=beta_asym,
            rs_slope=rs_slope, rs_change=rs_chg, recov_part=rec_part,
            resilience=resilience, corr_btc=corr, cur_dd=cur_dd,
            vol_trend=vol_trend, funding_mean=funding_map.get(coin, np.nan),
            funding_now=cur_funding, oi_usd=oi_usd, day_vol_usd=day_vol,
            oi_to_vol=oi_to_vol,
        ))

    res = pd.DataFrame(out)
    if res.empty:
        sys.exit("No coins with sufficient overlapping history.")

    # ---- composite scores via cross-sectional z-scores ----
    def z(col, robust=True):
        s = res[col].astype(float)
        if robust:
            med = s.median(); mad = (s - med).abs().median()
            sd = mad * 1.4826
        else:
            med = s.mean(); sd = s.std(ddof=0)
        if not sd or sd != sd:
            return pd.Series(0.0, index=s.index)
        zz = (s - med) / sd
        return zz.clip(-3, 3).fillna(0.0)

    # STRENGTH: rallies hard, resists drops, RS trending up, recovers
    res["StrengthScore"] = (
        0.30 * z("capture_spread") +
        0.25 * z("rs_slope") +
        0.20 * (-z("dn_cap")) +          # low/negative down-capture is good
        0.15 * z("recov_part") +
        0.10 * z("beta_asym")
    )
    # BID-IN-BEAR (perp conviction): relative strength while macro weak +
    # sticky positioning + sustained funding + rising volume
    res["BidInBear"] = (
        0.35 * z("resilience") +         # held up on BTC-down periods
        0.20 * z("rs_slope") +
        0.20 * z("funding_mean") +       # paying to stay long
        0.15 * z("oi_to_vol") +          # positions held, not churned
        0.10 * z("vol_trend")            # participation rising
    )
    # BROKEN: BTC recovered, these didn't (your target group)
    res["BrokenScore"] = (
        0.40 * (-z("recov_part")) +
        0.30 * (-z("rs_slope")) +
        0.30 * z("dn_cap")               # high down-capture = falls with BTC, no offset
    )

    res = res.sort_values("StrengthScore", ascending=False).reset_index(drop=True)
    res.insert(0, "rank", res.index + 1)
    return res, legs, btc_close, args


# ----------------------------------------------------------------------------
# Reporting
# ----------------------------------------------------------------------------
def fmt(res, legs, btc_close, args):
    os.makedirs(OUT_DIR, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    path = os.path.join(OUT_DIR, f"hl_strength_{args.interval}_{ts}.csv")
    res.to_csv(path, index=False)

    btc_cur_dd = current_drawdown(btc_close)
    btc_max_dd = max_drawdown(btc_close)

    def show(df, cols, n):
        d = df.head(n)[cols].copy()
        with pd.option_context("display.max_columns", None,
                               "display.width", 200,
                               "display.float_format", lambda x: f"{x:,.3f}"):
            print(d.to_string(index=False))

    print("\n" + "=" * 78)
    print(f"HYPERLIQUID RELATIVE-STRENGTH vs BTC  |  {args.interval}, {args.days}d")
    print(f"BTC: current drawdown {btc_cur_dd:+.1%} | max drawdown in window "
          f"{btc_max_dd:+.1%} | {len(legs)} recovery leg(s) detected")
    print(f"Coins ranked: {len(res)}   (CSV: {path})")
    print("=" * 78)

    core = ["rank", "coin", "StrengthScore", "capture_spread", "up_cap",
            "dn_cap", "rs_slope", "recov_part", "cur_dd"]

    print("\n▲ LEADERS — rally with BTC, resist its drops, RS rising")
    show(res, core, args.top)

    print("\n▼ BROKEN / NOT RECOVERING — BTC bounced, these didn't "
          "(recov_part<0 = fell while BTC rose)")
    broken = res.sort_values("BrokenScore", ascending=False)
    show(broken, ["rank", "coin", "BrokenScore", "recov_part", "rs_slope",
                  "dn_cap", "cur_dd"], args.top)

    print("\n● STILL BID IN THE BEAR (perp conviction: RS + sticky OI + funding)")
    bib = res.sort_values("BidInBear", ascending=False)
    show(bib, ["rank", "coin", "BidInBear", "resilience", "funding_mean",
               "oi_to_vol", "vol_trend", "rs_slope"], args.top)

    print("\nLegend: up_cap/dn_cap = mean coin move per +1 BTC move on up/down "
          "periods (dn_cap<0 means it RISES when BTC falls).")
    print("        recov_part>1 leads BTC recoveries, 0..1 lags, <0 = broken.")
    print("        rs_slope = trend of log(coin/BTC); >0 outperforming BTC.")
    print("        funding_mean: + = longs paying (perp demand); also crowding risk.")
    print(f"\nFull table -> {path}\n")


def main():
    ap = argparse.ArgumentParser(description="Hyperliquid relative-strength screener vs BTC")
    ap.add_argument("--source", default="hyperliquid",
                    choices=["hyperliquid", "binance"],
                    help="price/universe source. binance = spot RS, no OI/funding")
    ap.add_argument("--days", type=int, default=120)
    ap.add_argument("--interval", default="1d", choices=list(MS_PER))
    ap.add_argument("--min-vol", type=float, default=2e6,
                    help="min 24h notional USD volume to include a coin")
    ap.add_argument("--dd-thresh", type=float, default=0.10,
                    help="BTC peak-to-trough %% to count as a drawdown episode")
    ap.add_argument("--top", type=int, default=25, help="rows per table")
    ap.add_argument("--no-funding", action="store_true",
                    help="skip per-coin funding pull (much faster)")
    args = ap.parse_args()
    res, legs, btc_close, args = build(args)
    fmt(res, legs, btc_close, args)


if __name__ == "__main__":
    main()

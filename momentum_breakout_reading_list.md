# Momentum & Breakout Strategy — Reference List (Equity + Crypto)

**Context for the reading model:** This list supports a research thread on a Qullamaggie-style
(Kristjan Kullamägi) discretionary momentum/breakout swing-trading method — concentrated positions
in high-relative-strength names breaking out of consolidations — and the question of whether it
(a) still works, (b) can be inverted for shorting / bear markets, and (c) ports to 24/7 crypto where
there is no opening price. Papers are grouped by purpose, with notes on the long-vs-short structure
and the equity-vs-crypto parameter differences.

Link reliability is marked: ✅ = verified URL pulled from source; ⚠️ = route to the canonical
version (confirm the exact URL before relying on it).

---

## 1. Foundational equity momentum

**Jegadeesh & Titman (1993) — "Returns to Buying Winners and Selling Losers: Implications for Stock Market Efficiency"** *(Journal of Finance, 48(1), 65–91)*
- ✅ Free PDF: https://www.bauer.uh.edu/rsusmel/phd/jegadeesh-titman93.pdf
- ✅ DOI: https://doi.org/10.1111/j.1540-6261.1993.tb04702.x
- The original momentum anomaly. Long past winners / short past losers over 3–12 month
  formation+holding windows. The short leg exists by construction (Winner-minus-Loser portfolio).
  This is the academic statement of the "buy strength" thesis. No opening price involved.

**van Vliet, Baltussen, Dom & Vidojevic (2025) — "Momentum factor investing: Evidence and evolution"**
- ✅ SSRN: https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5561720
- Freshest broad synthesis (~150 years of data, global). Covers crash risk and risk-managed
  momentum. Good single overview to anchor the "evergreen factor" claim.

**Karki & Khadka (2024) — "Momentum Investment Strategies across Time and Trends: A Review and Preview"**
- ✅ SSRN: https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4837507
- Bibliometric literature map, 1993–2024. Useful for tracing the citation network.

## 2. The bear-market / short-side / crash-risk problem

**Daniel & Moskowitz — "Momentum Crashes"** *(NBER Working Paper 20439)*
- ✅ Free PDF: https://www.nber.org/system/files/working_papers/w20439/w20439.pdf
- THE key paper for the shorting/bear-market question. Momentum suffers rare but catastrophic
  losses in bear-market rebounds (violent rallies off a low). The short leg of the WML portfolio
  is where this damage concentrates. Mandatory reading before building any systematic short side.

**Moskowitz, Ooi & Pedersen (2012) — "Time Series Momentum"** *(Journal of Financial Economics)*
- ⚠️ Canonical PDF hosted by AQR — search "Time Series Momentum AQR" or use DOI: 10.1016/j.jfineco.2011.11.003
- Absolute (trend-following) momentum rather than cross-sectional. This is the framework that
  *naturally* accommodates going short in downtrends (signal = sign of past 12-mo excess return),
  so it is arguably more relevant to the bear-market inversion than the classic cross-sectional papers.

## 3. The breakout mechanic (opening range)

**Zarattini, Barbon & Aziz (2024) — Opening Range Breakout for "stocks in play"**
- ✅ Implementation writeup (QuantConnect): https://www.quantconnect.com/research/18444/opening-range-breakout-for-stocks-in-play/
- ⚠️ Original paper on SSRN — search "Zarattini Barbon Aziz opening range breakout" at https://papers.ssrn.com
  (Carlo Zarattini / Concretum Research has several related ORB papers)
- Closest rigorous quantification of a Qullamaggie-style intraday entry: filters to a universe of
  liquid stocks on abnormal volume (≈ his "stocks in play"), enters on break of the opening range,
  reports a high Sharpe with near-zero beta. The ORB rule is symmetric by construction (long above /
  short below the open).
- **CAVEAT — this is the ONLY family here that depends on an opening price.** All others use
  close-to-close returns over longer windows and port to 24/7 markets unchanged.

## 4. Crypto momentum (24/7, no opening price)

**Fracassi & Kogan — "Pure Momentum in Cryptocurrency Markets"**
- ✅ Free PDF: https://assets.ctfassets.net/c5bd0wqjc7v0/4RzmvaUG64ixNPXWuZGXbo/7115cc7bef963d2ff5abbacf879f5b1e/SSRN-id4138685.pdf
- Most relevant to the "no opening price" issue: hourly long-short quintile sorts on lagged 24-hour
  returns. Fully clock-free / 24-7-native design. Short leg = bottom quintile by construction.

**"Cryptocurrency momentum has (not) its moments"** *(Financial Markets and Portfolio Management, 2025)*
- ✅ https://link.springer.com/article/10.1007/s11408-025-00474-9
- The crypto analog of Daniel-Moskowitz. Crypto momentum is subject to *severe* crashes — even a
  single coin can erase portfolio returns — and volatility management helps mitigate them.
  Most important crypto paper for the bear-market/short-risk question: confirms the crash asymmetry
  is worse in crypto.

**"Cryptocurrency market risk-managed momentum strategies"** *(Finance Research Letters, 2025)*
- ✅ https://www.sciencedirect.com/science/article/abs/pii/S1544612325011377
- Tests whether equity risk-managed momentum (Barroso–Santa-Clara) ports to crypto. Contains the
  key parameter divergence (see notes below). Uses standard WML: long top quintile, short bottom.

**"Momentum trading in cryptocurrencies: Short-term returns and diversification benefits"** *(Economics Letters, 2019)*
- ✅ https://www.sciencedirect.com/science/article/abs/pii/S0165176519303647
- Documents short-horizon crypto momentum (7/7, 15/7 day windows most profitable) and decomposes
  long vs short contribution to returns.

**"High frequency momentum trading with cryptocurrencies"** *(Research in International Business and Finance, 2019)*
- ✅ https://www.sciencedirect.com/science/article/abs/pii/S0275531919308062
- Implements both time-series and cross-sectional momentum at HF, with robustness across different
  market states (incl. down regimes) — closest test of the short side across bear conditions.

**Begušić & Kostanjčar — "Momentum and liquidity in cryptocurrencies"** *(arXiv)*
- ✅ Free PDF: https://arxiv.org/pdf/1904.00890
- Ties the effect to liquidity. Directly relevant to the short side, where borrow/squeeze risk on
  illiquid small caps is the main hazard.

**Canonical crypto factor references (cited repeatedly above; confirm exact links):**
- ⚠️ Liu, Tsyvinski & Wu — "Common Risk Factors in Cryptocurrency" (Journal of Finance, 2022)
- ⚠️ Liu & Tsyvinski — "Risks and Returns of Cryptocurrency" (Review of Financial Studies, 2021)
- These are the standard "factor exists in crypto" citations; search by title (both on SSRN/NBER).

---

## Key annotations to carry forward

**Long vs short structure.** Every cross-sectional momentum paper above "shorts" only in the sense of
a long-short Winner-minus-Loser basket (short the bottom-ranked names). None formalizes a
*discretionary technical breakdown short* (the true inversion of a Qullamaggie breakout). That
specific setup has not been studied academically — the WML short leg and the time-series-momentum
short side are the nearest rigorous proxies. The bridge from "factor short leg" to "chart-pattern
breakdown short" is not in the literature and must be built/backtested independently.

**Equity vs crypto parameters.** Equity momentum: 6–12 month formation, persistence ~1–3 months.
Crypto momentum: 1–4 week formation, persistence ~1 week. Compress all lookbacks dramatically when
porting equity designs to crypto.

**Crypto small-cap reversal trap.** Multiple crypto papers find the largest/most-liquid coins show
*momentum* while smaller/illiquid coins show short-term *reversal*. So a naive "short the weak small
caps" can backfire — those names tend to mean-revert, the opposite of the equity breakdown logic.
Liquidity-aware filtering is essential on the short side.

**The opening-price issue.** Only the ORB family (Zarattini et al.) requires an opening price.
In 24/7 crypto the "open" is best replaced by event/volume-anchored ranges (consolidation breakout
after a volume/volatility surge) rather than a clock time — which is also closer to what
Qullamaggie's *core* setups (flag, breakout, episodic pivot) actually are. CME BTC/ETH futures are
the one venue with real sessions and real gaps if a literal ORB analog is wanted.

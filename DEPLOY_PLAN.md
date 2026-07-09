# Deploy Plan — Qualla Trading Edge App

Goal: turn the research harness into a **deploy-worthy web app** that presents my
trading logic, my data-driven decision process, and the live edge to other traders
in the firm — and showcases me as a trader-developer.

## Current architecture (what we're building on)

- **Backend:** `src/qualla/ui_server.py` — stdlib `BaseHTTPRequestHandler` server.
  Serves static files from `src/qualla/ui_static/` and JSON from `/api/*`.
- **Frontend:** vanilla HTML/CSS/JS — `ui_static/index.html`, `app.js`, `styles.css`.
- **Tabs today:** Today · Charts · Evidence · HL Screener.
- **Known issue (memory):** Today scan uses Hyperliquid `data/`; backtests use
  `data/binance_futures`. Chart drilldown of HL-only coins can show "No candles".
  Keep in mind for "today's setups → chart" flow.

---

## Work order — simple → complex

Each item is independently shippable. We do them one at a time, top to bottom.

### Phase 1 — UI cleanups (frontend only, low risk)

**1.1 — Collapse the filter by default**
- *Why (my reasoning):* the filter shows previous trades = historical data. The app's
  job is to give an **edge today**. History stays available but lives *under* Strategy
  Performances, collapsed by default.
- Move the control-stack/filter into a collapsible section under strategy metrics;
  default `hidden`/collapsed; add a "Show filters / history" toggle.

**1.2 — Relative pressure search field**
- Add a search input above the relative-pressure map so I can type a coin and jump to
  its row instead of scrolling/digging. Filter the pressure table client-side.

**1.3 — "News (coming soon)" section**
- New tab/card. On click, explain it is **not** just coin news: it will be
  **sentiment analysis of the "buzz" + token unlock/lockup schedule + all relevant
  catalyst data**. Pure placeholder copy for now, styled like a real feature.

### Phase 2 — Today's setups as the home view

**2.1 — Rich "Today's Setups" list**
- *Why:* this is the at-a-glance edge view. For each setup found today, show on one row:
  everything detected + HL screener read + short evidence summary.
- Then I can drill into Evidence / HL Screener only for the ones that look promising.
- Likely needs a small backend join: today's candidates ⨝ screener ⨝ evidence rating,
  surfaced via `/api/today` (or a new `/api/today/full`).
- Clicking a coin → chart with stop & target plotted (already works; verify venue/candles).

### Phase 3 — The story: strategy explanation + edge + tree

**3.1 — Strategy narrative page**
- A written, navigable explanation of: the strategy, how we found the edge, the data
  behind every decision, and the **strategy tree** (how each strategy sprang from
  another — e.g. Qualla long → breakdown short → late-bear relief-rally failure).
- Source material already exists: `README.md`, `Qullamaggie Breakout Research.md`,
  `docs/evidence-engine/*`, `loss_control_testing_plan.md`. Curate into a clean,
  presentation-grade page (Markdown rendered in-app + a visual tree diagram).

### Phase 4 — Auth / login (required before public web)

**4.1 — Login page + session gate**
- *Why:* app will live on the web; not open to everyone.
- Simple, nice login screen. Server-side session/token check on every page + `/api/*`.
- Start with a shared firm password or small allowlist (env-configured secret), HTTPS
  via the deploy host. Decide single shared vs. per-user (see open questions).

### Phase 5 — MCP + AI trading helper (most complex)

**5.1 — Qualla MCP server**
- Build an MCP server that exposes our data to an AI in a **predetermined response
  format**: today's setups, a coin's screener read, evidence rating, chart levels, etc.
- Backed by the same functions powering `/api/*` so there is one source of truth.

**5.2 — Chat page ("trading helper")**
- One page with a chat interface. Preload an `.md` context file (strategy explanation +
  the freshly fetched data) and pass it to Claude (model: `claude-opus-4-8`) underneath,
  with the MCP tools attached. Claude answers questions about a given trade/setup.

### Phase 6 — Deploy

- Containerize, configure secrets (login secret, `ANTHROPIC_API_KEY`, `NANSEN_API_KEY`, `COINGECKO_API_KEY`),
  pick host, set up HTTPS + a refresh schedule for live data.

---

## Open questions (decide as we reach them)

- Login: one shared firm password, or per-user accounts?
- Hosting target (Fly.io / Render / a firm VPS)?
- Should the chat helper be able to trigger live refreshes, or read-only snapshots?

## Status

- [x] 1.1 Collapse filter by default
- [x] 1.2 Relative pressure search
- [x] 1.3 News coming-soon section
- [x] 2.1 Rich today's setups
- [x] 3.1 Strategy narrative + tree
- [x] 4.1 Login page
- [x] 5.1 MCP server
- [x] 5.2 Chat helper page
- [x] 6 Deploy — Docker + Render Blueprint, HTTPS, persistent data, health check, scheduled refresh

const els = {
  chartViewButton: document.querySelector("#chartViewButton"),
  storyViewButton: document.querySelector("#storyViewButton"),
  evidenceViewButton: document.querySelector("#evidenceViewButton"),
  chatViewButton: document.querySelector("#chatViewButton"),
  screenerViewButton: document.querySelector("#screenerViewButton"),
  newsViewButton: document.querySelector("#newsViewButton"),
  logoutButton: document.querySelector("#logoutButton"),
  chartView: document.querySelector("#chartView"),
  storyView: document.querySelector("#storyView"),
  evidenceView: document.querySelector("#evidenceView"),
  chatView: document.querySelector("#chatView"),
  screenerView: document.querySelector("#screenerView"),
  newsView: document.querySelector("#newsView"),
  strategy: document.querySelector("#strategySelect"),
  coin: document.querySelector("#coinSelect"),
  day: document.querySelector("#dayInput"),
  calendarToggle: document.querySelector("#calendarToggle"),
  filterToggle: document.querySelector("#filterToggle"),
  filterBody: document.querySelector("#filterBody"),
  signalCalendar: document.querySelector("#signalCalendar"),
  calendarPrev: document.querySelector("#calendarPrev"),
  calendarNext: document.querySelector("#calendarNext"),
  calendarTitle: document.querySelector("#calendarTitle"),
  calendarGrid: document.querySelector("#calendarGrid"),
  prevDay: document.querySelector("#prevDayButton"),
  nextDay: document.querySelector("#nextDayButton"),
  reset: document.querySelector("#resetButton"),
  dailyList: document.querySelector("#dailyList"),
  dailyCount: document.querySelector("#dailyCount"),
  tradeTable: document.querySelector("#tradeTable"),
  tradeCount: document.querySelector("#tradeCount"),
  chart: document.querySelector("#priceCanvas"),
  chartTitle: document.querySelector("#chartTitle"),
  scaleLinearButton: document.querySelector("#scaleLinearButton"),
  scaleLogButton: document.querySelector("#scaleLogButton"),
  btcOverlayToggle: document.querySelector("#btcOverlayToggle"),
  strategyGroup: document.querySelector("#strategyGroup"),
  selectedTrade: document.querySelector("#selectedTrade"),
  metricTrades: document.querySelector("#metricTrades"),
  metricWin: document.querySelector("#metricWin"),
  metricExp: document.querySelector("#metricExp"),
  metricPf: document.querySelector("#metricPf"),
  metricEv: document.querySelector("#metricEv"),
  metricEvVerdict: document.querySelector("#metricEvVerdict"),
  levelList: document.querySelector("#levelList"),
  levelStatus: document.querySelector("#levelStatus"),
  screenerVenue: document.querySelector("#screenerVenue"),
  screenerLookback: document.querySelector("#screenerLookback"),
  screenerMove: document.querySelector("#screenerMove"),
  screenerTop: document.querySelector("#screenerTop"),
  screenerRefresh: document.querySelector("#screenerRefresh"),
  screenerMeta: document.querySelector("#screenerMeta"),
  pressureMostBroken: document.querySelector("#pressureMostBroken"),
  pressureBearHolder: document.querySelector("#pressureBearHolder"),
  pressureCleanLeader: document.querySelector("#pressureCleanLeader"),
  pressureMapCanvas: document.querySelector("#pressureMapCanvas"),
  pressureMapTooltip: document.querySelector("#pressureMapTooltip"),
  pressureMapCount: document.querySelector("#pressureMapCount"),
  pressureMapZoomIn: document.querySelector("#pressureMapZoomIn"),
  pressureMapZoomOut: document.querySelector("#pressureMapZoomOut"),
  pressureMapReset: document.querySelector("#pressureMapReset"),
  pressureSearchForm: document.querySelector("#pressureSearchForm"),
  pressureSearch: document.querySelector("#pressureSearch"),
  pressureSearchList: document.querySelector("#pressureSearchList"),
  pressureSearchHint: document.querySelector("#pressureSearchHint"),
  pressureDetail: document.querySelector("#pressureDetail"),
  pressureDetailClose: document.querySelector("#pressureDetailClose"),
  pressureDetailCoin: document.querySelector("#pressureDetailCoin"),
  pressureDetailVerdict: document.querySelector("#pressureDetailVerdict"),
  pressureDetailWhy: document.querySelector("#pressureDetailWhy"),
  pressureDetailRecovery: document.querySelector("#pressureDetailRecovery"),
  pressureDetailResilience: document.querySelector("#pressureDetailResilience"),
  pressureDetailRs: document.querySelector("#pressureDetailRs"),
  pressureDetailDownCap: document.querySelector("#pressureDetailDownCap"),
  pressureDetailDrawdown: document.querySelector("#pressureDetailDrawdown"),
  pressureDetailOiVol: document.querySelector("#pressureDetailOiVol"),
  pressureDetailChart: document.querySelector("#pressureDetailChart"),
  bidInBearTable: document.querySelector("#bidInBearTable"),
  bidInBearCount: document.querySelector("#bidInBearCount"),
  brokenTable: document.querySelector("#brokenTable"),
  brokenCount: document.querySelector("#brokenCount"),
  leadersTable: document.querySelector("#leadersTable"),
  leadersCount: document.querySelector("#leadersCount"),
  railCollapse: document.querySelector("#railCollapse"),
  railExpand: document.querySelector("#railExpand"),
  todayViewButton: document.querySelector("#todayViewButton"),
  todayView: document.querySelector("#todayView"),
  todayMeta: document.querySelector("#todayMeta"),
  todayRefresh: document.querySelector("#todayRefresh"),
  todayList: document.querySelector("#todayList"),
  todayCount: document.querySelector("#todayCount"),
  storyNav: document.querySelector("#storyNav"),
  storyContent: document.querySelector("#storyContent"),
  chatModel: document.querySelector("#chatModel"),
  chatConfigState: document.querySelector("#chatConfigState"),
  chatThread: document.querySelector("#chatThread"),
  chatForm: document.querySelector("#chatForm"),
  chatInput: document.querySelector("#chatInput"),
  chatSend: document.querySelector("#chatSend"),
  chatHint: document.querySelector("#chatHint"),
  stratPerfTable: document.querySelector("#stratPerfTable"),
  stratCount: document.querySelector("#stratCount"),
  tradeTableTitle: document.querySelector("#tradeTableTitle"),
  tradeHead: document.querySelector("#tradeHead"),
  detailTitle: document.querySelector("#detailTitle"),
  evidenceMeta: document.querySelector("#evidenceMeta"),
  evidenceRefresh: document.querySelector("#evidenceRefresh"),
  evidenceCollectorStatus: document.querySelector("#evidenceCollectorStatus"),
  evidenceUnavailable: document.querySelector("#evidenceUnavailable"),
  evidenceUnavailableTitle: document.querySelector("#evidenceUnavailableTitle"),
  evidenceUnavailableCopy: document.querySelector("#evidenceUnavailableCopy"),
  evidenceContent: document.querySelector("#evidenceContent"),
  evidenceProbability: document.querySelector("#evidenceProbability"),
  evidenceProbabilityMode: document.querySelector("#evidenceProbabilityMode"),
  evidenceConfidence: document.querySelector("#evidenceConfidence"),
  evidenceVerdict: document.querySelector("#evidenceVerdict"),
  evidenceVerdictNote: document.querySelector("#evidenceVerdictNote"),
  evidenceSummary: document.querySelector("#evidenceSummary"),
  evidenceMeterTrack: document.querySelector("#evidenceMeterTrack"),
  evidenceMeterFill: document.querySelector("#evidenceMeterFill"),
  evidenceMeterBase: document.querySelector("#evidenceMeterBase"),
  evidenceMeterFinal: document.querySelector("#evidenceMeterFinal"),
  evidenceConfidenceFill: document.querySelector("#evidenceConfidenceFill"),
  evidenceTornado: document.querySelector("#evidenceTornado"),
  evidenceTornadoCount: document.querySelector("#evidenceTornadoCount"),
  evidenceBoardCount: document.querySelector("#evidenceBoardCount"),
  evidenceBoardNote: document.querySelector("#evidenceBoardNote"),
  evidenceNumberLine: document.querySelector("#evidenceNumberLine"),
  evidenceLedgerCount: document.querySelector("#evidenceLedgerCount"),
  evidenceLedger: document.querySelector("#evidenceLedger"),
  evidenceGroupCount: document.querySelector("#evidenceGroupCount"),
  evidenceGroups: document.querySelector("#evidenceGroups"),
  evidenceCalibrationStatus: document.querySelector("#evidenceCalibrationStatus"),
  evidenceCalibrationList: document.querySelector("#evidenceCalibrationList"),
  evidenceModules: document.querySelector("#evidenceModules"),
};

const app = {
  strategies: [],
  days: [],
  strategy: "",
  coin: "",
  tradeId: "",
  chartData: null,
  chartScale: "linear",
  screenerLoaded: false,
  storyLoaded: false,
  chatLoaded: false,
  chatMessages: [],
  todayTimer: null,
  evidenceRefreshTimer: null,
  view: "today",
  evidenceRequest: 0,
  viewport: { start: 0, end: 0 },
  pointer: { dragging: false, mode: "pan", startX: 0, startStart: 0, startEnd: 0, startY: 0, startOffset: 0 },
  btc: { visible: true, offset: 0, points: [] },
  calendarMonth: "",
  pressureMapRows: [],
  pressureMapPoints: [],
  pressureMapView: null,
  pressureMapFrame: null,
  pressureMapDrag: null,
  pressureMapSuppressClick: false,
  pressureDetailCoin: "",
};

const CHART = {};

function loadPalette() {
  const cs = getComputedStyle(document.documentElement);
  const v = (name, fallback) => {
    const value = cs.getPropertyValue(name).trim();
    return value || fallback;
  };
  Object.assign(CHART, {
    bg: v("--chart-bg", "oklch(17% 0.013 50)"),
    strip: v("--chart-strip", "oklch(14% 0.011 48)"),
    accent: v("--accent", "oklch(73% 0.13 40)"),
    grid: v("--line", "oklch(29% 0.013 52)"),
    label: v("--muted", "oklch(73% 0.022 68)"),
    ma10: v("--ma10", "oklch(81% 0.12 78)"),
    ma20: v("--ma20", "oklch(71% 0.075 248)"),
    ma50: v("--ma50", "oklch(55% 0.018 58)"),
    up: v("--win", "oklch(77% 0.15 152)"),
    down: v("--loss", "oklch(64% 0.2 24)"),
    bull: v("--chart-bull", "oklch(61% 0.12 152)"),
    bear: v("--chart-bear", "oklch(56% 0.17 24)"),
    btc: v("--chart-btc", "oklch(74% 0.05 66)"),
    font11: '11px "Schibsted Grotesk", system-ui, sans-serif',
    font12: '12px "Schibsted Grotesk", system-ui, sans-serif',
  });
}

function setEditionDate() {
  const el = document.querySelector("#editionDate");
  if (!el) return;
  const today = new Date();
  el.textContent = today.toLocaleDateString("en", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
  });
}

async function api(path, params = {}, options = {}) {
  const url = new URL(path, window.location.origin);
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") url.searchParams.set(key, value);
  });
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), options.timeoutMs || 20000);
  try {
    const response = await fetch(url, { signal: controller.signal });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || "Request failed");
    return payload;
  } catch (error) {
    if (error.name === "AbortError") throw new Error(`${path} timed out`);
    throw error;
  } finally {
    window.clearTimeout(timeout);
  }
}

async function postJson(path, payload, options = {}) {
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), options.timeoutMs || 120000);
  try {
    const response = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      signal: controller.signal,
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Request failed");
    return data;
  } catch (error) {
    if (error.name === "AbortError") throw new Error("The trading helper timed out");
    throw error;
  } finally {
    window.clearTimeout(timeout);
  }
}

function fmtR(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "";
  return `${Number(value).toFixed(2)}R`;
}

function fmtPct(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "";
  return `${(Number(value) * 100).toFixed(1)}%`;
}

function fmtSignedPct(value, digits = 1) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "";
  const number = Number(value) * 100;
  return `${number >= 0 ? "+" : ""}${number.toFixed(digits)}%`;
}

function fmtNum(value, digits = 2) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "";
  return Number(value).toFixed(digits);
}

function signedR(value, digits = 2) {
  const number = Number(value || 0);
  return `${number >= 0 ? "+" : ""}${number.toFixed(digits)}R`;
}

// Escape a string for safe use inside a double-quoted HTML attribute.
function escapeAttr(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/"/g, "&quot;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

// Maps an EV verdict to a label + css class for the colored badge.
function evVerdictMeta(verdict) {
  switch (verdict) {
    case "positive":
      return { label: "positive EV", cls: "ev-pos" };
    case "marginal":
      return { label: "marginal", cls: "ev-marginal" };
    default:
      return { label: "negative EV", cls: "ev-neg" };
  }
}

// One-line plain-English read of the EV math behind a summary, for tooltips.
function evTooltip(summary) {
  if (!summary || !summary.ev_sample_size) return "No trades yet — EV undefined.";
  const pWin = (Number(summary.ev_p_win || 0) * 100).toFixed(0);
  const win = Number(summary.ev_avg_win_r || 0).toFixed(2);
  const loss = Math.abs(Number(summary.ev_avg_loss_r || 0)).toFixed(2);
  const ev = Number(summary.ev_r || 0).toFixed(2);
  const conf = (Number(summary.ev_confidence || 0) * 100).toFixed(0);
  const adj = Number(summary.adjusted_ev_r || 0).toFixed(2);
  const lo = Number(summary.ev_ci_low || 0).toFixed(2);
  const hi = Number(summary.ev_ci_high || 0).toFixed(2);
  return (
    `EV = ${pWin}% × ${win}R − ${100 - pWin}% × ${loss}R = ${ev}R\n` +
    `Confidence ${conf}% over ${summary.ev_sample_size} trades → adjusted EV ${adj}R\n` +
    `95% CI of EV: [${lo}R, ${hi}R]`
  );
}

function fmtMoney(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "";
  const number = Math.abs(Number(value));
  if (number >= 1_000_000_000) return `$${(Number(value) / 1_000_000_000).toFixed(1)}B`;
  if (number >= 1_000_000) return `$${(Number(value) / 1_000_000).toFixed(1)}M`;
  if (number >= 1_000) return `$${(Number(value) / 1_000).toFixed(1)}K`;
  return `$${Number(value).toFixed(0)}`;
}

function fmtPrice(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "";
  const n = Number(value);
  if (Math.abs(n) >= 100) return n.toFixed(2);
  if (Math.abs(n) >= 1) return n.toFixed(4);
  return n.toPrecision(5);
}

function dayOf(value) {
  return value ? String(value).slice(0, 10) : "";
}

function monthOf(value) {
  const day = dayOf(value);
  return day ? day.slice(0, 7) : "";
}

function rClass(value) {
  return Number(value || 0) >= 0 ? "r-pos" : "r-neg";
}

async function init() {
  loadPalette();
  setEditionDate();
  await configureAuth();
  const state = await api("/api/state");
  app.strategies = state.strategies || [];
  app.strategy = state.default_strategy || app.strategies[0]?.id || "";
  renderStrategyOptions();
  renderStrategyPerf();
  await loadStrategy({ coin: "ALL", day: new Date().toISOString().slice(0, 10) });
  bindEvents();
  bindScreenerHelp();
  bindChartEvents();
  bindPressureMapEvents();
  new ResizeObserver(() => drawChart()).observe(els.chart.parentElement);
  if (els.pressureMapCanvas) {
    new ResizeObserver(() => drawPressureMap()).observe(els.pressureMapCanvas.parentElement);
  }
  setView("today");
  loadToday();
}

function renderStrategyOptions() {
  els.strategy.innerHTML = "";
  const groups = [...new Set(app.strategies.map((item) => item.group))];
  groups.forEach((group) => {
    const optgroup = document.createElement("optgroup");
    optgroup.label = group;
    app.strategies.filter((item) => item.group === group).forEach((item) => {
      const option = document.createElement("option");
      option.value = item.id;
      option.textContent = item.label;
      option.disabled = !item.available;
      optgroup.appendChild(option);
    });
    els.strategy.appendChild(optgroup);
  });
  els.strategy.value = app.strategy;
}

function setRailCollapsed(collapsed) {
  document.body.classList.toggle("rail-collapsed", collapsed);
  els.railCollapse.setAttribute("aria-expanded", String(!collapsed));
  els.railExpand.hidden = !collapsed;
}

function bindEvents() {
  els.railCollapse.addEventListener("click", () => setRailCollapsed(true));
  els.railExpand.addEventListener("click", () => setRailCollapsed(false));
  els.filterToggle?.addEventListener("click", () => {
    const expanded = els.filterToggle.getAttribute("aria-expanded") === "true";
    els.filterToggle.setAttribute("aria-expanded", String(!expanded));
    els.filterBody.hidden = expanded;
  });
  els.todayViewButton.addEventListener("click", () => setView("today"));
  els.storyViewButton.addEventListener("click", () => setView("story"));
  els.todayRefresh.addEventListener("click", () => loadToday(true));
  els.chartViewButton.addEventListener("click", () => setView("chart"));
  els.evidenceViewButton.addEventListener("click", () => setView("evidence"));
  els.chatViewButton.addEventListener("click", () => setView("chat"));
  els.evidenceRefresh.addEventListener("click", () => refreshEvidence(true));
  els.screenerViewButton.addEventListener("click", () => setView("screener"));
  els.screenerRefresh.addEventListener("click", () => loadScreener(true));
  els.newsViewButton?.addEventListener("click", () => setView("news"));
  els.logoutButton?.addEventListener("click", logout);
  els.chatForm?.addEventListener("submit", (event) => {
    event.preventDefault();
    sendChat();
  });
  els.chatInput?.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      sendChat();
    }
  });
  document.querySelectorAll("[data-chat-prompt]").forEach((button) => {
    button.addEventListener("click", () => {
      els.chatInput.value = button.dataset.chatPrompt || "";
      els.chatInput.focus();
    });
  });
  els.pressureDetailClose?.addEventListener("click", closePressureDetail);
  els.pressureDetailChart?.addEventListener("click", async () => {
    if (app.pressureDetailCoin) await openScreenerCoin(app.pressureDetailCoin);
  });
  [els.screenerVenue, els.screenerLookback, els.screenerMove, els.screenerTop].forEach((control) => {
    control.addEventListener("change", () => {
      app.screenerLoaded = false;
      loadScreener();
    });
  });
  els.strategy.addEventListener("change", async () => {
    app.strategy = els.strategy.value;
    app.tradeId = "";
    await loadStrategy();
  });
  els.coin.addEventListener("change", async () => {
    app.coin = els.coin.value;
    app.tradeId = "";
    await loadChart();
    if (app.view === "evidence") await loadEvidence();
  });
  els.day.addEventListener("change", async () => {
    app.calendarMonth = monthOf(els.day.value || app.calendarMonth);
    renderSignalCalendar();
    await loadDay(els.day.value);
  });
  els.day.addEventListener("focus", () => showCalendar(true));
  els.calendarToggle.addEventListener("click", () => showCalendar(els.signalCalendar.hidden));
  els.calendarPrev.addEventListener("click", () => shiftCalendarMonth(-1));
  els.calendarNext.addEventListener("click", () => shiftCalendarMonth(1));
  els.prevDay.addEventListener("click", async () => moveDay(-1));
  els.nextDay.addEventListener("click", async () => moveDay(1));
  els.reset.addEventListener("click", async () => {
    els.day.value = app.days[app.days.length - 1] || "";
    app.calendarMonth = monthOf(els.day.value || app.calendarMonth);
    renderSignalCalendar();
    await loadDay(els.day.value);
  });
}

async function configureAuth() {
  if (!els.logoutButton) return;
  try {
    const status = await api("/auth/status");
    els.logoutButton.hidden = !status.enabled;
  } catch (_) {
    els.logoutButton.hidden = true;
  }
}

async function logout() {
  els.logoutButton.disabled = true;
  try {
    await fetch("/auth/logout", { method: "POST" });
    window.location.assign("/login");
  } catch (_) {
    els.logoutButton.disabled = false;
  }
}

// Delegated so anchors rendered after init (e.g. strategy-table rows) also work.
// An explicit `data-screener-help-title` overrides the anchor's own text as the
// popover heading — used where the visible label is short but a fuller name helps.
function bindScreenerHelp() {
  const popover = document.createElement("div");
  popover.className = "screener-help-popover";
  popover.setAttribute("role", "tooltip");
  popover.hidden = true;
  document.body.appendChild(popover);

  let activeAnchor = null;

  const position = (anchor) => {
    if (!anchor || popover.hidden) return;
    const rect = anchor.getBoundingClientRect();
    const popRect = popover.getBoundingClientRect();
    const gap = 10;
    let left = rect.left + rect.width / 2 - popRect.width / 2;
    let top = rect.bottom + gap;
    left = Math.max(12, Math.min(left, window.innerWidth - popRect.width - 12));
    if (top + popRect.height > window.innerHeight - 12) {
      top = rect.top - popRect.height - gap;
    }
    popover.style.left = `${Math.max(12, left)}px`;
    popover.style.top = `${Math.max(12, top)}px`;
  };

  const show = (anchor) => {
    activeAnchor = anchor;
    const title = anchor.dataset.screenerHelpTitle || anchor.textContent.trim();
    const body = anchor.dataset.screenerHelp || "";
    popover.innerHTML = "";
    const titleEl = document.createElement("div");
    titleEl.className = "screener-help-title";
    titleEl.textContent = title;
    const bodyEl = document.createElement("div");
    bodyEl.className = "screener-help-body";
    bodyEl.textContent = body;
    popover.append(titleEl, bodyEl);
    popover.hidden = false;
    position(anchor);
  };

  const hide = () => {
    activeAnchor = null;
    popover.hidden = true;
  };

  const anchorFrom = (event) =>
    event.target && event.target.closest ? event.target.closest("[data-screener-help]") : null;

  document.addEventListener("pointerover", (event) => {
    const anchor = anchorFrom(event);
    if (anchor && anchor !== activeAnchor) show(anchor);
  });
  document.addEventListener("pointerout", (event) => {
    const anchor = anchorFrom(event);
    // Ignore moves that stay inside the same anchor (onto a child element).
    if (anchor && !anchor.contains(event.relatedTarget)) hide();
  });
  document.addEventListener("focusin", (event) => {
    const anchor = anchorFrom(event);
    if (anchor) show(anchor);
    else if (activeAnchor) hide();
  });
  document.addEventListener("focusout", (event) => {
    if (anchorFrom(event)) hide();
  });

  window.addEventListener("scroll", () => position(activeAnchor), true);
  window.addEventListener("resize", () => position(activeAnchor));
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      hide();
      closePressureDetail();
    }
  });
}

async function setView(view) {
  app.view = view;
  els.todayView.hidden = view !== "today";
  els.storyView.hidden = view !== "story";
  els.chartView.hidden = view !== "chart";
  els.evidenceView.hidden = view !== "evidence";
  els.chatView.hidden = view !== "chat";
  els.screenerView.hidden = view !== "screener";
  if (els.newsView) els.newsView.hidden = view !== "news";
  els.todayViewButton.classList.toggle("active", view === "today");
  els.storyViewButton.classList.toggle("active", view === "story");
  els.chartViewButton.classList.toggle("active", view === "chart");
  els.evidenceViewButton.classList.toggle("active", view === "evidence");
  els.chatViewButton.classList.toggle("active", view === "chat");
  els.screenerViewButton.classList.toggle("active", view === "screener");
  els.newsViewButton?.classList.toggle("active", view === "news");
  if (view === "story" && !app.storyLoaded) await loadStrategyStory();
  if (view === "chat" && !app.chatLoaded) await loadChatStatus();
  if (view === "screener" && !app.screenerLoaded) await loadScreener();
  if (view === "evidence") await loadEvidence();
  if (view === "chart") drawChart();
  if (view === "screener") drawPressureMap();
}

/* ---------- Trading helper ---------- */
function chatToolLabel(name) {
  const labels = {
    get_todays_setups: "Today’s setups",
    get_coin_context: "Coin context",
    get_screener_read: "HL screener",
    get_evidence_rating: "Evidence rating",
    get_chart_levels: "Chart levels",
    get_strategy_overview: "Strategy overview",
  };
  return labels[name] || evidenceLabel(name);
}

function appendChatMessage(role, content, tools = []) {
  const message = document.createElement("article");
  message.className = `chat-message chat-message-${role}`;
  const author = document.createElement("span");
  const body = document.createElement("p");
  author.textContent = role === "user" ? "You" : role === "error" ? "Helper unavailable" : "Qualla helper";
  body.textContent = content;
  message.append(author, body);
  if (tools.length) {
    const toolRow = document.createElement("div");
    toolRow.className = "chat-tools-used";
    const label = document.createElement("span");
    label.textContent = "Read";
    toolRow.appendChild(label);
    tools.forEach((tool) => {
      const item = document.createElement("b");
      const subject = tool.input?.coin ? ` · ${tool.input.coin}` : "";
      item.textContent = `${chatToolLabel(tool.name)}${subject}`;
      toolRow.appendChild(item);
    });
    message.appendChild(toolRow);
  }
  els.chatThread.appendChild(message);
  els.chatThread.scrollTop = els.chatThread.scrollHeight;
}

async function loadChatStatus() {
  try {
    const status = await api("/api/chat/status");
    els.chatModel.textContent = status.model || "Claude Opus 4.8";
    els.chatConfigState.textContent = status.configured
      ? `${(status.tools || []).length} Qualla tools ready`
      : "ANTHROPIC_API_KEY required";
    els.chatConfigState.classList.toggle("is-ready", !!status.configured);
    els.chatInput.disabled = !status.configured;
    els.chatSend.disabled = !status.configured;
    els.chatHint.textContent = status.configured
      ? "Enter to send · Shift+Enter for a new line"
      : "Set ANTHROPIC_API_KEY on the server to enable chat";
    app.chatLoaded = true;
  } catch (error) {
    els.chatConfigState.textContent = error.message;
    els.chatInput.disabled = true;
    els.chatSend.disabled = true;
  }
}

async function sendChat() {
  const content = String(els.chatInput?.value || "").trim();
  if (!content || els.chatSend.disabled) return;
  app.chatMessages.push({ role: "user", content });
  appendChatMessage("user", content);
  els.chatInput.value = "";
  els.chatInput.disabled = true;
  els.chatSend.disabled = true;
  els.chatSend.firstChild.textContent = "Reading desk ";
  els.chatHint.textContent = "Claude is checking the current Qualla context…";
  try {
    const payload = await postJson("/api/chat", { messages: app.chatMessages });
    app.chatMessages.push({ role: "assistant", content: payload.answer });
    appendChatMessage("assistant", payload.answer, payload.tools_used || []);
    els.chatHint.textContent = `${payload.model || "Claude"} · ${payload.usage?.output_tokens || 0} output tokens`;
  } catch (error) {
    appendChatMessage("error", error.message || "Could not reach the trading helper.");
    els.chatHint.textContent = "The question was not sent again automatically.";
  } finally {
    els.chatInput.disabled = false;
    els.chatSend.disabled = false;
    els.chatSend.firstChild.textContent = "Ask Claude ";
    els.chatInput.focus();
  }
}

/* ---------- Strategy: curated Markdown narrative ---------- */
function appendStoryInline(parent, text) {
  const pattern = /(\*\*[^*]+\*\*|`[^`]+`)/g;
  let cursor = 0;
  for (const match of String(text).matchAll(pattern)) {
    if (match.index > cursor) parent.appendChild(document.createTextNode(text.slice(cursor, match.index)));
    const token = match[0];
    const element = document.createElement(token.startsWith("**") ? "strong" : "code");
    element.textContent = token.startsWith("**") ? token.slice(2, -2) : token.slice(1, -1);
    parent.appendChild(element);
    cursor = match.index + token.length;
  }
  if (cursor < text.length) parent.appendChild(document.createTextNode(text.slice(cursor)));
}

function storySlug(text, index) {
  const slug = String(text)
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");
  return slug || `section-${index}`;
}

function renderStrategyStory(markdown) {
  els.storyContent.replaceChildren();
  els.storyNav.replaceChildren();
  const navLabel = document.createElement("span");
  navLabel.textContent = "On this page";
  els.storyNav.appendChild(navLabel);

  let list = null;
  let listType = "";
  let headingIndex = 0;
  const closeList = () => {
    list = null;
    listType = "";
  };

  String(markdown).split(/\r?\n/).forEach((rawLine) => {
    const line = rawLine.trim();
    if (!line) {
      closeList();
      return;
    }

    const headingMatch = line.match(/^(#{1,3})\s+(.+)$/);
    if (headingMatch) {
      closeList();
      const level = headingMatch[1].length;
      const text = headingMatch[2];
      const heading = document.createElement(`h${level}`);
      heading.id = storySlug(text, headingIndex);
      appendStoryInline(heading, text);
      els.storyContent.appendChild(heading);
      headingIndex += 1;
      if (level === 2) {
        const link = document.createElement("a");
        link.href = `#${heading.id}`;
        link.textContent = text;
        els.storyNav.appendChild(link);
      }
      return;
    }

    if (line.startsWith("> ")) {
      closeList();
      const quote = document.createElement("blockquote");
      appendStoryInline(quote, line.slice(2));
      els.storyContent.appendChild(quote);
      return;
    }

    const unordered = line.match(/^-\s+(.+)$/);
    const ordered = line.match(/^\d+\.\s+(.+)$/);
    if (unordered || ordered) {
      const nextType = ordered ? "ol" : "ul";
      if (!list || listType !== nextType) {
        list = document.createElement(nextType);
        listType = nextType;
        els.storyContent.appendChild(list);
      }
      const item = document.createElement("li");
      appendStoryInline(item, (unordered || ordered)[1]);
      list.appendChild(item);
      return;
    }

    closeList();
    const paragraph = document.createElement("p");
    appendStoryInline(paragraph, line);
    els.storyContent.appendChild(paragraph);
  });
}

async function loadStrategyStory() {
  els.storyContent.innerHTML = '<p class="story-loading">Loading the research narrative…</p>';
  try {
    const response = await fetch("/strategy.md");
    if (!response.ok) throw new Error("Strategy narrative is unavailable");
    renderStrategyStory(await response.text());
    app.storyLoaded = true;
  } catch (error) {
    els.storyContent.replaceChildren();
    const message = document.createElement("p");
    message.className = "story-loading";
    message.textContent = error.message || "Strategy narrative is unavailable";
    els.storyContent.appendChild(message);
  }
}

/* ---------- Evidence: persisted rating ledger ---------- */
function evidenceNumber(value) {
  if (value === null || value === undefined || value === "") return null;
  const number = Number(value);
  return Number.isFinite(number) ? number : null;
}

function evidenceList(value) {
  return Array.isArray(value) ? value.filter(Boolean).map((item) => String(item)) : [];
}

function evidenceLabel(value, fallback = "—") {
  if (value === null || value === undefined || value === "") return fallback;
  const words = String(value)
    .replace(/([a-z0-9])([A-Z])/g, "$1 $2")
    .replace(/[._-]+/g, " ")
    .trim()
    .split(/\s+/)
    .filter(Boolean);
  if (!words.length) return fallback;
  const acronyms = { atr: "ATR", cvd: "CVD", dex: "DEX", hl: "HL", llr: "LLR", oi: "OI", r: "R", rs: "RS", vwap: "VWAP" };
  return words.map((word) => acronyms[word.toLowerCase()] || `${word.charAt(0).toUpperCase()}${word.slice(1)}`).join(" ");
}

function evidenceVerdictLabel(verdict) {
  const labels = {
    bounce_failure: "Failure-weighted",
    hold_or_pump: "Hold / pump-weighted",
    neutral: "Mixed / neutral",
    insufficient_evidence: "Insufficient evidence",
  };
  return labels[verdict] || evidenceLabel(verdict);
}

function evidenceProbabilityModeLabel(mode) {
  const labels = {
    evidence_adjusted: "Evidence-adjusted production rating",
    base_only: "Production base rate only",
    provisional: "Provisional research base — not a production probability",
    not_available: "No compatible production calibration",
  };
  return labels[mode] || evidenceLabel(mode, "No compatible production calibration");
}

function fmtEvidenceProbability(value) {
  const number = evidenceNumber(value);
  return number === null || number < 0 || number > 1 ? "Not published" : `${(number * 100).toFixed(1)}%`;
}

function fmtEvidenceConfidence(value) {
  const number = evidenceNumber(value);
  if (number === null) return "—";
  const score = number <= 1 ? number * 100 : number;
  return `${Math.round(Math.max(0, Math.min(100, score)))} / 100`;
}

function fmtEvidenceQuality(value) {
  const number = evidenceNumber(value);
  if (number === null) return "—";
  const score = number <= 1 ? number * 100 : number;
  return `${Math.round(Math.max(0, Math.min(100, score)))}%`;
}

function fmtEvidenceLlr(value) {
  const number = evidenceNumber(value);
  if (number === null) return "—";
  return `${number >= 0 ? "+" : ""}${number.toFixed(2)}`;
}

function evidenceImpactLabel(value) {
  const number = evidenceNumber(value);
  if (number === null || Math.abs(number) < 0.005) return "Neutral odds";
  return number > 0 ? "Raises failure odds" : "Lowers failure odds";
}

function evidenceQualityScore(finding) {
  const quality = finding?.data_quality;
  return evidenceNumber(quality && typeof quality === "object" ? quality.score : quality);
}

function evidenceTimestamp(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value);
  return date.toLocaleString("en", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function evidenceRatingFrom(payload) {
  if (!payload || typeof payload !== "object") return null;
  const rating = payload.rating || payload.evidence || payload.data || payload;
  return rating && typeof rating === "object" && !Array.isArray(rating) ? rating : null;
}

function setEvidenceUnavailable(title, copy, meta = "Evidence unavailable") {
  els.evidenceMeta.textContent = meta;
  els.evidenceContent.hidden = true;
  els.evidenceUnavailable.hidden = false;
  els.evidenceUnavailableTitle.textContent = title;
  els.evidenceUnavailableCopy.textContent = copy;
}

function renderEvidenceLoading() {
  setEvidenceUnavailable(
    "Reading persisted evidence",
    "The ledger is loaded from the saved research record; it never recalculates a setup in the browser.",
    "Loading persisted rating…"
  );
}

function evidenceRefreshSummary(payload) {
  const result = payload?.result || {};
  const bootstrap = result.bootstrap || {};
  const collected = result.collected || {};
  const sourceHealth = payload?.source_health || {};
  const errors = Array.isArray(result.errors) ? result.errors.length : 0;
  const parts = [];
  if (payload?.refreshing) parts.push("collecting Hyperliquid evidence");
  if (payload?.computed_at) parts.push(`updated ${fmtClock(payload.computed_at)}`);
  if (payload?.collector?.running) parts.push("recorder running");
  if (bootstrap.ratings_written !== undefined) parts.push(`${bootstrap.ratings_written} ratings`);
  if (bootstrap.findings_written !== undefined) parts.push(`${bootstrap.findings_written} findings`);
  if (Array.isArray(collected.symbols)) parts.push(`${collected.symbols.length} symbols`);
  if (sourceHealth.status) parts.push(`sources ${sourceHealth.status}`);
  if (errors) parts.push(`${errors} issue${errors === 1 ? "" : "s"}`);
  if (payload?.error && !errors) parts.push(payload.error);
  return parts.join(" · ") || "Refresh evidence";
}

function renderEvidenceRefreshStatus(payload) {
  renderEvidenceCollectorStatus(payload);
  if (!els.evidenceRefresh) return;
  const refreshing = !!payload?.refreshing;
  els.evidenceRefresh.disabled = refreshing;
  els.evidenceRefresh.textContent = refreshing
    ? "Refreshing evidence…"
    : payload?.computed_at
      ? `Evidence ${fmtClock(payload.computed_at)}`
      : "Refresh evidence";
  els.evidenceRefresh.title = evidenceRefreshSummary(payload);
}

function renderEvidenceCollectorStatus(payload) {
  if (!els.evidenceCollectorStatus) return;
  const collector = payload?.collector || {};
  const sourceHealth = payload?.source_health || {};
  const result = payload?.result || {};
  const collected = result.collected || {};
  const errors = Array.isArray(result.errors) ? result.errors.length : 0;
  const symbols = Array.isArray(collected.symbols) ? collected.symbols.length : null;
  const missing = Array.isArray(sourceHealth.missing_collectors) ? sourceHealth.missing_collectors : [];
  const knownNotWired = Array.isArray(sourceHealth.known_not_wired) ? sourceHealth.known_not_wired : [];
  const sources = Array.isArray(sourceHealth.sources) ? sourceHealth.sources : [];
  const running = !!collector.running;
  const headline = payload?.refreshing
    ? "Collecting fresh evidence…"
    : running
      ? "Recorder running"
      : "Recorder not running";
  const healthText = sourceHealth.status
    ? `Sources ${evidenceLabel(sourceHealth.status)}`
    : "No source health yet";
  const details = [];
  if (collector.scope) details.push(collector.scope);
  if (symbols !== null) details.push(`${symbols} symbols touched`);
  if (sourceHealth.last_observed_at) details.push(`last source ${fmtClock(sourceHealth.last_observed_at)}`);
  else if (payload?.computed_at) details.push(`last run ${fmtClock(payload.computed_at)}`);
  if (errors) details.push(`${errors} collection issue${errors === 1 ? "" : "s"}`);
  const body = [];
  body.push(details.join(" · ") || "Waiting for the first collector run.");
  if (missing.length) body.push(`Missing collector health: ${missing.join(", ")}.`);
  if (knownNotWired.length) body.push(`Known gaps: ${knownNotWired.join(" ")}`);
  if (!running) body.push("Start the Qualla UI server to record fresh evidence; old order-book/trade-flow state cannot be rebuilt later.");
  els.evidenceCollectorStatus.replaceChildren();
  const head = document.createElement("div");
  const label = document.createElement("span");
  label.className = "evidence-collector-label";
  label.textContent = "Collector";
  const strong = document.createElement("strong");
  strong.textContent = headline;
  const health = document.createElement("span");
  health.className = `evidence-collector-pill ${sourceHealth.status || "unknown"}`;
  health.textContent = healthText;
  head.append(label, strong, health);
  const copy = document.createElement("p");
  copy.textContent = body.join(" ");
  const sourceLine = document.createElement("small");
  sourceLine.textContent = sources.length
    ? `${sources.length} source${sources.length === 1 ? "" : "s"} reporting. ${collector.note || ""}`.trim()
    : (collector.note || "Fresh Hyperliquid evidence is recorded while this app is open.");
  els.evidenceCollectorStatus.append(head, copy, sourceLine);
}

function scheduleEvidenceRefreshPoll(payload) {
  if (app.evidenceRefreshTimer) {
    clearTimeout(app.evidenceRefreshTimer);
    app.evidenceRefreshTimer = null;
  }
  if (!payload?.refreshing) return;
  app.evidenceRefreshTimer = setTimeout(async () => {
    try {
      const next = await api("/api/evidence/refresh/status");
      renderEvidenceRefreshStatus(next);
      if (next.refreshing) {
        scheduleEvidenceRefreshPoll(next);
      } else if (app.view === "evidence") {
        await loadEvidence();
      }
    } catch (_) {
      /* keep last known refresh status */
    }
  }, 2500);
}

async function refreshEvidence(force = false) {
  if (els.evidenceRefresh) {
    els.evidenceRefresh.disabled = true;
    els.evidenceRefresh.textContent = force ? "Refreshing evidence…" : "Checking evidence…";
  }
  try {
    const payload = await api("/api/evidence/refresh", force ? { force: "1" } : {});
    renderEvidenceRefreshStatus(payload);
    scheduleEvidenceRefreshPoll(payload);
    if (!payload.refreshing && app.view === "evidence") await loadEvidence();
  } catch (error) {
    if (!els.evidenceRefresh) return;
    els.evidenceRefresh.disabled = false;
    els.evidenceRefresh.textContent = "Refresh evidence";
    els.evidenceRefresh.title = `Evidence refresh failed: ${error.message}`;
  }
}

async function loadEvidence() {
  const request = ++app.evidenceRequest;
  renderEvidenceLoading();
  try {
    const [payload, board, refreshStatus] = await Promise.all([
      api("/api/evidence", { strategy: app.strategy, coin: app.coin }),
      api("/api/evidence/leaderboard", { strategy: app.strategy, limit: 20 }),
      api("/api/evidence/refresh/status").catch(() => null),
    ]);
    if (request !== app.evidenceRequest) return;
    if (refreshStatus) renderEvidenceRefreshStatus(refreshStatus);
    const rating = evidenceRatingFrom(payload);
    const findings = Array.isArray(rating?.findings) ? rating.findings : [];
    if (!rating || (rating.status === "error" && !findings.length)) {
      setEvidenceUnavailable(
        "Evidence ledger is unavailable",
        "This selection has no readable persisted rating. Existing chart and setup research remain available.",
        "No readable evidence rating"
      );
      return;
    }
    if (rating.status === "unavailable" && !findings.length && !rating.summary) {
      setEvidenceUnavailable(
        "No persisted rating for this selection",
        "Evidence is optional and has not been published here. Chart research and setup detection remain unchanged.",
        "Evidence not published"
      );
      return;
    }
    renderEvidence(rating);
    renderEvidenceBoard(board);
  } catch (error) {
    if (request !== app.evidenceRequest) return;
    const message = error?.message || "The evidence service did not return a rating.";
    const absent = /404|not found|no persisted/i.test(message);
    setEvidenceUnavailable(
      absent ? "No persisted rating for this selection" : "Evidence ledger is unavailable",
      absent
        ? "Evidence is optional and has not been published here. Chart research and setup detection remain unchanged."
        : "The saved evidence record could not be read. Chart research and setup detection remain unchanged.",
      absent ? "Evidence not published" : "Evidence service unavailable"
    );
  }
}

function renderEvidence(rating) {
  const findings = Array.isArray(rating.findings) ? rating.findings : [];
  const subject = rating.subject || app.coin || "Selected instrument";
  const evaluatedAt = evidenceTimestamp(rating.evaluated_at);
  els.evidenceUnavailable.hidden = true;
  els.evidenceContent.hidden = false;
  els.evidenceMeta.textContent = [subject, evaluatedAt, rating.data_mode && evidenceLabel(rating.data_mode)].filter(Boolean).join(" · ") || "Persisted evidence";
  els.evidenceProbability.textContent = fmtEvidenceProbability(rating.failure_probability);
  els.evidenceProbabilityMode.textContent = evidenceProbabilityModeLabel(rating.probability_mode);
  els.evidenceConfidence.textContent = fmtEvidenceConfidence(rating.confidence);
  els.evidenceVerdict.textContent = evidenceVerdictLabel(rating.verdict);
  els.evidenceVerdictNote.textContent = evidenceImpactLabel(rating.evidence_log_likelihood_ratio);
  els.evidenceSummary.textContent = rating.summary || "No written summary was persisted with this rating.";
  renderEvidenceMeter(rating);
  renderEvidenceConfidenceBar(rating);
  renderEvidenceTornado(findings);
  renderEvidenceLedger(findings);
  renderEvidenceGroups(rating.group_adjustments);
  renderEvidenceCalibration(rating);
  renderEvidenceModules(findings);
}

function fmtEvidenceSignedScore(value) {
  const number = evidenceNumber(value);
  if (number === null) return "—";
  const sign = number > 0 ? "+" : "";
  return `${sign}${number.toFixed(2)}`;
}

function evidenceBoardReadingLabel(value) {
  if (value === "bounce_fail") return "Fail lean";
  if (value === "hold_or_pump") return "Run lean";
  return "Mixed";
}

/* ---------- Evidence visuals ---------- */
function evidenceClamp01(value) {
  const n = evidenceNumber(value);
  return n === null ? null : Math.max(0, Math.min(1, n));
}

// 0..1 quality/certainty regardless of whether the feed stores it as 0..1 or 0..100,
// floored so weak-but-present evidence stays legible rather than vanishing.
function evidenceFraction(value, floor = 0.35) {
  const n = evidenceNumber(value);
  if (n === null) return 1;
  const frac = n <= 1 ? n : n / 100;
  return Math.max(floor, Math.min(1, frac));
}

// Recover the base rate the evidence moved away from: in logit space the model is
// logit(final) = logit(base) + netLLR, so logit(base) = logit(final) − netLLR.
function evidenceBaseFromFinal(final, netLlr) {
  const p = Math.max(0.001, Math.min(0.999, final));
  const logit = Math.log(p / (1 - p)) - netLlr;
  return 1 / (1 + Math.exp(-logit));
}

// ① The Reading — failure probability as a meter against base rate and coin-flip.
function renderEvidenceMeter(rating) {
  const track = els.evidenceMeterTrack;
  if (!track) return;
  track.dataset.tone = rating.verdict === "bounce_failure" ? "fail"
    : rating.verdict === "hold_or_pump" ? "hold" : "mixed";
  const final = evidenceClamp01(rating.failure_probability);
  if (final === null) {
    track.dataset.state = "empty";
    els.evidenceMeterFill.style.width = "0%";
    els.evidenceMeterFinal.hidden = true;
    els.evidenceMeterBase.hidden = true;
    return;
  }
  track.dataset.state = "ready";
  const finalPct = final * 100;
  els.evidenceMeterFill.style.width = `${finalPct}%`;
  els.evidenceMeterFinal.hidden = false;
  els.evidenceMeterFinal.style.left = `${finalPct}%`;

  const netLlr = evidenceNumber(rating.evidence_log_likelihood_ratio);
  const base = netLlr === null ? null : evidenceBaseFromFinal(final, netLlr);
  if (base === null) {
    els.evidenceMeterBase.hidden = true;
    return;
  }
  const basePct = Math.max(0, Math.min(100, base * 100));
  const delta = Math.round((final - base) * 100);
  els.evidenceMeterBase.hidden = false;
  els.evidenceMeterBase.style.left = `${basePct}%`;
  els.evidenceMeterBase.querySelector("i").textContent = `base ${Math.round(basePct)}%`;
  els.evidenceMeterBase.title = delta === 0
    ? `Evidence held failure odds at the ${Math.round(basePct)}% base`
    : `Evidence ${delta > 0 ? "raised" : "lowered"} failure odds ${Math.abs(delta)} pts from a ${Math.round(basePct)}% base`;
}

function renderEvidenceConfidenceBar(rating) {
  if (!els.evidenceConfidenceFill) return;
  const c = evidenceNumber(rating.confidence);
  const pct = c === null ? 0 : Math.max(0, Math.min(100, c <= 1 ? c * 100 : c));
  els.evidenceConfidenceFill.style.width = `${pct}%`;
}

// ② The Evidence — diverging per-module log-likelihood bars (the centerpiece).
function renderEvidenceTornado(findings) {
  const host = els.evidenceTornado;
  if (!host) return;
  host.innerHTML = "";
  const rows = (Array.isArray(findings) ? findings : [])
    .map((finding) => ({ finding, llr: evidenceNumber(finding.log_likelihood_ratio) }))
    .filter((r) => r.llr !== null && Math.abs(r.llr) >= 0.005)
    .sort((a, b) => Math.abs(b.llr) - Math.abs(a.llr));
  els.evidenceTornadoCount.textContent = rows.length === 1 ? "1 check moves odds" : `${rows.length} checks move odds`;
  if (!rows.length) {
    const empty = document.createElement("p");
    empty.className = "evidence-tornado-empty";
    empty.textContent = "No check moved the odds materially for this rating.";
    host.appendChild(empty);
    return;
  }
  const maxAbs = Math.max(...rows.map((r) => Math.abs(r.llr)));
  rows.forEach(({ finding, llr }, index) => {
    const row = document.createElement("button");
    row.type = "button";
    row.className = "evidence-tornado-row";
    row.dataset.tone = llr > 0 ? "fail" : "hold";
    row.style.setProperty("--mag", (maxAbs > 0 ? Math.abs(llr) / maxAbs : 0).toFixed(4));
    row.style.setProperty("--q", evidenceFraction(evidenceQualityScore(finding)).toFixed(3));
    if (finding.module_id) row.dataset.moduleId = String(finding.module_id);
    row.addEventListener("click", () => focusEvidenceModule(finding.module_id, index));

    const name = document.createElement("span");
    name.className = "ev-tor-name";
    name.textContent = finding.module_name || evidenceLabel(finding.module_id, "Unnamed check");

    const plot = document.createElement("span");
    plot.className = "ev-tor-plot";
    const axis = document.createElement("span");
    axis.className = "ev-tor-axis";
    const bar = document.createElement("span");
    bar.className = "ev-tor-bar";
    plot.append(axis, bar);

    const val = document.createElement("span");
    val.className = "ev-tor-val";
    val.textContent = fmtEvidenceLlr(llr);
    val.title = evidenceImpactLabel(llr);

    row.append(name, plot, val);
    host.appendChild(row);
  });
}

function focusEvidenceModule(moduleId, index) {
  const modules = Array.from(els.evidenceModules.querySelectorAll(".evidence-module"));
  let target = moduleId ? modules.find((m) => m.dataset.moduleId === String(moduleId)) : null;
  if (!target) target = modules[index] || null;
  if (!target) return;
  modules.forEach((m) => { if (m !== target) m.open = false; });
  target.open = true;
  target.scrollIntoView({ behavior: "smooth", block: "center" });
}

// ③ The Board — every coin's net research score on one diverging axis.
function renderEvidenceBoard(board) {
  const fail = Array.isArray(board?.fail) ? board.fail : [];
  const run = Array.isArray(board?.run) ? board.run : [];
  const rows = [...fail, ...run]
    .map((item) => ({ item, score: evidenceNumber(item.research_score) }))
    .filter((r) => r.score !== null)
    .sort((a, b) => b.score - a.score);
  els.evidenceBoardCount.textContent = `${board?.count ?? rows.length} ranked`;
  els.evidenceBoardNote.textContent = board?.explanation
    || "Each coin's net research score on one axis — fail-lean extends right, run/hold-lean extends left.";
  renderEvidenceNumberLine(rows);
}

function renderEvidenceNumberLine(rows) {
  const host = els.evidenceNumberLine;
  if (!host) return;
  host.innerHTML = "";
  if (!rows.length) {
    const empty = document.createElement("p");
    empty.className = "evidence-board-empty";
    empty.textContent = "No ranked candidates have been persisted yet.";
    host.appendChild(empty);
    return;
  }
  const maxAbs = Math.max(...rows.map((r) => Math.abs(r.score)), 0.0001);
  rows.slice(0, 16).forEach(({ item, score }) => {
    const row = document.createElement("button");
    row.type = "button";
    row.className = "evidence-numberline-row";
    row.dataset.tone = score > 0 ? "fail" : "hold";
    row.style.setProperty("--mag", (Math.abs(score) / maxAbs).toFixed(4));
    row.style.setProperty("--q", evidenceFraction(item.certainty, 0.4).toFixed(3));
    row.addEventListener("click", () => {
      if (!item.subject) return;
      app.coin = String(item.subject);
      els.coin.value = app.coin;
      loadChart();
      loadEvidence();
    });
    row.title = [
      item.subject,
      evidenceBoardReadingLabel(item.reading),
      `${item.checks_available ?? 0}/${item.checks_eligible ?? 0} checks`,
      item.checks_unavailable ? `${item.checks_unavailable} missing feeds` : "",
      `${fmtEvidenceConfidence(item.certainty)} certainty`,
    ].filter(Boolean).join(" · ");

    const name = document.createElement("span");
    name.className = "ev-nl-name";
    name.textContent = item.subject || "—";

    const plot = document.createElement("span");
    plot.className = "ev-nl-plot";
    const axis = document.createElement("span");
    axis.className = "ev-nl-axis";
    const bar = document.createElement("span");
    bar.className = "ev-nl-bar";
    plot.append(axis, bar);

    const val = document.createElement("span");
    val.className = "ev-nl-val";
    val.textContent = fmtEvidenceSignedScore(score);

    row.append(name, plot, val);
    host.appendChild(row);
  });
}

function appendEvidenceCell(row, value, className = "") {
  const cell = document.createElement("td");
  if (className) cell.className = className;
  cell.textContent = value;
  row.appendChild(cell);
  return cell;
}

function renderEvidenceLedger(findings) {
  els.evidenceLedger.innerHTML = "";
  els.evidenceLedgerCount.textContent = `${findings.length} ${findings.length === 1 ? "check" : "checks"}`;
  if (!findings.length) {
    const row = document.createElement("tr");
    const cell = document.createElement("td");
    cell.colSpan = 6;
    cell.className = "evidence-empty-cell";
    cell.textContent = "No applicable module findings were persisted for this rating.";
    row.appendChild(cell);
    els.evidenceLedger.appendChild(row);
    return;
  }
  findings.forEach((finding) => {
    const row = document.createElement("tr");
    row.className = "evidence-ledger-row";
    const module = document.createElement("td");
    const name = document.createElement("strong");
    const identifier = document.createElement("span");
    name.textContent = finding.module_name || evidenceLabel(finding.module_id, "Unnamed module");
    identifier.textContent = finding.correlation_group ? evidenceLabel(finding.correlation_group) : finding.module_id || "";
    module.append(name, identifier);
    row.appendChild(module);
    appendEvidenceCell(row, evidenceVerdictLabel(finding.verdict));
    appendEvidenceCell(row, evidenceLabel(finding.status));
    const llr = appendEvidenceCell(row, fmtEvidenceLlr(finding.log_likelihood_ratio), "evidence-llr");
    llr.title = evidenceImpactLabel(finding.log_likelihood_ratio);
    appendEvidenceCell(row, fmtEvidenceConfidence(finding.confidence));
    appendEvidenceCell(row, fmtEvidenceQuality(evidenceQualityScore(finding)));
    els.evidenceLedger.appendChild(row);
  });
}

function normaliseGroupAdjustments(value) {
  if (Array.isArray(value)) {
    return value.map((item) => ({
      group: item?.group || item?.correlation_group || item?.name || "Unknown group",
      adjustment: evidenceNumber(item?.adjustment ?? item?.log_likelihood_ratio ?? item?.value),
    }));
  }
  if (!value || typeof value !== "object") return [];
  return Object.entries(value).map(([group, adjustment]) => ({
    group,
    adjustment: evidenceNumber(
      adjustment && typeof adjustment === "object"
        ? adjustment.adjustment ?? adjustment.log_likelihood_ratio ?? adjustment.value
        : adjustment
    ),
  }));
}

function renderEvidenceGroups(groupAdjustments) {
  const groups = normaliseGroupAdjustments(groupAdjustments);
  els.evidenceGroups.innerHTML = "";
  els.evidenceGroupCount.textContent = `${groups.length} ${groups.length === 1 ? "group" : "groups"}`;
  if (!groups.length) {
    const empty = document.createElement("p");
    empty.className = "evidence-inline-empty";
    empty.textContent = "No correlation-group impacts were persisted.";
    els.evidenceGroups.appendChild(empty);
    return;
  }
  groups.forEach((group) => {
    const item = document.createElement("div");
    item.className = "evidence-group-item";
    const label = document.createElement("strong");
    const note = document.createElement("span");
    const value = document.createElement("b");
    label.textContent = evidenceLabel(group.group);
    note.textContent = evidenceImpactLabel(group.adjustment);
    value.textContent = fmtEvidenceLlr(group.adjustment);
    item.append(label, note, value);
    els.evidenceGroups.appendChild(item);
  });
}

function appendEvidenceDefinition(list, label, value) {
  const term = document.createElement("dt");
  const definition = document.createElement("dd");
  term.textContent = label;
  definition.textContent = value === null || value === undefined || value === "" ? "—" : String(value);
  list.append(term, definition);
}

function renderEvidenceCalibration(rating) {
  els.evidenceCalibrationList.innerHTML = "";
  const status = rating.probability_mode === "evidence_adjusted"
    ? "Production calibrated"
    : rating.probability_mode === "base_only"
      ? "Base-rate only"
      : rating.probability_mode === "provisional"
        ? "Provisional — neutral odds"
        : "Not available";
  els.evidenceCalibrationStatus.textContent = status;
  appendEvidenceDefinition(els.evidenceCalibrationList, "Base artifact", rating.base_calibration_version || "No compatible production artifact");
  appendEvidenceDefinition(els.evidenceCalibrationList, "Base reliability", fmtEvidenceQuality(rating.base_calibration_reliability));
  appendEvidenceDefinition(els.evidenceCalibrationList, "Rating policy", rating.rating_policy_version || "—");
  appendEvidenceDefinition(els.evidenceCalibrationList, "Registry", rating.registry_version || "—");
  appendEvidenceDefinition(els.evidenceCalibrationList, "Outcome", rating.outcome_version || "—");
  appendEvidenceDefinition(els.evidenceCalibrationList, "Contributing checks", `${rating.checks_contributing ?? 0} of ${rating.checks_eligible ?? 0}`);
}

function formatEvidenceMetric(value) {
  if (value === null || value === undefined) return "—";
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (typeof value === "number") {
    if (!Number.isFinite(value)) return "—";
    if (Math.abs(value) >= 1000) return value.toLocaleString("en", { maximumFractionDigits: 1 });
    if (Math.abs(value) >= 1) return value.toFixed(2);
    return value.toFixed(3);
  }
  if (Array.isArray(value)) return value.length ? `${value.length} recorded` : "—";
  if (typeof value === "object") return "Recorded";
  return String(value);
}

function appendEvidenceNarrative(parent, title, items, emptyText) {
  const section = document.createElement("section");
  section.className = "evidence-narrative";
  const heading = document.createElement("h4");
  const list = document.createElement("ul");
  heading.textContent = title;
  if (items.length) {
    items.forEach((item) => {
      const row = document.createElement("li");
      row.textContent = item;
      list.appendChild(row);
    });
  } else {
    const row = document.createElement("li");
    row.className = "evidence-narrative-empty";
    row.textContent = emptyText;
    list.appendChild(row);
  }
  section.append(heading, list);
  parent.appendChild(section);
}

function renderEvidenceModules(findings) {
  els.evidenceModules.innerHTML = "";
  if (!findings.length) {
    const empty = document.createElement("p");
    empty.className = "evidence-modules-empty";
    empty.textContent = "No module files were persisted with this rating.";
    els.evidenceModules.appendChild(empty);
    return;
  }
  findings.forEach((finding, index) => {
    const module = document.createElement("details");
    module.className = "evidence-module";
    module.open = index === 0;
    if (finding.module_id) module.dataset.moduleId = String(finding.module_id);
    const summary = document.createElement("summary");
    const number = document.createElement("span");
    const heading = document.createElement("span");
    const title = document.createElement("strong");
    const identifier = document.createElement("small");
    const state = document.createElement("span");
    number.className = "evidence-module-number";
    heading.className = "evidence-module-heading";
    state.className = "evidence-module-state";
    number.textContent = String(index + 1).padStart(2, "0");
    title.textContent = finding.module_name || evidenceLabel(finding.module_id, "Unnamed module");
    identifier.textContent = finding.module_id || "";
    heading.append(title, identifier);
    state.textContent = `${evidenceVerdictLabel(finding.verdict)} · ${fmtEvidenceLlr(finding.log_likelihood_ratio)} LLR`;
    summary.append(number, heading, state);

    const body = document.createElement("div");
    body.className = "evidence-module-body";
    const copy = document.createElement("p");
    copy.className = "evidence-module-summary";
    copy.textContent = finding.summary || "No narrative summary was persisted for this module.";
    body.appendChild(copy);

    const facts = document.createElement("dl");
    facts.className = "evidence-module-facts";
    appendEvidenceDefinition(facts, "Status", evidenceLabel(finding.status));
    appendEvidenceDefinition(facts, "Calibration", evidenceLabel(finding.calibration_status));
    appendEvidenceDefinition(facts, "Freshness", fmtEvidenceQuality(finding.freshness));
    appendEvidenceDefinition(facts, "Reliability", fmtEvidenceQuality(finding.reliability));
    appendEvidenceDefinition(facts, "Sample", finding.effective_sample_size ?? finding.sample_size ?? "—");
    appendEvidenceDefinition(facts, "Odds multiplier", evidenceNumber(finding.odds_multiplier) === null ? "—" : `×${Number(finding.odds_multiplier).toFixed(2)}`);
    body.appendChild(facts);

    const metrics = finding.metrics && typeof finding.metrics === "object" ? Object.entries(finding.metrics).slice(0, 8) : [];
    const metricSection = document.createElement("section");
    metricSection.className = "evidence-metrics";
    const metricHeading = document.createElement("h4");
    const metricList = document.createElement("dl");
    metricHeading.textContent = "Recorded metrics";
    if (metrics.length) {
      metrics.forEach(([key, value]) => appendEvidenceDefinition(metricList, evidenceLabel(key), formatEvidenceMetric(value)));
    } else {
      appendEvidenceDefinition(metricList, "Metrics", "No scalar metrics persisted");
    }
    metricSection.append(metricHeading, metricList);
    body.appendChild(metricSection);

    const narratives = document.createElement("div");
    narratives.className = "evidence-narratives";
    appendEvidenceNarrative(narratives, "Drivers", evidenceList(finding.drivers), "No material drivers recorded.");
    appendEvidenceNarrative(narratives, "Contradictions", evidenceList(finding.contradictions), "No contradictions recorded.");
    appendEvidenceNarrative(narratives, "Missing data", evidenceList(finding.missing), "No missing-data flags recorded.");
    body.appendChild(narratives);

    module.append(summary, body);
    els.evidenceModules.appendChild(module);
  });
}

/* ---------- Today: live scan ---------- */
async function loadToday(force = false) {
  els.todayRefresh.disabled = true;
  els.todayRefresh.textContent = force ? "Refreshing…" : "Refresh data";
  try {
    const payload = await api(force ? "/api/today/refresh" : "/api/today/full");
    renderToday(payload);
    scheduleTodayPoll(payload);
    if (!payload.refreshing) refreshEvidence(false);
  } catch (error) {
    els.todayMeta.textContent = `Scan error: ${error.message}`;
    els.todayRefresh.disabled = false;
  }
}

function scheduleTodayPoll(payload) {
  if (app.todayTimer) {
    clearTimeout(app.todayTimer);
    app.todayTimer = null;
  }
  if (payload && payload.refreshing) {
    app.todayTimer = setTimeout(async () => {
      try {
        const next = await api("/api/today/full");
        renderToday(next);
        scheduleTodayPoll(next);
        if (!next.refreshing) refreshEvidence(false);
      } catch (_) {
        /* keep last good render */
      }
    }, 2500);
  }
}

function todayMetaText(payload) {
  const parts = [];
  if (payload.data_through) parts.push(`data ${dayOf(payload.data_through)}`);
  if (payload.computed_at) parts.push(`scanned ${fmtClock(payload.computed_at)}`);
  if (payload.pulled === false && payload.computed_at) parts.push("on-disk candles");
  if (payload.refreshing) parts.push("pulling fresh candles…");
  if (payload.error) parts.push(payload.error);
  return parts.join(" · ") || (payload.refreshing ? "Scanning…" : "Ready");
}

function fmtClock(iso) {
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? "" : date.toLocaleTimeString("en", { hour: "2-digit", minute: "2-digit" });
}

function renderToday(payload) {
  const candidates = payload.candidates || [];
  els.todayCount.textContent = candidates.length;
  els.todayMeta.textContent = todayMetaText(payload);
  els.todayRefresh.disabled = !!payload.refreshing;
  els.todayRefresh.textContent = payload.refreshing ? "Refreshing…" : "Refresh data";
  els.todayList.innerHTML = "";
  if (!candidates.length) {
    const empty = document.createElement("div");
    empty.className = "today-empty";
    empty.textContent = payload.refreshing ? "Scanning the universe…" : "No qualifying setups right now.";
    els.todayList.appendChild(empty);
    return;
  }
  candidates.forEach((candidate) => els.todayList.appendChild(renderCandidate(candidate)));
}

function hlTopPct(pct) {
  if (pct === null || pct === undefined) return "";
  return `top ${Math.max(1, Math.round((1 - Number(pct)) * 100))}%`;
}

function hlHoverTitle(hl) {
  const scores = hl.scores || {};
  const pcts = hl.pcts || {};
  const line = (name, key) => {
    const score = scores[key];
    const pct = pcts[key];
    const pctText = pct === undefined ? "" : ` (${hlTopPct(pct)})`;
    return `${name} ${fmtNum(score)}${pctText}`;
  };
  return ["HL screener — relative strength vs BTC", line("Leader", "leader"), line("Bid-in-bear", "bid"), line("Broken rally", "broken")].join("\n");
}

const EVIDENCE_READING_META = {
  bounce_fail: { label: "Bounce-fail lean", cls: "ev-read-fail" },
  hold_or_pump: { label: "Hold / can run", cls: "ev-read-run" },
  mixed: { label: "Mixed evidence", cls: "ev-read-mixed" },
};

function evidenceBlockHtml(evidence) {
  if (!evidence) {
    return `<div class="cand-evidence cand-evidence-none">No evidence rating yet</div>`;
  }
  const meta = EVIDENCE_READING_META[evidence.reading] || { label: evidenceLabel(evidence.reading), cls: "ev-read-mixed" };
  const certainty = evidence.certainty != null ? `${Math.round(Number(evidence.certainty) * 100)}% certainty` : "";
  const drivers = (evidence.drivers || []).slice(0, 2).map((driver) => {
    const text = String(driver || "").replace(/_/g, " ").trim();
    return text ? `${text.charAt(0).toUpperCase()}${text.slice(1)}` : "";
  }).filter(Boolean);
  const driverText = [evidence.summary || "", drivers.join(" · ")].filter(Boolean).join(" — ");
  return `<div class="cand-evidence">
      <span class="ev-read ${meta.cls}">${meta.label}</span>
      ${certainty ? `<span class="ev-certainty">${certainty}</span>` : ""}
      ${driverText ? `<span class="cand-evidence-text">${escapeAttr(driverText)}</span>` : ""}
    </div>`;
}

function candidateFact(label, value) {
  if (value === null || value === undefined || value === "") return "";
  return `<span><b>${label}</b>${escapeAttr(value)}</span>`;
}

function renderCandidate(candidate) {
  const card = document.createElement("div");
  card.className = "cand-item";
  const side = String(candidate.side || "").toLowerCase();
  const levels = [];
  if (candidate.trigger != null) levels.push(`trigger ${fmtPrice(candidate.trigger)}`);
  if (candidate.stop != null) levels.push(`stop ${fmtPrice(candidate.stop)}`);
  if (candidate.target != null) levels.push(`target ${fmtPrice(candidate.target)}`);
  if (candidate.regime) levels.push(candidate.regime);
  const detected = [
    candidateFact("Liquidity", fmtNum(candidate.liquidity_score, 1)),
    candidateFact("First leg", fmtSignedPct(candidate.first_leg_return)),
    candidateFact("Base", candidate.consolidation_bars != null ? `${Number(candidate.consolidation_bars)} bars` : ""),
    candidateFact("Touches", candidate.level_touches != null ? String(Number(candidate.level_touches)) : ""),
    candidateFact("Occupancy", fmtPct(candidate.occupancy)),
    candidateFact("ADR", fmtPct(candidate.adr_pct)),
    candidateFact("7d", fmtSignedPct(candidate.ret_7d)),
    candidateFact("30d", fmtSignedPct(candidate.ret_30d)),
    candidateFact("90d", fmtSignedPct(candidate.ret_90d)),
    candidateFact("Funding", fmtSignedPct(candidate.funding, 3)),
    candidateFact("Mkt cap", candidate.market_cap != null ? fmtMoney(candidate.market_cap) : candidate.market_cap_bucket),
  ].filter(Boolean);
  const hl = candidate.hl;
  const hlHtml = hl
    ? `<div class="cand-hl" title="${escapeAttr(hlHoverTitle(hl))}">
         <span class="hl-label hl-${String(hl.label).toLowerCase().replace(/[^a-z]/g, "")}">${escapeAttr(hl.label)}</span>
         <span class="cand-hl-text">${escapeAttr(hl.text || "")}</span>
         <span class="hl-score">${hl.pct !== undefined && hl.pct !== null ? hlTopPct(hl.pct) : `HL ${fmtNum(hl.score)}`}</span>
       </div>`
    : `<div class="cand-hl cand-hl-none">Not on HL screener</div>`;
  const main = document.createElement("button");
  main.type = "button";
  main.className = "cand-main";
  main.innerHTML = `
    <div class="cand-top">
      <span class="coin-badge">${escapeAttr(candidate.coin || "")}</span>
      <span class="side side-${side}">${escapeAttr(String(candidate.side || "").toUpperCase())}</span>
      <span class="cand-score">score ${fmtNum(candidate.setup_score, 1)}</span>
      <span class="cand-rr">RR ${fmtNum(candidate.risk_reward)}</span>
    </div>
    <div class="cand-levels">${escapeAttr(levels.join("  ·  "))}</div>
    ${detected.length ? `<div class="cand-detected">${detected.join("")}</div>` : ""}
    ${hlHtml}
    ${evidenceBlockHtml(candidate.evidence)}`;
  main.addEventListener("click", () => openChartForCoin(candidate.coin));

  const actions = document.createElement("div");
  actions.className = "cand-actions";
  const chartBtn = document.createElement("button");
  chartBtn.type = "button";
  chartBtn.textContent = "Chart";
  chartBtn.addEventListener("click", () => openChartForCoin(candidate.coin));
  const evBtn = document.createElement("button");
  evBtn.type = "button";
  evBtn.textContent = "Evidence";
  evBtn.addEventListener("click", () => openEvidenceForCoin(candidate.coin));
  const scrBtn = document.createElement("button");
  scrBtn.type = "button";
  scrBtn.textContent = "Screener";
  scrBtn.disabled = !hl;
  scrBtn.addEventListener("click", () => openScreenerForCoin(candidate.coin));
  actions.append(chartBtn, evBtn, scrBtn);

  card.append(main, actions);
  return card;
}

async function openEvidenceForCoin(coin) {
  if (!coin) return;
  app.strategy = "live_scan";
  if (Array.from(els.strategy.options).some((option) => option.value === "live_scan")) {
    els.strategy.value = "live_scan";
  }
  app.tradeId = "";
  await loadStrategy({ coin });
  await setView("evidence");
}

async function openScreenerForCoin(coin) {
  await setView("screener");
  if (!app.screenerLoaded) await loadScreener();
  searchPressureCoin(coin);
}

function renderStrategyPerf() {
  const list = app.strategies || [];
  els.stratCount.textContent = list.length;
  els.stratPerfTable.innerHTML = "";
  list.forEach((strategy) => {
    const summary = strategy.summary || {};
    const tr = document.createElement("tr");
    if (strategy.available) tr.classList.add("chart-link");
    const totalR = Number(summary.total_r || 0);
    const evMeta = evVerdictMeta(summary.ev_verdict);
    const stratLabel = strategy.label || strategy.id;
    const stratDesc = strategy.description
      ? `<span class="screener-help-anchor" tabindex="0" data-screener-help="${escapeAttr(strategy.description)}" data-screener-help-title="${escapeAttr(stratLabel)}">${stratLabel}</span>`
      : stratLabel;
    tr.innerHTML = `
      <td>${stratDesc}</td>
      <td>${summary.trades || 0}</td>
      <td>${fmtPct(summary.win_rate || 0)}</td>
      <td class="${totalR >= 0 ? "r-pos" : "r-neg"}">${totalR >= 0 ? "+" : ""}${fmtNum(totalR, 1)}R</td>
      <td>${fmtNum(summary.profit_factor)}</td>
      <td><span class="ev-cell ${evMeta.cls}" title="${evTooltip(summary).replace(/"/g, "&quot;")}">${signedR(summary.adjusted_ev_r)}</span></td>`;
    if (strategy.available) tr.addEventListener("click", () => openStrategyAggregate(strategy.id));
    els.stratPerfTable.appendChild(tr);
  });
}

async function openChartForCoin(coin) {
  app.strategy = "live_scan";
  if (Array.from(els.strategy.options).some((option) => option.value === "live_scan")) {
    els.strategy.value = "live_scan";
  }
  app.tradeId = "";
  await loadStrategy({ coin });
  await setView("chart");
}

async function openStrategyAggregate(strategyId) {
  app.strategy = strategyId;
  els.strategy.value = strategyId;
  app.tradeId = "";
  await loadStrategy();
  app.coin = "ALL";
  if (Array.from(els.coin.options).some((option) => option.value === "ALL")) els.coin.value = "ALL";
  await setView("chart");
  await loadChart();
}

/* ---------- Aggregate (ALL) rendering ---------- */
function setSingleTableHeaders() {
  els.tradeTableTitle.textContent = "Backtrades";
  els.tradeHead.innerHTML = "<th>Signal</th><th>Entry</th><th>Exit</th><th>R</th><th>Reason</th>";
  els.detailTitle.textContent = "Levels";
}

function renderAggregate(payload) {
  const byStrategy = payload.breakdown_by === "strategy";
  const label = byStrategy ? "Strategy" : "Coin";
  const rows = payload.breakdown || [];
  els.tradeTableTitle.textContent = `Breakdown · by ${label.toLowerCase()}`;
  els.tradeCount.textContent = rows.length;
  const labelHelp = byStrategy
    ? "Each strategy contributing trades to this portfolio view. Click a row to drill into it."
    : "Each coin traded by this strategy. Click a row to open its chart.";
  const th = (text, help) =>
    `<th><span class="screener-help-anchor" tabindex="0" data-screener-help="${escapeAttr(help)}">${text}</span></th>`;
  els.tradeHead.innerHTML =
    th(label, labelHelp) +
    th("Trades", "Number of completed backtested trades in this group. Larger samples make the statistics more reliable.") +
    th("Win", "Win rate: the share of trades that closed positive. A high win rate alone does not guarantee a positive edge.") +
    th("Total R", "Sum of every trade result in R (risk multiples). 1R is the initial risk per trade. Positive means net profitable over the sample.") +
    th("PF", "Profit factor: gross winning R divided by gross losing R. Above 1.0 is profitable; 1.5 or more is strong.") +
    th("Adj EV", "Adjusted expected value per trade in R: P(win)×AvgWin − P(loss)×AvgLoss, discounted by a sample-size confidence factor. Green = positive edge above +0.20R, amber = marginal, red = no edge.");
  els.tradeTable.innerHTML = "";
  rows.forEach((row) => {
    const tr = document.createElement("tr");
    tr.classList.add("chart-link");
    const totalR = Number(row.total_r || 0);
    const evMeta = evVerdictMeta(row.ev_verdict);
    tr.innerHTML = `
      <td>${row.name || ""}</td>
      <td>${row.trades || 0}</td>
      <td>${fmtPct(row.win_rate || 0)}</td>
      <td class="${totalR >= 0 ? "r-pos" : "r-neg"}">${totalR >= 0 ? "+" : ""}${fmtNum(totalR, 1)}R</td>
      <td>${fmtNum(row.profit_factor)}</td>
      <td><span class="ev-cell ${evMeta.cls}" title="${evTooltip(row).replace(/"/g, "&quot;")}">${signedR(row.adjusted_ev_r)}</span></td>`;
    tr.addEventListener("click", () => drillBreakdown(payload.breakdown_by, row.name));
    els.tradeTable.appendChild(tr);
  });
  els.detailTitle.textContent = "Performance";
  renderSummaryDetail(payload.summary || {});
}

function renderSummaryDetail(summary) {
  const signed1 = (value) => `${Number(value || 0) >= 0 ? "+" : ""}${fmtNum(value, 1)}R`;
  const evMeta = evVerdictMeta(summary.ev_verdict);
  const ci = `[${signedR(summary.ev_ci_low)}, ${signedR(summary.ev_ci_high)}]`;
  const rows = [
    ["Trades", summary.trades ?? 0],
    ["Win rate", fmtPct(summary.win_rate || 0)],
    ["Total R", signed1(summary.total_r)],
    ["Expectancy", `${fmtNum(summary.expectancy_r)}R`],
    ["Profit factor", fmtNum(summary.profit_factor)],
    ["Avg win", `${fmtNum(summary.avg_win_r)}R`],
    ["Avg loss", `${fmtNum(summary.avg_loss_r)}R`],
    ["Max DD", `${fmtNum(summary.max_drawdown_r, 1)}R`],
    ["__divider__", "Expected Value"],
    ["EV / trade", signedR(summary.ev_r)],
    ["Confidence", `${fmtPct(summary.ev_confidence || 0)} · n=${summary.ev_sample_size ?? 0}`],
    ["Adjusted EV", signedR(summary.adjusted_ev_r)],
    ["EV 95% CI", ci],
    ["Verdict", evMeta.label, evMeta.cls],
  ];
  els.levelList.innerHTML = "";
  rows.forEach(([key, value, cls]) => {
    if (key === "__divider__") {
      const dt = document.createElement("dt");
      dt.className = "level-divider";
      dt.textContent = value;
      els.levelList.append(dt);
      return;
    }
    const dt = document.createElement("dt");
    const dd = document.createElement("dd");
    dt.textContent = key;
    dd.textContent = value;
    if (cls) dd.className = `ev-text ${cls}`;
    els.levelList.append(dt, dd);
  });
}

async function drillBreakdown(by, name) {
  if (by === "coin") {
    openChartForCoin(name);
    return;
  }
  const match = (app.strategies || []).find((strategy) => strategy.label === name);
  if (match) openStrategyAggregate(match.id);
}

function drawEquity(points) {
  const canvas = els.chart;
  const parent = canvas.parentElement;
  const dpr = window.devicePixelRatio || 1;
  const width = Math.max(320, parent.clientWidth);
  const height = Math.max(360, parent.clientHeight);
  canvas.width = Math.floor(width * dpr);
  canvas.height = Math.floor(height * dpr);
  canvas.style.width = `${width}px`;
  canvas.style.height = `${height}px`;
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, width, height);
  ctx.fillStyle = CHART.bg;
  ctx.fillRect(0, 0, width, height);
  if (!points.length) {
    ctx.fillStyle = CHART.label;
    ctx.font = CHART.font12;
    ctx.fillText("No trades in selection", 28, 44);
    return;
  }
  const margin = { left: 64, right: 18, top: 30, bottom: 34 };
  const plotW = width - margin.left - margin.right;
  const plotH = height - margin.top - margin.bottom;
  const cum = points.map((point) => point.cum_r);
  let lo = Math.min(0, ...cum);
  let hi = Math.max(0, ...cum);
  const pad = (hi - lo) * 0.08 || 1;
  lo -= pad;
  hi += pad;
  const xAt = (i) => margin.left + (points.length <= 1 ? plotW / 2 : (i / (points.length - 1)) * plotW);
  const yAt = (value) => margin.top + ((hi - value) / (hi - lo)) * plotH;

  ctx.strokeStyle = CHART.grid;
  ctx.fillStyle = CHART.label;
  ctx.font = CHART.font11;
  ctx.lineWidth = 1;
  for (let i = 0; i <= 4; i += 1) {
    const value = lo + ((hi - lo) * i) / 4;
    const y = yAt(value);
    ctx.beginPath();
    ctx.moveTo(margin.left, y);
    ctx.lineTo(width - margin.right, y);
    ctx.stroke();
    ctx.fillText(`${value.toFixed(0)}R`, 12, y + 4);
  }
  if (lo < 0 && hi > 0) {
    ctx.save();
    ctx.strokeStyle = CHART.label;
    ctx.globalAlpha = 0.5;
    ctx.beginPath();
    ctx.moveTo(margin.left, yAt(0));
    ctx.lineTo(width - margin.right, yAt(0));
    ctx.stroke();
    ctx.restore();
  }
  ctx.beginPath();
  points.forEach((point, i) => {
    const x = xAt(i);
    const y = yAt(point.cum_r);
    if (i) ctx.lineTo(x, y);
    else ctx.moveTo(x, y);
  });
  ctx.strokeStyle = CHART.accent;
  ctx.lineWidth = 2;
  ctx.stroke();

  const last = points[points.length - 1];
  ctx.fillStyle = last.cum_r >= 0 ? CHART.up : CHART.down;
  ctx.beginPath();
  ctx.arc(xAt(points.length - 1), yAt(last.cum_r), 4, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = CHART.label;
  ctx.font = CHART.font12;
  ctx.fillText(`${points.length} trades  ·  ${last.cum_r >= 0 ? "+" : ""}${last.cum_r.toFixed(1)}R cumulative`, margin.left, margin.top - 10);

  ctx.font = CHART.font11;
  const ticks = Math.min(5, points.length);
  for (let t = 0; t < ticks; t += 1) {
    const index = Math.round((t / (ticks - 1 || 1)) * (points.length - 1));
    ctx.fillText(String(points[index].time || "").slice(0, 10), xAt(index) - 28, height - 12);
  }
}

async function loadStrategy(overrides = {}) {
  const spec = app.strategies.find((item) => item.id === app.strategy);
  els.strategyGroup.textContent = spec?.group || "";
  const coins = await api("/api/coins", { strategy: app.strategy });
  renderCoinOptions(coins.coins || []);
  const hasCoin = (value) => Array.from(els.coin.options).some((option) => option.value === value);
  app.coin = (overrides.coin && hasCoin(overrides.coin) && overrides.coin) || coins.default_coin || els.coin.value || "";
  els.coin.value = app.coin;
  const days = await api("/api/days", { strategy: app.strategy });
  app.days = days.days || [];
  els.day.value = overrides.day || days.latest || "";
  app.calendarMonth = monthOf(els.day.value || new Date().toISOString().slice(0, 10));
  renderSignalCalendar();
  await Promise.all([loadDay(els.day.value), loadChart()]);
  if (app.view === "evidence") await loadEvidence();
}

function renderCoinOptions(coins) {
  els.coin.innerHTML = "";
  coins.forEach((row) => {
    const option = document.createElement("option");
    option.value = row.coin;
    option.textContent = row.trades > 0 ? `${row.coin} (${row.trades})` : row.coin;
    els.coin.appendChild(option);
  });
}

async function loadDay(date) {
  const payload = await api("/api/day", { strategy: app.strategy, date });
  els.day.value = payload.date || "";
  app.calendarMonth = monthOf(els.day.value || app.calendarMonth);
  renderSignalCalendar();
  renderDailyTape(payload.setups || []);
}

async function loadChart(tradeId = app.tradeId) {
  app.tradeId = tradeId || "";
  const payload = await api("/api/chart", {
    strategy: app.strategy,
    coin: app.coin,
    trade_id: app.tradeId,
    bars: 2500,
  });
  app.chartData = payload;
  app.btc.offset = 0;
  app.coin = payload.coin || app.coin;
  if (Array.from(els.coin.options).some((option) => option.value === app.coin)) els.coin.value = app.coin;
  if (payload.mode === "aggregate") {
    renderStats(payload);
    renderAggregate(payload);
  } else {
    resetViewport(payload.candles || [], payload.selected_trade);
    renderStats(payload);
    setSingleTableHeaders();
    renderTrades(payload.trades || [], payload.selected_trade);
    renderLevels(payload.selected_trade);
  }
  drawChart();
}

async function loadScreener(force = false) {
  if (!force && app.screenerLoaded) return;
  const endpoint = force ? "/api/screener/refresh" : "/api/screener";
  els.screenerMeta.textContent = force
    ? "Collecting latest Hyperliquid data with the standard screener window…"
    : "Loading screener";
  els.screenerRefresh.disabled = true;
  els.screenerRefresh.textContent = force ? "Collecting…" : "Loading…";
  try {
    const payload = await api(endpoint, {
      venue: els.screenerVenue.value,
      lookback: els.screenerLookback.value,
      min_btc_move: els.screenerMove.value,
      top: els.screenerTop.value,
    }, {
      timeoutMs: force ? 16 * 60 * 1000 : 20000,
    });
    app.screenerLoaded = true;
    renderScreener(payload);
  } catch (error) {
    app.screenerLoaded = false;
    renderScreenerError(error);
  } finally {
    els.screenerRefresh.disabled = false;
    els.screenerRefresh.textContent = "Collect latest data";
  }
}

function renderScreener(payload) {
  const source = payload.source === "hl-screener"
    ? (payload.refreshed ? "fresh hl-screener CSV" : "hl-screener CSV")
    : "local candles";
  const stamp = dayOf(payload.as_of || payload.source_mtime);
  const meta = [source, stamp, `${payload.venue || ""}`, payload.source_path || ""].filter(Boolean);
  els.screenerMeta.textContent = meta.join(" · ");
  els.screenerMeta.title = payload.source_path || "";
  const bidRows = payload.bid_in_bear || payload.buy_pressure || [];
  const brokenRows = payload.broken || payload.weak_while_btc_up || [];
  const leaderRows = payload.leaders || [];
  const mapRows = payload.all || unionScreenerRows([bidRows, brokenRows, leaderRows]);
  renderPressureBrief(bidRows, brokenRows, leaderRows);
  renderPressureMap(mapRows);
  renderScreenerRows(bidRows, els.bidInBearTable, els.bidInBearCount, "bid");
  renderScreenerRows(brokenRows, els.brokenTable, els.brokenCount, "broken");
  renderScreenerRows(leaderRows, els.leadersTable, els.leadersCount, "leaders");
}

function renderScreenerError(error) {
  const message = error?.message || String(error);
  els.screenerMeta.textContent = `Screener error: ${message}`;
  renderPressureBrief([], [], []);
  renderPressureMap([]);
  renderScreenerRows([], els.bidInBearTable, els.bidInBearCount, "bid");
  renderScreenerRows([], els.brokenTable, els.brokenCount, "broken");
  renderScreenerRows([], els.leadersTable, els.leadersCount, "leaders");
}

function renderPressureBrief(bidRows, brokenRows, leaderRows) {
  renderPressurePick(
    els.pressureMostBroken,
    "Most Broken",
    bestScreenerCandidate(brokenRows, "broken"),
    "broken",
    "No broken-rally candidate"
  );
  renderPressurePick(
    els.pressureBearHolder,
    "Strongest Bear Holder",
    bestScreenerCandidate(bidRows, "bid"),
    "bid",
    "No bear-holder candidate"
  );
  renderPressurePick(
    els.pressureCleanLeader,
    "Cleanest Leader",
    bestScreenerCandidate(leaderRows, "leaders"),
    "leaders",
    "No clean leader candidate"
  );
}

function renderPressurePick(button, label, candidate, mode, emptyText) {
  if (!button) return;
  button.replaceChildren();
  if (!candidate) {
    button.disabled = true;
    button.className = "pressure-pick";
    appendPressurePickText(button, label, "—", "No data", emptyText, "");
    button.onclick = null;
    return;
  }
  const { row, read } = candidate;
  const canChart = coinAvailable(row.coin);
  button.disabled = false;
  button.className = `pressure-pick ${read.tone}${canChart ? " chart-link" : " no-chart"}`;
  button.title = canChart
    ? `Read ${row.coin}, then open chart if needed`
    : `${row.coin} is ranked here, but no local chart is available.`;
  appendPressurePickText(button, label, row.coin || "—", read.verdict, read.why, `${read.conviction}/100`);
  button.onclick = () => openPressureDetail(row, mode);
}

function appendPressurePickText(button, label, coin, verdict, why, score) {
  const labelEl = document.createElement("span");
  labelEl.className = "pressure-pick-label";
  labelEl.textContent = label;
  const coinEl = document.createElement("strong");
  coinEl.textContent = coin;
  const verdictEl = document.createElement("span");
  verdictEl.className = "pressure-pick-verdict";
  verdictEl.textContent = verdict;
  const whyEl = document.createElement("span");
  whyEl.className = "pressure-pick-why";
  whyEl.textContent = why;
  button.append(labelEl, coinEl, verdictEl, whyEl);
  if (score) {
    const scoreEl = document.createElement("span");
    scoreEl.className = "pressure-pick-score";
    scoreEl.textContent = score;
    button.appendChild(scoreEl);
  }
}

function bestScreenerCandidate(rows, mode) {
  if (!Array.isArray(rows) || !rows.length) return null;
  return rows
    .map((row) => ({ row, read: screenerRead(row, mode), score: screenerCompositeScore(row, mode) }))
    .sort((left, right) => right.read.conviction - left.read.conviction || right.score - left.score)[0];
}

function screenerCompositeScore(row, mode) {
  if (mode === "broken") return fallbackNumber(row.BrokenScore, 0);
  if (mode === "bid") return fallbackNumber(row.BidInBear, 0);
  return fallbackNumber(row.StrengthScore, 0);
}

function unionScreenerRows(groups) {
  const seen = new Map();
  groups.flat().forEach((row) => {
    if (!row?.coin) return;
    seen.set(String(row.coin), { ...(seen.get(String(row.coin)) || {}), ...row });
  });
  return Array.from(seen.values());
}

function renderPressureMap(rows) {
  const mapRows = Array.isArray(rows) ? rows.filter((row) => row && row.coin) : [];
  app.pressureMapRows = mapRows;
  app.pressureMapView = null;
  app.pressureMapFrame = null;
  if (els.pressureMapCount) els.pressureMapCount.textContent = `${mapRows.length} coins`;
  if (els.pressureMapTooltip) els.pressureMapTooltip.hidden = true;
  if (els.pressureSearchList) {
    els.pressureSearchList.innerHTML = mapRows
      .map((row) => `<option value="${row.coin}"></option>`)
      .join("");
  }
  if (els.pressureSearchHint) els.pressureSearchHint.textContent = "";
  drawPressureMap();
}

function findPressureRow(query) {
  const term = String(query || "").trim().toLowerCase();
  if (!term) return null;
  const rows = app.pressureMapRows || [];
  return (
    rows.find((row) => String(row.coin).toLowerCase() === term) ||
    rows.find((row) => String(row.coin).toLowerCase().startsWith(term)) ||
    rows.find((row) => String(row.coin).toLowerCase().includes(term)) ||
    null
  );
}

function searchPressureCoin(query) {
  const row = findPressureRow(query);
  if (!row) {
    if (els.pressureSearchHint) {
      els.pressureSearchHint.textContent = query ? `No "${query}" in the current map` : "";
    }
    return;
  }
  if (els.pressureSearchHint) els.pressureSearchHint.textContent = "";
  if (els.pressureSearch) els.pressureSearch.value = row.coin;
  openPressureDetail(row);
}

function bindPressureMapEvents() {
  const canvas = els.pressureMapCanvas;
  if (!canvas) return;
  els.pressureMapZoomIn?.addEventListener("click", () => zoomPressureMap(0.72));
  els.pressureMapZoomOut?.addEventListener("click", () => zoomPressureMap(1.38));
  els.pressureMapReset?.addEventListener("click", resetPressureMapView);
  els.pressureSearchForm?.addEventListener("submit", (event) => {
    event.preventDefault();
    searchPressureCoin(els.pressureSearch?.value);
  });
  els.pressureSearch?.addEventListener("change", () => searchPressureCoin(els.pressureSearch.value));
  canvas.addEventListener("wheel", (event) => {
    if (!app.pressureMapFrame) return;
    event.preventDefault();
    const anchor = pressureMapEventData(event);
    zoomPressureMap(event.deltaY < 0 ? 0.82 : 1.22, anchor);
  }, { passive: false });
  canvas.addEventListener("pointerdown", (event) => {
    if (!app.pressureMapFrame) return;
    if (event.button !== undefined && event.button !== 0) return;
    canvas.setPointerCapture(event.pointerId);
    canvas.classList.add("is-panning");
    app.pressureMapDrag = {
      startX: event.clientX,
      startY: event.clientY,
      moved: false,
      view: clonePressureMapView(app.pressureMapView),
    };
    if (els.pressureMapTooltip) els.pressureMapTooltip.hidden = true;
  });
  canvas.addEventListener("pointermove", (event) => {
    if (app.pressureMapDrag) {
      panPressureMap(event);
      return;
    }
    const point = nearestPressurePoint(event);
    if (!point) {
      if (els.pressureMapTooltip) els.pressureMapTooltip.hidden = true;
      return;
    }
    showPressureMapTooltip(point);
  });
  canvas.addEventListener("pointerleave", () => {
    if (els.pressureMapTooltip) els.pressureMapTooltip.hidden = true;
  });
  canvas.addEventListener("pointerup", (event) => {
    if (!app.pressureMapDrag) return;
    if (canvas.hasPointerCapture(event.pointerId)) canvas.releasePointerCapture(event.pointerId);
    canvas.classList.remove("is-panning");
    app.pressureMapSuppressClick = !!app.pressureMapDrag.moved;
    app.pressureMapDrag = null;
  });
  canvas.addEventListener("pointercancel", (event) => {
    if (canvas.hasPointerCapture(event.pointerId)) canvas.releasePointerCapture(event.pointerId);
    canvas.classList.remove("is-panning");
    app.pressureMapDrag = null;
  });
  canvas.addEventListener("click", async (event) => {
    if (app.pressureMapSuppressClick) {
      app.pressureMapSuppressClick = false;
      return;
    }
    const point = nearestPressurePoint(event);
    if (point) openPressureDetail(point.row, point.mode || "auto");
  });
}

function drawPressureMap() {
  const canvas = els.pressureMapCanvas;
  if (!canvas) return;
  const rect = canvas.getBoundingClientRect();
  if (rect.width <= 0 || rect.height <= 0) return;
  const dpr = window.devicePixelRatio || 1;
  canvas.width = Math.round(rect.width * dpr);
  canvas.height = Math.round(rect.height * dpr);
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, rect.width, rect.height);

  const cs = getComputedStyle(document.documentElement);
  const fontUi = cs.getPropertyValue("--font-ui").trim() || "sans-serif";
  const colors = {
    ink: cs.getPropertyValue("--ink").trim() || CHART.label,
    muted: cs.getPropertyValue("--muted").trim() || CHART.label,
    faint: cs.getPropertyValue("--faint").trim() || CHART.label,
    line: cs.getPropertyValue("--line").trim() || CHART.grid,
    panel: cs.getPropertyValue("--panel").trim() || CHART.bg,
    win: cs.getPropertyValue("--win").trim() || CHART.up,
    loss: cs.getPropertyValue("--loss").trim() || CHART.down,
    accent: cs.getPropertyValue("--accent").trim() || CHART.accent,
  };
  ctx.fillStyle = colors.panel;
  ctx.fillRect(0, 0, rect.width, rect.height);

  const rows = app.pressureMapRows || [];
  if (!rows.length) {
    ctx.fillStyle = colors.muted;
    ctx.font = `14px ${fontUi}`;
    ctx.fillText("No pressure map data yet.", 22, 34);
    app.pressureMapPoints = [];
    return;
  }

  const raw = rows.map((row) => pressureMapDatum(row)).filter(Boolean);
  const xValues = raw.map((item) => item.xPlot);
  const yValues = raw.map((item) => item.y);
  const xFull = paddedDomain(xValues, 0.12, 0);
  const yFull = paddedDomain(yValues, 0.18, 0);
  ensurePressureMapView(xFull, yFull);
  const xDomain = app.pressureMapView.x;
  const yDomain = app.pressureMapView.y;
  const pad = { left: 66, right: 28, top: 34, bottom: 52 };
  const plot = {
    x: pad.left,
    y: pad.top,
    w: Math.max(1, rect.width - pad.left - pad.right),
    h: Math.max(1, rect.height - pad.top - pad.bottom),
  };
  const xScale = (value) => plot.x + ((value - xDomain[0]) / Math.max(xDomain[1] - xDomain[0], 1e-9)) * plot.w;
  const yScale = (value) => plot.y + plot.h - ((value - yDomain[0]) / Math.max(yDomain[1] - yDomain[0], 1e-9)) * plot.h;
  const zeroX = xScale(0);
  const zeroY = yScale(0);
  app.pressureMapFrame = { plot, xDomain: [...xDomain], yDomain: [...yDomain], xFull, yFull };
  updatePressureMapCount(raw.length);

  drawPressureZones(ctx, plot, zeroX, zeroY, colors);
  drawPressureAxes(ctx, plot, zeroX, zeroY, colors);

  const maxVol = Math.max(...raw.map((item) => item.volume || 0), 1);
  app.pressureMapPoints = raw.map((item) => {
    const x = xScale(item.xPlot);
    const y = yScale(item.y);
    const radius = 4.5 + Math.sqrt(Math.max(item.volume || 0, 0) / maxVol) * 7;
    const color = item.tone === "is-broken" ? colors.loss : item.tone === "is-caution" ? colors.accent : colors.win;
    ctx.beginPath();
    ctx.arc(x, y, radius, 0, Math.PI * 2);
    ctx.fillStyle = color;
    ctx.globalAlpha = 0.78;
    ctx.fill();
    ctx.globalAlpha = 1;
    ctx.strokeStyle = colors.panel;
    ctx.lineWidth = 1.25;
    ctx.stroke();
    if (item.conviction >= 62 || raw.length <= 18) {
      ctx.fillStyle = colors.ink;
      ctx.font = `700 11px ${fontUi}`;
      ctx.fillText(item.row.coin, x + radius + 4, y + 4);
    }
    return { ...item, x, y, radius };
  });
}

function drawPressureZones(ctx, plot, zeroX, zeroY, colors) {
  ctx.save();
  ctx.strokeStyle = colors.line;
  ctx.lineWidth = 1;
  ctx.strokeRect(plot.x, plot.y, plot.w, plot.h);
  ctx.fillStyle = colors.faint;
  ctx.font = `700 11px ${getComputedStyle(document.documentElement).getPropertyValue("--font-ui").trim() || "sans-serif"}`;
  ctx.textBaseline = "top";
  ctx.fillText("Bear holders", plot.x + 12, plot.y + 10);
  ctx.textAlign = "right";
  ctx.fillText("Clean leaders", plot.x + plot.w - 12, plot.y + 10);
  ctx.textBaseline = "bottom";
  ctx.fillText("High beta", plot.x + plot.w - 12, plot.y + plot.h - 10);
  ctx.textAlign = "left";
  ctx.fillText("Dead coins", plot.x + 12, plot.y + plot.h - 10);
  ctx.restore();

  ctx.save();
  ctx.strokeStyle = colors.line;
  ctx.setLineDash([4, 6]);
  if (zeroX > plot.x && zeroX < plot.x + plot.w) {
    ctx.beginPath();
    ctx.moveTo(zeroX, plot.y);
    ctx.lineTo(zeroX, plot.y + plot.h);
    ctx.stroke();
  }
  if (zeroY > plot.y && zeroY < plot.y + plot.h) {
    ctx.beginPath();
    ctx.moveTo(plot.x, zeroY);
    ctx.lineTo(plot.x + plot.w, zeroY);
    ctx.stroke();
  }
  ctx.restore();
}

function drawPressureAxes(ctx, plot, zeroX, zeroY, colors) {
  ctx.save();
  ctx.fillStyle = colors.muted;
  ctx.font = `700 11px ${getComputedStyle(document.documentElement).getPropertyValue("--font-ui").trim() || "sans-serif"}`;
  ctx.textAlign = "center";
  ctx.fillText("Fails BTC bounce  ←  Recovery participation  →  Joins BTC bounce", plot.x + plot.w / 2, plot.y + plot.h + 34);
  ctx.translate(18, plot.y + plot.h / 2);
  ctx.rotate(-Math.PI / 2);
  ctx.fillText("Dumps on BTC red  ←  Resilience  →  Holds BTC red", 0, 0);
  ctx.restore();
}

function pressureMapDatum(row) {
  const x = finiteNumber(row.recov_part);
  const y = finiteNumber(row.resilience);
  if (x === null || y === null) return null;
  const dominant = dominantPressureRead(row);
  return {
    row,
    x,
    xPlot: signedLog(x),
    y,
    volume: finiteNumber(row.day_vol_usd) || 0,
    mode: dominant.mode,
    conviction: dominant.read.conviction,
    verdict: dominant.read.verdict,
    why: dominant.read.why,
    tone: dominant.read.tone,
  };
}

function dominantPressureRead(row) {
  return [
    { mode: "broken", read: brokenRead(row) },
    { mode: "bid", read: bidRead(row) },
    { mode: "leaders", read: leaderRead(row) },
  ].sort((left, right) => right.read.conviction - left.read.conviction)[0];
}

function signedLog(value) {
  return Math.sign(value) * Math.log1p(Math.abs(value));
}

function paddedDomain(values, padding = 0.1, include = null) {
  const clean = values.filter((value) => Number.isFinite(value));
  if (include !== null) clean.push(include);
  if (!clean.length) return [-1, 1];
  let min = Math.min(...clean);
  let max = Math.max(...clean);
  if (min === max) {
    min -= 1;
    max += 1;
  }
  const span = max - min;
  return [min - span * padding, max + span * padding];
}

function ensurePressureMapView(xFull, yFull) {
  if (!app.pressureMapView) {
    app.pressureMapView = { x: [...xFull], y: [...yFull] };
    return;
  }
  app.pressureMapView = clampPressureMapView(app.pressureMapView, { x: xFull, y: yFull });
}

function clonePressureMapView(view) {
  return view ? { x: [...view.x], y: [...view.y] } : null;
}

function resetPressureMapView() {
  const frame = app.pressureMapFrame;
  if (frame) {
    app.pressureMapView = { x: [...frame.xFull], y: [...frame.yFull] };
  } else {
    app.pressureMapView = null;
  }
  if (els.pressureMapTooltip) els.pressureMapTooltip.hidden = true;
  drawPressureMap();
}

function updatePressureMapCount(count) {
  if (!els.pressureMapCount || !app.pressureMapFrame || !app.pressureMapView) return;
  const fullSpan = app.pressureMapFrame.xFull[1] - app.pressureMapFrame.xFull[0];
  const viewSpan = app.pressureMapView.x[1] - app.pressureMapView.x[0];
  const zoom = fullSpan / Math.max(viewSpan, 1e-9);
  els.pressureMapCount.textContent = zoom > 1.05
    ? `${count} coins · ${zoom.toFixed(1)}×`
    : `${count} coins`;
}

function zoomPressureMap(factor, anchor = null) {
  const frame = app.pressureMapFrame;
  if (!frame || !app.pressureMapView) return;
  const xAnchor = anchor?.x ?? midpoint(app.pressureMapView.x);
  const yAnchor = anchor?.y ?? midpoint(app.pressureMapView.y);
  const next = {
    x: [
      xAnchor + (app.pressureMapView.x[0] - xAnchor) * factor,
      xAnchor + (app.pressureMapView.x[1] - xAnchor) * factor,
    ],
    y: [
      yAnchor + (app.pressureMapView.y[0] - yAnchor) * factor,
      yAnchor + (app.pressureMapView.y[1] - yAnchor) * factor,
    ],
  };
  app.pressureMapView = clampPressureMapView(next, { x: frame.xFull, y: frame.yFull });
  if (els.pressureMapTooltip) els.pressureMapTooltip.hidden = true;
  drawPressureMap();
}

function panPressureMap(event) {
  const drag = app.pressureMapDrag;
  const frame = app.pressureMapFrame;
  if (!drag || !frame || !drag.view) return;
  const dx = event.clientX - drag.startX;
  const dy = event.clientY - drag.startY;
  if (Math.hypot(dx, dy) > 3) drag.moved = true;
  const xSpan = drag.view.x[1] - drag.view.x[0];
  const ySpan = drag.view.y[1] - drag.view.y[0];
  const dxData = (dx / Math.max(frame.plot.w, 1)) * xSpan;
  const dyData = (dy / Math.max(frame.plot.h, 1)) * ySpan;
  app.pressureMapView = clampPressureMapView(
    {
      x: [drag.view.x[0] - dxData, drag.view.x[1] - dxData],
      y: [drag.view.y[0] + dyData, drag.view.y[1] + dyData],
    },
    { x: frame.xFull, y: frame.yFull }
  );
  drawPressureMap();
}

function pressureMapEventData(event) {
  const frame = app.pressureMapFrame;
  const canvas = els.pressureMapCanvas;
  if (!frame || !canvas) return null;
  const rect = canvas.getBoundingClientRect();
  const x = event.clientX - rect.left;
  const y = event.clientY - rect.top;
  const xRatio = (x - frame.plot.x) / Math.max(frame.plot.w, 1);
  const yRatio = (frame.plot.y + frame.plot.h - y) / Math.max(frame.plot.h, 1);
  return {
    x: frame.xDomain[0] + clamp01(xRatio) * (frame.xDomain[1] - frame.xDomain[0]),
    y: frame.yDomain[0] + clamp01(yRatio) * (frame.yDomain[1] - frame.yDomain[0]),
  };
}

function clampPressureMapView(view, full) {
  return {
    x: clampDomain(view.x, full.x, 24),
    y: clampDomain(view.y, full.y, 24),
  };
}

function clampDomain(domain, full, maxZoom = 24) {
  const fullSpan = Math.max(full[1] - full[0], 1e-9);
  const minSpan = fullSpan / maxZoom;
  let span = Math.max(domain[1] - domain[0], minSpan);
  if (span >= fullSpan) return [...full];
  let center = midpoint(domain);
  let start = center - span / 2;
  let end = center + span / 2;
  if (start < full[0]) {
    start = full[0];
    end = start + span;
  }
  if (end > full[1]) {
    end = full[1];
    start = end - span;
  }
  return [Math.max(full[0], start), Math.min(full[1], end)];
}

function midpoint(domain) {
  return (domain[0] + domain[1]) / 2;
}

function nearestPressurePoint(event) {
  const canvas = els.pressureMapCanvas;
  if (!canvas || !app.pressureMapPoints?.length) return null;
  const rect = canvas.getBoundingClientRect();
  const x = event.clientX - rect.left;
  const y = event.clientY - rect.top;
  let best = null;
  let bestDistance = Infinity;
  app.pressureMapPoints.forEach((point) => {
    const distance = Math.hypot(point.x - x, point.y - y);
    if (distance < bestDistance) {
      best = point;
      bestDistance = distance;
    }
  });
  return best && bestDistance <= Math.max(best.radius + 9, 14) ? best : null;
}

function showPressureMapTooltip(point) {
  const tooltip = els.pressureMapTooltip;
  if (!tooltip) return;
  tooltip.replaceChildren();
  const title = document.createElement("strong");
  title.textContent = `${point.row.coin} · ${point.verdict}`;
  const why = document.createElement("span");
  why.textContent = point.why;
  const metrics = document.createElement("span");
  metrics.textContent = `Recovery ${fmtNum(point.x)} · Resil ${fmtSignedPct(point.y, 2)} · Conviction ${point.conviction}/100`;
  tooltip.append(title, why, metrics);
  tooltip.style.left = `${Math.max(12, Math.min(point.x + 14, els.pressureMapCanvas.clientWidth - 260))}px`;
  tooltip.style.top = `${Math.max(point.y - 18, 12)}px`;
  tooltip.hidden = false;
}

function renderScreenerRows(rows, tbody, countEl, mode) {
  countEl.textContent = rows.length;
  tbody.innerHTML = "";
  if (!rows.length) {
    const tr = document.createElement("tr");
    const td = document.createElement("td");
    td.colSpan = mode === "leaders" ? 11 : 10;
    td.className = "muted-cell";
    td.textContent = "No rows";
    tr.appendChild(td);
    tbody.appendChild(tr);
    return;
  }
  rows.forEach((row) => {
    const tr = document.createElement("tr");
    if (coinAvailable(row.coin)) tr.classList.add("chart-link");
    const cells = screenerCells(row, mode);
    cells.forEach(([text, className, options]) => appendCell(tr, text, className, options));
    tr.addEventListener("click", () => {
      openPressureDetail(row, mode);
    });
    tbody.appendChild(tr);
  });
}

function openPressureDetail(row, mode = "auto") {
  if (!row || !els.pressureDetail) return;
  const dominant = mode === "auto" ? dominantPressureRead(row) : { mode, read: screenerRead(row, mode) };
  const read = dominant.read;
  app.pressureDetailCoin = row.coin || "";
  els.pressureDetail.className = `pressure-detail ${read.tone}`;
  els.pressureDetail.hidden = false;
  els.pressureDetailCoin.textContent = row.coin || "—";
  els.pressureDetailVerdict.textContent = `${read.verdict} · ${read.conviction}/100 conviction`;
  els.pressureDetailWhy.textContent = read.why;
  els.pressureDetailRecovery.textContent = fmtNum(row.recov_part);
  els.pressureDetailResilience.textContent = fmtSignedPct(row.resilience, 2);
  els.pressureDetailRs.textContent = fmtSignedPct(row.rs_slope, 2);
  els.pressureDetailDownCap.textContent = fmtNum(row.dn_cap);
  els.pressureDetailDrawdown.textContent = fmtSignedPct(row.cur_dd);
  els.pressureDetailOiVol.textContent = fmtNum(row.oi_to_vol);
  const canChart = coinAvailable(row.coin);
  els.pressureDetailChart.disabled = !canChart;
  els.pressureDetailChart.textContent = canChart ? "Open chart" : "No local chart";
  els.pressureDetailClose?.focus({ preventScroll: true });
}

function closePressureDetail() {
  if (!els.pressureDetail) return;
  els.pressureDetail.hidden = true;
  app.pressureDetailCoin = "";
}

async function openScreenerCoin(coin) {
  if (!coinAvailable(coin)) return;
  closePressureDetail();
  app.coin = coin;
  app.tradeId = "";
  els.coin.value = app.coin;
  await setView("chart");
  await loadChart();
}

function screenerCells(row, mode) {
  const read = screenerRead(row, mode);
  if (mode === "bid") {
    return [
      [row.coin || "", ""],
      [read.verdict, `verdict-cell ${read.tone}`],
      [String(read.conviction), `conviction-cell ${read.tone}`, { meter: read.conviction }],
      [read.why, "why-cell", { title: read.why }],
      [fmtNum(row.BidInBear), "score-cell"],
      [fmtSignedPct(row.resilience, 2), signClass(row.resilience)],
      [fmtSignedPct(row.rs_slope, 2), signClass(row.rs_slope)],
      [fmtSignedPct(row.funding_mean, 3), signClass(row.funding_mean)],
      [fmtNum(row.oi_to_vol), "muted-cell"],
      [fmtSignedPct(row.cur_dd), "muted-cell"],
    ];
  }
  if (mode === "broken") {
    return [
      [row.coin || "", ""],
      [read.verdict, `verdict-cell ${read.tone}`],
      [String(read.conviction), `conviction-cell ${read.tone}`, { meter: read.conviction }],
      [read.why, "why-cell", { title: read.why }],
      [fmtNum(row.BrokenScore), "score-cell"],
      [fmtNum(row.recov_part), Number(row.recov_part || 0) < 0 ? "r-neg" : "muted-cell"],
      [fmtSignedPct(row.rs_slope, 2), signClass(row.rs_slope)],
      [fmtNum(row.dn_cap), Number(row.dn_cap || 0) > 1 ? "r-neg" : "muted-cell"],
      [fmtSignedPct(row.cur_dd), "muted-cell"],
      [fmtMoney(row.day_vol_usd), "muted-cell"],
    ];
  }
  return [
    [row.coin || "", ""],
    [read.verdict, `verdict-cell ${read.tone}`],
    [String(read.conviction), `conviction-cell ${read.tone}`, { meter: read.conviction }],
    [read.why, "why-cell", { title: read.why }],
    [fmtNum(row.StrengthScore), "score-cell"],
    [fmtNum(row.up_cap), "muted-cell"],
    [fmtNum(row.dn_cap), "muted-cell"],
    [fmtNum(row.capture_spread), "muted-cell"],
    [fmtNum(row.recov_part), "muted-cell"],
    [fmtSignedPct(row.cur_dd), "muted-cell"],
    [fmtSignedPct(row.vol_trend), "muted-cell"],
  ];
}

function screenerRead(row, mode) {
  if (mode === "broken") return brokenRead(row);
  if (mode === "bid") return bidRead(row);
  return leaderRead(row);
}

function brokenRead(row) {
  const recovery = finiteNumber(row.recov_part);
  const rs = finiteNumber(row.rs_slope);
  const downCap = finiteNumber(row.dn_cap);
  const drawdown = finiteNumber(row.cur_dd);
  const score = finiteNumber(row.BrokenScore);
  const parts = [
    [clamp01((0.8 - fallbackNumber(recovery, 0.8)) / 1.7), 26],
    [clamp01(-fallbackNumber(rs, 0) / 0.006), 22],
    [clamp01((fallbackNumber(downCap, 1) - 1.0) / 0.8), 22],
    [clamp01((-fallbackNumber(drawdown, 0) - 0.12) / 0.38), 18],
    [clamp01((fallbackNumber(score, 0) + 0.15) / 1.0), 12],
  ];
  const conviction = weightedScore(parts);
  const weakRecovery = recovery !== null && recovery < 0.5;
  const failedRecovery = recovery !== null && recovery < 0;
  const fallingRs = rs !== null && rs < 0;
  const badDownCap = downCap !== null && downCap > 1;
  const uglyDrawdown = drawdown !== null && drawdown < -0.25;

  let verdict = "Broken watch";
  if (failedRecovery && fallingRs && badDownCap && uglyDrawdown) verdict = "Dead bounce";
  else if (fallingRs && badDownCap && uglyDrawdown) verdict = "Dumps with BTC";
  else if (weakRecovery && fallingRs) verdict = "Weak recovery";
  else if (uglyDrawdown && fallingRs) verdict = "Still fragile";

  const why = compactReasons([
    failedRecovery ? "Recovery < 0" : weakRecovery ? "Weak recovery" : "",
    fallingRs ? "RS falling" : "",
    badDownCap ? `Down Cap ${fmtNum(downCap)}` : "",
    uglyDrawdown ? `DD ${fmtSignedPct(drawdown)}` : drawdown !== null && drawdown < -0.15 ? `DD ${fmtSignedPct(drawdown)}` : "",
  ]);
  return { verdict, conviction, why, tone: "is-broken" };
}

function bidRead(row) {
  const resilience = finiteNumber(row.resilience);
  const rs = finiteNumber(row.rs_slope);
  const funding = finiteNumber(row.funding_mean);
  const oiToVol = finiteNumber(row.oi_to_vol);
  const drawdown = finiteNumber(row.cur_dd);
  const score = finiteNumber(row.BidInBear);
  const parts = [
    [clamp01((fallbackNumber(resilience, -0.03) + 0.032) / 0.032), 22],
    [clamp01((fallbackNumber(rs, 0) + 0.001) / 0.009), 24],
    [clamp01((fallbackNumber(drawdown, -0.35) + 0.35) / 0.35), 18],
    [1 - clamp01((Math.abs(fallbackNumber(funding, 0)) - 0.00008) / 0.00012), 12],
    [1 - clamp01((fallbackNumber(oiToVol, 2.5) - 5.0) / 6.0), 10],
    [clamp01((fallbackNumber(score, 0) + 0.2) / 1.3), 14],
  ];
  const conviction = weightedScore(parts);
  const heldRedTape = resilience !== null && resilience > -0.016;
  const risingRs = rs !== null && rs > 0;
  const shallowDrawdown = drawdown !== null && drawdown > -0.18;
  const crowded = (oiToVol !== null && oiToVol > 6) || (funding !== null && funding > 0.00008);

  let verdict = "Bear holder watch";
  if (risingRs && heldRedTape && shallowDrawdown && !crowded) verdict = "Hidden leader";
  else if (risingRs && heldRedTape && crowded) verdict = "Bid but crowded";
  else if (risingRs && heldRedTape) verdict = "Held red tape";
  else if (risingRs && shallowDrawdown) verdict = "Strong but extended";

  const why = compactReasons([
    heldRedTape ? "Held BTC red days" : "",
    risingRs ? "RS rising" : "",
    shallowDrawdown ? "DD shallow" : drawdown !== null && drawdown < -0.25 ? `DD ${fmtSignedPct(drawdown)}` : "",
    crowded ? "Crowding check" : "",
    oiToVol !== null && oiToVol > 0 ? `OI/Vol ${fmtNum(oiToVol)}` : "",
  ]);
  return { verdict, conviction, why, tone: crowded ? "is-caution" : "is-strong" };
}

function leaderRead(row) {
  const upCap = finiteNumber(row.up_cap);
  const downCap = finiteNumber(row.dn_cap);
  const spread = finiteNumber(row.capture_spread);
  const recovery = finiteNumber(row.recov_part);
  const drawdown = finiteNumber(row.cur_dd);
  const volTrend = finiteNumber(row.vol_trend);
  const score = finiteNumber(row.StrengthScore);
  const parts = [
    [clamp01((fallbackNumber(upCap, 1) - 0.8) / 1.0), 20],
    [1 - clamp01((fallbackNumber(downCap, 1.2) - 0.7) / 1.0), 20],
    [clamp01((fallbackNumber(spread, 0) + 0.2) / 1.0), 18],
    [clamp01(fallbackNumber(recovery, 0) / 1.5), 16],
    [clamp01((fallbackNumber(drawdown, -0.35) + 0.35) / 0.35), 14],
    [clamp01((fallbackNumber(volTrend, 0) + 0.2) / 1.2), 6],
    [clamp01((fallbackNumber(score, 0) + 0.2) / 1.6), 6],
  ];
  const conviction = weightedScore(parts);
  const participates = upCap !== null && upCap > 1;
  const resists = downCap !== null && downCap < 1;
  const positiveSpread = spread !== null && spread > 0;
  const shallowDrawdown = drawdown !== null && drawdown > -0.20;
  const expandingVolume = volTrend !== null && volTrend > 0;
  const highBeta = upCap !== null && upCap > 1.5 && downCap !== null && downCap > 1.3;

  let verdict = "Leader watch";
  if (participates && resists && positiveSpread && shallowDrawdown) verdict = "Clean leader";
  else if (highBeta) verdict = "High beta";
  else if (resists && shallowDrawdown) verdict = "Defensive leader";
  else if (participates && positiveSpread) verdict = "Strong but stretched";

  const why = compactReasons([
    participates ? `Up Cap ${fmtNum(upCap)}` : "",
    resists ? `Down Cap ${fmtNum(downCap)}` : highBeta ? `Down Cap ${fmtNum(downCap)}` : "",
    positiveSpread ? "Spread > 0" : "",
    recovery !== null && recovery > 1 ? "Recovery leads" : "",
    shallowDrawdown ? "DD shallow" : drawdown !== null && drawdown < -0.25 ? `DD ${fmtSignedPct(drawdown)}` : "",
    expandingVolume ? "Volume expanding" : "",
  ]);
  return { verdict, conviction, why, tone: highBeta ? "is-caution" : "is-strong" };
}

function weightedScore(parts) {
  const total = parts.reduce((sum, [, weight]) => sum + weight, 0);
  const value = parts.reduce((sum, [score, weight]) => sum + clamp01(score) * weight, 0) / Math.max(total, 1);
  return Math.round(clamp01(value) * 100);
}

function compactReasons(reasons) {
  const clean = reasons.filter(Boolean);
  return clean.slice(0, 4).join(" · ") || "Mixed signal";
}

function finiteNumber(value) {
  if (value === null || value === undefined || value === "") return null;
  const number = Number(value);
  return Number.isFinite(number) ? number : null;
}

function fallbackNumber(value, fallback) {
  return value === null || value === undefined || Number.isNaN(Number(value)) ? fallback : Number(value);
}

function clamp01(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return 0;
  return Math.max(0, Math.min(1, Number(value)));
}

function appendCell(tr, text, className = "", options = {}) {
  const td = document.createElement("td");
  if (options?.meter !== undefined) {
    const meter = document.createElement("span");
    meter.className = "conviction-meter";
    meter.style.setProperty("--conviction", `${clamp01(Number(options.meter) / 100) * 100}%`);
    const value = document.createElement("span");
    value.className = "conviction-value";
    value.textContent = text;
    const bar = document.createElement("span");
    bar.className = "conviction-bar";
    meter.append(value, bar);
    td.appendChild(meter);
  } else {
    td.textContent = text;
  }
  if (options?.title) td.title = options.title;
  if (className) td.className = className;
  tr.appendChild(td);
}

function signClass(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "muted-cell";
  return Number(value) >= 0 ? "r-pos" : "r-neg";
}

function coinAvailable(coin) {
  return Array.from(els.coin.options).some((option) => option.value === coin);
}

function bindChartEvents() {
  els.chart.addEventListener("pointerdown", (event) => {
    els.chart.setPointerCapture(event.pointerId);
    const rect = els.chart.getBoundingClientRect();
    if (nearBtcLine(event.clientX - rect.left, event.clientY - rect.top)) {
      // Grab the BTC line and slide it vertically.
      app.pointer = { dragging: true, mode: "btc", startY: event.clientY, startOffset: app.btc.offset };
      els.chart.classList.add("dragging");
      return;
    }
    app.pointer = {
      dragging: true,
      mode: "pan",
      startX: event.clientX,
      startStart: app.viewport.start,
      startEnd: app.viewport.end,
    };
    els.chart.classList.add("dragging");
  });
  els.chart.addEventListener("pointermove", (event) => {
    if (app.pointer.dragging && app.pointer.mode === "btc") {
      const parent = els.chart.parentElement;
      const layout = chartLayout(parent.clientWidth, parent.clientHeight);
      const limit = layout.plotH;
      const next = app.pointer.startOffset + (event.clientY - app.pointer.startY);
      app.btc.offset = Math.max(-limit, Math.min(limit, next));
      drawChart();
      return;
    }
    if (app.pointer.dragging) {
      if (!app.chartData?.candles?.length) return;
      const layout = chartLayout(els.chart.parentElement.clientWidth, els.chart.parentElement.clientHeight);
      const visible = app.pointer.startEnd - app.pointer.startStart;
      const barsPerPixel = visible / Math.max(layout.plotW, 1);
      const shift = Math.round((app.pointer.startX - event.clientX) * barsPerPixel);
      setViewport(app.pointer.startStart + shift, app.pointer.startEnd + shift);
      drawChart();
      return;
    }
    // Not dragging: hint that the BTC line is grabbable.
    const rect = els.chart.getBoundingClientRect();
    els.chart.style.cursor = nearBtcLine(event.clientX - rect.left, event.clientY - rect.top) ? "ns-resize" : "";
  });
  window.addEventListener("pointerup", () => {
    app.pointer.dragging = false;
    els.chart.classList.remove("dragging");
  });
  els.btcOverlayToggle?.addEventListener("click", () => {
    app.btc.visible = !app.btc.visible;
    els.btcOverlayToggle.classList.toggle("active", app.btc.visible);
    els.btcOverlayToggle.setAttribute("aria-pressed", String(app.btc.visible));
    drawChart();
  });
  els.chart.addEventListener(
    "wheel",
    (event) => {
      if (!app.chartData?.candles?.length) return;
      event.preventDefault();
      const rect = els.chart.getBoundingClientRect();
      const layout = chartLayout(rect.width, rect.height);
      const x = event.clientX - rect.left;
      const ratio = Math.max(0, Math.min(1, (x - layout.margin.left) / Math.max(layout.plotW, 1)));
      const visible = app.viewport.end - app.viewport.start;
      const zoom = event.deltaY < 0 ? 0.82 : 1.22;
      const nextVisible = Math.round(Math.max(36, Math.min(app.chartData.candles.length, visible * zoom)));
      const anchor = app.viewport.start + visible * ratio;
      const nextStart = Math.round(anchor - nextVisible * ratio);
      setViewport(nextStart, nextStart + nextVisible);
      drawChart();
    },
    { passive: false }
  );
  els.scaleLinearButton.addEventListener("click", () => setChartScale("linear"));
  els.scaleLogButton.addEventListener("click", () => setChartScale("log"));
}

function setScaleToggleEnabled(enabled) {
  const title = enabled ? "" : "Price scale applies to candlestick charts only";
  [els.scaleLinearButton, els.scaleLogButton].forEach((button) => {
    if (!button) return;
    button.disabled = !enabled;
    button.title = title;
  });
}

function setChartScale(mode) {
  if (els.scaleLinearButton?.disabled) return;
  if (app.chartScale === mode) return;
  app.chartScale = mode;
  els.scaleLinearButton.classList.toggle("active", mode === "linear");
  els.scaleLogButton.classList.toggle("active", mode === "log");
  drawChart();
}

function makeYScale(mode, min, max, layout) {
  const { margin, plotH } = layout;
  if (mode === "log" && min > 0 && max > 0) {
    let lMin = Math.log(min);
    let lMax = Math.log(max);
    const lpad = Math.max((lMax - lMin) * 0.08, 0.002);
    lMin -= lpad;
    lMax += lpad;
    const span = (lMax - lMin) || 1;
    return {
      toY: (price) => margin.top + ((lMax - Math.log(Math.max(price, 1e-12))) / span) * plotH,
      priceAt: (t) => Math.exp(lMin + (lMax - lMin) * t),
    };
  }
  const pad = Math.max((max - min) * 0.08, max * 0.002);
  const yMin = min - pad;
  const yMax = max + pad;
  const span = (yMax - yMin) || 1;
  return {
    toY: (price) => margin.top + ((yMax - price) / span) * plotH,
    priceAt: (t) => yMin + (yMax - yMin) * t,
  };
}

function resetViewport(candles, selected) {
  const length = candles.length;
  if (!length) {
    app.viewport = { start: 0, end: 0 };
    return;
  }
  const visible = Math.min(length, 260);
  const focusDay = selected?.entry_time
    ? dayOf(selected.entry_time)
    : selected?.signal_time
      ? dayOf(selected.signal_time)
      : "";
  const focusIndex = candles.findIndex((c) => dayOf(c.time) === focusDay);
  if (focusIndex >= 0) {
    const start = Math.max(0, focusIndex - Math.floor(visible * 0.45));
    setViewport(start, start + visible);
  } else {
    setViewport(Math.max(0, length - visible), length);
  }
}

function setViewport(start, end) {
  const length = app.chartData?.candles?.length || 0;
  if (!length) {
    app.viewport = { start: 0, end: 0 };
    return;
  }
  const minVisible = Math.min(36, length);
  const visible = Math.max(minVisible, Math.min(length, Math.round(end - start)));
  let nextStart = Math.round(start);
  nextStart = Math.max(0, Math.min(length - visible, nextStart));
  app.viewport = { start: nextStart, end: nextStart + visible };
}

function renderStats(payload) {
  const spec = payload.strategy || {};
  const summary = payload.summary || {};
  const aggregate = payload.mode === "aggregate";
  els.chartTitle.textContent = aggregate
    ? `${spec.label || ""}${payload.coin && payload.coin !== "ALL" ? ` · ${payload.coin}` : ""}`
    : `${payload.coin || ""} / ${spec.label || ""}`;
  els.strategyGroup.textContent = spec.group || "";
  els.metricTrades.textContent = summary.trades ?? 0;
  els.metricWin.textContent = fmtPct(summary.win_rate || 0);
  els.metricExp.textContent = fmtR(summary.expectancy_r || 0);
  els.metricPf.textContent = Number(summary.profit_factor || 0).toFixed(2);
  if (els.metricEv) {
    const meta = evVerdictMeta(summary.ev_verdict);
    els.metricEv.textContent = signedR(summary.adjusted_ev_r);
    els.metricEv.parentElement.setAttribute("title", evTooltip(summary));
    if (els.metricEvVerdict) {
      els.metricEvVerdict.textContent = meta.label;
      els.metricEvVerdict.className = `ev-badge ${meta.cls}`;
    }
  }
  if (aggregate) {
    const totalR = Number(summary.total_r || 0);
    els.selectedTrade.innerHTML = `<strong class="${totalR >= 0 ? "r-pos" : "r-neg"}">${totalR >= 0 ? "+" : ""}${totalR.toFixed(1)}R</strong> total · ${summary.trades || 0} trades`;
    return;
  }
  const selected = payload.selected_trade;
  if (selected && selected.entry_time) {
    els.selectedTrade.innerHTML = `${dayOf(selected.entry_time)} <strong class="${rClass(selected.net_r)}">${fmtR(selected.net_r)}</strong> ${selected.exit_reason || ""}`;
  } else if (selected && selected.signal_time) {
    const side = String(selected.side || "setup").toUpperCase();
    els.selectedTrade.innerHTML = `${dayOf(selected.signal_time)} <strong>${side} setup</strong>`;
  } else {
    els.selectedTrade.textContent = "No trade selected";
  }
}

function renderDailyTape(setups) {
  els.dailyCount.textContent = setups.length;
  els.dailyList.innerHTML = "";
  if (!setups.length) {
    const empty = document.createElement("div");
    empty.className = "daily-item";
    empty.textContent = "No setups";
    els.dailyList.appendChild(empty);
    return;
  }
  setups.forEach((setup) => {
    const button = document.createElement("button");
    button.className = "daily-item";
    button.type = "button";
    button.innerHTML = `
      <span class="coin-badge">${setup.coin || ""}</span>
      <span>${dayOf(setup.entry_time)} -> ${dayOf(setup.exit_time)}</span>
      <strong class="${rClass(setup.net_r)}">${fmtR(setup.net_r)}</strong>
    `;
    button.addEventListener("click", async () => {
      app.coin = setup.coin || app.coin;
      els.coin.value = app.coin;
      await loadChart(setup.trade_id || "");
    });
    els.dailyList.appendChild(button);
  });
}

function renderTrades(trades, selected) {
  els.tradeCount.textContent = trades.length;
  els.tradeTable.innerHTML = "";
  trades.slice().reverse().forEach((trade) => {
    const tr = document.createElement("tr");
    if (selected && String(selected.trade_id) === String(trade.trade_id)) tr.classList.add("active");
    tr.innerHTML = `
      <td>${dayOf(trade.signal_time)}</td>
      <td>${dayOf(trade.entry_time)}</td>
      <td>${dayOf(trade.exit_time)}</td>
      <td class="${rClass(trade.net_r)}">${fmtR(trade.net_r)}</td>
      <td>${trade.exit_reason || ""}</td>
    `;
    tr.addEventListener("click", () => loadChart(trade.trade_id || ""));
    els.tradeTable.appendChild(tr);
  });
}

function renderLevels(trade) {
  els.levelList.innerHTML = "";
  if (!trade || (!trade.entry_time && !trade.signal_time)) {
    els.levelStatus.textContent = "Empty";
    return;
  }
  els.levelStatus.textContent = trade.coin || "";
  const rows = trade.entry_time
    ? [
        ["Signal", dayOf(trade.signal_time)],
        ["Entry", fmtPrice(trade.entry)],
        ["Stop", fmtPrice(trade.stop)],
        ["Target", fmtPrice(trade.target)],
        ["Exit", fmtPrice(trade.exit)],
        ["Net", fmtR(trade.net_r)],
        ["MFE", fmtR(trade.mfe_r)],
        ["MAE", fmtR(trade.mae_r)],
        ["Risk", fmtPct(trade.risk_pct)],
        ["Reason", trade.exit_reason || ""],
      ]
    : [
        ["Signal", dayOf(trade.signal_time)],
        ["Side", String(trade.side || "").toUpperCase()],
        ["Trigger", fmtPrice(trade.trigger)],
        ["Stop", fmtPrice(trade.stop)],
        ["Target", fmtPrice(trade.target)],
        ["Risk / reward", fmtNum(trade.risk_reward)],
        ["Setup score", fmtNum(trade.setup_score, 1)],
        ["Liquidity", fmtNum(trade.liquidity_score, 1)],
        ["Regime", evidenceLabel(trade.regime)],
      ];
  rows.forEach(([key, value]) => {
    const dt = document.createElement("dt");
    const dd = document.createElement("dd");
    dt.textContent = key;
    dd.textContent = value || "";
    els.levelList.append(dt, dd);
  });
}

function moveDay(direction) {
  if (!app.days.length) return;
  const current = els.day.value;
  let index = app.days.indexOf(current);
  if (index < 0) index = app.days.length - 1;
  index = Math.max(0, Math.min(app.days.length - 1, index + direction));
  els.day.value = app.days[index];
  app.calendarMonth = monthOf(els.day.value || app.calendarMonth);
  renderSignalCalendar();
  loadDay(els.day.value);
}

function showCalendar(open) {
  els.signalCalendar.hidden = !open;
  if (open) renderSignalCalendar();
}

function shiftCalendarMonth(delta) {
  const [year, month] = (app.calendarMonth || monthOf(new Date().toISOString())).split("-").map(Number);
  const next = new Date(Date.UTC(year, month - 1 + delta, 1));
  app.calendarMonth = `${next.getUTCFullYear()}-${String(next.getUTCMonth() + 1).padStart(2, "0")}`;
  renderSignalCalendar();
}

function renderSignalCalendar() {
  if (!els.calendarGrid || !app.calendarMonth) return;
  const tradeDays = new Set(app.days);
  const selectedDay = els.day.value;
  const [year, month] = app.calendarMonth.split("-").map(Number);
  const first = new Date(Date.UTC(year, month - 1, 1));
  const startOffset = (first.getUTCDay() + 6) % 7;
  const start = new Date(Date.UTC(year, month - 1, 1 - startOffset));
  els.calendarTitle.textContent = first.toLocaleString("en", { month: "short", year: "numeric", timeZone: "UTC" });
  els.calendarGrid.innerHTML = "";
  for (let i = 0; i < 42; i += 1) {
    const date = new Date(start);
    date.setUTCDate(start.getUTCDate() + i);
    const iso = date.toISOString().slice(0, 10);
    const button = document.createElement("button");
    button.type = "button";
    button.className = "calendar-day";
    button.textContent = String(date.getUTCDate());
    if (date.getUTCMonth() !== month - 1) button.classList.add("muted");
    if (tradeDays.has(iso)) button.classList.add("has-trades");
    if (iso === selectedDay) button.classList.add("selected");
    button.disabled = !tradeDays.has(iso);
    button.addEventListener("click", async () => {
      els.day.value = iso;
      app.calendarMonth = monthOf(iso);
      await loadDay(iso);
    });
    els.calendarGrid.appendChild(button);
  }
}

function drawChart() {
  const payload = app.chartData;
  if (!payload || !els.chart.parentElement) return;
  // The price-scale toggle only applies to candlestick charts. The aggregate
  // equity curve is plotted in cumulative-R units (which cross zero), so a log
  // scale is meaningless there — disable the buttons instead of letting them
  // look clickable but do nothing.
  setScaleToggleEnabled(payload.mode !== "aggregate");
  if (payload.mode === "aggregate") {
    drawEquity(payload.equity || []);
    return;
  }
  const candles = payload.candles || [];
  const trades = payload.trades || [];
  const selected = payload.selected_trade;
  const canvas = els.chart;
  const parent = canvas.parentElement;
  const dpr = window.devicePixelRatio || 1;
  const width = Math.max(320, parent.clientWidth);
  const height = Math.max(360, parent.clientHeight);
  const layout = chartLayout(width, height);
  canvas.width = Math.floor(width * dpr);
  canvas.height = Math.floor(height * dpr);
  canvas.style.width = `${width}px`;
  canvas.style.height = `${height}px`;
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, width, height);
  ctx.fillStyle = CHART.bg;
  ctx.fillRect(0, 0, width, height);
  if (!candles.length) {
    ctx.fillStyle = CHART.label;
    ctx.fillText("No candles", 28, 42);
    return;
  }

  if (app.viewport.end <= app.viewport.start) resetViewport(candles, selected);
  const viewStart = Math.max(0, Math.min(app.viewport.start, candles.length - 1));
  const viewEnd = Math.max(viewStart + 1, Math.min(app.viewport.end, candles.length));
  const visibleCandles = candles.slice(viewStart, viewEnd);
  const prices = [];
  visibleCandles.forEach((c) => {
    ["high", "low", "ma10", "ma20", "ma50"].forEach((key) => {
      if (c[key] !== null && c[key] !== undefined) prices.push(Number(c[key]));
    });
  });
  if (selected && tradeTouchesView(selected, candles, viewStart, viewEnd)) {
    ["trigger", "entry", "stop", "target", "exit", "partial_exit"].forEach((key) => {
      if (selected[key] !== null && selected[key] !== undefined) prices.push(Number(selected[key]));
    });
  }
  const min = Math.min(...prices);
  const max = Math.max(...prices);
  const scale = makeYScale(app.chartScale, min, max, layout);
  const xStep = layout.plotW / Math.max(visibleCandles.length, 1);
  const xAt = (globalIndex) => layout.margin.left + (globalIndex - viewStart) * xStep + xStep * 0.5;
  const yAt = scale.toY;
  const indexByDay = new Map(candles.map((c, i) => [dayOf(c.time), i]));

  drawGrid(ctx, width, layout, scale);
  drawTradeVerticalLines(ctx, trades, selected, indexByDay, viewStart, viewEnd, layout, xAt);
  drawCandles(ctx, visibleCandles, viewStart, xAt, yAt, xStep);
  drawMa(ctx, candles, "ma50", CHART.ma50, viewStart, viewEnd, xAt, yAt);
  drawMa(ctx, candles, "ma20", CHART.ma20, viewStart, viewEnd, xAt, yAt);
  drawMa(ctx, candles, "ma10", CHART.ma10, viewStart, viewEnd, xAt, yAt);
  drawBtcOverlay(ctx, visibleCandles, viewStart, xAt, layout);
  drawTradeMarkers(ctx, trades, selected, indexByDay, viewStart, viewEnd, xAt, yAt);
  if (selected && tradeTouchesView(selected, candles, viewStart, viewEnd)) {
    drawSelectedLevels(ctx, selected, width, layout.margin, yAt);
  }
  drawDateAxis(ctx, visibleCandles, viewStart, width, layout, xAt);
  drawMaStatusStrip(ctx, visibleCandles, viewStart, width, layout, xAt, xStep);
}

function chartLayout(width, height) {
  const margin = { left: 62, right: 18, top: 24 };
  const dateAxisH = 34;
  const maStripH = 72;
  const bottomPad = 12;
  const plotW = width - margin.left - margin.right;
  const plotH = Math.max(220, height - margin.top - dateAxisH - maStripH - bottomPad);
  const dateY = margin.top + plotH;
  const stripY = dateY + dateAxisH;
  return { margin, plotW, plotH, dateAxisH, maStripH, bottomPad, dateY, stripY };
}

function drawGrid(ctx, width, layout, scale) {
  const { margin, plotW, plotH } = layout;
  ctx.strokeStyle = CHART.grid;
  ctx.lineWidth = 1;
  ctx.font = CHART.font11;
  ctx.fillStyle = CHART.label;
  for (let i = 0; i <= 5; i += 1) {
    const price = scale.priceAt(i / 5);
    const y = scale.toY(price);
    ctx.beginPath();
    ctx.moveTo(margin.left, y);
    ctx.lineTo(width - margin.right, y);
    ctx.stroke();
    ctx.fillText(fmtPrice(price), 10, y + 4);
  }
  ctx.strokeRect(margin.left, margin.top, plotW, plotH);
  ctx.fillStyle = CHART.btc;
  ctx.fillText("BTC", width - 198, margin.top + 14);
  ctx.fillStyle = CHART.ma10;
  ctx.fillText("MA10", width - 150, margin.top + 14);
  ctx.fillStyle = CHART.ma20;
  ctx.fillText("MA20", width - 102, margin.top + 14);
  ctx.fillStyle = CHART.ma50;
  ctx.fillText("MA50", width - 54, margin.top + 14);
}

function drawCandles(ctx, candles, viewStart, xAt, yAt, xStep) {
  const bodyW = Math.max(2, Math.min(11, xStep * 0.56));
  candles.forEach((c, i) => {
    const x = xAt(viewStart + i);
    const open = Number(c.open);
    const close = Number(c.close);
    const high = Number(c.high);
    const low = Number(c.low);
    const up = close >= open;
    ctx.strokeStyle = up ? CHART.up : CHART.down;
    ctx.fillStyle = ctx.strokeStyle;
    ctx.beginPath();
    ctx.moveTo(x, yAt(high));
    ctx.lineTo(x, yAt(low));
    ctx.stroke();
    const y1 = yAt(open);
    const y2 = yAt(close);
    const top = Math.min(y1, y2);
    const h = Math.max(1.2, Math.abs(y2 - y1));
    ctx.fillRect(x - bodyW / 2, top, bodyW, h);
  });
}

// BTC reference line. Normalized to its own visible range (not price-scaled to
// the coin) so the shape of BTC's moves can be read against the coin's candles.
// Toggleable, and draggable vertically via app.btc.offset (a screen-pixel shift).
function drawBtcOverlay(ctx, candles, viewStart, xAt, layout) {
  app.btc.points = [];
  if (!app.btc.visible) return;
  const values = candles.map((c) =>
    c.btc_close === null || c.btc_close === undefined ? null : Number(c.btc_close),
  );
  const present = values.filter((v) => v !== null && Number.isFinite(v));
  if (present.length < 2) return;
  const lo = Math.min(...present);
  const hi = Math.max(...present);
  const span = hi - lo || 1;
  const pad = layout.plotH * 0.08;
  const top = layout.margin.top + pad;
  const usableH = layout.plotH - pad * 2;
  const yOf = (v) => top + (1 - (v - lo) / span) * usableH + app.btc.offset;

  const points = [];
  ctx.save();
  ctx.strokeStyle = CHART.btc;
  ctx.globalAlpha = 0.9;
  ctx.lineWidth = 1.6;
  ctx.setLineDash([5, 4]);
  ctx.beginPath();
  let drawing = false;
  values.forEach((v, i) => {
    if (v === null || !Number.isFinite(v)) {
      drawing = false;
      return;
    }
    const x = xAt(viewStart + i);
    const y = yOf(v);
    points.push({ x, y });
    if (drawing) ctx.lineTo(x, y);
    else {
      ctx.moveTo(x, y);
      drawing = true;
    }
  });
  ctx.stroke();
  ctx.restore();
  app.btc.points = points;
}

// Is the pointer within grabbing distance of the rendered BTC line?
function nearBtcLine(px, py) {
  const pts = app.btc.points;
  if (!app.btc.visible || !pts || pts.length < 2) return false;
  for (let i = 1; i < pts.length; i += 1) {
    const a = pts[i - 1];
    const b = pts[i];
    if (px >= a.x && px <= b.x) {
      const t = (px - a.x) / Math.max(b.x - a.x, 1e-6);
      const y = a.y + (b.y - a.y) * t;
      return Math.abs(py - y) <= 9;
    }
  }
  return false;
}

function drawMa(ctx, candles, key, color, viewStart, viewEnd, xAt, yAt) {
  ctx.strokeStyle = color;
  ctx.lineWidth = 1.35;
  ctx.beginPath();
  let active = false;
  for (let i = viewStart; i < viewEnd; i += 1) {
    const c = candles[i];
    const value = c[key];
    if (value === null || value === undefined) {
      active = false;
      continue;
    }
    const x = xAt(i);
    const y = yAt(Number(value));
    if (!active) {
      ctx.moveTo(x, y);
      active = true;
    } else {
      ctx.lineTo(x, y);
    }
  }
  ctx.stroke();
}

function drawTradeMarkers(ctx, trades, selected, indexByDay, viewStart, viewEnd, xAt, yAt) {
  trades.forEach((trade) => {
    const entryIndex = indexByDay.get(dayOf(trade.entry_time));
    if (entryIndex === undefined || trade.entry === null || trade.entry === undefined) return;
    if (entryIndex < viewStart || entryIndex >= viewEnd) return;
    const isSelected = selected && String(selected.trade_id) === String(trade.trade_id);
    const x = xAt(entryIndex);
    const y = yAt(Number(trade.entry));
    ctx.fillStyle = isSelected ? CHART.ma10 : CHART.down;
    ctx.beginPath();
    ctx.moveTo(x, y - 8);
    ctx.lineTo(x - 5, y + 2);
    ctx.lineTo(x + 5, y + 2);
    ctx.closePath();
    ctx.fill();
  });
  if (!selected) return;
  const exitIndex = indexByDay.get(dayOf(selected.exit_time));
  if (exitIndex !== undefined && selected.exit !== null && selected.exit !== undefined) {
    if (exitIndex < viewStart || exitIndex >= viewEnd) return;
    const x = xAt(exitIndex);
    const y = yAt(Number(selected.exit));
    ctx.strokeStyle = Number(selected.net_r || 0) >= 0 ? CHART.up : CHART.down;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(x, y, 5, 0, Math.PI * 2);
    ctx.stroke();
  }
}

function drawTradeVerticalLines(ctx, trades, selected, indexByDay, viewStart, viewEnd, layout, xAt) {
  const selectedId = selected ? String(selected.trade_id) : "";
  trades.forEach((trade) => {
    const isSelected = selectedId && String(trade.trade_id) === selectedId;
    drawEventLine(ctx, {
      index: indexByDay.get(dayOf(trade.entry_time)),
      viewStart,
      viewEnd,
      xAt,
      layout,
      color: CHART.down,
      label: "Entry",
      selected: isSelected,
    });
    const exitColor = Number(trade.net_r || 0) >= 0 ? CHART.up : CHART.down;
    drawEventLine(ctx, {
      index: indexByDay.get(dayOf(trade.exit_time)),
      viewStart,
      viewEnd,
      xAt,
      layout,
      color: exitColor,
      label: "Exit",
      selected: isSelected,
    });
  });
}

function drawEventLine(ctx, { index, viewStart, viewEnd, xAt, layout, color, label, selected }) {
  if (index === undefined || index < viewStart || index >= viewEnd) return;
  const x = xAt(index);
  ctx.save();
  ctx.strokeStyle = color;
  ctx.globalAlpha = selected ? 0.95 : 0.22;
  ctx.lineWidth = selected ? 1.4 : 1;
  ctx.setLineDash(selected ? [3, 5] : [2, 7]);
  ctx.beginPath();
  ctx.moveTo(x, layout.margin.top);
  ctx.lineTo(x, layout.dateY);
  ctx.stroke();
  ctx.setLineDash([]);
  if (selected) {
    ctx.globalAlpha = 1;
    ctx.fillStyle = color;
    ctx.font = CHART.font11;
    ctx.fillText(label, x + 5, layout.margin.top + (label === "Entry" ? 30 : 48));
  }
  ctx.restore();
}

function drawDateAxis(ctx, candles, viewStart, width, layout, xAt) {
  const y = layout.dateY;
  ctx.strokeStyle = CHART.grid;
  ctx.fillStyle = CHART.label;
  ctx.font = CHART.font11;
  ctx.beginPath();
  ctx.moveTo(layout.margin.left, y);
  ctx.lineTo(width - layout.margin.right, y);
  ctx.stroke();

  const desiredTicks = Math.max(4, Math.floor(layout.plotW / 115));
  const step = Math.max(1, Math.ceil(candles.length / desiredTicks));
  for (let local = 0; local < candles.length; local += step) {
    const globalIndex = viewStart + local;
    const x = xAt(globalIndex);
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(x, y + 5);
    ctx.stroke();
    ctx.fillText(formatAxisDate(candles[local].time), x - 24, y + 20);
  }
}

function drawMaStatusStrip(ctx, candles, viewStart, width, layout, xAt, xStep) {
  const rows = [
    {
      label: "C/10",
      valid: (c) => finite(c.close) && finite(c.ma10),
      test: (c) => Number(c.close) < Number(c.ma10),
      bear: CHART.bear,
      bull: CHART.bull,
    },
    {
      label: "10/20",
      valid: (c) => finite(c.ma10) && finite(c.ma20),
      test: (c) => Number(c.ma10) < Number(c.ma20),
      bear: CHART.bear,
      bull: CHART.bull,
    },
    {
      label: "20/50",
      valid: (c) => finite(c.ma20) && finite(c.ma50),
      test: (c) => Number(c.ma20) < Number(c.ma50),
      bear: CHART.bear,
      bull: CHART.bull,
    },
  ];
  const rowH = 14;
  const gap = 5;
  const startY = layout.stripY + 10;
  ctx.fillStyle = CHART.strip;
  ctx.fillRect(layout.margin.left, layout.stripY, layout.plotW, layout.maStripH - 8);
  ctx.strokeStyle = CHART.grid;
  ctx.strokeRect(layout.margin.left, layout.stripY, layout.plotW, layout.maStripH - 8);
  ctx.font = CHART.font11;

  rows.forEach((row, rowIndex) => {
    const y = startY + rowIndex * (rowH + gap);
    ctx.fillStyle = CHART.label;
    ctx.fillText(row.label, 14, y + 10);
    candles.forEach((c, local) => {
      if (!row.valid(c)) return;
      const bearish = row.test(c);
      const x = xAt(viewStart + local) - xStep * 0.5;
      ctx.fillStyle = bearish ? row.bear : row.bull;
      ctx.globalAlpha = 0.88;
      ctx.fillRect(x, y, Math.max(1, xStep + 0.5), rowH);
      ctx.globalAlpha = 1;
    });
  });

  const legendY = layout.stripY + layout.maStripH - 13;
  ctx.fillStyle = CHART.bear;
  ctx.fillRect(width - 166, legendY - 9, 11, 8);
  ctx.fillStyle = CHART.label;
  ctx.fillText("bear", width - 150, legendY);
  ctx.fillStyle = CHART.bull;
  ctx.fillRect(width - 108, legendY - 9, 11, 8);
  ctx.fillStyle = CHART.label;
  ctx.fillText("bull", width - 92, legendY);
}

function tradeTouchesView(trade, candles, viewStart, viewEnd) {
  const dates = [trade.signal_time, trade.entry_time, trade.exit_time, trade.partial_exit_time]
    .filter(Boolean)
    .map(dayOf);
  return dates.some((date) => {
    const index = candles.findIndex((c) => dayOf(c.time) === date);
    return index >= viewStart && index < viewEnd;
  });
}

function formatAxisDate(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return dayOf(value);
  const month = String(date.getUTCMonth() + 1).padStart(2, "0");
  const day = String(date.getUTCDate()).padStart(2, "0");
  return `${date.getUTCFullYear()}-${month}-${day}`;
}

function finite(value) {
  return value !== null && value !== undefined && Number.isFinite(Number(value));
}

function drawSelectedLevels(ctx, trade, width, margin, yAt) {
  const levels = [
    ["trigger", trade.trigger, "Trigger", CHART.down],
    ["entry", trade.entry, "Entry", CHART.down],
    ["stop", trade.stop, "Stop", CHART.ma10],
    ["target", trade.target || trade.partial_exit, "Target", CHART.ma20],
    ["exit", trade.exit, "Exit", Number(trade.net_r || 0) >= 0 ? CHART.up : CHART.down],
  ];
  ctx.font = CHART.font12;
  levels.forEach(([, value, label, color]) => {
    if (value === null || value === undefined || Number.isNaN(Number(value))) return;
    const y = yAt(Number(value));
    ctx.strokeStyle = color;
    ctx.fillStyle = color;
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    ctx.moveTo(margin.left, y);
    ctx.lineTo(width - margin.right, y);
    ctx.stroke();
    ctx.fillText(`${label} ${fmtPrice(value)}`, width - margin.right - 112, y - 5);
  });
}

init().catch((error) => {
  console.error(error);
  els.chartTitle.textContent = "UI error";
  els.selectedTrade.textContent = error.message;
});

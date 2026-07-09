const els = {
  chartViewButton: document.querySelector("#chartViewButton"),
  storyViewButton: document.querySelector("#storyViewButton"),
  evidenceViewButton: document.querySelector("#evidenceViewButton"),
  onchainViewButton: document.querySelector("#onchainViewButton"),
  screenerViewButton: document.querySelector("#screenerViewButton"),
  researchMenuButton: document.querySelector("#researchMenuButton"),
  researchMenu: document.querySelector("#researchMenu"),
  logoutButton: document.querySelector("#logoutButton"),
  chartView: document.querySelector("#chartView"),
  storyView: document.querySelector("#storyView"),
  evidenceView: document.querySelector("#evidenceView"),
  onchainView: document.querySelector("#onchainView"),
  screenerView: document.querySelector("#screenerView"),
  // The Charts-page selectors are the single source of truth now that the old
  // Strategy-page "Browse past trades" block has been removed; strategy/coin
  // alias them so the rest of the app keeps working unchanged.
  strategy: document.querySelector("#chartStrategySelect"),
  coin: document.querySelector("#chartCoinSelect"),
  day: document.querySelector("#dayInput"),
  calendarToggle: document.querySelector("#calendarToggle"),
  signalCalendar: document.querySelector("#signalCalendar"),
  calendarPrev: document.querySelector("#calendarPrev"),
  calendarNext: document.querySelector("#calendarNext"),
  calendarTitle: document.querySelector("#calendarTitle"),
  calendarGrid: document.querySelector("#calendarGrid"),
  combinedPnlCanvas: document.querySelector("#combinedPnlCanvas"),
  combinedPnlTrades: document.querySelector("#combinedPnlTrades"),
  combinedPnlTotal: document.querySelector("#combinedPnlTotal"),
  chartStrategy: document.querySelector("#chartStrategySelect"),
  chartCoin: document.querySelector("#chartCoinSelect"),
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
  onchainCoinForm: document.querySelector("#onchainCoinForm"),
  onchainCoin: document.querySelector("#onchainCoin"),
  onchainCoinList: document.querySelector("#onchainCoinList"),
  onchainChain: document.querySelector("#onchainChain"),
  onchainAddress: document.querySelector("#onchainAddress"),
  onchainRefresh: document.querySelector("#onchainRefresh"),
  onchainUnavailable: document.querySelector("#onchainUnavailable"),
  onchainUnavailableTitle: document.querySelector("#onchainUnavailableTitle"),
  onchainUnavailableCopy: document.querySelector("#onchainUnavailableCopy"),
  onchainContent: document.querySelector("#onchainContent"),
  onchainCards: document.querySelector("#onchainCards"),
  onchainTokenEmpty: document.querySelector("#onchainTokenEmpty"),
  onchainTokenEmptyTitle: document.querySelector("#onchainTokenEmptyTitle"),
  onchainTokenEmptyCopy: document.querySelector("#onchainTokenEmptyCopy"),
  onchainTokenContent: document.querySelector("#onchainTokenContent"),
  onchainTokenLogo: document.querySelector("#onchainTokenLogo"),
  onchainTokenChain: document.querySelector("#onchainTokenChain"),
  onchainTokenName: document.querySelector("#onchainTokenName"),
  onchainTokenSite: document.querySelector("#onchainTokenSite"),
  onchainTokenPrice: document.querySelector("#onchainTokenPrice"),
  onchainTokenChange: document.querySelector("#onchainTokenChange"),
  onchainTokenAge: document.querySelector("#onchainTokenAge"),
  onchainMarketCap: document.querySelector("#onchainMarketCap"),
  onchainVolume: document.querySelector("#onchainVolume"),
  onchainLiquidity: document.querySelector("#onchainLiquidity"),
  onchainHolderTotal: document.querySelector("#onchainHolderTotal"),
  onchainDistributionScore: document.querySelector("#onchainDistributionScore"),
  onchainHolderRead: document.querySelector("#onchainHolderRead"),
  onchainConcentration: document.querySelector("#onchainConcentration"),
  onchainIndicatorCount: document.querySelector("#onchainIndicatorCount"),
  onchainRiskIndicators: document.querySelector("#onchainRiskIndicators"),
  onchainHolderCanvas: document.querySelector("#onchainHolderCanvas"),
  onchainHolderCategories: document.querySelector("#onchainHolderCategories"),
  onchainHolderBehavior: document.querySelector("#onchainHolderBehavior"),
  onchainTopHolderCount: document.querySelector("#onchainTopHolderCount"),
  onchainTopHolderTable: document.querySelector("#onchainTopHolderTable"),
  onchainTone: document.querySelector("#onchainTone"),
  onchainReading: document.querySelector("#onchainReading"),
  onchainReadingDetail: document.querySelector("#onchainReadingDetail"),
  onchainNet: document.querySelector("#onchainNet"),
  onchainGross: document.querySelector("#onchainGross"),
  onchainWallets: document.querySelector("#onchainWallets"),
  onchainTrades: document.querySelector("#onchainTrades"),
  onchainFlowRange: document.querySelector("#onchainFlowRange"),
  onchainPriceRange: document.querySelector("#onchainPriceRange"),
  onchainFlowCanvas: document.querySelector("#onchainFlowCanvas"),
  onchainPriceCanvas: document.querySelector("#onchainPriceCanvas"),
  onchainDirectionBreakdown: document.querySelector("#onchainDirectionBreakdown"),
  onchainSideBreakdown: document.querySelector("#onchainSideBreakdown"),
  onchainActionBreakdown: document.querySelector("#onchainActionBreakdown"),
  onchainOrderBreakdown: document.querySelector("#onchainOrderBreakdown"),
  onchainWalletCount: document.querySelector("#onchainWalletCount"),
  onchainWalletTable: document.querySelector("#onchainWalletTable"),
  onchainTradeCount: document.querySelector("#onchainTradeCount"),
  onchainTradeTable: document.querySelector("#onchainTradeTable"),
  onchainBoundaryCopy: document.querySelector("#onchainBoundaryCopy"),
  strategyBreakdown: document.querySelector("#strategyBreakdown"),
  todayViewButton: document.querySelector("#todayViewButton"),
  todayView: document.querySelector("#todayView"),
  todayMeta: document.querySelector("#todayMeta"),
  todayRefresh: document.querySelector("#todayRefresh"),
  todayList: document.querySelector("#todayList"),
  todayCount: document.querySelector("#todayCount"),
  storyNav: document.querySelector("#storyNav"),
  storyContent: document.querySelector("#storyContent"),
  tradeTableTitle: document.querySelector("#tradeTableTitle"),
  tradeHead: document.querySelector("#tradeHead"),
  detailTitle: document.querySelector("#detailTitle"),
  evidenceMeta: document.querySelector("#evidenceMeta"),
  evidenceRefresh: document.querySelector("#evidenceRefresh"),
  evidenceUnavailable: document.querySelector("#evidenceUnavailable"),
  evidenceUnavailableTitle: document.querySelector("#evidenceUnavailableTitle"),
  evidenceUnavailableCopy: document.querySelector("#evidenceUnavailableCopy"),
  evidenceContent: document.querySelector("#evidenceContent"),
  evidenceCoinTabs: document.querySelector("#evidenceCoinTabs"),
  chartCoinTabs: document.querySelector("#chartCoinTabs"),
  evidenceModules: document.querySelector("#evidenceModules"),
  chartEmpty: document.querySelector("#chartEmpty"),
  chartEmptyTitle: document.querySelector("#chartEmptyTitle"),
  chartEmptyCopy: document.querySelector("#chartEmptyCopy"),
  chartEmptyScreener: document.querySelector("#chartEmptyScreener"),
  shortcutHelp: document.querySelector("#shortcutHelp"),
  shortcutHelpClose: document.querySelector("#shortcutHelpClose"),
  positioningViewButton: document.querySelector("#positioningViewButton"),
  positioningView: document.querySelector("#positioningView"),
  positioningMeta: document.querySelector("#positioningMeta"),
  positioningRunRank: document.querySelector("#positioningRunRank"),
  positioningRunFlow: document.querySelector("#positioningRunFlow"),
  positioningTabs: document.querySelector("#positioningTabs"),
  positioningUnavailable: document.querySelector("#positioningUnavailable"),
  positioningUnavailableTitle: document.querySelector("#positioningUnavailableTitle"),
  positioningUnavailableCopy: document.querySelector("#positioningUnavailableCopy"),
  positioningRankingsPane: document.querySelector("#positioningRankingsPane"),
  positioningMapPane: document.querySelector("#positioningMapPane"),
  positioningFlowPane: document.querySelector("#positioningFlowPane"),
  positioningCalPane: document.querySelector("#positioningCalPane"),
  positioningRankTable: document.querySelector("#positioningRankTable"),
  positioningRankCount: document.querySelector("#positioningRankCount"),
  positioningRegime: document.querySelector("#positioningRegime"),
  positioningFactors: document.querySelector("#positioningFactors"),
  positioningMapCoin: document.querySelector("#positioningMapCoin"),
  positioningMapChip: document.querySelector("#positioningMapChip"),
  positioningPriceTitle: document.querySelector("#positioningPriceTitle"),
  positioningPriceCanvas: document.querySelector("#positioningPriceCanvas"),
  positioningPriceLegend: document.querySelector("#positioningPriceLegend"),
  positioningFuelCanvas: document.querySelector("#positioningFuelCanvas"),
  positioningFuelLegend: document.querySelector("#positioningFuelLegend"),
  positioningWallsTitle: document.querySelector("#positioningWallsTitle"),
  positioningWallsCanvas: document.querySelector("#positioningWallsCanvas"),
  positioningWallsLegend: document.querySelector("#positioningWallsLegend"),
  positioningReadouts: document.querySelector("#positioningReadouts"),
  positioningFlowCoin: document.querySelector("#positioningFlowCoin"),
  positioningFlowChip: document.querySelector("#positioningFlowChip"),
  positioningCascadeTitle: document.querySelector("#positioningCascadeTitle"),
  positioningCascadeCanvas: document.querySelector("#positioningCascadeCanvas"),
  positioningCascadeLegend: document.querySelector("#positioningCascadeLegend"),
  positioningSweepTable: document.querySelector("#positioningSweepTable"),
  positioningContagionTable: document.querySelector("#positioningContagionTable"),
  positioningCalibration: document.querySelector("#positioningCalibration"),
  todayPositioning: document.querySelector("#todayPositioning"),
  todayPositioningOpen: document.querySelector("#todayPositioningOpen"),
  positioningTooltip: document.querySelector("#positioningTooltip"),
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
  storySpy: null,
  pnlLoaded: false,
  todaySig: null,
  todayCoins: [],
  pnlData: {},
  combinedEquity: [],
  strategyPnlCanvas: {},
  todayTimer: null,
  evidenceRefreshTimer: null,
  evidenceAutoRefreshAt: 0,
  evidencePassiveRefreshAt: 0,
  view: "today",
  applyingHash: false,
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
  onchainLoaded: false,
  onchainData: null,
  onchainRequest: 0,
  onchainMetric: "token_amount",
  onchainCardMetrics: {},
  onchainCardScale: {},
  onchainCardPrice: {},
  onchainCardCohorts: {},
  positioningPane: "map",
  positioningRankings: null,
  positioningMap: null,
  positioningMapCoin: "",
  positioningMapZoom: null,
  positioningMapDrag: null,
  positioningFlow: null,
  positioningFlowCoin: "",
  positioningCalibration: null,
  positioningRequest: 0,
  positioningRefreshTimer: null,
};

const CHART = {};
const CHART_STATUS_ROW_H = 14;
const CHART_STATUS_ROW_GAP = 5;
const CHART_STATUS_TOP_PAD = 12;
const CHART_STATUS_BOTTOM_PAD = 24;
const EVIDENCE_PASSIVE_REFRESH_COOLDOWN_MS = 5 * 60 * 1000;

function loadPalette() {
  const cs = getComputedStyle(document.documentElement);
  const v = (name, fallback) => {
    const value = cs.getPropertyValue(name).trim();
    return value || fallback;
  };
  Object.assign(CHART, {
    bg: v("--chart-bg", "oklch(17% 0.013 50)"),
    panel: v("--panel", "oklch(19% 0.013 50)"),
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
    font10: '10px "Schibsted Grotesk", system-ui, sans-serif',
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
    if (error.name === "AbortError") throw new Error("Request timed out");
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
  if (!summary || !summary.ev_sample_size) return "No trades yet, so EV is undefined.";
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
  renderStrategyMetrics();
  // When the hash names a specific chart/evidence selection, its route handler
  // runs loadStrategy itself — skip the default load to avoid loading twice.
  const initialHash = window.location.hash;
  const hashLoadsStrategy = initialHash.startsWith("#chart/") || initialHash.startsWith("#evidence/");
  if (!hashLoadsStrategy) {
    await loadStrategy({ coin: "ALL", day: new Date().toISOString().slice(0, 10) });
  }
  bindEvents();
  bindScreenerHelp();
  bindChartEvents();
  bindPressureMapEvents();
  new ResizeObserver(() => drawChart()).observe(els.chart.parentElement);
  // Card width changes (viewport resize) change how sections wrap, so re-fit.
  if (els.todayList) {
    new ResizeObserver(() => {
      if (app.view === "today") fitCandSections();
    }).observe(els.todayList);
  }
  if (els.storyView) {
    new ResizeObserver(() => {
      if (app.view === "story") {
        drawCombinedPnl();
        drawStrategyPnls();
        fitStrategyCards();
      }
    }).observe(els.storyView);
  }
  if (els.pressureMapCanvas) {
    new ResizeObserver(() => drawPressureMap()).observe(els.pressureMapCanvas.parentElement);
  }
  if (els.onchainCards) {
    new ResizeObserver(() => {
      if (app.view === "onchain") drawOnchainCharts();
    }).observe(els.onchainCards);
  }
  if (els.positioningView) {
    new ResizeObserver(() => {
      if (app.view === "positioning") drawPositioningCharts();
    }).observe(els.positioningView);
  }
  const restored = await applyHashRoute();
  if (!restored) await setView("today");
  syncHash(true);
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
  // The Charts view carries a mirrored strategy dropdown so the instrument can
  // be changed from either page; keep its options identical.
  if (els.chartStrategy) els.chartStrategy.innerHTML = els.strategy.innerHTML;
  syncSelectors();
}

// app.strategy / app.coin are the source of truth; reflect them into every
// matching <select> (Strategy page + Charts page) without firing change events.
function syncSelectors() {
  [els.strategy, els.chartStrategy].forEach((sel) => {
    if (sel && [...sel.options].some((o) => o.value === app.strategy)) sel.value = app.strategy;
  });
  [els.coin, els.chartCoin].forEach((sel) => {
    if (sel && [...sel.options].some((o) => o.value === app.coin)) sel.value = app.coin;
  });
}

async function onStrategyChange(value) {
  app.strategy = value;
  app.tradeId = "";
  syncSelectors();
  await loadStrategy();
}

async function onCoinChange(value) {
  app.coin = value;
  app.tradeId = "";
  syncSelectors();
  await loadChart();
  if (app.view === "evidence") await loadEvidence();
}

function bindEvents() {
  els.todayViewButton.addEventListener("click", () => setView("today"));
  els.storyViewButton.addEventListener("click", () => setView("story"));
  els.todayRefresh?.addEventListener("click", () => loadToday(true));
  els.chartViewButton.addEventListener("click", () => openChartView());
  els.evidenceViewButton.addEventListener("click", () => openEvidenceView());
  els.onchainViewButton?.addEventListener("click", () => setView("onchain"));
  els.positioningViewButton?.addEventListener("click", () => setView("positioning"));
  els.positioningTabs?.addEventListener("click", (event) => {
    const button = event.target.closest("[data-pane]");
    if (button) setPositioningPane(button.dataset.pane);
  });
  els.positioningRunRank?.addEventListener("click", () => runPositioningRefresh("rank"));
  els.positioningRunFlow?.addEventListener("click", () => runPositioningRefresh("flow"));
  els.todayPositioningOpen?.addEventListener("click", () => setView("positioning"));
  els.positioningMapCoin?.addEventListener("change", () => {
    app.positioningMapCoin = els.positioningMapCoin.value;
    loadPositioningMap();
  });
  els.positioningFlowCoin?.addEventListener("change", () => {
    app.positioningFlowCoin = els.positioningFlowCoin.value;
    loadPositioningFlow();
  });
  els.evidenceRefresh?.addEventListener("click", () => refreshEvidence(true));
  els.screenerViewButton.addEventListener("click", () => setView("screener"));
  els.screenerRefresh?.addEventListener("click", () => loadScreener(true));
  els.onchainRefresh?.addEventListener("click", () => loadOnchain(true));
  els.researchMenuButton?.addEventListener("click", () => toggleResearchMenu());
  document.addEventListener("click", (event) => {
    if (!els.researchMenu || !els.researchMenuButton) return;
    if (els.researchMenu.hidden) return;
    if (event.target.closest(".view-menu")) return;
    closeResearchMenu();
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") closeResearchMenu();
  });
  els.logoutButton?.addEventListener("click", logout);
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
  els.chartStrategy?.addEventListener("change", () => onStrategyChange(els.chartStrategy.value));
  els.chartCoin?.addEventListener("change", () => onCoinChange(els.chartCoin.value));
  els.day.addEventListener("change", async () => {
    app.calendarMonth = monthOf(els.day.value || app.calendarMonth);
    renderSignalCalendar();
    await loadDay(els.day.value);
  });
  els.day.addEventListener("focus", () => showCalendar(true));
  els.calendarToggle.addEventListener("click", () => showCalendar(els.signalCalendar.hidden));
  els.calendarPrev.addEventListener("click", () => shiftCalendarMonth(-1));
  els.calendarNext.addEventListener("click", () => shiftCalendarMonth(1));
  els.chartEmptyScreener?.addEventListener("click", () => {
    if (app.coin && app.coin !== "ALL") openScreenerForCoin(app.coin);
    else setView("screener");
  });
  els.shortcutHelpClose?.addEventListener("click", () => toggleShortcutHelp(false));
  els.shortcutHelp?.addEventListener("click", (event) => {
    if (event.target === els.shortcutHelp) toggleShortcutHelp(false);
  });
  document.addEventListener("keydown", handleGlobalShortcuts);
  window.addEventListener("popstate", async () => {
    const restored = await applyHashRoute();
    if (!restored) {
      app.applyingHash = true;
      try {
        await setView("today");
      } finally {
        app.applyingHash = false;
      }
    }
  });
}

/* ---------- Keyboard shortcuts ---------- */
const VIEW_SHORTCUTS = { 1: "today", 2: "story", 3: "chart", 4: "evidence", 5: "screener", 6: "onchain", 7: "positioning" };

function toggleShortcutHelp(force) {
  if (!els.shortcutHelp) return;
  const show = force !== undefined ? force : els.shortcutHelp.hidden;
  els.shortcutHelp.hidden = !show;
}

function isTypingTarget(target) {
  if (!target || !target.tagName) return false;
  const tag = target.tagName;
  return tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || target.isContentEditable;
}

// Step through today's ranked setups without touching the mouse; wraps at the ends.
async function cycleTodayCoin(step) {
  const coins = app.todayCoins || [];
  if (!coins.length) return;
  const index = coins.indexOf(app.coin);
  const next = coins[(index + step + coins.length) % coins.length];
  if (app.view === "evidence") await openEvidenceForCoin(next);
  else await openChartForCoin(next);
}

function handleGlobalShortcuts(event) {
  if (event.metaKey || event.ctrlKey || event.altKey) return;
  if (isTypingTarget(event.target)) return;
  if (event.key === "?") {
    event.preventDefault();
    toggleShortcutHelp();
    return;
  }
  if (event.key === "Escape") {
    toggleShortcutHelp(false);
    return;
  }
  const view = VIEW_SHORTCUTS[event.key];
  if (view) {
    event.preventDefault();
    if (view === "chart") openChartView();
    else if (view === "evidence") openEvidenceView();
    else setView(view);
    return;
  }
  if (event.key === "/" && app.view === "screener" && els.pressureSearch) {
    event.preventDefault();
    els.pressureSearch.focus();
    return;
  }
  const key = event.key.toLowerCase();
  if ((key === "j" || key === "k") && (app.view === "chart" || app.view === "evidence")) {
    event.preventDefault();
    cycleTodayCoin(key === "j" ? 1 : -1);
  }
}

function closeResearchMenu() {
  if (!els.researchMenu || !els.researchMenuButton) return;
  els.researchMenu.hidden = true;
  els.researchMenuButton.setAttribute("aria-expanded", "false");
}

function toggleResearchMenu() {
  if (!els.researchMenu || !els.researchMenuButton) return;
  const open = els.researchMenu.hidden;
  els.researchMenu.hidden = !open;
  els.researchMenuButton.setAttribute("aria-expanded", String(open));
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

  // Native title elements have their title stashed while the popover is up so the
  // OS tooltip never fires; restore it when we're done with that element.
  const restoreNative = (anchor) => {
    if (anchor && anchor.dataset && anchor.dataset.nativeTitle !== undefined) {
      anchor.setAttribute("title", anchor.dataset.nativeTitle);
      delete anchor.dataset.nativeTitle;
    }
  };

  const show = (anchor) => {
    if (activeAnchor && activeAnchor !== anchor) restoreNative(activeAnchor);
    activeAnchor = anchor;
    let title;
    let body;
    if (anchor.hasAttribute("data-screener-help")) {
      title = anchor.dataset.screenerHelpTitle || anchor.textContent.trim();
      body = anchor.dataset.screenerHelp || "";
    } else {
      // Plain title="" element: adopt it into the house tooltip.
      const native = anchor.getAttribute("title");
      if (!native) { activeAnchor = null; return; }
      anchor.dataset.nativeTitle = native;
      anchor.removeAttribute("title");
      title = anchor.dataset.screenerHelpTitle || "";
      body = native;
    }
    if (!body) { activeAnchor = null; return; }
    popover.innerHTML = "";
    if (title) {
      const titleEl = document.createElement("div");
      titleEl.className = "screener-help-title";
      titleEl.textContent = title;
      popover.appendChild(titleEl);
    }
    const bodyEl = document.createElement("div");
    bodyEl.className = "screener-help-body";
    bodyEl.textContent = body;
    popover.appendChild(bodyEl);
    popover.hidden = false;
    position(anchor);
  };

  const hide = () => {
    restoreNative(activeAnchor);
    activeAnchor = null;
    popover.hidden = true;
  };

  const anchorFrom = (event) =>
    event.target && event.target.closest ? event.target.closest("[data-screener-help], [title]") : null;

  document.addEventListener("pointerover", (event) => {
    const anchor = anchorFrom(event);
    if (anchor && anchor !== activeAnchor) show(anchor);
  });
  document.addEventListener("pointerout", (event) => {
    // Hide off the tracked anchor, not a re-query: a native title is stripped
    // while shown, so it would no longer match [title]. Keep showing only while
    // the pointer stays inside the active anchor (moving onto a child).
    if (activeAnchor && !activeAnchor.contains(event.relatedTarget)) hide();
  });
  document.addEventListener("focusin", (event) => {
    const anchor = anchorFrom(event);
    if (anchor) show(anchor);
    else if (activeAnchor) hide();
  });
  document.addEventListener("focusout", () => {
    if (activeAnchor) hide();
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

/* ---------- Hash routing ---------- */
// The URL hash mirrors the active view (and, for charts/evidence, the current
// selection) so refresh restores the working state and the browser back button
// walks between views instead of leaving the terminal.
const HASH_VIEWS = ["today", "story", "chart", "evidence", "screener", "onchain", "positioning"];

function hashForState() {
  if (app.view === "chart" && app.coin) {
    const parts = ["chart", encodeURIComponent(app.coin), encodeURIComponent(app.strategy || "")];
    const day = els.day?.value || "";
    if (day) parts.push(day);
    return `#${parts.join("/")}`;
  }
  if (app.view === "evidence" && app.coin && app.coin !== "ALL") {
    return `#evidence/${encodeURIComponent(app.coin)}`;
  }
  if (app.view === "positioning" && app.positioningPane !== "map") {
    return `#positioning/${app.positioningPane}`;
  }
  return `#${app.view}`;
}

// View changes push a history entry; selection changes within a view replace it.
function syncHash(replace = false) {
  if (app.applyingHash) return;
  const target = hashForState();
  if (window.location.hash === target) return;
  if (replace) window.history.replaceState(null, "", target);
  else window.history.pushState(null, "", target);
}

// Restore view + selection from the location hash. Returns false when the hash
// doesn't name a view, so callers can fall back to the default landing view.
async function applyHashRoute() {
  const raw = window.location.hash.replace(/^#/, "");
  if (!raw) return false;
  const segments = raw.split("/").map((part) => {
    try { return decodeURIComponent(part); } catch (_) { return part; }
  });
  const view = segments[0];
  if (!HASH_VIEWS.includes(view)) return false;
  app.applyingHash = true;
  try {
    if (view === "chart" && segments[1]) {
      const [, coin, strategy, day] = segments;
      if (strategy && app.strategies.some((item) => item.id === strategy)) app.strategy = strategy;
      app.tradeId = "";
      syncSelectors();
      await loadStrategy({ coin, day: day || undefined });
      await setView("chart");
    } else if (view === "evidence" && segments[1]) {
      await openEvidenceForCoin(segments[1]);
    } else if (view === "positioning" && segments[1] && positioningPaneHosts()[segments[1]]) {
      setPositioningPane(segments[1]);
      await setView("positioning");
    } else {
      await setView(view);
    }
  } finally {
    app.applyingHash = false;
  }
  return true;
}

async function setView(view) {
  app.view = view;
  els.todayView.hidden = view !== "today";
  els.storyView.hidden = view !== "story";
  els.chartView.hidden = view !== "chart";
  els.evidenceView.hidden = view !== "evidence";
  els.onchainView.hidden = view !== "onchain";
  els.screenerView.hidden = view !== "screener";
  if (els.positioningView) els.positioningView.hidden = view !== "positioning";
  [
    [els.todayViewButton, "today"],
    [els.storyViewButton, "story"],
    [els.chartViewButton, "chart"],
    [els.evidenceViewButton, "evidence"],
    [els.onchainViewButton, "onchain"],
    [els.positioningViewButton, "positioning"],
    [els.screenerViewButton, "screener"],
  ].forEach(([button, name]) => {
    if (!button) return;
    button.classList.toggle("active", view === name);
    if (view === name) button.setAttribute("aria-current", "page");
    else button.removeAttribute("aria-current");
  });
  els.researchMenuButton?.classList.toggle(
    "active",
    view === "evidence" || view === "screener" || view === "onchain" || view === "positioning"
  );
  closeResearchMenu();
  if (view === "story") {
    if (!app.storyLoaded) await loadStrategyStory();
    if (!app.pnlLoaded) {
      app.pnlLoaded = true;
      await Promise.all([loadCombinedPnl(), loadStrategyPnls()]);
    } else {
      drawCombinedPnl();
      drawStrategyPnls();
    }
    fitStrategyCards();
  }
  if (view === "screener" && !app.screenerLoaded) await loadScreener();
  if (view === "evidence") await loadEvidence();
  if (view === "onchain") {
    if (!app.onchainLoaded || !app.onchainData) {
      await loadOnchain(false);
    } else {
      drawOnchainCharts();
    }
  }
  if (view === "positioning") await loadPositioningPane();
  if (view === "chart") {
    renderChartCoinTabs();
    drawChart();
  }
  if (view === "screener") drawPressureMap();
  // Sections can't be measured while the view is hidden; re-fit once it shows.
  if (view === "today") fitCandSections();
  syncHash();
}

/* ---------- Strategy: curated Markdown narrative ---------- */
// Numbers in the narrative (counts, %, R multiples, profit factors, dates) are
// pulled out and emphasised so the evidence reads at a glance.
// A number plus any logical unit attached to it, so "10MA", "90-day", "20-day",
// "3 bars" etc. highlight as one whole token rather than just the digits.
const STORY_NUMBER = /[+-]?\d[\d,]*(?:\.\d+)?(?:-\d+)*(?:%|R)?(?:[-\s]?(?:MA|days?|bars?|periods?|weeks?|months?|candles?|sessions?)\b)?/g;

function appendStoryText(parent, text) {
  let cursor = 0;
  for (const match of String(text).matchAll(STORY_NUMBER)) {
    if (match.index > cursor) parent.appendChild(document.createTextNode(text.slice(cursor, match.index)));
    const num = document.createElement("span");
    num.className = "story-num";
    num.textContent = match[0];
    parent.appendChild(num);
    cursor = match.index + match[0].length;
  }
  if (cursor < text.length) parent.appendChild(document.createTextNode(text.slice(cursor)));
}

function appendStoryInline(parent, text) {
  const pattern = /(\*\*[^*]+\*\*|`[^`]+`)/g;
  let cursor = 0;
  for (const match of String(text).matchAll(pattern)) {
    if (match.index > cursor) appendStoryText(parent, text.slice(cursor, match.index));
    const token = match[0];
    const element = document.createElement(token.startsWith("**") ? "strong" : "code");
    element.textContent = token.startsWith("**") ? token.slice(2, -2) : token.slice(1, -1);
    parent.appendChild(element);
    cursor = match.index + token.length;
  }
  if (cursor < text.length) appendStoryText(parent, text.slice(cursor));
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
  let revealIndex = 0;
  const closeList = () => {
    list = null;
    listType = "";
  };
  // Stagger the narrative blocks in as they render. Cap the delay so the
  // article below the fold doesn't lag behind the reader.
  const reveal = (el) => {
    el.classList.add("story-reveal");
    el.style.animationDelay = `${Math.min(revealIndex, 10) * 45}ms`;
    revealIndex += 1;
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
      reveal(heading);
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
      reveal(quote);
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
        reveal(list);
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
    reveal(paragraph);
  });

  setupStoryScrollSpy();
}

// Highlight the section the reader is currently in within the contents nav.
function setupStoryScrollSpy() {
  if (app.storySpy) {
    app.storySpy.disconnect();
    app.storySpy = null;
  }
  const links = Array.from(els.storyNav.querySelectorAll("a"));
  const headings = Array.from(els.storyContent.querySelectorAll("h2"));
  if (!links.length || !headings.length || !("IntersectionObserver" in window)) {
    return;
  }

  const visible = new Set();
  const refresh = () => {
    let activeId = headings.find((h) => visible.has(h.id))?.id || null;
    links.forEach((link) => {
      const id = link.getAttribute("href").slice(1);
      link.classList.toggle("is-active", id === activeId);
    });
  };

  app.storySpy = new IntersectionObserver(
    (entries) => {
      for (const entry of entries) {
        if (entry.isIntersecting) visible.add(entry.target.id);
        else visible.delete(entry.target.id);
      }
      refresh();
    },
    // The document is the scroller, so observe against the viewport. The top
    // offset clears the sticky bar; the bottom margin keeps the active section
    // to the upper third of the reading column.
    { root: null, rootMargin: "-112px 0px -65% 0px", threshold: 0 }
  );
  headings.forEach((heading) => app.storySpy.observe(heading));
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
  return Array.isArray(value)
    ? value.filter(Boolean).map((item) => {
      const text = String(item);
      return text.endsWith("_smart_money") ? "smart_money_snapshot" : text;
    })
    : [];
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

function evidenceHasPublishedRead(rating) {
  if (!rating || rating.status !== "available") return false;
  const probability = evidenceNumber(rating.failure_probability);
  if (probability === null || probability < 0 || probability > 1) return false;
  const mode = String(rating.probability_mode || "");
  if (!["evidence_adjusted", "base_only"].includes(mode)) return false;
  return Array.isArray(rating.findings) && rating.findings.length > 0;
}

// A rating that is not a calibrated/published read but still carries module
// findings worth showing. The engine fail-closes to this "provisional" shape
// when no released production calibration exists: the checks, verdicts and
// summaries are real research, they just don't yield a live probability.
function evidenceHasProvisionalFindings(rating) {
  return !!rating
    && typeof rating === "object"
    && Array.isArray(rating.findings)
    && rating.findings.length > 0;
}

function setEvidenceUnavailable(title, copy, meta = "Evidence unavailable", state = "static") {
  els.evidenceMeta.textContent = meta;
  els.evidenceContent.hidden = true;
  els.evidenceUnavailable.hidden = false;
  els.evidenceUnavailable.dataset.state = state;
  els.evidenceUnavailableTitle.textContent = title;
  els.evidenceUnavailableCopy.textContent = copy;
}

// Transient placeholder shown only for the fraction of a second between opening
// the tab and the persisted read arriving. NOT tied to the collector — the empty
// state below is what shows when there is genuinely nothing to read.
function renderEvidenceLoading() {
  setEvidenceUnavailable(
    "Loading evidence…",
    "Reading the persisted module records for this coin.",
    "Loading evidence",
    "building"
  );
}

// Terminal empty state: no module reads are persisted for this coin. Static (no
// spinner) and self-contained — it never polls or re-triggers a collection.
function renderEvidenceEmpty(rating) {
  const coin = app.coin || rating?.subject || "this coin";
  setEvidenceUnavailable(
    "No complete module reads yet",
    `No module has returned a complete read for ${coin}. Modules still collecting or missing their data are not shown until the next production refresh completes.`,
    "No module reads",
    "static"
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
  return parts.join(" · ") || "Evidence refresh pending";
}

function renderEvidenceRefreshStatus(payload) {
  if (!els.evidenceRefresh) return;
  const refreshing = !!payload?.refreshing;
  els.evidenceRefresh.disabled = refreshing;
  els.evidenceRefresh.textContent = refreshing
      ? "Refreshing evidence…"
      : payload?.computed_at
        ? `Evidence ${fmtClock(payload.computed_at)}`
        : "Evidence pending";
  els.evidenceRefresh.title = evidenceRefreshSummary(payload);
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
  if (!force) {
    const now = Date.now();
    if (now - app.evidencePassiveRefreshAt < EVIDENCE_PASSIVE_REFRESH_COOLDOWN_MS) return;
    app.evidencePassiveRefreshAt = now;
    try {
      const status = await api("/api/evidence/refresh/status");
      renderEvidenceRefreshStatus(status);
      scheduleEvidenceRefreshPoll(status);
    } catch (_) {
      /* keep last known refresh status */
    }
    return;
  }
  if (els.evidenceRefresh) {
    els.evidenceRefresh.disabled = true;
    els.evidenceRefresh.textContent = "Refreshing evidence…";
  }
  try {
    const payload = await api("/api/evidence/refresh", { force: "1" });
    renderEvidenceRefreshStatus(payload);
    scheduleEvidenceRefreshPoll(payload);
    if (!payload.refreshing && app.view === "evidence") await loadEvidence();
  } catch (error) {
    if (!els.evidenceRefresh) return;
    els.evidenceRefresh.disabled = false;
    els.evidenceRefresh.textContent = "Evidence pending";
    els.evidenceRefresh.title = `Evidence refresh failed: ${error.message}`;
  }
}

// Tabs across the top of the Evidence view — one per coin in today's scan — so
// the reader can move between setups without returning to the Today page.
function renderEvidenceCoinTabs() {
  const host = els.evidenceCoinTabs;
  if (!host) return;
  const coins = app.todayCoins || [];
  host.closest(".workbench")?.classList.toggle("has-coin-tabs", Boolean(coins.length));
  host.innerHTML = "";
  if (!coins.length) {
    host.hidden = true;
    return;
  }
  host.hidden = false;
  const label = document.createElement("span");
  label.className = "evidence-coin-tabs-label";
  label.textContent = "Today's potential setups:";
  host.appendChild(label);
  coins.forEach((coin) => {
    const tab = document.createElement("button");
    tab.type = "button";
    tab.className = "evidence-coin-tab";
    tab.textContent = coin;
    if (coin === app.coin) tab.classList.add("is-active");
    tab.addEventListener("click", () => {
      if (coin !== app.coin) openEvidenceForCoin(coin);
    });
    host.appendChild(tab);
  });
}

// The same per-coin tab strip on the Charts view — one tab per coin in today's
// scan — so the reader can switch instruments without leaving the chart.
function renderChartCoinTabs() {
  const host = els.chartCoinTabs;
  if (!host) return;
  const coins = app.todayCoins || [];
  host.closest(".workbench")?.classList.toggle("has-coin-tabs", Boolean(coins.length));
  host.innerHTML = "";
  if (!coins.length) {
    host.hidden = true;
    return;
  }
  host.hidden = false;
  const label = document.createElement("span");
  label.className = "evidence-coin-tabs-label";
  label.textContent = "Today's potential setups:";
  host.appendChild(label);
  coins.forEach((coin) => {
    const tab = document.createElement("button");
    tab.type = "button";
    tab.className = "evidence-coin-tab";
    tab.textContent = coin;
    if (coin === app.coin) tab.classList.add("is-active");
    tab.addEventListener("click", () => {
      if (coin !== app.coin) openChartForCoin(coin);
    });
    host.appendChild(tab);
  });
}

async function loadEvidence() {
  const request = ++app.evidenceRequest;
  renderEvidenceCoinTabs();
  renderEvidenceLoading();
  try {
    const [payload, refreshStatus] = await Promise.all([
      api("/api/evidence", { strategy: app.strategy, coin: app.coin }),
      api("/api/evidence/refresh/status").catch(() => null),
    ]);
    if (request !== app.evidenceRequest) return;
    if (refreshStatus) renderEvidenceRefreshStatus(refreshStatus);
    const rating = evidenceRatingFrom(payload);
    // Deterministic: show whatever module reads are persisted right now. The
    // engine never publishes a probability, so a "published" read and a
    // "provisional" read render identically — as descriptive context.
    if (evidenceHasPublishedRead(rating) || evidenceHasProvisionalFindings(rating)) {
      renderEvidence(rating);
      return;
    }
    // No module reads for this coin. Terminal, honest empty state — never a
    // spinner tied to the collector's `refreshing` flag, never an auto-triggered
    // rebuild (that self-perpetuating loop was the old bug), and no "refresh
    // needed" nag (staleness is shown via the timestamp, not hidden reads).
    renderEvidenceEmpty(rating);
  } catch (error) {
    if (request !== app.evidenceRequest) return;
    const message = error?.message || "The evidence service did not return a rating.";
    const absent = /404|not found|no persisted/i.test(message);
    setEvidenceUnavailable(
      absent ? "No module reads recorded yet" : "Evidence ledger is unavailable",
      absent
        ? `No evidence modules have been persisted for ${app.coin || "this coin"} yet. The daily production refresh collects them automatically.`
        : "The saved evidence record could not be read. Chart research and setup detection remain unchanged.",
      absent ? "No module reads" : "Evidence service unavailable"
    );
  }
}

// Whether the reader has asked the OS to keep motion calm. Checked live so a
// mid-session preference change is honored on the next reading.
function prefersReducedMotion() {
  return !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
}

// Count a number up to its target along the page's ease-out-quart curve, like a
// gauge needle settling. `format` turns the running value into the shown string.
// Reduced-motion (or a missing target) jumps straight to the final frame. A
// per-element generation token cancels any earlier count-up still in flight so
// rapid re-renders never leave two animations fighting over the same node.
function animateCountUp(el, to, format, duration = 640) {
  if (!el) return;
  const gen = String((Number(el.dataset.countGen) || 0) + 1);
  el.dataset.countGen = gen;
  if (to === null || Number.isNaN(to) || prefersReducedMotion()) {
    el.textContent = format(to);
    return;
  }
  const start = performance.now();
  const ease = (t) => 1 - Math.pow(1 - t, 4);
  const tick = (now) => {
    if (el.dataset.countGen !== gen) return;
    const p = Math.min(1, (now - start) / duration);
    el.textContent = format(to * ease(p));
    if (p < 1) requestAnimationFrame(tick);
    else el.textContent = format(to);
  };
  requestAnimationFrame(tick);
}

// Descriptive-only evidence view. The engine never publishes a releasable
// failure probability, so we deliberately show no probability/verdict/LLR — those
// would be false precision. We show only the module reads that came back COMPLETE
// (status "available"). A module still "partial"/"unavailable" after every
// collection cycle is data we couldn't get; per the product decision it is
// dropped entirely rather than shown as a half-empty card.
function renderEvidence(rating) {
  const allFindings = Array.isArray(rating.findings) ? rating.findings : [];
  const findings = allFindings.filter((f) => String(f.status || "").toLowerCase() === "available");
  const subject = rating.subject || app.coin || "Selected instrument";
  if (!findings.length) {
    renderEvidenceEmpty(rating);
    return;
  }
  const evaluatedAt = evidenceTimestamp(rating.evaluated_at);
  els.evidenceUnavailable.hidden = true;
  els.evidenceContent.hidden = false;
  els.evidenceMeta.textContent = [subject, evaluatedAt].filter(Boolean).join(" · ") || "Persisted evidence";
  renderEvidenceModules(findings);
}

// Short, human module name — drop the redundant "Hyperliquid " prefix that every
// perp module carries so the card titles read cleanly.
function evidenceModuleTitle(finding) {
  const name = finding.module_name || evidenceLabel(finding.module_id, "Module");
  return name.replace(/^Hyperliquid\s+/i, "");
}

function appendEvidenceSignalGroup(parent, title, items, tone) {
  const group = document.createElement("section");
  group.className = "evidence-signal-group";
  group.dataset.tone = tone;
  const heading = document.createElement("h4");
  heading.textContent = title;
  const list = document.createElement("ul");
  items.forEach((item) => {
    const row = document.createElement("li");
    row.textContent = item;
    list.appendChild(row);
  });
  group.append(heading, list);
  parent.appendChild(group);
}

// One clean card per complete module read: the plain-English summary as the
// headline, then the supporting and counter signals (drivers / contradictions).
// No status/calibration/reliability/sample facts and no raw metric dump — those
// are uniformly empty or machine-only; the real numbers already live in the
// signal lines ("$11,089 net Smart Money buying", "Up-market participation -2.99%").
function renderEvidenceModules(findings) {
  els.evidenceModules.innerHTML = "";
  if (!findings.length) {
    const empty = document.createElement("p");
    empty.className = "evidence-modules-empty";
    empty.textContent = "No complete module reads for this coin.";
    els.evidenceModules.appendChild(empty);
    return;
  }
  findings.forEach((finding) => {
    const card = document.createElement("article");
    card.className = "evidence-module";
    if (finding.module_id) card.dataset.moduleId = String(finding.module_id);

    const head = document.createElement("header");
    head.className = "evidence-module-head";
    const title = document.createElement("strong");
    title.className = "evidence-module-title";
    title.textContent = evidenceModuleTitle(finding);
    head.appendChild(title);
    const fresh = evidenceNumber(finding.freshness);
    if (fresh !== null) {
      const chip = document.createElement("span");
      chip.className = "evidence-module-fresh";
      chip.textContent = `${Math.round((fresh <= 1 ? fresh : fresh / 100) * 100)}% fresh`;
      head.appendChild(chip);
    }
    card.appendChild(head);

    if (finding.summary) {
      const copy = document.createElement("p");
      copy.className = "evidence-module-summary";
      copy.textContent = finding.summary;
      card.appendChild(copy);
    }

    const drivers = evidenceList(finding.drivers);
    const contradictions = evidenceList(finding.contradictions);
    if (drivers.length || contradictions.length) {
      const signals = document.createElement("div");
      signals.className = "evidence-module-signals";
      if (drivers.length) appendEvidenceSignalGroup(signals, "Supporting", drivers, "support");
      if (contradictions.length) appendEvidenceSignalGroup(signals, "Counter", contradictions, "counter");
      card.appendChild(signals);
    }

    els.evidenceModules.appendChild(card);
  });
}

/* ---------- Today: live scan ---------- */
async function loadToday(force = false) {
  if (els.todayRefresh) {
    els.todayRefresh.disabled = true;
    els.todayRefresh.textContent = force ? "Refreshing…" : "Loading…";
  }
  try {
    const payload = await api(force ? "/api/today/refresh" : "/api/today/full");
    renderToday(payload);
    scheduleTodayPoll(payload);
    if (!payload.refreshing) refreshEvidence(false);
  } catch (error) {
    els.todayMeta.textContent = `Scan error: ${error.message}`;
    if (els.todayRefresh) els.todayRefresh.disabled = false;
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
  const date = payload.data_through ? dayOf(payload.data_through) : "";
  const scanned = payload.computed_at ? fmtClock(payload.computed_at) : "";
  if (date && scanned) return `${date} · scanned ${scanned}`;
  if (date) return date;
  if (scanned) return `scanned ${scanned}`;
  return payload.refreshing ? "Scanning…" : "";
}

function fmtClock(iso) {
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? "" : date.toLocaleTimeString("en", { hour: "2-digit", minute: "2-digit" });
}

function renderToday(payload) {
  const candidates = payload.candidates || [];
  els.todayCount.textContent = candidates.length;
  els.todayMeta.textContent = todayMetaText(payload);
  if (els.todayRefresh) {
    els.todayRefresh.disabled = !!payload.refreshing;
    els.todayRefresh.textContent = payload.refreshing ? "Refreshing…" : "Loaded";
  }

  // Keep the Evidence view's coin tabs in sync with today's setups.
  app.todayCoins = candidates.map((c) => c.coin).filter(Boolean);
  // Full candidate objects so the positioning read can tell "has a Hyperliquid
  // perp but wasn't in the last rank run" apart from "not tradable on HL".
  app.todayCandidates = candidates;
  if (app.view === "evidence") renderEvidenceCoinTabs();
  renderTodayPositioning();

  // The view polls every couple seconds while a scan refreshes. Only rebuild the
  // list when the ranked set actually changes, otherwise re-rendering identical
  // DOM (and re-running the entrance animation) makes it flicker on every poll.
  const sig = candidates.map((c) => {
    const smart = c.smart_money || {};
    return `${c.coin}:${c.side}:${c.setup_score}:${smart.status || ""}:${smart.fetched_at || ""}:${smart.net_value_usd || 0}`;
  }).join("|");
  if (sig === app.todaySig && els.todayList.childElementCount) return;
  const firstReveal = !app.todaySig && sig !== "";
  app.todaySig = sig;

  els.todayList.innerHTML = "";
  if (!candidates.length) {
    const empty = document.createElement("div");
    empty.className = "today-empty";
    empty.textContent = payload.refreshing
      ? "Scanning the universe…"
      : "Nothing clean in today's tape. Patience is a position.";
    els.todayList.appendChild(empty);
    return;
  }
  // Stagger the ranked setups in only the first time results land; later changes
  // swap in calmly without re-animating the whole list.
  candidates.forEach((candidate, index) => {
    const card = renderCandidate(candidate);
    if (firstReveal) {
      card.classList.add("cand-reveal");
      card.style.animationDelay = `${Math.min(index, 12) * 40}ms`;
    }
    els.todayList.appendChild(card);
  });
  fitCandSections();
}

// Make every card uniform without clipping: measure each section's natural
// height across all cards, then lock every card's matching band to the tallest
// one. Same band heights everywhere → the same section starts on the same line
// across cards, and the tallest content always fits.
function fitCandSections() {
  const list = els.todayList;
  if (!list || !list.querySelector(".cand-item")) return;
  const cards = list.querySelectorAll(".cand-item");
  const bands = [
    ["--cand-levels-h", ".cand-levels"],
    ["--cand-detected-h", ".cand-detected"],
    ["--cand-hl-h", ".cand-hl"],
    ["--cand-smart-money-h", ".cand-smart-money"],
  ];
  // Let the bands size to content so each section reports its natural height.
  bands.forEach(([name]) => list.style.setProperty(name, "auto"));
  const measured = bands.map(([name, sel]) => {
    let max = 0;
    cards.forEach((card) => {
      const el = card.querySelector(sel);
      if (el) max = Math.max(max, el.offsetHeight);
    });
    return [name, max];
  });
  // Lock every card to those maxima.
  measured.forEach(([name, max]) => {
    if (max > 0) list.style.setProperty(name, `${Math.ceil(max)}px`);
    else list.style.removeProperty(name);
  });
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
  return ["Market Screener · relative strength vs BTC", line("Leader", "leader"), line("Bid-in-bear", "bid"), line("Broken rally", "broken")].join("\n");
}


function candidateFact(label, value, help) {
  if (value === null || value === undefined || value === "") return "";
  const helpAttr = help ? ` title="${escapeAttr(help)}"` : "";
  return `<span${helpAttr}><b>${label}</b>${escapeAttr(value)}</span>`;
}

function smartMoneyBlockHtml(smart) {
  if (!smart) {
    return `<div class="cand-smart-money cand-smart-money-none">Smart Money · pending daily refresh</div>`;
  }
  const status = String(smart.status || "unavailable");
  if (!["available", "stale"].includes(status)) {
    return `<div class="cand-smart-money cand-smart-money-none">Smart Money · data unavailable</div>`;
  }
  const dominant = String(smart.dominant || "no_activity");
  const meta = {
    buying: { label: "Smart Money buying", cls: "smart-buying" },
    selling: { label: "Smart Money selling", cls: "smart-selling" },
    mixed: { label: "Smart Money two-way", cls: "smart-mixed" },
    no_activity: { label: "No Smart Money trades", cls: "smart-none" },
  }[dominant] || { label: "Smart Money", cls: "smart-none" };
  const net = Number(smart.net_value_usd || 0);
  const netText = Number(smart.gross_value_usd || 0) > 0
    ? `${net >= 0 ? "+" : "−"}${fmtMoney(Math.abs(net))} net`
    : `No labeled perp activity in ${Number(smart.window_hours || 24)}h`;
  const detail = Number(smart.trade_count || 0) > 0
    ? `${Number(smart.trade_count)} trades · ${Number(smart.trader_count || 0)} wallets · ${fmtMoney(smart.gross_value_usd)} gross`
    : "";
  const stale = status === "stale" ? " · stale fallback" : "";
  return `<div class="cand-smart-money">
      <div class="cand-smart-money-row">
        <span class="smart-money-label ${meta.cls}">${meta.label}</span>
        <span class="smart-money-net">${netText}${stale}</span>
      </div>
      ${detail ? `<span class="cand-smart-money-text">${detail}</span>` : ""}
    </div>`;
}

// Mini price line for a candidate card: recent daily closes drawn as an SVG
// polyline, coloured by trade direction — green for longs, red for shorts — so
// the deck reads the thesis at a glance. Returns "" when there isn't enough
// data, so the card simply renders without a chart.
function candidateSparkline(spark, side) {
  const series = (Array.isArray(spark) ? spark : [])
    .map((value) => Number(value))
    .filter((value) => Number.isFinite(value));
  if (series.length < 2) return "";
  const w = 100;
  const h = 30;
  const pad = 3;
  const min = Math.min(...series);
  const max = Math.max(...series);
  const range = max - min || 1;
  const points = series
    .map((value, index) => {
      const x = (index / (series.length - 1)) * w;
      const y = h - pad - ((value - min) / range) * (h - pad * 2);
      return `${x.toFixed(2)},${y.toFixed(2)}`;
    })
    .join(" ");
  const tone = side === "short" ? "cand-spark-down" : "cand-spark-up";
  return `<span class="cand-spark ${tone}" aria-hidden="true">
      <svg viewBox="0 0 ${w} ${h}" preserveAspectRatio="none">
        <polyline points="${points}" fill="none" vector-effect="non-scaling-stroke" />
      </svg>
    </span>`;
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
    candidateFact("Score", fmtNum(candidate.setup_score, 1),
      "Setup rank score combining first-leg strength, base occupancy, level touches, ADR, and 30-day return. Used only to order today's list."),
    candidateFact("RR", fmtNum(candidate.risk_reward),
      "Risk/reward at the trigger: distance to target divided by distance to stop."),
    candidateFact("Liquidity", fmtNum(candidate.liquidity_score, 1),
      "Liquidity score from recent traded volume. Higher supports larger size with less slippage."),
    candidateFact("First leg", fmtSignedPct(candidate.first_leg_return),
      "Return of the fast first leg into the base. The setup wants a strong prior move."),
    candidateFact("Base", candidate.consolidation_bars != null ? `${Number(candidate.consolidation_bars)} bars` : "",
      "Length of the consolidation base in daily bars."),
    candidateFact("Touches", candidate.level_touches != null ? String(Number(candidate.level_touches)) : "",
      "How many times price tested the breakout level while basing. More touches, more pressure at the line."),
    candidateFact("Occupancy", fmtPct(candidate.occupancy),
      "Share of base closes holding the favorable half of the range: above the midpoint for longs, below for shorts. One-sided bases score higher."),
    candidateFact("ADR", fmtPct(candidate.adr_pct),
      "Average daily range: how much the coin moves in a typical day."),
    candidateFact("7d", fmtSignedPct(candidate.ret_7d), "Return over the last 7 days."),
    candidateFact("30d", fmtSignedPct(candidate.ret_30d), "Return over the last 30 days."),
    candidateFact("90d", fmtSignedPct(candidate.ret_90d), "Return over the last 90 days."),
    candidateFact("Funding", fmtSignedPct(candidate.funding, 3),
      "Current perp funding rate. Positive: longs pay shorts. Negative: shorts pay longs."),
  ].filter(Boolean);
  const sparkHtml = candidateSparkline(candidate.spark, side);
  const hl = candidate.hl;
  let hlHtml;
  if (hl) {
    const hlKey = String(hl.label).toLowerCase().replace(/[^a-z]/g, "");
    const hasPct = hl.pct !== undefined && hl.pct !== null;
    const hlScore = hasPct ? hlTopPct(hl.pct) : `HL ${fmtNum(hl.score)}`;
    const hlScoreTitle = hasPct
      ? `${hlTopPct(hl.pct)} of the Hyperliquid perp universe on the ${hl.label} screener (relative strength vs BTC).`
      : "Hyperliquid screener score (relative strength vs BTC).";
    hlHtml = `<div class="cand-hl" title="${escapeAttr(hlHoverTitle(hl))}">
         <div class="cand-hl-row">
           <span class="hl-label hl-${hlKey}">${escapeAttr(hl.label)}</span>
           <span class="hl-score" title="${escapeAttr(hlScoreTitle)}">${escapeAttr(hlScore)}</span>
         </div>
         ${hl.text ? `<span class="cand-hl-text">${escapeAttr(hl.text)}</span>` : ""}
       </div>`;
  } else {
    hlHtml = `<div class="cand-hl cand-hl-none">
         <span class="hl-label hl-none-label">No HL read</span>
         <span class="cand-hl-text">This coin isn't in the Hyperliquid relative-strength screener — most likely it isn't listed as a Hyperliquid perp, so there's no pressure-vs-BTC read and it can't be traded there. The setup still stands on the backtested universe.</span>
       </div>`;
  }
  const main = document.createElement("button");
  main.type = "button";
  main.className = "cand-main";
  main.innerHTML = `
    <div class="cand-top">
      <span class="coin-badge">${escapeAttr(candidate.coin || "")}</span>
      <span class="side side-${side}">${escapeAttr(String(candidate.side || "").toUpperCase())}</span>
    </div>
    ${sparkHtml || '<span class="cand-spark cand-spark-empty" aria-hidden="true"></span>'}
    <div class="cand-levels">${escapeAttr(levels.join("  ·  "))}</div>
    <div class="cand-detected">${detected.join("")}</div>
    ${hlHtml}
    ${smartMoneyBlockHtml(candidate.smart_money)}`;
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

// Strategy page: one metric-grid + equity curve per strategy, fed from the
// summaries already loaded in app.strategies. Clicking an available card opens
// that strategy's aggregate in the Charts view.
// The live scanner has no backtested equity and "ALL" is the portfolio shown by
// the combined chart at the top, so neither belongs in the per-strategy cards.
function breakdownStrategies() {
  return (app.strategies || []).filter((s) => s.id !== "ALL" && s.id !== "live_scan");
}

function renderStrategyMetrics() {
  const list = breakdownStrategies();
  const container = els.strategyBreakdown;
  if (!container) return;
  container.innerHTML = "";
  app.strategyPnlCanvas = {};
  list.forEach((strategy) => {
    const summary = strategy.summary || {};
    const evMeta = evVerdictMeta(summary.ev_verdict);
    const totalR = Number(summary.total_r || 0);
    const totalCls = totalR >= 0 ? "r-pos" : "r-neg";
    const label = strategy.label || strategy.id;
    const card = document.createElement("article");
    card.className = "strategy-card";
    if (strategy.available) card.classList.add("is-available");
    card.innerHTML = `
      <div class="strategy-card-head">
        <div>
          <p class="eyebrow">${escapeAttr(strategy.group || "Strategy")}</p>
          <h3>${escapeAttr(label)}</h3>
        </div>
        <strong class="strategy-card-total ${totalCls}">${totalR >= 0 ? "+" : ""}${fmtNum(totalR, 1)}R</strong>
      </div>
      <p class="strategy-card-desc">${escapeAttr(strategy.description || "")}</p>
      <div class="metric-grid">
        <div><span>Trades</span><strong>${summary.trades || 0}</strong></div>
        <div><span>Win</span><strong>${fmtPct(summary.win_rate || 0)}</strong></div>
        <div><span>Exp</span><strong>${fmtR(summary.expectancy_r || 0)}</strong></div>
        <div><span>PF</span><strong>${fmtNum(summary.profit_factor)}</strong></div>
        <div class="metric-ev" title="${evTooltip(summary).replace(/"/g, "&quot;")}">
          <span>Adj EV / trade</span>
          <strong>${signedR(summary.adjusted_ev_r)}</strong>
          <small class="ev-badge ${evMeta.cls}">${evMeta.label}</small>
        </div>
      </div>
      <div class="pnl-canvas-wrap pnl-canvas-sm"><canvas></canvas></div>`;
    app.strategyPnlCanvas[strategy.id] = card.querySelector("canvas");
    if (strategy.available) {
      card.tabIndex = 0;
      card.setAttribute("role", "button");
      card.addEventListener("click", () => openStrategyAggregate(strategy.id));
      card.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          openStrategyAggregate(strategy.id);
        }
      });
    }
    container.appendChild(card);
  });

  // Cumulative portfolio equity sits at the end as one more small chart,
  // alongside the per-strategy curves rather than as a hero banner.
  const combined = document.createElement("article");
  combined.className = "strategy-card strategy-card-combined";
  combined.innerHTML = `
    <div class="strategy-card-head">
      <div>
        <p class="eyebrow">Portfolio</p>
        <h3>All strategies combined</h3>
      </div>
    </div>
    <p class="strategy-card-desc">Cumulative R across every backtested strategy.</p>
    <div class="metric-grid portfolio-metric-grid">
      <div><span>Trades</span><strong id="combinedPnlTrades">—</strong></div>
      <div><span>Total R</span><strong id="combinedPnlTotal">—</strong></div>
    </div>
    <div class="pnl-canvas-wrap pnl-canvas-sm"><canvas id="combinedPnlCanvas"></canvas></div>`;
  container.appendChild(combined);
  els.combinedPnlCanvas = combined.querySelector("#combinedPnlCanvas");
  els.combinedPnlTrades = combined.querySelector("#combinedPnlTrades");
  els.combinedPnlTotal = combined.querySelector("#combinedPnlTotal");
}

function drawStrategyPnls() {
  const map = app.strategyPnlCanvas || {};
  Object.entries(map).forEach(([id, canvas]) => {
    const points = (app.pnlData && app.pnlData[id]) || [];
    drawEquity(points, { canvas, compact: true, minHeight: 280, emptyText: "No equity yet", bg: CHART.panel });
  });
}

// Uniform per-strategy cards: lock the head and blurb bands to the tallest card
// so the metrics and equity curves line up across every card. Same approach as
// the Today cards; the combined summary card is excluded (it spans two columns).
function fitStrategyCards() {
  const host = els.strategyBreakdown;
  if (!host) return;
  const cards = host.querySelectorAll(".strategy-card:not(.strategy-card-combined)");
  if (!cards.length) return;
  const bands = [
    ["--sc-head-h", ".strategy-card-head"],
    ["--sc-desc-h", ".strategy-card-desc"],
  ];
  bands.forEach(([name]) => host.style.setProperty(name, "auto"));
  const measured = bands.map(([name, sel]) => {
    let max = 0;
    cards.forEach((card) => {
      const el = card.querySelector(sel);
      if (el) max = Math.max(max, el.offsetHeight);
    });
    return [name, max];
  });
  measured.forEach(([name, max]) => {
    if (max > 0) host.style.setProperty(name, `${Math.ceil(max)}px`);
    else host.style.removeProperty(name);
  });
}

function drawCombinedPnl() {
  if (!els.combinedPnlCanvas) return;
  drawEquity(app.combinedEquity || [], {
    canvas: els.combinedPnlCanvas,
    compact: true,
    minHeight: 280,
    emptyText: "No trades yet",
    bg: CHART.panel,
  });
}

// Fetch the per-strategy and portfolio equity curves once, then draw. The
// aggregate chart endpoint already returns a cumulative-R curve per strategy
// (and across all strategies when strategy=ALL), so we reuse it directly.
async function loadStrategyPnls() {
  app.pnlData = app.pnlData || {};
  const list = breakdownStrategies().filter((strategy) => strategy.available);
  await Promise.all(
    list.map(async (strategy) => {
      try {
        const payload = await api("/api/chart", { strategy: strategy.id, coin: "ALL" });
        app.pnlData[strategy.id] = payload.equity || [];
      } catch (error) {
        app.pnlData[strategy.id] = [];
      }
    })
  );
  drawStrategyPnls();
}

async function loadCombinedPnl() {
  try {
    const payload = await api("/api/chart", { strategy: "ALL", coin: "ALL" });
    app.combinedEquity = payload.equity || [];
    const summary = payload.summary || {};
    const totalR = Number(summary.total_r || 0);
    if (els.combinedPnlTrades) {
      els.combinedPnlTrades.textContent = summary.trades || 0;
    }
    if (els.combinedPnlTotal) {
      els.combinedPnlTotal.textContent = signedR(totalR, 1);
      els.combinedPnlTotal.classList.toggle("r-pos", totalR >= 0);
      els.combinedPnlTotal.classList.toggle("r-neg", totalR < 0);
    }
  } catch (error) {
    app.combinedEquity = [];
  }
  drawCombinedPnl();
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

// Opening the Charts tab defaults to the first of today's setups (and makes its
// tab active) unless a today coin is already charted, so the page lands on a
// live setup rather than a blank/stale instrument.
async function openChartView() {
  const coins = app.todayCoins || [];
  if (coins.length && !coins.includes(app.coin)) {
    await openChartForCoin(coins[0]);
  } else {
    await setView("chart");
  }
}

// Opening the Evidence tab always lands on the first of today's setups and makes
// its tab active, so the page opens on the top-ranked live setup rather than a
// blank/stale read. Per-coin entry (the Today card's evidence button) still calls
// openEvidenceForCoin directly, so drilling into a specific coin is unaffected.
async function openEvidenceView() {
  const coins = app.todayCoins || [];
  if (coins.length) {
    await openEvidenceForCoin(coins[0]);
  } else {
    await setView("evidence");
  }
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
  els.tradeTableTitle.textContent = "Backtested trades";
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

function drawEquity(points, opts = {}) {
  const canvas = opts.canvas || els.chart;
  const parent = canvas.parentElement;
  if (!parent) return;
  const compact = !!opts.compact;
  const dpr = window.devicePixelRatio || 1;
  const width = Math.max(compact ? 240 : 320, parent.clientWidth);
  const height = Math.max(opts.minHeight || 360, parent.clientHeight);
  canvas.width = Math.floor(width * dpr);
  canvas.height = Math.floor(height * dpr);
  canvas.style.width = `${width}px`;
  canvas.style.height = `${height}px`;
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, width, height);
  ctx.fillStyle = opts.bg || CHART.bg;
  ctx.fillRect(0, 0, width, height);
  if (!points.length) {
    ctx.fillStyle = CHART.label;
    ctx.font = compact ? CHART.font11 : CHART.font12;
    ctx.fillText(opts.emptyText || "No trades in selection", compact ? 12 : 28, compact ? 24 : 44);
    return;
  }
  const margin = compact
    ? { left: 40, right: 12, top: 14, bottom: 20 }
    : { left: 64, right: 18, top: 30, bottom: 34 };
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
  if (!compact) {
    ctx.fillStyle = CHART.label;
    ctx.font = CHART.font12;
    ctx.fillText(`${points.length} trades  ·  ${last.cum_r >= 0 ? "+" : ""}${last.cum_r.toFixed(1)}R cumulative`, margin.left, margin.top - 10);
  }

  // Date axis. Compact charts only get the first and last date, pinned to the
  // edges, so the labels never overlap into an unreadable smear.
  ctx.fillStyle = CHART.label;
  ctx.font = compact ? CHART.font10 : CHART.font11;
  const ticks = compact ? Math.min(2, points.length) : Math.min(5, points.length);
  const baseline = height - (compact ? 6 : 12);
  for (let t = 0; t < ticks; t += 1) {
    const index = Math.round((t / (ticks - 1 || 1)) * (points.length - 1));
    const label = String(points[index].time || "").slice(0, 10);
    ctx.textAlign = t === 0 ? "left" : t === ticks - 1 ? "right" : "center";
    ctx.fillText(label, xAt(index), baseline);
  }
  ctx.textAlign = "left";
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
  if (els.chartCoin) els.chartCoin.innerHTML = els.coin.innerHTML;
  syncSelectors();
}

async function loadDay(date) {
  const payload = await api("/api/day", { strategy: app.strategy, date });
  els.day.value = payload.date || "";
  app.calendarMonth = monthOf(els.day.value || app.calendarMonth);
  renderSignalCalendar();
  if (app.view === "chart") syncHash(true);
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
  renderChartCoinTabs();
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
  if (app.view === "chart") syncHash(true);
}

/* ---------- On-chain Analysis ---------- */
const ONCHAIN_METRIC_LABELS = {
  token_amount: "Balance",
  holders_count: "Holders",
  transfers: "Transfers",
  balance_change: "Balance change",
};

const ONCHAIN_SCALE_LABELS = {
  linear: "Linear",
  log: "Log",
};

async function loadOnchain(force = false) {
  const request = ++app.onchainRequest;
  if (els.onchainRefresh) {
    els.onchainRefresh.disabled = true;
    els.onchainRefresh.textContent = force ? "Refreshing approved tokens..." : "Loading snapshots...";
  }
  try {
    const payload = await api(
      "/api/onchain",
      {
        refresh: force ? "true" : "false",
      },
      { timeoutMs: force ? 240000 : 20000 }
    );
    if (request !== app.onchainRequest) return;
    app.onchainData = payload;
    app.onchainLoaded = true;
    renderOnchain(payload);
  } catch (error) {
    if (request !== app.onchainRequest) return;
    app.onchainLoaded = false;
    renderOnchainError(error);
  } finally {
    if (request === app.onchainRequest) {
      if (els.onchainRefresh) {
        els.onchainRefresh.disabled = false;
        els.onchainRefresh.textContent = "Loaded";
      }
    }
  }
}

function renderOnchain(payload) {
  const cards = Array.isArray(payload?.cards) ? payload.cards : [];
  const perpCards = Array.isArray(payload?.perp_cards) ? payload.perp_cards : [];
  const ready = cards.filter((card) => onchainCardHasData(card));
  const readyPerp = perpCards.filter((card) => onchainPerpCardHasData(card));
  if (!ready.length && !readyPerp.length) {
    els.onchainContent.hidden = true;
    els.onchainUnavailable.hidden = false;
    els.onchainUnavailableTitle.textContent = "No Nansen snapshots yet";
    els.onchainUnavailableCopy.textContent = "The daily production refresh collects smart-money perp flow for setup coins and token-contract dossiers where a supported contract exists.";
    return;
  }

  els.onchainUnavailable.hidden = true;
  els.onchainContent.hidden = false;
  els.onchainCards.replaceChildren();
  ready.forEach((card) => {
    els.onchainCards.appendChild(createOnchainTokenCard(card));
  });
  readyPerp.forEach((card) => {
    els.onchainCards.appendChild(createOnchainPerpCard(card));
  });
  els.onchainCards.hidden = ready.length + readyPerp.length === 0;
  requestAnimationFrame(drawOnchainCharts);
}

// A card counts as "having data" if there is anything worth drawing: market
// quote facts, a holder-cohort timeline, or at least one cohort balance. Status
// labels ("partial" etc.) are unreliable, so key off renderable content instead.
function onchainCardHasData(card) {
  const token = card?.token || {};
  const market = token.market || {};
  const hasMarket = ["price_usd", "market_cap_usd", "volume_usd", "liquidity_usd", "holders"]
    .some((key) => positiveNumber(market[key]));
  const hasTimeline = Array.isArray(token.timeline) && token.timeline.some(onchainTimelineRowHasData);
  const categories = token.distribution?.categories;
  const hasCategories = Array.isArray(categories)
    && categories.some((category) => onchainCategoryHasData(category));
  const hasHolderList = Array.isArray(token.holders) && token.holders.length > 0;
  return hasMarket || hasTimeline || hasCategories || hasHolderList;
}

function onchainPerpCardHasData(card) {
  const smart = card?.smart_money || {};
  return Boolean(
    smart.fetched_at
    || smart.latest_trade_at
    || positiveNumber(smart.gross_value_usd)
    || positiveNumber(smart.trade_count)
  );
}

function positiveNumber(value) {
  const number = numericOrNull(value);
  return number !== null && number > 0;
}

function onchainCategoryHasData(category) {
  return ["token_amount", "value_usd", "holders_count"].some((key) => positiveNumber(category?.[key]));
}

function onchainTimelineRowHasData(row) {
  if (positiveNumber(row?.price_usd)) return true;
  return Object.entries(row || {}).some(([key, value]) => {
    if (key === "date" || key === "price_usd") return false;
    if (!value || typeof value !== "object") return false;
    return [
      "token_amount",
      "value_usd",
      "holders_count",
      "total_inflows_count",
      "total_outflows_count",
      "balance_change",
      "transfers",
    ].some((metric) => positiveNumber(value[metric]));
  });
}

function renderOnchainSymbols(symbols, selected) {
  if (!els.onchainCoinList) return;
  const unique = [...new Set((symbols || []).map((value) => String(value || "").trim().toUpperCase()).filter(Boolean))];
  els.onchainCoinList.replaceChildren();
  unique.forEach((symbol) => {
    const option = document.createElement("option");
    option.value = symbol;
    els.onchainCoinList.appendChild(option);
  });
  if (selected) els.onchainCoin.value = selected;
}

function renderOnchainError(error) {
  els.onchainContent.hidden = true;
  els.onchainUnavailable.hidden = false;
  els.onchainUnavailableTitle.textContent = "The analysis could not be read";
  els.onchainUnavailableCopy.textContent = error?.message || "Try the cached snapshot again.";
}

// Token mark for the card board. Render real icon artwork, then pick the backing
// surface for monochrome SVGs: dark marks get a light backing, light marks stay
// on the brown panel backing.
function onchainTokenLogo(symbol, primaryUrl) {
  const sym = String(symbol || "").trim();
  const primary = imageUrlOrEmpty(primaryUrl);
  const upper = sym.toUpperCase();
  const lower = sym.toLowerCase();
  const sources = [
    primary,
    upper && `https://cdn.jsdelivr.net/gh/0xa3k5/web3icons@main/packages/core/src/svgs/tokens/branded/${encodeURIComponent(upper)}.svg`,
    lower && `https://cdn.jsdelivr.net/npm/cryptocurrency-icons@0.18.1/svg/color/${encodeURIComponent(lower)}.svg`,
  ].filter(Boolean);

  const frame = document.createElement("span");
  frame.className = "onchain-logo-icon is-unknown-icon";
  frame.title = sym;
  if (!sources.length) {
    const fallback = document.createElement("span");
    fallback.className = "onchain-logo-fallback";
    fallback.textContent = sym.slice(0, 3) || "?";
    frame.appendChild(fallback);
    return frame;
  }

  const img = document.createElement("img");
  img.alt = "";
  img.loading = "lazy";
  frame.appendChild(img);
  let index = 0;
  const loadCurrent = () => {
    const source = sources[index];
    img.src = source;
    applyOnchainIconTone(frame, img, source);
  };
  img.addEventListener("error", () => {
    index += 1;
    if (index < sources.length) {
      loadCurrent();
    } else {
      frame.className = "onchain-logo-icon is-unknown-icon";
      frame.replaceChildren();
      const fallback = document.createElement("span");
      fallback.className = "onchain-logo-fallback";
      fallback.textContent = sym.slice(0, 3) || "?";
      frame.appendChild(fallback);
    }
  });
  loadCurrent();
  return frame;
}

function imageUrlOrEmpty(value) {
  const url = String(value || "").trim();
  if (!/^https?:\/\//i.test(url)) return "";
  try {
    return new URL(url).href;
  } catch (_) {
    return "";
  }
}

async function applyOnchainIconTone(frame, img, source) {
  setOnchainIconTone(frame, "unknown");
  if (!String(source || "").split("?")[0].toLowerCase().endsWith(".svg")) return;
  try {
    const response = await fetch(source, { cache: "force-cache" });
    if (!response.ok) return;
    const svg = await response.text();
    if (img.src !== source) return;
    setOnchainIconTone(frame, onchainSvgTone(svg));
  } catch (_) {
    setOnchainIconTone(frame, "unknown");
  }
}

function setOnchainIconTone(frame, tone) {
  frame.classList.remove("is-dark-icon", "is-light-icon", "is-color-icon", "is-unknown-icon");
  frame.classList.add(
    tone === "dark"
      ? "is-dark-icon"
      : tone === "light"
        ? "is-light-icon"
        : tone === "color"
          ? "is-color-icon"
          : "is-unknown-icon"
  );
}

function onchainSvgTone(svg) {
  const text = String(svg || "");
  const colors = [];
  const attr = /\b(?:fill|stroke)\s*=\s*["']([^"']+)["']/gi;
  const style = /\b(?:fill|stroke)\s*:\s*([^;"'}]+)/gi;
  let match;
  while ((match = attr.exec(text))) colors.push(match[1]);
  while ((match = style.exec(text))) colors.push(match[1]);
  const counts = { dark: 0, light: 0, color: 0 };
  colors.forEach((color) => {
    const tone = onchainCssColorTone(color);
    if (tone) counts[tone] += 1;
  });
  if (!counts.dark && !counts.light) return counts.color ? "color" : "unknown";
  if (counts.dark && !counts.light && !counts.color) return "dark";
  if (counts.light && !counts.dark && !counts.color) return "light";
  if (counts.dark >= counts.light * 2 && counts.dark > counts.color) return "dark";
  if (counts.light >= counts.dark * 2 && counts.light > counts.color) return "light";
  return "color";
}

function onchainCssColorTone(value) {
  const raw = String(value || "").trim().toLowerCase();
  if (!raw || raw === "none" || raw === "transparent" || raw === "currentcolor" || raw.startsWith("url(")) return null;
  const named = {
    black: [0, 0, 0],
    white: [255, 255, 255],
  };
  let rgb = named[raw] || null;
  if (!rgb && /^#[0-9a-f]{3,8}$/i.test(raw)) {
    const hex = raw.slice(1);
    const chars = hex.length === 3 || hex.length === 4
      ? hex.slice(0, 3).split("").map((char) => char + char).join("")
      : hex.slice(0, 6);
    rgb = [0, 2, 4].map((start) => parseInt(chars.slice(start, start + 2), 16));
  }
  if (!rgb) {
    const rgba = raw.match(/^rgba?\(([^)]+)\)$/);
    if (rgba) {
      const parts = rgba[1].split(/[\s,\/]+/).filter(Boolean).map(Number);
      if (parts.length >= 3 && parts.slice(0, 3).every(Number.isFinite)) rgb = parts.slice(0, 3);
    }
  }
  if (!rgb) return null;
  const [r, g, b] = rgb;
  const max = Math.max(r, g, b);
  const min = Math.min(r, g, b);
  const luma = 0.2126 * r + 0.7152 * g + 0.0722 * b;
  if (max - min > 36 && luma > 70 && luma < 205) return "color";
  if (luma < 92) return "dark";
  if (luma > 178) return "light";
  return "color";
}

function createOnchainTokenCard(card) {
  const token = card?.token || {};
  const identity = token.identity || {};
  const market = token.market || {};
  const distribution = token.distribution || {};
  const coverage = token.coverage || {};
  const symbol = identity.symbol || card?.symbol || "TOKEN";
  const name = identity.name && identity.name !== symbol ? identity.name : symbol;
  const metric = app.onchainCardMetrics[symbol] || "token_amount";
  const article = document.createElement("article");
  article.className = "onchain-token-card";
  article.dataset.symbol = symbol;

  const masthead = document.createElement("section");
  masthead.className = "onchain-card-masthead";
  const identityBlock = document.createElement("div");
  identityBlock.className = "onchain-card-identity";
  identityBlock.appendChild(onchainTokenLogo(symbol, identity.logo));
  const titleBlock = document.createElement("div");
  const chain = document.createElement("p");
  chain.className = "eyebrow";
  chain.textContent = identity.chain ? evidenceLabel(identity.chain) : "On-chain";
  const heading = document.createElement("h3");
  heading.textContent = symbol;
  const site = document.createElement("a");
  const safeSite = /^https?:\/\//i.test(String(identity.website || "")) ? String(identity.website) : "";
  if (safeSite) {
    site.href = safeSite;
    site.target = "_blank";
    site.rel = "noopener noreferrer";
    try {
      site.textContent = new URL(safeSite).hostname.replace(/^www\./, "");
    } catch (_) {
      site.textContent = name;
    }
  } else {
    site.textContent = name;
    site.removeAttribute("href");
  }
  titleBlock.append(chain, heading, site);
  identityBlock.appendChild(titleBlock);

  const quote = document.createElement("div");
  quote.className = "onchain-card-quote";
  const price = document.createElement("strong");
  price.textContent = market.price_usd === null || market.price_usd === undefined
    ? "Price unavailable"
    : `$${fmtPrice(market.price_usd)}`;
  const change = document.createElement("span");
  change.textContent = market.price_change === null || market.price_change === undefined
    ? "No price history"
    : `${fmtSignedPct(market.price_change, 0)} observed`;
  change.dataset.tone = Number(market.price_change || 0) >= 0 ? "up" : "down";
  const age = document.createElement("small");
  age.textContent = market.age_days === null || market.age_days === undefined
    ? "Age unavailable"
    : `${market.age_days}D old`;
  quote.append(price, change, age);
  masthead.append(identityBlock, quote);

  const terminalRead = createOnchainCardRead(card, token);

  const marketStrip = document.createElement("dl");
  marketStrip.className = "onchain-market-strip";
  appendOnchainMetric(marketStrip, "Mkt cap", nullableMoney(market.market_cap_usd));
  appendOnchainMetric(marketStrip, "Volume", nullableMoney(market.volume_usd));
  appendOnchainMetric(marketStrip, "Liquidity", nullableMoney(market.liquidity_usd));
  appendOnchainMetric(
    marketStrip,
    "Holders",
    market.holders ? Number(market.holders).toLocaleString("en") : "--"
  );

  // Only surface scores Nansen actually returned for this token. Safety/Snipers
  // and Fresh-Wallet supply are meme/new-token telemetry and are null on large
  // caps — dropping them keeps the card honest instead of a wall of "--".
  const scoreGrid = document.createElement("section");
  scoreGrid.className = "onchain-score-grid";
  [
    createOnchainScore("Safety", token.safety?.score),
    createOnchainScore("Snipers", token.snipers?.score),
    createOnchainScore("Distribution", distribution.score),
  ].forEach((tile) => tile && scoreGrid.appendChild(tile));
  const freshPct = numericOrNull(distribution.fresh_wallet_supply_percentage);
  if (freshPct !== null) {
    const fresh = document.createElement("div");
    fresh.className = "onchain-fresh-wallets";
    const freshHeading = document.createElement("span");
    freshHeading.textContent = "Fresh wallet supply";
    const freshValue = document.createElement("strong");
    freshValue.textContent = `${freshPct.toFixed(freshPct >= 10 ? 0 : 1)}%`;
    const freshCopy = document.createElement("small");
    freshCopy.textContent = "held by wallets < 30 days old";
    fresh.append(freshHeading, freshValue, freshCopy);
    scoreGrid.appendChild(fresh);
  }

  const categoryList = document.createElement("section");
  categoryList.className = "onchain-card-categories";
  const totalSupply = numericOrNull(market.total_supply);
  // Skip cohorts Nansen returns with no balance (e.g. Fresh wallets on large
  // caps) so the ledger never shows a dead "—" cell — matching the chart, which
  // only plots cohorts that carry data.
  (distribution.categories || [])
    .filter((category) => numericOrNull(category.token_amount) !== null)
    .forEach((category) => {
      categoryList.appendChild(createOnchainCategory(category, totalSupply));
    });

  const chartSection = document.createElement("section");
  chartSection.className = "onchain-holder-history";
  const chartHeader = document.createElement("header");
  const chartTitle = document.createElement("div");
  const eyebrow = document.createElement("p");
  eyebrow.className = "eyebrow";
  eyebrow.textContent = "What are holders doing?";
  const chartHeading = document.createElement("h3");
  chartHeading.id = `onchain-${onchainDomId(symbol)}-holder-history`;
  chartHeading.textContent = "Holder cohort history";
  chartSection.setAttribute("aria-labelledby", chartHeading.id);
  chartTitle.append(eyebrow, chartHeading);
  const switcher = document.createElement("div");
  switcher.className = "onchain-metric-switch";
  switcher.setAttribute("role", "radiogroup");
  switcher.setAttribute("aria-label", `${symbol} holder chart metric`);
  [
    ["token_amount", "Balance"],
    ["holders_count", "Holders"],
    ["transfers", "Transfers"],
    ["balance_change", "Balance change"],
  ].forEach(([value, label]) => {
    const button = document.createElement("button");
    button.type = "button";
    button.dataset.metric = value;
    button.setAttribute("role", "radio");
    button.setAttribute("aria-checked", value === metric ? "true" : "false");
    button.tabIndex = value === metric ? 0 : -1;
    button.classList.toggle("active", value === metric);
    button.textContent = label;
    button.addEventListener("keydown", (event) => handleOnchainRadioKeydown(event, switcher));
    button.addEventListener("click", () => {
      app.onchainCardMetrics[symbol] = value;
      switcher.querySelectorAll("button").forEach((item) => {
        item.classList.toggle("active", item === button);
        item.setAttribute("aria-checked", item === button ? "true" : "false");
        item.tabIndex = item === button ? 0 : -1;
      });
      renderOnchainCardChart(canvas);
    });
    switcher.appendChild(button);
  });
  chartHeader.append(chartTitle, switcher);

  // Second control row: linear/log scale (cohort balances span orders of
  // magnitude, so log makes small cohorts legible) and a price on/off toggle.
  const controls = document.createElement("div");
  controls.className = "onchain-chart-controls";
  const scaleGroup = document.createElement("div");
  scaleGroup.className = "onchain-metric-switch onchain-scale-switch";
  scaleGroup.setAttribute("role", "radiogroup");
  scaleGroup.setAttribute("aria-label", `${symbol} chart scale`);
  const activeScale = app.onchainCardScale[symbol] || "linear";
  [["linear", "Linear"], ["log", "Log"]].forEach(([value, label]) => {
    const button = document.createElement("button");
    button.type = "button";
    button.dataset.scale = value;
    button.setAttribute("role", "radio");
    button.setAttribute("aria-checked", value === activeScale ? "true" : "false");
    button.tabIndex = value === activeScale ? 0 : -1;
    button.textContent = label;
    button.classList.toggle("active", value === activeScale);
    button.addEventListener("keydown", (event) => handleOnchainRadioKeydown(event, scaleGroup));
    button.addEventListener("click", () => {
      app.onchainCardScale[symbol] = value;
      scaleGroup.querySelectorAll("button").forEach((item) => {
        item.classList.toggle("active", item === button);
        item.setAttribute("aria-checked", item === button ? "true" : "false");
        item.tabIndex = item === button ? 0 : -1;
      });
      renderOnchainCardChart(canvas);
    });
    scaleGroup.appendChild(button);
  });
  const priceToggle = document.createElement("button");
  priceToggle.type = "button";
  priceToggle.className = "onchain-price-toggle";
  const priceOn = app.onchainCardPrice[symbol] !== false;
  priceToggle.classList.toggle("active", priceOn);
  priceToggle.setAttribute("aria-pressed", priceOn ? "true" : "false");
  priceToggle.setAttribute("aria-label", `${symbol} price overlay`);
  priceToggle.textContent = "Price overlay";
  priceToggle.addEventListener("click", () => {
    const next = !(app.onchainCardPrice[symbol] !== false);
    app.onchainCardPrice[symbol] = next;
    priceToggle.classList.toggle("active", next);
    priceToggle.setAttribute("aria-pressed", next ? "true" : "false");
    renderOnchainCardChart(canvas);
  });
  controls.append(scaleGroup);

  const canvas = document.createElement("canvas");
  canvas.className = "onchain-holder-canvas";
  canvas.dataset.symbol = symbol;
  canvas.setAttribute("role", "img");
  canvas.setAttribute("aria-label", `${symbol} holder cohort history chart`);
  const chartSummary = document.createElement("p");
  chartSummary.className = "sr-only onchain-chart-summary";
  chartSummary.id = `onchain-${onchainDomId(symbol)}-chart-summary`;
  canvas.setAttribute("aria-describedby", chartSummary.id);
  // Per-cohort on/off chips so the reader can isolate Top 100 / Smart money /
  // Whales / Exchanges etc. instead of reading six overlaid lines at once.
  const cohortToggles = buildOnchainCohortToggles(symbol, canvas);
  // The price overlay toggle lives at the end of the cohort row (not on its own
  // line above it), pushed to the far edge so it reads as a sibling control.
  priceToggle.style.marginInlineStart = "auto";
  cohortToggles.appendChild(priceToggle);
  const legend = document.createElement("div");
  legend.className = "onchain-chart-legend";
  chartSection.append(chartHeader, controls, cohortToggles, canvas, chartSummary, legend);

  const meta = document.createElement("footer");
  meta.className = "onchain-card-meta";
  const updated = document.createElement("span");
  updated.textContent = coverage.fetched_at
    ? `Updated ${evidenceTimestamp(coverage.fetched_at)}`
    : "No successful fetch";
  const identityLine = document.createElement("span");
  identityLine.textContent = card.token_identity?.chain && card.token_identity?.token_address
    ? `${evidenceLabel(card.token_identity.chain)} · ${shortHash(card.token_identity.token_address)}`
    : "Exact token identity needed";
  meta.append(updated, identityLine);

  article.append(masthead, terminalRead, marketStrip);
  if (scoreGrid.childElementCount) article.append(scoreGrid);
  article.append(categoryList, chartSection, meta);
  return article;
}

function createOnchainPerpCard(card) {
  const smart = card?.smart_money || {};
  const symbol = String(card?.symbol || smart.symbol || "TOKEN").toUpperCase();
  const dominant = String(smart.dominant || "unknown");
  const tone = onchainSmartMoneyTone(dominant, smart.net_value_usd);
  const article = document.createElement("article");
  article.className = "onchain-token-card onchain-perp-card";
  article.dataset.symbol = symbol;

  const masthead = document.createElement("section");
  masthead.className = "onchain-card-masthead";
  const identityBlock = document.createElement("div");
  identityBlock.className = "onchain-card-identity";
  identityBlock.appendChild(onchainTokenLogo(symbol, null));
  const titleBlock = document.createElement("div");
  const chain = document.createElement("p");
  chain.className = "eyebrow";
  chain.textContent = "Nansen smart money";
  const heading = document.createElement("h3");
  heading.textContent = symbol;
  const source = document.createElement("a");
  source.textContent = "Hyperliquid perp flow";
  source.removeAttribute("href");
  titleBlock.append(chain, heading, source);
  identityBlock.appendChild(titleBlock);

  const quote = document.createElement("div");
  quote.className = "onchain-card-quote";
  const net = document.createElement("strong");
  net.textContent = nullableSignedMoney(smart.net_value_usd);
  const label = document.createElement("span");
  label.textContent = onchainSmartMoneyLabel(dominant);
  label.dataset.tone = tone;
  const window = document.createElement("small");
  window.textContent = onchainSmartMoneyWindow(smart.window_hours);
  quote.append(net, label, window);
  masthead.append(identityBlock, quote);

  const read = createOnchainPerpRead(smart);

  const marketStrip = document.createElement("dl");
  marketStrip.className = "onchain-market-strip";
  appendOnchainMetric(marketStrip, "Buy flow", nullableMoney(smart.buy_value_usd));
  appendOnchainMetric(marketStrip, "Sell flow", nullableMoney(smart.sell_value_usd));
  appendOnchainMetric(marketStrip, "Gross", nullableMoney(smart.gross_value_usd));
  appendOnchainMetric(
    marketStrip,
    "Imbalance",
    numericOrNull(smart.flow_imbalance) === null ? "--" : fmtSignedPct(smart.flow_imbalance, 0)
  );

  const flow = createOnchainPerpFlow(smart);

  const meta = document.createElement("footer");
  meta.className = "onchain-card-meta";
  const updated = document.createElement("span");
  updated.textContent = smart.fetched_at
    ? `Updated ${evidenceTimestamp(smart.fetched_at)}`
    : smart.last_attempt_at ? `Attempted ${evidenceTimestamp(smart.last_attempt_at)}` : "No successful fetch";
  const latest = document.createElement("span");
  latest.textContent = smart.latest_trade_at
    ? `Latest trade ${evidenceTimestamp(smart.latest_trade_at)}`
    : "No latest trade timestamp";
  meta.append(updated, latest);

  article.append(masthead, read, marketStrip, flow, meta);
  return article;
}

function createOnchainPerpRead(smart) {
  const dominant = String(smart?.dominant || "unknown");
  const read = document.createElement("section");
  read.className = "onchain-card-read";
  const primary = document.createElement("div");
  primary.className = "onchain-read-primary";
  const eyebrow = document.createElement("p");
  eyebrow.className = "eyebrow";
  eyebrow.textContent = "Native/perp read";
  const heading = document.createElement("h4");
  heading.textContent = onchainSmartMoneyHeading(dominant, smart?.net_value_usd);
  const copy = document.createElement("p");
  const buy = nullableMoney(smart?.buy_value_usd);
  const sell = nullableMoney(smart?.sell_value_usd);
  copy.textContent = `Nansen labeled wallets show ${nullableSignedMoney(smart?.net_value_usd)} net flow on the latest Hyperliquid page: ${buy} bought against ${sell} sold.`;
  primary.append(eyebrow, heading, copy);

  const facts = document.createElement("dl");
  facts.className = "onchain-read-facts";
  appendOnchainMetric(facts, "Trades", Number(smart?.trade_count || 0).toLocaleString("en"));
  appendOnchainMetric(facts, "Traders", Number(smart?.trader_count || 0).toLocaleString("en"));
  appendOnchainMetric(facts, "State", evidenceLabel(smart?.status || "unavailable"));
  read.append(primary, facts);
  return read;
}

function createOnchainPerpFlow(smart) {
  const buy = Math.max(0, Number(smart?.buy_value_usd || 0));
  const sell = Math.max(0, Number(smart?.sell_value_usd || 0));
  const total = buy + sell;
  const buyPct = total > 0 ? buy / total * 100 : 50;
  const sellPct = total > 0 ? sell / total * 100 : 50;
  const section = document.createElement("section");
  section.className = "onchain-perp-flow";
  const rail = document.createElement("div");
  rail.className = "onchain-perp-flow-bar";
  const buyFill = document.createElement("span");
  buyFill.className = "is-buy";
  buyFill.style.flexBasis = `${buyPct}%`;
  const sellFill = document.createElement("span");
  sellFill.className = "is-sell";
  sellFill.style.flexBasis = `${sellPct}%`;
  rail.append(buyFill, sellFill);
  const detail = document.createElement("p");
  detail.textContent = `${Number(smart?.buy_count || 0).toLocaleString("en")} buys · ${Number(smart?.sell_count || 0).toLocaleString("en")} sells`;
  section.append(rail, detail);
  return section;
}

function onchainSmartMoneyLabel(dominant) {
  const labels = {
    buying: "Net buying",
    selling: "Net selling",
    mixed: "Mixed",
    no_activity: "No activity",
    unknown: "Unknown",
  };
  return labels[dominant] || evidenceLabel(dominant || "unknown");
}

function onchainSmartMoneyHeading(dominant, netValue) {
  const net = numericOrNull(netValue);
  if (dominant === "buying" || (net !== null && net > 0)) return "Smart money is buying";
  if (dominant === "selling" || (net !== null && net < 0)) return "Smart money is selling";
  if (dominant === "mixed") return "Smart money flow is mixed";
  if (dominant === "no_activity") return "No smart-money prints";
  return "Smart-money flow unavailable";
}

function onchainSmartMoneyTone(dominant, netValue) {
  const net = numericOrNull(netValue);
  if (dominant === "selling" || (net !== null && net < 0)) return "down";
  return "up";
}

function onchainSmartMoneyWindow(value) {
  const hours = numericOrNull(value);
  if (hours === null || hours <= 0) return "Latest page";
  if (hours < 48) return `${hours.toFixed(hours >= 10 ? 0 : 1)}h window`;
  return `${(hours / 24).toFixed(hours >= 240 ? 0 : 1)}d window`;
}

function appendOnchainMetric(host, label, value) {
  const item = document.createElement("div");
  const term = document.createElement("dt");
  const definition = document.createElement("dd");
  term.textContent = label;
  definition.textContent = value || "--";
  item.append(term, definition);
  host.appendChild(item);
}

function createOnchainCardRead(card, token) {
  const identity = token?.identity || {};
  const distribution = token?.distribution || {};
  const market = token?.market || {};
  const coverage = token?.coverage || {};
  const symbol = identity.symbol || card?.symbol || "TOKEN";
  const score = numericOrNull(distribution.score);
  const concentration = numericOrNull(distribution.top_100_supply_percentage);
  const historyDays = numericOrNull(coverage.history_days);
  const sections = Array.isArray(coverage.sections_available) ? coverage.sections_available : [];
  const errors = coverage.errors && typeof coverage.errors === "object"
    ? Object.values(coverage.errors).filter(Boolean)
    : [];

  const read = document.createElement("section");
  read.className = "onchain-card-read";
  read.setAttribute("aria-label", `${symbol} holder read`);

  const primary = document.createElement("div");
  primary.className = "onchain-read-primary";
  const eyebrow = document.createElement("p");
  eyebrow.className = "eyebrow";
  eyebrow.textContent = "Desk read";
  const heading = document.createElement("h4");
  const copy = document.createElement("p");
  const deskRead = onchainDeskRead({ score, concentration, sections, market });
  heading.textContent = deskRead.heading;
  copy.textContent = deskRead.copy;
  primary.append(eyebrow, heading, copy);

  const facts = document.createElement("dl");
  facts.className = "onchain-read-facts";
  appendOnchainMetric(facts, "Distribution", score === null ? "--" : `${Math.round(score)}/100`);
  appendOnchainMetric(
    facts,
    "Coverage",
    historyDays !== null
      ? `${historyDays.toFixed(historyDays >= 10 ? 0 : 1)}d · ${sections.length} feeds`
      : sections.length ? `${sections.length} feeds` : "No holder tape"
  );
  appendOnchainMetric(facts, "Data state", onchainCoverageState(coverage.status || token?.status, errors.length));

  read.append(primary, facts);
  return read;
}

function onchainDeskRead({ score, concentration, sections, market }) {
  if (!sections.length && numericOrNull(market?.price_usd) === null) {
    return {
      heading: "Waiting for first snapshot",
      copy: "The contract is approved, but no market or holder tape has been collected yet.",
    };
  }
  if (score === null) {
    return {
      heading: "Holder structure unavailable",
      copy: "Market data is present, but the concentration score is still missing from this snapshot.",
    };
  }
  if (score >= 80) {
    return {
      heading: "Broad ownership",
      copy: concentration === null
        ? "Supply looks comparatively distributed on the latest holder read."
        : `Top 100 addresses hold ${concentration.toFixed(1)}% of supply, so concentration is not the main risk.`,
    };
  }
  if (score >= 55) {
    return {
      heading: "Moderate concentration",
      copy: concentration === null
        ? "Holder structure is workable, but not clean enough to ignore."
        : `Top 100 addresses hold ${concentration.toFixed(1)}% of supply; size the read with supply risk in mind.`,
    };
  }
  return {
    heading: "Concentrated supply",
    copy: concentration === null
      ? "The distribution score is weak; treat holder structure as a risk input."
      : `Top 100 addresses hold ${concentration.toFixed(1)}% of supply. Treat holder structure as a drag until distribution improves.`,
  };
}

function onchainCoverageState(status, errorCount) {
  const state = evidenceLabel(status || "unavailable");
  if (errorCount > 0) return `${state} · ${errorCount} limited ${errorCount === 1 ? "feed" : "feeds"}`;
  return state;
}

function onchainDomId(value) {
  return String(value || "token").toLowerCase().replace(/[^a-z0-9_-]+/g, "-") || "token";
}

function handleOnchainRadioKeydown(event, group) {
  const keys = ["ArrowLeft", "ArrowUp", "ArrowRight", "ArrowDown", "Home", "End"];
  if (!keys.includes(event.key)) return;
  const buttons = [...group.querySelectorAll('button[role="radio"]')];
  const current = buttons.indexOf(event.currentTarget);
  if (current === -1) return;
  event.preventDefault();
  let next = current;
  if (event.key === "ArrowLeft" || event.key === "ArrowUp") next = (current - 1 + buttons.length) % buttons.length;
  if (event.key === "ArrowRight" || event.key === "ArrowDown") next = (current + 1) % buttons.length;
  if (event.key === "Home") next = 0;
  if (event.key === "End") next = buttons.length - 1;
  buttons[next]?.focus();
  buttons[next]?.click();
}

// Returns null when the score is absent so the caller can drop it entirely.
// Nansen only scores Safety/Snipers for new/meme tokens; on large caps they come
// back null and an empty "--" tile is just noise.
function createOnchainScore(label, value) {
  const numeric = numericOrNull(value);
  if (numeric === null) return null;
  const item = document.createElement("div");
  item.className = "onchain-score";
  const term = document.createElement("span");
  const score = document.createElement("strong");
  const scale = document.createElement("small");
  term.textContent = label;
  score.textContent = String(Math.round(numeric));
  scale.textContent = "/100";
  item.append(term, score, scale);
  return item;
}

function createOnchainCategory(category, totalSupply) {
  const row = document.createElement("div");
  const label = document.createElement("span");
  const amount = document.createElement("strong");
  const detail = document.createElement("small");
  const tokenAmount = numericOrNull(category.token_amount);
  const share = tokenAmount !== null && totalSupply ? tokenAmount / totalSupply * 100 : null;
  label.textContent = category.label || evidenceLabel(category.key);
  amount.textContent = compactTokenAmount(tokenAmount);
  detail.textContent = share === null
    ? nullableMoney(category.value_usd)
    : `${share.toLocaleString("en", { maximumFractionDigits: share >= 100 ? 0 : 2 })}% supply`;
  row.append(label, amount, detail);
  return row;
}

function renderTokenDossier(token, identity, fallbackSymbol) {
  const coverage = token?.coverage || {};
  const sections = Array.isArray(coverage.sections_available) ? coverage.sections_available : [];
  const usable = sections.length > 0;
  els.onchainTokenEmpty.hidden = usable;
  els.onchainTokenContent.hidden = !usable;
  if (!usable) {
    const hasIdentity = Boolean(identity?.chain && identity?.token_address);
    els.onchainTokenEmptyTitle.textContent = hasIdentity
      ? `${fallbackSymbol} holder intelligence is not available yet`
      : `Identify ${fallbackSymbol} once`;
    const errors = coverage.errors && typeof coverage.errors === "object"
      ? Object.values(coverage.errors).filter(Boolean)
      : [];
    els.onchainTokenEmptyCopy.textContent = errors[0]
      || (hasIdentity
        ? "Refresh the analysis to collect holder balances, cohort flows, concentration, market activity, and risk/reward indicators."
        : "Add the chain and exact contract address above, then refresh. This prevents a ticker collision from attaching another token’s holders to this analysis.");
    return;
  }

  const info = token.identity || {};
  const market = token.market || {};
  const distribution = token.distribution || {};
  const symbol = info.symbol || fallbackSymbol || "Token";
  els.onchainTokenChain.textContent = `${evidenceLabel(info.chain, "On-chain")} · ${symbol}`;
  els.onchainTokenName.textContent = info.name && info.name !== symbol ? `${info.name} (${symbol})` : symbol;
  const safeLogo = /^https?:\/\//i.test(String(info.logo || "")) ? String(info.logo) : "";
  els.onchainTokenLogo.hidden = !safeLogo;
  if (safeLogo) els.onchainTokenLogo.src = safeLogo;
  const safeSite = /^https?:\/\//i.test(String(info.website || "")) ? String(info.website) : "";
  els.onchainTokenSite.hidden = !safeSite;
  if (safeSite) {
    els.onchainTokenSite.href = safeSite;
    try {
      els.onchainTokenSite.textContent = `${new URL(safeSite).hostname.replace(/^www\./, "")} ↗`;
    } catch (_) {
      els.onchainTokenSite.textContent = "Official site ↗";
    }
  }
  els.onchainTokenPrice.textContent = market.price_usd === null || market.price_usd === undefined
    ? "Price unavailable"
    : `$${fmtPrice(market.price_usd)}`;
  els.onchainTokenChange.textContent = market.price_change === null || market.price_change === undefined
    ? "No history change"
    : `${fmtSignedPct(market.price_change)} observed`;
  els.onchainTokenChange.dataset.tone = Number(market.price_change || 0) >= 0 ? "up" : "down";
  els.onchainTokenAge.textContent = market.age_days === null || market.age_days === undefined
    ? "Age unavailable"
    : `${market.age_days}D old`;
  els.onchainMarketCap.textContent = nullableMoney(market.market_cap_usd);
  els.onchainVolume.textContent = nullableMoney(market.volume_usd);
  els.onchainLiquidity.textContent = nullableMoney(market.liquidity_usd);
  els.onchainHolderTotal.textContent = market.holders
    ? Number(market.holders).toLocaleString("en")
    : "—";

  const score = distribution.score;
  const concentration = distribution.top_100_supply_percentage;
  els.onchainDistributionScore.textContent = score === null || score === undefined ? "—" : String(Math.round(score));
  els.onchainHolderRead.textContent = score === null || score === undefined
    ? "Supply concentration unavailable"
    : score >= 80 ? "Ownership is relatively distributed"
      : score >= 55 ? "Ownership is moderately concentrated"
        : "Ownership is concentrated";
  els.onchainConcentration.textContent = concentration === null || concentration === undefined
    ? "The score appears when both total supply and the Top 100 balance are available."
    : `The Top 100 addresses hold ${Number(concentration).toFixed(1)}% of total supply. The score is 100 minus that share, so higher means less concentration.`;
  renderOnchainIndicators(token.risk_indicators || [], token.reward_indicators || []);
  renderOnchainHolderCategories(distribution.categories || []);
  renderOnchainHolderBehavior(token.holder_behavior || []);
  renderOnchainTopHolders(token.holders || []);
}

function renderOnchainIndicators(risks, rewards) {
  const rows = [
    ...risks.map((row) => ({ ...row, group: "Risk" })),
    ...rewards.map((row) => ({ ...row, group: "Reward" })),
  ];
  els.onchainIndicatorCount.textContent = `${rows.length} ${rows.length === 1 ? "signal" : "signals"}`;
  els.onchainRiskIndicators.replaceChildren();
  if (!rows.length) {
    const empty = document.createElement("p");
    empty.className = "onchain-breakdown-empty";
    empty.textContent = "No comparable indicators recorded.";
    els.onchainRiskIndicators.appendChild(empty);
    return;
  }
  rows.slice(0, 8).forEach((indicator) => {
    const item = document.createElement("div");
    const heading = document.createElement("span");
    const value = document.createElement("strong");
    const percentile = document.createElement("small");
    heading.textContent = `${indicator.group} · ${evidenceLabel(indicator.indicator_type || indicator.type || "indicator")}`;
    value.textContent = evidenceLabel(indicator.score || "neutral");
    percentile.textContent = indicator.signal_percentile === null || indicator.signal_percentile === undefined
      ? formatIndicatorSignal(indicator.signal)
      : `${Number(indicator.signal_percentile).toFixed(0)}th percentile`;
    item.append(heading, value, percentile);
    els.onchainRiskIndicators.appendChild(item);
  });
}

function renderOnchainHolderCategories(categories) {
  els.onchainHolderCategories.replaceChildren();
  const colors = onchainChartColors();
  categories.forEach((category, index) => {
    const item = document.createElement("div");
    item.style.setProperty("--series-color", colors.series[index % colors.series.length]);
    const label = document.createElement("span");
    const amount = document.createElement("strong");
    const detail = document.createElement("small");
    label.textContent = category.label || evidenceLabel(category.key);
    amount.textContent = category.token_amount === null || category.token_amount === undefined
      ? "—"
      : compactTokenAmount(category.token_amount);
    detail.textContent = [
      nullableMoney(category.value_usd),
      category.holders_count ? `${Number(category.holders_count).toLocaleString("en")} wallets` : "",
    ].filter((value) => value && value !== "—").join(" · ") || "No current balance";
    item.append(label, amount, detail);
    els.onchainHolderCategories.appendChild(item);
  });
}

function renderOnchainHolderBehavior(behavior) {
  const rows = Array.isArray(behavior) ? behavior : [];
  els.onchainHolderBehavior.replaceChildren();
  if (!rows.length) {
    const empty = document.createElement("p");
    empty.className = "onchain-breakdown-empty";
    empty.textContent = "No cohort activity recorded for the current window.";
    els.onchainHolderBehavior.appendChild(empty);
    return;
  }
  rows.forEach((item) => {
    const row = document.createElement("div");
    const identity = document.createElement("span");
    const flow = document.createElement("strong");
    const context = document.createElement("small");
    const net = Number(item.net_flow_usd || 0);
    identity.textContent = item.label || evidenceLabel(item.key);
    flow.textContent = fmtSignedMoney(net);
    flow.className = net >= 0 ? "onchain-net-buy" : "onchain-net-sell";
    context.textContent = `${Number(item.wallet_count || 0).toLocaleString("en")} wallets · ${nullableMoney(item.avg_flow_usd)} average`;
    row.append(identity, flow, context);
    els.onchainHolderBehavior.appendChild(row);
  });
}

function renderOnchainTopHolders(holders) {
  const rows = Array.isArray(holders) ? holders : [];
  els.onchainTopHolderTable.replaceChildren();
  els.onchainTopHolderCount.textContent = `${rows.length} ${rows.length === 1 ? "address" : "addresses"}`;
  if (!rows.length) {
    appendOnchainEmptyRow(els.onchainTopHolderTable, 5, "No top-holder rows were recorded.");
    return;
  }
  rows.forEach((holder) => {
    const row = document.createElement("tr");
    const address = appendOnchainCell(row, shortHash(holder.address || holder.entity_name));
    address.title = holder.address || "";
    appendOnchainCell(row, holder.address_label || holder.label || holder.entity_name || "Unlabelled");
    appendOnchainCell(row, compactTokenAmount(holder.token_amount));
    appendOnchainCell(row, nullableMoney(holder.value_usd));
    const change = firstPresent(holder.balance_change_24h, holder.balance_change_7d, holder.balance_change_30d);
    appendOnchainCell(
      row,
      change === null ? "—" : signedTokenAmount(change),
      change === null ? "" : Number(change) >= 0 ? "onchain-net-buy" : "onchain-net-sell"
    );
    els.onchainTopHolderTable.appendChild(row);
  });
}

function renderOnchainBreakdown(breakdowns) {
  [
    [els.onchainDirectionBreakdown, breakdowns.direction || []],
    [els.onchainSideBreakdown, breakdowns.side || []],
    [els.onchainActionBreakdown, breakdowns.action || []],
    [els.onchainOrderBreakdown, breakdowns.order_type || []],
  ].forEach(([host, rows]) => {
    if (!host) return;
    host.replaceChildren();
    const max = Math.max(...rows.map((row) => Number(row.value_usd || 0)), 1);
    if (!rows.length) {
      const empty = document.createElement("span");
      empty.className = "onchain-breakdown-empty";
      empty.textContent = "No returned activity";
      host.appendChild(empty);
      return;
    }
    rows.slice(0, 6).forEach((row) => {
      const item = document.createElement("div");
      const label = document.createElement("span");
      const meter = document.createElement("i");
      const value = document.createElement("strong");
      label.textContent = row.label;
      meter.style.setProperty("--share", String(Number(row.value_usd || 0) / max));
      value.textContent = `${fmtMoney(row.value_usd)} · ${row.trade_count}`;
      item.append(label, meter, value);
      host.appendChild(item);
    });
  });
}

function renderOnchainWallets(wallets) {
  els.onchainWalletTable.replaceChildren();
  els.onchainWalletCount.textContent = `${wallets.length} ${wallets.length === 1 ? "wallet" : "wallets"}`;
  if (!wallets.length) {
    appendOnchainEmptyRow(els.onchainWalletTable, 6, "No labeled wallets were returned.");
    return;
  }
  wallets.forEach((wallet) => {
    const row = document.createElement("tr");
    const identity = document.createElement("td");
    const label = document.createElement("strong");
    const address = document.createElement("span");
    label.textContent = wallet.label || "Unlabelled Smart Money";
    address.textContent = shortHash(wallet.address);
    identity.append(label, address);
    row.appendChild(identity);
    appendOnchainCell(row, evidenceLabel(wallet.dominant), `onchain-bias onchain-${wallet.dominant}`);
    appendOnchainCell(row, fmtMoney(wallet.buy_value_usd));
    appendOnchainCell(row, fmtMoney(wallet.sell_value_usd));
    appendOnchainCell(row, fmtSignedMoney(wallet.net_value_usd), Number(wallet.net_value_usd || 0) >= 0 ? "onchain-net-buy" : "onchain-net-sell");
    appendOnchainCell(row, String(wallet.trade_count || 0));
    els.onchainWalletTable.appendChild(row);
  });
}

function renderOnchainTrades(trades) {
  const rows = [...trades].sort((a, b) => String(b.block_timestamp || "").localeCompare(String(a.block_timestamp || "")));
  els.onchainTradeTable.replaceChildren();
  els.onchainTradeCount.textContent = `${rows.length} ${rows.length === 1 ? "row" : "rows"}`;
  if (!rows.length) {
    appendOnchainEmptyRow(els.onchainTradeTable, 10, "No executions were returned.");
    return;
  }
  rows.forEach((trade) => {
    const row = document.createElement("tr");
    appendOnchainCell(row, evidenceTimestamp(trade.block_timestamp) || "—");
    const wallet = appendOnchainCell(row, trade.trader_address_label || "Unlabelled");
    wallet.title = trade.trader_address || "";
    appendOnchainCell(row, trade.side || "—");
    appendOnchainCell(row, trade.action || "—");
    appendOnchainCell(row, evidenceLabel(trade.direction), `onchain-flow onchain-${trade.direction || "unknown"}`);
    appendOnchainCell(row, formatTokenAmount(trade.token_amount));
    appendOnchainCell(row, trade.price_usd === null || trade.price_usd === undefined ? "—" : `$${fmtPrice(trade.price_usd)}`);
    appendOnchainCell(row, fmtMoney(trade.value_usd));
    appendOnchainCell(row, trade.type || "—");
    const tx = appendOnchainCell(row, shortHash(trade.transaction_hash));
    tx.title = trade.transaction_hash || "";
    els.onchainTradeTable.appendChild(row);
  });
}

function appendOnchainCell(row, text, className = "") {
  const cell = document.createElement("td");
  if (className) cell.className = className;
  cell.textContent = text;
  row.appendChild(cell);
  return cell;
}

function appendOnchainEmptyRow(host, colspan, text) {
  const row = document.createElement("tr");
  const cell = document.createElement("td");
  cell.colSpan = colspan;
  cell.className = "muted-cell";
  cell.textContent = text;
  row.appendChild(cell);
  host.appendChild(row);
}

function drawOnchainCharts() {
  if (!app.onchainData || app.view !== "onchain") return;
  els.onchainCards?.querySelectorAll(".onchain-holder-canvas").forEach((canvas) => {
    renderOnchainCardChart(canvas);
  });
}

// A row of chips, one per holder cohort, that toggles each line on the card's
// chart. Each chip carries the cohort colour, so the row doubles as a legend.
// The bulk chip flips every cohort at once for quick reset/isolate.
function buildOnchainCohortToggles(symbol, canvas) {
  const host = document.createElement("div");
  host.className = "onchain-cohort-toggles";
  host.setAttribute("role", "group");
  host.setAttribute("aria-label", `${symbol} holder cohorts`);
  host.dataset.symbol = symbol;

  const cohorts = onchainCohortSeries();
  const redraw = () => renderOnchainCardChart(canvas);

  const allChip = document.createElement("button");
  allChip.type = "button";
  allChip.className = "onchain-cohort-all";
  allChip.dataset.role = "all";
  allChip.textContent = "Hide all";
  allChip.setAttribute("aria-label", `Hide all ${symbol} holder cohorts`);
  allChip.addEventListener("click", () => {
    // If anything is currently on, hide all; otherwise show all.
    const anyOn = cohorts.some((cohort) => onchainCohortVisible(symbol, cohort.key));
    const state = app.onchainCardCohorts[symbol] || (app.onchainCardCohorts[symbol] = {});
    cohorts.forEach((cohort) => { state[cohort.key] = !anyOn; });
    redraw();
  });
  host.appendChild(allChip);

  cohorts.forEach((cohort) => {
    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = "onchain-cohort-chip";
    chip.dataset.cohort = cohort.key;
    chip.setAttribute("aria-pressed", "true");
    const swatch = document.createElement("i");
    swatch.style.background = cohort.color;
    const label = document.createElement("span");
    label.textContent = cohort.label;
    chip.append(swatch, label);
    chip.addEventListener("click", () => {
      const state = app.onchainCardCohorts[symbol] || (app.onchainCardCohorts[symbol] = {});
      state[cohort.key] = !onchainCohortVisible(symbol, cohort.key);
      redraw();
    });
    host.appendChild(chip);
  });
  return host;
}

// Reflect current on/off + data-availability state onto the cohort chips. A
// cohort that is toggled on but has no points for the active metric is marked
// "empty" so the reader can see it is genuinely absent, not just switched off.
function syncOnchainCohortToggles(canvas, result) {
  const host = canvas.parentElement?.querySelector(".onchain-cohort-toggles");
  if (!host) return;
  const symbol = host.dataset.symbol || "";
  const plotted = new Set((result?.legend || []).map((entry) => entry.key).filter(Boolean));
  let anyOn = false;
  host.querySelectorAll(".onchain-cohort-chip").forEach((chip) => {
    const key = chip.dataset.cohort;
    const on = onchainCohortVisible(symbol, key);
    if (on) anyOn = true;
    chip.classList.toggle("active", on);
    chip.setAttribute("aria-pressed", on ? "true" : "false");
    chip.classList.toggle("empty", on && !plotted.has(key));
  });
  const allChip = host.querySelector(".onchain-cohort-all");
  if (allChip) {
    allChip.textContent = anyOn ? "Hide all" : "Show all";
    allChip.setAttribute("aria-label", anyOn ? `Hide all ${symbol} holder cohorts` : `Show all ${symbol} holder cohorts`);
  }
}

// Read the per-card chart state (metric / scale / price) and redraw, then fill
// the legend beside the canvas so every plotted line is identifiable.
function renderOnchainCardChart(canvas) {
  if (!canvas) return;
  const cards = Array.isArray(app.onchainData?.cards) ? app.onchainData.cards : [];
  const symbol = canvas.dataset.symbol || "";
  const card = cards.find(
    (item) => String(item.symbol || item.token?.identity?.symbol || "") === symbol
  );
  const options = {
    metric: app.onchainCardMetrics[symbol] || "token_amount",
    scale: app.onchainCardScale[symbol] || "linear",
    showPrice: app.onchainCardPrice[symbol] !== false,
    isCohortVisible: (key) => onchainCohortVisible(symbol, key),
  };
  const result = drawOnchainHolderHistory(canvas, card?.token?.timeline || [], options);
  const legend = canvas.parentElement?.querySelector(".onchain-chart-legend");
  if (legend) renderOnchainChartLegend(legend, result);
  const summary = canvas.parentElement?.querySelector(".onchain-chart-summary");
  if (summary) renderOnchainChartSummary(summary, card, options, result);
  // Keep the cohort toggle chips in sync with what actually plotted (e.g. a
  // cohort with no data for this metric reads as unavailable, not merely off).
  syncOnchainCohortToggles(canvas, result);
}

function renderOnchainChartSummary(host, card, options, result) {
  const token = card?.token || {};
  const symbol = card?.symbol || token.identity?.symbol || "Token";
  const rows = Array.isArray(token.timeline) ? token.timeline : [];
  const cohortCount = (result?.legend || []).filter((entry) => entry.key).length;
  const metric = ONCHAIN_METRIC_LABELS[options.metric] || evidenceLabel(options.metric);
  const scale = ONCHAIN_SCALE_LABELS[options.scale] || evidenceLabel(options.scale);
  const price = options.showPrice ? "price overlay on" : "price overlay off";
  const range = rows.length
    ? `${shortChartDate(rows[0].date)} through ${shortChartDate(rows[rows.length - 1].date)}`
    : "no holder history";
  host.textContent = `${symbol} holder chart: ${metric}, ${scale} scale, ${price}, ${cohortCount} plotted cohorts, ${range}.`;
}

function renderOnchainChartLegend(host, result) {
  host.replaceChildren();
  // Cohorts are labelled by their interactive toggle chips above the chart, so
  // the passive legend only carries non-cohort series (e.g. the price line).
  const entries = (result?.legend || []).filter((entry) => !entry.key);
  entries.forEach((entry) => {
    const item = document.createElement("span");
    item.className = "onchain-legend-item";
    const swatch = document.createElement("i");
    if (entry.dashed) {
      swatch.classList.add("dashed");
      swatch.style.color = entry.color;
    } else {
      swatch.style.background = entry.color;
    }
    const label = document.createElement("span");
    label.textContent = entry.label;
    item.append(swatch, label);
    host.appendChild(item);
  });
}

function onchainCanvas(canvas) {
  if (!canvas) return null;
  const rect = canvas.getBoundingClientRect();
  if (rect.width <= 0 || rect.height <= 0) return null;
  const dpr = window.devicePixelRatio || 1;
  canvas.width = Math.round(rect.width * dpr);
  canvas.height = Math.round(rect.height * dpr);
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, rect.width, rect.height);
  return { ctx, width: rect.width, height: rect.height };
}

// The holder-cohort series drawn on every on-chain card chart, in a fixed order
// so each cohort keeps the same colour whether or not its neighbours are toggled
// off. Colour is assigned by this index into onchainChartColors().series.
const ONCHAIN_COHORTS = [
  ["top_100_holders", "Top 100"],
  ["smart_money", "Smart money"],
  ["public_figure", "Public figures"],
  ["whale", "Whales"],
  ["exchange", "Exchanges"],
];

// Cohort definitions paired with their resolved chart colour, so the toggle
// swatches match the plotted lines exactly.
function onchainCohortSeries() {
  const palette = onchainChartColors().series;
  return ONCHAIN_COHORTS.map(([key, label], index) => ({
    key,
    label,
    color: palette[index % palette.length],
  }));
}

// Per-card cohort visibility. Defaults to all-on; a cohort is hidden only once
// the reader explicitly toggles it off. Stored per symbol so switching cards
// keeps each chart's isolation intact.
function onchainCohortVisible(symbol, key) {
  const state = app.onchainCardCohorts[symbol];
  return !state || state[key] !== false;
}

function onchainChartColors() {
  const css = getComputedStyle(document.documentElement);
  const color = (name, fallback) => css.getPropertyValue(name).trim() || fallback;
  return {
    ink: color("--ink", "#eee"),
    muted: color("--muted", "#aaa"),
    faint: color("--faint", "#777"),
    line: color("--line", "#333"),
    accent: color("--accent", "#d9856f"),
    loss: color("--loss", "#d1495b"),
    price: color("--onchain-price", "#d8cfae"),
    paper: color("--panel", "#211d1a"),
    series: [
      color("--accent", "#d9856f"),
      color("--ink", "#eee5dc"),
      color("--ma10", "#d8b46b"),
      color("--ma20", "#8194b8"),
      color("--faint", "#7b746d"),
      color("--muted", "#b5aaa0"),
    ],
  };
}

function drawOnchainHolderHistory(canvas, timeline, options) {
  // Back-compat: callers used to pass a metric string as the 3rd arg.
  const opts = typeof options === "string" ? { metric: options } : (options || {});
  const metric = opts.metric || app.onchainMetric || "token_amount";
  const showPrice = opts.showPrice !== false;
  // Log only makes sense for the non-negative metrics; balance changes cross zero.
  const useLog = opts.scale === "log" && metric !== "balance_change";
  const rows = Array.isArray(timeline) ? timeline : [];
  const frame = onchainCanvas(canvas);
  if (!frame) return { legend: [] };
  const { ctx, width, height } = frame;
  const colors = onchainChartColors();
  const margin = { top: 22, right: showPrice ? 64 : 20, bottom: 30, left: 66 };
  const plotW = Math.max(1, width - margin.left - margin.right);
  const plotH = Math.max(1, height - margin.top - margin.bottom);
  ctx.fillStyle = colors.paper;
  ctx.fillRect(0, 0, width, height);
  if (!rows.length) {
    drawOnchainEmptyChart(ctx, width, height, "No holder history recorded", colors);
    return { legend: [] };
  }

  // Cohort visibility comes in as a predicate so a cohort toggled off is dropped
  // before it can clutter the plot. Colour is keyed to each cohort's fixed index
  // so isolating one line never reshuffles the palette of the rest.
  const isVisible = typeof opts.isCohortVisible === "function"
    ? opts.isCohortVisible
    : () => true;
  const stamps = rows.map((row, index) => {
    const stamp = new Date(row.date).getTime();
    return Number.isFinite(stamp) ? stamp : index;
  });
  const xMin = Math.min(...stamps);
  const xMax = Math.max(...stamps);
  const xAt = (stamp) => margin.left + (xMax === xMin ? plotW / 2 : (stamp - xMin) / (xMax - xMin) * plotW);
  const series = ONCHAIN_COHORTS.map(([key, label], index) => {
    if (!isVisible(key)) return null;
    let previous = null;
    const points = rows.map((row, i) => {
      const current = row?.[key] || {};
      let value = null;
      if (metric === "transfers") {
        const inflows = numericOrNull(current.total_inflows_count);
        const outflows = numericOrNull(current.total_outflows_count);
        value = inflows === null && outflows === null ? null : Number(inflows || 0) + Number(outflows || 0);
      } else if (metric === "balance_change") {
        const amount = numericOrNull(current.token_amount);
        value = amount === null || previous === null ? null : amount - previous;
        if (amount !== null) previous = amount;
      } else {
        value = numericOrNull(current[metric]);
      }
      return { stamp: stamps[i], value };
    }).filter((point) => point.value !== null);
    return { key, label, color: colors.series[index % colors.series.length], points };
  }).filter((item) => item && item.points.length);

  const values = series.flatMap((item) => item.points.map((point) => point.value));
  if (!values.length) {
    // Distinguish "you hid everything" from "the data isn't there" so the reader
    // knows to toggle a cohort back on rather than assume the card is broken.
    const anyVisible = ONCHAIN_COHORTS.some(([key]) => isVisible(key));
    drawOnchainEmptyChart(
      ctx,
      width,
      height,
      anyVisible ? "This holder metric is not available" : "All cohorts hidden — toggle one on to plot it",
      colors
    );
    return { legend: [] };
  }

  // Value scale. Log compresses cohorts that span orders of magnitude so the
  // small ones stay legible; linear keeps balance-change symmetry around zero.
  const positive = values.filter((value) => value > 0);
  const logFloor = positive.length ? Math.max(Math.min(...positive) * 0.5, 1e-9) : 1;
  const tf = useLog ? (value) => Math.log10(Math.max(value, logFloor)) : (value) => value;
  let vMin = useLog ? tf(logFloor) : (metric === "balance_change" ? Math.min(0, ...values) : 0);
  let vMax = tf(Math.max(...values));
  if (vMax <= vMin) vMax = vMin + 1;
  const pad = (vMax - vMin) * (metric === "balance_change" ? 0.08 : 0.06);
  vMin -= pad;
  vMax += pad;
  const yAt = (value) => margin.top + (vMax - tf(value)) / (vMax - vMin) * plotH;

  // Gridlines + value axis labels.
  ctx.strokeStyle = colors.line;
  ctx.lineWidth = 1;
  ctx.fillStyle = colors.muted;
  ctx.font = CHART.font10;
  [0, 0.25, 0.5, 0.75, 1].forEach((ratio) => {
    const y = margin.top + ratio * plotH;
    const tValue = vMax - ratio * (vMax - vMin);
    const value = useLog ? Math.pow(10, tValue) : tValue;
    ctx.beginPath();
    ctx.moveTo(margin.left, y);
    ctx.lineTo(width - margin.right, y);
    ctx.stroke();
    ctx.textAlign = "right";
    ctx.fillText(formatOnchainAxis(value, metric), margin.left - 8, y + 3);
  });

  // Clip cohort + price lines to the plot rectangle so nothing bleeds over the
  // axes or labels.
  ctx.save();
  ctx.beginPath();
  ctx.rect(margin.left, margin.top, plotW, plotH);
  ctx.clip();

  series.forEach((item) => {
    ctx.strokeStyle = item.color;
    ctx.lineWidth = 1.75;
    ctx.globalAlpha = 0.95;
    ctx.beginPath();
    item.points.forEach((point, pointIndex) => {
      const x = xAt(point.stamp);
      const y = yAt(point.value);
      if (pointIndex === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    ctx.stroke();
  });
  ctx.globalAlpha = 1;

  const legend = series.map((item) => ({ key: item.key, label: item.label, color: item.color, dashed: false }));

  const prices = showPrice
    ? rows.map((row, index) => ({ stamp: stamps[index], value: numericOrNull(row.price_usd) }))
        .filter((point) => point.value !== null)
    : [];
  if (prices.length) {
    let priceMin = Math.min(...prices.map((point) => point.value));
    let priceMax = Math.max(...prices.map((point) => point.value));
    const pricePad = Math.max((priceMax - priceMin) * 0.1, priceMax * 0.01, 1e-12);
    priceMin -= pricePad;
    priceMax += pricePad;
    const priceY = (value) => margin.top + (priceMax - value) / (priceMax - priceMin) * plotH;
    ctx.strokeStyle = colors.price;
    ctx.lineWidth = 1.6;
    ctx.setLineDash([6, 5]);
    ctx.beginPath();
    prices.forEach((point, index) => {
      if (index === 0) ctx.moveTo(xAt(point.stamp), priceY(point.value));
      else ctx.lineTo(xAt(point.stamp), priceY(point.value));
    });
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.restore();
    ctx.fillStyle = colors.price;
    ctx.textAlign = "left";
    ctx.fillText(`$${fmtPrice(priceMax - pricePad)}`, width - margin.right + 8, margin.top + 3);
    ctx.fillText(`$${fmtPrice(priceMin + pricePad)}`, width - margin.right + 8, height - margin.bottom);
    legend.push({ label: "Price (USD)", color: colors.price, dashed: true });
  } else {
    ctx.restore();
  }

  ctx.fillStyle = colors.muted;
  ctx.font = CHART.font10;
  ctx.textAlign = "left";
  ctx.fillText(shortChartDate(rows[0].date), margin.left, height - 8);
  ctx.textAlign = "right";
  ctx.fillText(shortChartDate(rows[rows.length - 1].date), width - margin.right, height - 8);
  return { legend };
}

function drawOnchainFlow(timeline) {
  const frame = onchainCanvas(els.onchainFlowCanvas);
  if (!frame) return;
  const { ctx, width, height } = frame;
  const colors = onchainChartColors();
  const margin = { top: 20, right: 18, bottom: 28, left: 56 };
  const plotW = Math.max(1, width - margin.left - margin.right);
  const plotH = Math.max(1, height - margin.top - margin.bottom);
  ctx.fillStyle = colors.paper;
  ctx.fillRect(0, 0, width, height);
  if (!timeline.length) {
    drawOnchainEmptyChart(ctx, width, height, "No timestamped flow in this response", colors);
    return;
  }
  const cumulative = timeline.map((row) => Number(row.cumulative_net_value_usd || 0));
  const hourly = timeline.map((row) => Number(row.net_value_usd || 0));
  const maxAbs = Math.max(...cumulative.map(Math.abs), ...hourly.map(Math.abs), 1);
  const xAt = (index) => margin.left + (timeline.length === 1 ? plotW / 2 : index / (timeline.length - 1) * plotW);
  const yAt = (value) => margin.top + plotH / 2 - (Number(value) / maxAbs) * (plotH * 0.42);
  const zero = yAt(0);

  ctx.strokeStyle = colors.line;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(margin.left, zero);
  ctx.lineTo(width - margin.right, zero);
  ctx.stroke();
  const barWidth = Math.max(2, Math.min(12, plotW / Math.max(timeline.length, 1) * 0.52));
  hourly.forEach((value, index) => {
    const x = xAt(index) - barWidth / 2;
    const y = yAt(value);
    ctx.fillStyle = value >= 0 ? colors.ink : colors.faint;
    ctx.globalAlpha = 0.32;
    ctx.fillRect(x, Math.min(y, zero), barWidth, Math.max(1, Math.abs(zero - y)));
  });
  ctx.globalAlpha = 1;
  ctx.strokeStyle = colors.accent;
  ctx.lineWidth = 2.2;
  ctx.beginPath();
  cumulative.forEach((value, index) => {
    const x = xAt(index);
    const y = yAt(value);
    if (index === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  });
  ctx.stroke();
  const lastX = xAt(cumulative.length - 1);
  const lastY = yAt(cumulative[cumulative.length - 1]);
  ctx.fillStyle = colors.accent;
  ctx.beginPath();
  ctx.arc(lastX, lastY, 3.5, 0, Math.PI * 2);
  ctx.fill();
  drawOnchainAxes(ctx, width, height, margin, timeline[0].time, timeline[timeline.length - 1].time, maxAbs, colors);
}

function drawOnchainExecutions(trades) {
  const frame = onchainCanvas(els.onchainPriceCanvas);
  if (!frame) return;
  const { ctx, width, height } = frame;
  const colors = onchainChartColors();
  const margin = { top: 20, right: 18, bottom: 28, left: 56 };
  const prepared = trades
    .map((trade, index) => ({
      ...trade,
      responseIndex: index,
      parsedStamp: trade.block_timestamp ? new Date(trade.block_timestamp).getTime() : NaN,
      price: Number(trade.price_usd),
      value: Number(trade.value_usd || 0),
    }))
    .filter((trade) => Number.isFinite(trade.price) && trade.price > 0);
  const hasTimestamps = prepared.some((trade) => Number.isFinite(trade.parsedStamp));
  const priced = prepared
    .map((trade) => ({
      ...trade,
      stamp: hasTimestamps && Number.isFinite(trade.parsedStamp)
        ? trade.parsedStamp
        : trades.length - 1 - trade.responseIndex,
    }))
    .filter((trade) => !hasTimestamps || Number.isFinite(trade.parsedStamp))
    .sort((a, b) => a.stamp - b.stamp);
  ctx.fillStyle = colors.paper;
  ctx.fillRect(0, 0, width, height);
  if (!priced.length) {
    drawOnchainEmptyChart(ctx, width, height, "No priced executions in this response", colors);
    return;
  }
  const minTime = priced[0].stamp;
  const maxTime = priced[priced.length - 1].stamp;
  let minPrice = Math.min(...priced.map((trade) => trade.price));
  let maxPrice = Math.max(...priced.map((trade) => trade.price));
  const padding = Math.max((maxPrice - minPrice) * 0.08, maxPrice * 0.002, 1e-9);
  minPrice -= padding;
  maxPrice += padding;
  const plotW = Math.max(1, width - margin.left - margin.right);
  const plotH = Math.max(1, height - margin.top - margin.bottom);
  const maxValue = Math.max(...priced.map((trade) => trade.value), 1);
  const xAt = (stamp) => margin.left + (maxTime === minTime ? plotW / 2 : (stamp - minTime) / (maxTime - minTime) * plotW);
  const yAt = (price) => margin.top + (maxPrice - price) / (maxPrice - minPrice) * plotH;
  ctx.strokeStyle = colors.line;
  ctx.lineWidth = 1;
  [0, 0.5, 1].forEach((ratio) => {
    const y = margin.top + ratio * plotH;
    ctx.beginPath();
    ctx.moveTo(margin.left, y);
    ctx.lineTo(width - margin.right, y);
    ctx.stroke();
  });
  priced.forEach((trade) => {
    const radius = 2.5 + Math.sqrt(Math.max(0, trade.value) / maxValue) * 6.5;
    ctx.fillStyle = trade.direction === "buy" ? colors.accent : colors.ink;
    ctx.globalAlpha = trade.direction === "unknown" ? 0.35 : 0.78;
    ctx.beginPath();
    ctx.arc(xAt(trade.stamp), yAt(trade.price), radius, 0, Math.PI * 2);
    ctx.fill();
    if (trade.direction === "sell") {
      ctx.strokeStyle = colors.faint;
      ctx.globalAlpha = 0.9;
      ctx.stroke();
    }
  });
  ctx.globalAlpha = 1;
  ctx.fillStyle = colors.muted;
  ctx.font = CHART.font10;
  ctx.textAlign = "right";
  ctx.fillText(fmtPrice(maxPrice - padding), margin.left - 8, margin.top + 4);
  ctx.fillText(fmtPrice(minPrice + padding), margin.left - 8, height - margin.bottom);
  ctx.textAlign = "left";
  ctx.fillText(hasTimestamps ? shortChartTime(priced[0].block_timestamp) : "Earlier", margin.left, height - 8);
  ctx.textAlign = "right";
  ctx.fillText(hasTimestamps ? shortChartTime(priced[priced.length - 1].block_timestamp) : "Latest", width - margin.right, height - 8);
}

function drawOnchainAxes(ctx, width, height, margin, first, last, maxAbs, colors) {
  ctx.fillStyle = colors.muted;
  ctx.font = CHART.font10;
  ctx.textAlign = "right";
  ctx.fillText(fmtMoney(maxAbs), margin.left - 8, margin.top + 4);
  ctx.fillText(`−${fmtMoney(maxAbs)}`, margin.left - 8, height - margin.bottom);
  ctx.textAlign = "left";
  ctx.fillText(first ? shortChartTime(first) : "Earlier", margin.left, height - 8);
  ctx.textAlign = "right";
  ctx.fillText(last ? shortChartTime(last) : "Latest", width - margin.right, height - 8);
}

function drawOnchainEmptyChart(ctx, width, height, text, colors) {
  ctx.fillStyle = colors.faint;
  ctx.font = CHART.font11;
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(text, width / 2, height / 2);
}

function fmtSignedMoney(value) {
  const number = Number(value || 0);
  return `${number > 0 ? "+" : number < 0 ? "−" : ""}${fmtMoney(Math.abs(number))}`;
}

function nullableSignedMoney(value) {
  return numericOrNull(value) === null ? "—" : fmtSignedMoney(value);
}

function nullableMoney(value) {
  return numericOrNull(value) === null ? "—" : fmtMoney(value);
}

function numericOrNull(value) {
  if (value === null || value === undefined || value === "") return null;
  const number = Number(value);
  return Number.isFinite(number) ? number : null;
}

function firstPresent(...values) {
  for (const value of values) {
    const number = numericOrNull(value);
    if (number !== null) return number;
  }
  return null;
}

function compactTokenAmount(value) {
  const amount = numericOrNull(value);
  if (amount === null) return "—";
  const absolute = Math.abs(amount);
  if (absolute >= 1_000_000_000) return `${(amount / 1_000_000_000).toFixed(1)}B`;
  if (absolute >= 1_000_000) return `${(amount / 1_000_000).toFixed(1)}M`;
  if (absolute >= 1_000) return `${(amount / 1_000).toFixed(1)}K`;
  return amount.toLocaleString("en", { maximumFractionDigits: 4 });
}

function signedTokenAmount(value) {
  const amount = Number(value || 0);
  return `${amount > 0 ? "+" : amount < 0 ? "−" : ""}${compactTokenAmount(Math.abs(amount))}`;
}

function formatIndicatorSignal(value) {
  const signal = numericOrNull(value);
  return signal === null ? "Raw signal unavailable" : `Signal ${signal.toLocaleString("en", { maximumFractionDigits: 3 })}`;
}

function formatOnchainAxis(value, metric) {
  if (metric === "value_usd") return fmtMoney(value);
  if (metric === "holders_count" || metric === "transfers") {
    return Math.round(value).toLocaleString("en", { notation: "compact" });
  }
  return compactTokenAmount(value);
}

function formatHours(value) {
  const hours = Number(value);
  if (!Number.isFinite(hours)) return "—";
  if (hours < 1) return `${Math.max(1, Math.round(hours * 60))}m`;
  if (hours < 48) return `${hours.toFixed(hours < 10 ? 1 : 0)}h`;
  return `${(hours / 24).toFixed(1)}d`;
}

function formatTokenAmount(value) {
  const amount = Number(value);
  if (!Number.isFinite(amount)) return "—";
  return amount.toLocaleString("en", { maximumFractionDigits: 6 });
}

function shortHash(value) {
  const text = String(value || "");
  if (!text) return "—";
  return text.length > 14 ? `${text.slice(0, 7)}…${text.slice(-5)}` : text;
}

function shortChartTime(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleString("en", { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
}

function shortChartDate(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleDateString("en", { month: "short", day: "numeric" });
}

function humanList(items) {
  const values = items.map((value) => String(value));
  if (values.length < 2) return values[0] || "";
  return `${values.slice(0, -1).join(", ")} and ${values[values.length - 1]}`;
}

async function loadScreener(force = false) {
  if (!force && app.screenerLoaded) return;
  const endpoint = force ? "/api/screener/refresh" : "/api/screener";
  if (els.screenerRefresh) {
    els.screenerRefresh.disabled = true;
    els.screenerRefresh.textContent = force ? "Collecting…" : "Loading…";
  }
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
    if (els.screenerRefresh) {
      els.screenerRefresh.disabled = false;
      els.screenerRefresh.textContent = "Loaded";
    }
  }
}

function renderScreener(payload) {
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
    paper: cs.getPropertyValue("--paper").trim() || CHART.bg,
    win: cs.getPropertyValue("--win").trim() || CHART.up,
    loss: cs.getPropertyValue("--loss").trim() || CHART.down,
    accent: cs.getPropertyValue("--accent").trim() || CHART.accent,
  };
  ctx.fillStyle = colors.paper;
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
    ctx.strokeStyle = colors.paper;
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

// HL-only coins from the live scan carry no local candle history (backtests run
// on the Binance-futures universe), so explain the gap instead of leaving a bare
// canvas — and hand off to the screener, which does cover the coin.
function showChartEmptyState() {
  if (!els.chartEmpty) return;
  const coin = app.coin && app.coin !== "ALL" ? app.coin : "";
  els.chartEmptyTitle.textContent = coin ? `No candle history for ${coin}` : "No candle history";
  els.chartEmptyCopy.textContent = coin
    ? `The local candle store has nothing to chart for ${coin}. Coins from the live Hyperliquid scan are not always part of the backtest universe (Binance futures), so no trades were simulated on it. The Market Screener still covers its relative pressure.`
    : "The local candle store has nothing to chart for this selection.";
  if (els.chartEmptyScreener) els.chartEmptyScreener.hidden = !coin;
  els.chartEmpty.hidden = false;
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
    if (els.chartEmpty) els.chartEmpty.hidden = true;
    drawEquity(payload.equity || []);
    return;
  }
  const candles = payload.candles || [];
  const trades = payload.trades || [];
  const smartMoney = payload.smart_money || null;
  const smartMoneyMarkers = Array.isArray(smartMoney?.markers) ? smartMoney.markers : [];
  const selected = payload.selected_trade;
  const canvas = els.chart;
  const parent = canvas.parentElement;
  const dpr = window.devicePixelRatio || 1;
  const width = Math.max(320, parent.clientWidth);
  const height = Math.max(430, parent.clientHeight);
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
    showChartEmptyState();
    return;
  }
  if (els.chartEmpty) els.chartEmpty.hidden = true;

  if (app.viewport.end <= app.viewport.start) resetViewport(candles, selected);
  const viewStart = Math.max(0, Math.min(app.viewport.start, candles.length - 1));
  const viewEnd = Math.max(viewStart + 1, Math.min(app.viewport.end, candles.length));
  const visibleCandles = candles.slice(viewStart, viewEnd);
  const indexByDay = new Map(candles.map((c, i) => [dayOf(c.time), i]));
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
  smartMoneyMarkers.forEach((marker) => {
    const markerIndex = indexByDay.get(dayOf(marker.time));
    if (markerIndex === undefined || markerIndex < viewStart || markerIndex >= viewEnd) return;
    if (marker.price_usd !== null && marker.price_usd !== undefined) prices.push(Number(marker.price_usd));
  });
  const min = Math.min(...prices);
  const max = Math.max(...prices);
  const scale = makeYScale(app.chartScale, min, max, layout);
  const xStep = layout.plotW / Math.max(visibleCandles.length, 1);
  const xAt = (globalIndex) => layout.margin.left + (globalIndex - viewStart) * xStep + xStep * 0.5;
  const yAt = scale.toY;

  drawGrid(ctx, width, layout, scale);
  drawTradeVerticalLines(ctx, trades, selected, indexByDay, viewStart, viewEnd, layout, xAt);
  drawCandles(ctx, visibleCandles, viewStart, xAt, yAt, xStep);
  drawMa(ctx, candles, "ma20", CHART.ma20, viewStart, viewEnd, xAt, yAt);
  drawMa(ctx, candles, "ma10", CHART.ma10, viewStart, viewEnd, xAt, yAt);
  drawMa(ctx, candles, "ma50", CHART.ma50, viewStart, viewEnd, xAt, yAt, 1.75);
  drawBtcOverlay(ctx, visibleCandles, viewStart, xAt, layout);
  drawTradeMarkers(ctx, trades, selected, indexByDay, viewStart, viewEnd, xAt, yAt);
  drawSmartMoneyMarkers(ctx, smartMoneyMarkers, indexByDay, viewStart, viewEnd, xAt, yAt);
  if (selected && tradeTouchesView(selected, candles, viewStart, viewEnd)) {
    drawSelectedLevels(ctx, selected, width, layout.margin, yAt);
  }
  drawDateAxis(ctx, visibleCandles, viewStart, width, layout, xAt);
  drawMaStatusStrip(ctx, visibleCandles, viewStart, width, layout, xAt, xStep);
}

function chartLayout(width, height) {
  const margin = { left: 62, right: 18, top: 24 };
  const dateAxisH = 34;
  const maStripH = chartStatusStripHeight();
  const bottomPad = 12;
  const plotW = width - margin.left - margin.right;
  const plotH = Math.max(170, height - margin.top - dateAxisH - maStripH - bottomPad);
  const dateY = margin.top + plotH;
  const stripY = dateY + dateAxisH;
  return { margin, plotW, plotH, dateAxisH, maStripH, bottomPad, dateY, stripY };
}

function chartStatusStripRows() {
  return [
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
    {
      label: "BTC C/50",
      valid: (c) => finite(c.btc_close) && finite(c.btc_ma50),
      test: (c) => Number(c.btc_close) < Number(c.btc_ma50),
      bear: CHART.bear,
      bull: CHART.bull,
    },
  ];
}

function chartStatusStripHeight() {
  const rowCount = chartStatusStripRows().length;
  return CHART_STATUS_TOP_PAD
    + rowCount * CHART_STATUS_ROW_H
    + Math.max(0, rowCount - 1) * CHART_STATUS_ROW_GAP
    + CHART_STATUS_BOTTOM_PAD;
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

function drawMa(ctx, candles, key, color, viewStart, viewEnd, xAt, yAt, lineWidth = 1.35) {
  ctx.strokeStyle = color;
  ctx.lineWidth = lineWidth;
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

function drawSmartMoneyMarkers(ctx, markers, indexByDay, viewStart, viewEnd, xAt, yAt) {
  const labeled = new Set();
  markers.forEach((marker) => {
    const index = indexByDay.get(dayOf(marker.time));
    const price = Number(marker.price_usd);
    if (index === undefined || index < viewStart || index >= viewEnd || !Number.isFinite(price)) return;
    const x = xAt(index);
    const y = yAt(price);
    const buying = marker.direction === "buy";
    ctx.save();
    ctx.fillStyle = buying ? CHART.up : CHART.down;
    ctx.strokeStyle = CHART.bg;
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(x, y - 6);
    ctx.lineTo(x + 6, y);
    ctx.lineTo(x, y + 6);
    ctx.lineTo(x - 6, y);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    const labelKey = `${index}:${buying ? "buy" : "sell"}`;
    if (!labeled.has(labelKey)) {
      labeled.add(labelKey);
      ctx.fillStyle = buying ? CHART.up : CHART.down;
      ctx.font = CHART.font10;
      ctx.textAlign = "center";
      ctx.fillText(buying ? "SM B" : "SM S", x, Math.max(12, y - 10));
    }
    ctx.restore();
  });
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
  const rows = chartStatusStripRows();
  const startY = layout.stripY + CHART_STATUS_TOP_PAD;
  ctx.fillStyle = CHART.strip;
  ctx.fillRect(layout.margin.left, layout.stripY, layout.plotW, layout.maStripH - 8);
  ctx.strokeStyle = CHART.grid;
  ctx.strokeRect(layout.margin.left, layout.stripY, layout.plotW, layout.maStripH - 8);
  ctx.font = CHART.font11;

  rows.forEach((row, rowIndex) => {
    const y = startY + rowIndex * (CHART_STATUS_ROW_H + CHART_STATUS_ROW_GAP);
    ctx.fillStyle = CHART.label;
    ctx.fillText(row.label, 14, y + 10);
    candles.forEach((c, local) => {
      if (!row.valid(c)) return;
      const bearish = row.test(c);
      const x = xAt(viewStart + local) - xStep * 0.5;
      ctx.fillStyle = bearish ? row.bear : row.bull;
      ctx.globalAlpha = 0.88;
      ctx.fillRect(x, y, Math.max(1, xStep + 0.5), CHART_STATUS_ROW_H);
      ctx.globalAlpha = 1;
    });
  });

  // Legend on its own line beneath the MA bars, so it never sits over them.
  const legendY = startY + rows.length * (CHART_STATUS_ROW_H + CHART_STATUS_ROW_GAP) + 4;
  let lx = layout.margin.left + 2;
  ctx.fillStyle = CHART.bear;
  ctx.fillRect(lx, legendY - 8, 11, 8);
  ctx.fillStyle = CHART.label;
  ctx.fillText("bear", lx + 16, legendY);
  lx += 58;
  ctx.fillStyle = CHART.bull;
  ctx.fillRect(lx, legendY - 8, 11, 8);
  ctx.fillStyle = CHART.label;
  ctx.fillText("bull", lx + 16, legendY);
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

/* ---------- Positioning intelligence ---------- */
// Web port of the HyperTUI panes over the positioning engine's artifacts:
// rankings (ranker_output.json), per-coin maps, flow (flow_output.json), and
// the calibration report. Colors keep the engine's fixed book semantics:
// green = long side, red = short side, blue = take-profit flow, amber = mark.
const POS_COLORS = {
  long: "#57a773",
  short: "#d1495b",
  tp: "#7a9bc4",
  mark: "#d8b46b",
  retailLong: "#3e6b52",
  retailShort: "#8a4a48",
  neutral: "#8c96a0",
};

// Cohort pain reads on the positioning price map — larger than the axis font
// so the underwater percentages are legible at a glance.
const POS_PAIN_FONT = '600 14px "Schibsted Grotesk", system-ui, sans-serif';

function positioningPaneHosts() {
  return {
    rankings: els.positioningRankingsPane,
    map: els.positioningMapPane,
    flow: els.positioningFlowPane,
    calibration: els.positioningCalPane,
  };
}

function setPositioningPane(pane) {
  const hosts = positioningPaneHosts();
  if (!hosts[pane]) return;
  app.positioningPane = pane;
  Object.entries(hosts).forEach(([name, host]) => {
    if (host) host.hidden = name !== pane;
  });
  els.positioningTabs?.querySelectorAll("[data-pane]").forEach((button) => {
    button.classList.toggle("active", button.dataset.pane === pane);
  });
  loadPositioningPane();
  syncHash(true);
}

function setPositioningUnavailable(message) {
  const show = Boolean(message);
  if (els.positioningUnavailable) els.positioningUnavailable.hidden = !show;
  if (show && els.positioningUnavailableCopy) els.positioningUnavailableCopy.textContent = message;
  const host = positioningPaneHosts()[app.positioningPane];
  if (host) host.hidden = show;
}

async function loadPositioningPane() {
  if (app.view !== "positioning") return;
  const pane = app.positioningPane;
  if (pane === "map") await loadPositioningMap();
  else if (pane === "flow") await loadPositioningFlow();
  else if (pane === "calibration") await loadPositioningCalibration();
  else await loadPositioningRankings();
  if (pane !== "rankings") await ensurePositioningMeta();
}

// The header chip carries the last-rank stamp + budget; panes other than
// Rankings still need it filled on a direct deep link.
async function ensurePositioningMeta() {
  if (!app.positioningRankings) {
    try {
      app.positioningRankings = await api("/api/positioning/rankings");
    } catch (_) {
      return;
    }
  }
  const data = app.positioningRankings;
  updatePositioningMeta(data.refresh, data.generated_at, data.call_budget);
}

async function loadPositioningRankings(force = false) {
  const request = ++app.positioningRequest;
  if (!app.positioningRankings || force) {
    try {
      app.positioningRankings = await api("/api/positioning/rankings");
    } catch (error) {
      setPositioningUnavailable(`Rankings request failed: ${error.message}`);
      return;
    }
  }
  if (request !== app.positioningRequest) return;
  renderPositioningRankings(app.positioningRankings);
}

function positioningDirectionBadge(direction) {
  const dir = String(direction || "").toLowerCase();
  const cls = dir === "long" ? "pos-dir-long" : dir === "short" ? "pos-dir-short" : "pos-dir-flat";
  return `<span class="pos-dir ${cls}">${escapeAttr(dir || "—").toUpperCase()}</span>`;
}

function renderPositioningRankings(data) {
  if (!data || !data.available) {
    setPositioningUnavailable(data?.message || "No ranker output yet — run rank.");
    updatePositioningMeta(data?.refresh);
    return;
  }
  setPositioningUnavailable("");
  updatePositioningMeta(data.refresh, data.generated_at, data.call_budget);
  const rows = data.rankings || [];
  if (els.positioningRankCount) els.positioningRankCount.textContent = String(rows.length);
  if (els.positioningRankTable) {
    els.positioningRankTable.innerHTML = rows
      .map((row, index) => {
        const conviction = Number(row.conviction || 0);
        const filled = Math.max(0, Math.min(100, conviction));
        const capped = row.regime_capped
          ? '<span class="pos-capped" title="Conviction capped by the BTC/ETH regime layer">⛔ regime</span>'
          : "";
        const factor = (row.top_factors || [])[0] || "—";
        return `
          <tr data-index="${index}" tabindex="0">
            <td><b>${escapeAttr(row.coin)}</b></td>
            <td>${positioningDirectionBadge(row.direction)}</td>
            <td>
              <span class="pos-conviction">
                <span class="pos-conviction-bar"><i style="width:${filled}%"></i></span>
                <span class="pos-conviction-value">${conviction.toFixed(1)}</span>
                ${capped}
              </span>
            </td>
            <td>${row.coverage === null || row.coverage === undefined ? "—" : `${Math.round(Number(row.coverage) * 100)}%`}</td>
            <td class="pos-factor-cell">${escapeAttr(factor)}</td>
          </tr>`;
      })
      .join("");
    els.positioningRankTable.querySelectorAll("tr").forEach((tr) => {
      const show = () => renderPositioningFactorDetail(rows[Number(tr.dataset.index)]);
      tr.addEventListener("click", show);
      tr.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          show();
        }
      });
    });
  }
  renderPositioningRegime(data);
}

function renderPositioningFactorDetail(row) {
  if (!els.positioningFactors || !row) return;
  const factors = (row.top_factors || []).map((factor) => `<li>${escapeAttr(factor)}</li>`).join("");
  const hint = row.screener_hint || {};
  const hintLine = hint.side_hint
    ? `<p>Screener hint: <b>${escapeAttr(hint.side_hint)}</b> (score ${escapeAttr(hint.screener_score ?? "—")})</p>`
    : "";
  const rawLine = row.conviction_raw !== null && row.conviction_raw !== undefined
    ? `<p class="pos-muted">Conviction before regime cap: ${Number(row.conviction_raw).toFixed(1)}</p>`
    : "";
  els.positioningFactors.innerHTML = `
    <h4>${escapeAttr(row.coin)} — factor contributions</h4>
    <ul class="pos-factor-list">${factors || "<li>No factor breakdown recorded.</li>"}</ul>
    ${hintLine}${rawLine}`;
}

function renderPositioningRegime(data) {
  if (!els.positioningRegime) return;
  const regime = data.regime || {};
  if (!Object.keys(regime).length) {
    els.positioningRegime.textContent = "No regime data — run rank.";
    return;
  }
  const coinLine = (coin) => {
    const ratio = regime[`${coin}_downside_fuel_ratio`];
    const crowd = regime[`${coin}_retail_crowding`];
    return `<p><b>${coin.toUpperCase()}</b> · downside fuel ratio ${ratio ?? "—"} · retail crowding ${crowd ?? "—"}</p>`;
  };
  const caps = [];
  if (regime.cap_alt_longs) caps.push('<span class="pos-cap-flag">alt LONGS capped</span>');
  if (regime.cap_alt_shorts) caps.push('<span class="pos-cap-flag">alt SHORTS capped</span>');
  const carry = data.carry || {};
  const triggered = Object.entries(carry)
    .filter(([, row]) => row && row.unwind_trigger)
    .map(([coin]) => coin);
  els.positioningRegime.innerHTML = `
    ${coinLine("btc")}
    ${coinLine("eth")}
    <p>${caps.length ? caps.join(" ") : '<span class="pos-ok-flag">no caps active</span>'}</p>
    <p>Carry unwind triggers: ${triggered.length ? escapeAttr(triggered.join(", ")) : "none"}</p>
    <p class="pos-muted">${escapeAttr(regime.caveat || "")}</p>`;
}

function updatePositioningMeta(refresh, generatedAt, callBudget) {
  if (!els.positioningMeta) return;
  const running = refresh && refresh.running;
  if (running) {
    els.positioningMeta.textContent = `Running ${refresh.kind}…`;
  } else if (generatedAt) {
    const budget = (callBudget || {}).hypertracker || {};
    const budgetText = budget.limit ? ` · HT budget ${budget.used}/${budget.limit}` : "";
    els.positioningMeta.textContent = `Last rank ${String(generatedAt).slice(0, 16).replace("T", " ")}${budgetText}`;
  } else if (refresh && refresh.error) {
    els.positioningMeta.textContent = `Last run failed: ${refresh.error}`.slice(0, 120);
  } else {
    els.positioningMeta.textContent = "No engine output yet";
  }
  if (els.positioningRunRank) els.positioningRunRank.disabled = Boolean(running);
  if (els.positioningRunFlow) els.positioningRunFlow.disabled = Boolean(running);
}

async function runPositioningRefresh(kind) {
  try {
    const status = await api("/api/positioning/refresh", { kind });
    updatePositioningMeta(status);
  } catch (error) {
    updatePositioningMeta({ running: false, error: error.message });
    return;
  }
  if (app.positioningRefreshTimer) clearInterval(app.positioningRefreshTimer);
  app.positioningRefreshTimer = setInterval(async () => {
    let status;
    try {
      status = await api("/api/positioning/refresh/status");
    } catch (_) {
      return;
    }
    updatePositioningMeta(status);
    if (!status.running) {
      clearInterval(app.positioningRefreshTimer);
      app.positioningRefreshTimer = null;
      // Engine finished: drop caches so every pane refetches fresh artifacts.
      app.positioningRankings = null;
      app.positioningMap = null;
      app.positioningFlow = null;
      app.positioningCalibration = null;
      await loadPositioningPane();
      renderTodayPositioning();
    }
  }, 5000);
}

async function loadPositioningMap(coin) {
  const request = ++app.positioningRequest;
  const target = coin || app.positioningMapCoin || "";
  const previousCoin = app.positioningMap?.coin;
  let data;
  try {
    // 120 days of candles so zooming out has history to reveal.
    data = await api("/api/positioning/map", { coin: target || undefined, days: 120 });
  } catch (error) {
    setPositioningUnavailable(`Map request failed: ${error.message}`);
    return;
  }
  if (request !== app.positioningRequest) return;
  app.positioningMap = data;
  if (data?.coin !== previousCoin) app.positioningMapZoom = null;
  renderPositioningMap(data);
}

function fillPositioningCoinSelect(select, coins, selected) {
  if (!select) return;
  select.innerHTML = (coins || [])
    .map((coin) => `<option value="${escapeAttr(coin)}"${coin === selected ? " selected" : ""}>${escapeAttr(coin)}</option>`)
    .join("");
}

function renderPositioningMap(data) {
  if (!data || !data.available) {
    setPositioningUnavailable(data?.message || "No positioning maps yet — run rank.");
    return;
  }
  setPositioningUnavailable("");
  app.positioningMapCoin = data.coin;
  fillPositioningCoinSelect(els.positioningMapCoin, data.coins, data.coin);
  const payload = data.map || {};
  if (els.positioningMapChip) {
    const snapshot = String(payload.snapshot_at || "?").slice(0, 16).replace("T", " ");
    els.positioningMapChip.textContent = data.stale ? `Snapshot ${snapshot} · STALE` : `Snapshot ${snapshot}`;
    els.positioningMapChip.classList.toggle("pos-stale", Boolean(data.stale));
  }
  if (els.positioningPriceTitle) {
    els.positioningPriceTitle.textContent = `${payload.coin || data.coin} — price with pain and defense levels`;
  }
  drawPositioningPriceMap(els.positioningPriceCanvas, data.candles || [], payload);
  drawPositioningFuel(els.positioningFuelCanvas, payload);
  drawPositioningWalls(els.positioningWallsCanvas, payload);
  renderPositioningReadouts(payload, data.stale);
}

function renderPositioningReadouts(payload, stale) {
  if (!els.positioningReadouts) return;
  const readouts = payload.readouts || {};
  const sweep = readouts.sweep_asymmetry || {};
  const under = readouts.underwater_share || {};
  const nearest = readouts.nearest_defended_level || {};
  const annotations = payload.annotations || {};
  const pct = (value) => (value === null || value === undefined ? "—" : `${Math.round(Number(value) * 100)}%`);
  const lines = [];
  if (sweep.verdict) {
    lines.push(
      `<p>Sweep ±${pct(sweep.band_pct)} band: harvestable below ${fmtMoney(sweep.harvestable_below_usd)} vs above ${fmtMoney(sweep.harvestable_above_usd)} → <b>${escapeAttr(sweep.verdict)}</b></p>`
    );
  }
  lines.push(`<p>Underwater: retail longs ${pct(under.retail_long)} · retail shorts ${pct(under.retail_short)}</p>`);
  ["below", "above"].forEach((side) => {
    const level = nearest[side];
    if (level) {
      lines.push(
        `<p>Nearest defense ${side}: <b>${fmtPrice(level.level)}</b> (${escapeAttr(level.cohort)} ${escapeAttr(level.side)}, ${fmtMoney(level.notional_usd)})</p>`
      );
    }
  });
  lines.push(
    `<p>HLP ${fmtSignedMoney(annotations.hlp_notional_usd)} · smart-money 24h flow ${fmtSignedMoney(annotations.sm_flow_24h_usd)}</p>`
  );
  ((payload.flow || {}).sweep_scenarios || []).slice(0, 2).forEach((scenario) => {
    lines.push(
      `<p>Sweep @${fmtPrice(scenario.trigger_price)}: ${fmtMoney(scenario.stop_flow_usd)} stops → ${escapeAttr(scenario.classification)}</p>`
    );
  });
  if (stale) {
    lines.push('<p class="pos-cap-flag">Snapshot is stale — rerun rank before trusting the levels.</p>');
  }
  els.positioningReadouts.innerHTML = lines.join("");
}

async function loadPositioningFlow(coin) {
  const request = ++app.positioningRequest;
  const target = coin || app.positioningFlowCoin || "";
  try {
    app.positioningFlow = await api("/api/positioning/flow", target ? { coin: target } : {});
  } catch (error) {
    setPositioningUnavailable(`Flow request failed: ${error.message}`);
    return;
  }
  if (request !== app.positioningRequest) return;
  renderPositioningFlow(app.positioningFlow);
}

function renderPositioningFlow(data) {
  if (!data || !data.available) {
    setPositioningUnavailable(data?.message || "No flow output yet — run flow.");
    return;
  }
  setPositioningUnavailable("");
  app.positioningFlowCoin = data.coin;
  fillPositioningCoinSelect(els.positioningFlowCoin, data.coins, data.coin);
  if (els.positioningFlowChip) {
    els.positioningFlowChip.textContent = `Generated ${String(data.generated_at || "?").slice(0, 16).replace("T", " ")}`;
  }
  const ladder = data.ladder || {};
  if (els.positioningCascadeTitle) {
    const step = ladder.step_pct ? `${(Number(ladder.step_pct) * 100).toFixed(1)}%` : "0.5%";
    const adl = ladder.adl_risk ? " — ADL RISK" : "";
    els.positioningCascadeTitle.textContent = `${data.coin} — cascade ladder ($M per ${step} step)${adl}`;
  }
  drawPositioningCascade(els.positioningCascadeCanvas, ladder);
  if (els.positioningSweepTable) {
    els.positioningSweepTable.innerHTML = (data.sweep_scenarios || [])
      .map((scenario) => {
        const risky = scenario.classification === "continuation risk";
        return `
          <tr>
            <td>${fmtPrice(scenario.trigger_price)} (${escapeAttr(scenario.side)})</td>
            <td>${fmtMoney(scenario.stop_flow_usd)}</td>
            <td>${fmtPrice(scenario.projected_landing)}</td>
            <td><span class="${risky ? "pos-dir-short" : "pos-dir-long"} pos-dir">${escapeAttr(scenario.classification)}</span></td>
          </tr>`;
      })
      .join("") || '<tr><td colspan="4" class="pos-muted">No sweep scenarios for this coin.</td></tr>';
  }
  if (els.positioningContagionTable) {
    const scenarios = (data.contagion || {}).scenarios || [];
    els.positioningContagionTable.innerHTML = scenarios
      .map((scenario) => {
        const shock = Number(scenario.shock || 0);
        const flows = (scenario.forced_flows || [])
          .slice(0, 3)
          .map((flow) => `${flow.coin} ${flow.direction} ${fmtMoney(flow.forced_flow_usd)}`)
          .join(", ");
        return `
          <tr>
            <td><span class="${shock < 0 ? "pos-dir-short" : "pos-dir-long"} pos-dir">${fmtSignedPct(shock, 0)}</span></td>
            <td>${escapeAttr(scenario.breaching_accounts ?? "—")}</td>
            <td>${escapeAttr(flows || "—")}</td>
          </tr>`;
      })
      .join("") || '<tr><td colspan="3" class="pos-muted">No contagion scenarios recorded.</td></tr>';
  }
}

async function loadPositioningCalibration() {
  const request = ++app.positioningRequest;
  if (!app.positioningCalibration) {
    try {
      app.positioningCalibration = await api("/api/positioning/calibration");
    } catch (error) {
      setPositioningUnavailable(`Calibration request failed: ${error.message}`);
      return;
    }
  }
  if (request !== app.positioningRequest) return;
  renderPositioningCalibration(app.positioningCalibration);
}

function renderPositioningCalibration(data) {
  if (!data || !data.available) {
    setPositioningUnavailable(data?.message || "No calibration report yet.");
    return;
  }
  setPositioningUnavailable("");
  const report = data.report || {};
  const sample = report.sample || {};
  const lines = [
    `<p><b>Generated</b> ${escapeAttr(String(report.generated_at || "?").slice(0, 16).replace("T", " "))}</p>`,
    `<p>${escapeAttr(sample.coin_runs_with_returns ?? "?")} graded coin-runs over ${escapeAttr(sample.distinct_run_days ?? "?")} days · ${escapeAttr(sample.realized_flow_scenarios ?? "?")} realized flow scenarios</p>`,
  ];
  Object.entries(report.direction_performance || {}).forEach(([direction, horizons]) => {
    Object.entries(horizons || {}).forEach(([horizon, stats]) => {
      const mean = Number(stats.mean_return || 0);
      lines.push(
        `<p><b>${escapeAttr(direction)}</b> ${escapeAttr(horizon)}: mean ${mean >= 0 ? "+" : ""}${mean.toFixed(4)} · hit ${Math.round(Number(stats.hit_rate || 0) * 100)}% (n=${escapeAttr(stats.count)})</p>`
      );
    });
  });
  Object.entries(report.metric_information || {}).forEach(([metric, horizons]) => {
    const ic = ((horizons || {})["3d"] || {}).mean_rank_ic;
    if (ic !== null && ic !== undefined) {
      lines.push(
        `<p>IC(3d) ${escapeAttr(metric)}: ${Number(ic) >= 0 ? "+" : ""}${Number(ic).toFixed(3)} over ${escapeAttr(horizons["3d"].runs)} runs</p>`
      );
    }
  });
  if (report.suggested_weights) {
    lines.push(`<p class="pos-muted">Suggested weights: ${escapeAttr(JSON.stringify(report.suggested_weights))}</p>`);
  }
  if (report.suggested_impact_k_per_coin) {
    lines.push(`<p class="pos-muted">Suggested impact k: ${escapeAttr(JSON.stringify(report.suggested_impact_k_per_coin))}</p>`);
  }
  if (report.note) lines.push(`<p class="pos-muted">${escapeAttr(report.note)}</p>`);
  els.positioningCalibration.innerHTML = lines.join("");
}

// Redraw whatever canvases belong to the visible pane (resize / view switch).
function drawPositioningCharts() {
  if (app.view !== "positioning") return;
  if (app.positioningPane === "map" && app.positioningMap?.available) {
    renderPositioningMap(app.positioningMap);
  } else if (app.positioningPane === "flow" && app.positioningFlow?.available) {
    renderPositioningFlow(app.positioningFlow);
  }
}

function renderPositioningLegend(host, entries) {
  if (!host) return;
  host.innerHTML = entries
    .map(
      (entry) =>
        `<span class="pos-legend-item"><i style="background:${escapeAttr(entry.color)}"></i>${escapeAttr(entry.label)}</span>`
    )
    .join("");
}

// Format a cohort band's pain at a glance: how much of the book is underwater
// versus in profit. underwater_share is a 0..1 fraction of that side's book.
function positioningPainText(share) {
  if (share === null || share === undefined || Number.isNaN(Number(share))) return "";
  const underwater = Math.round(Number(share) * 100);
  return underwater >= 50
    ? `${underwater}% underwater`
    : `${100 - underwater}% in profit`;
}

// Visible candle window for the zoomable price map. Defaults to the last 30
// candles; wheel/drag interactions mutate app.positioningMapZoom.
function positioningZoomWindow(total) {
  const zoom = app.positioningMapZoom;
  const fallback = { start: Math.max(0, total - 30), end: total };
  if (!zoom || !total) return fallback;
  const start = Math.max(0, Math.min(zoom.start, total - 2));
  const end = Math.max(start + 2, Math.min(zoom.end, total));
  return { start, end };
}

function positioningMapRedraw() {
  const data = app.positioningMap;
  if (!data || !data.available) return;
  drawPositioningPriceMap(els.positioningPriceCanvas, data.candles || [], data.map || {});
}

// Candles plus the engine's levels: smart-money entry bands (solid), retail
// pain bands (dashed dim), and the mark price in amber. The side gutters show
// the order-book context at each price like a depth ladder: liquidation fuel
// on the left, resting stop/TP walls on the right. Wheel zooms, drag pans,
// double-click resets.
function drawPositioningPriceMap(canvas, allCandles, payload) {
  const frame = onchainCanvas(canvas);
  if (!frame) return;
  const { ctx, width, height } = frame;
  const colors = onchainChartColors();
  ctx.fillStyle = colors.paper;
  ctx.fillRect(0, 0, width, height);
  const layers = payload.layers || {};
  const defense = layers.defense_lines || [];
  const pain = layers.pain_lines || [];
  const mark = Number(payload.mark_px || 0);
  const bandLevel = (band, cohort) => {
    const painNote = positioningPainText(band.underwater_share);
    return {
      value: Number(band.entry_vwap),
      cohort,
      side: band.side,
      color:
        cohort === "smart"
          ? band.side === "long" ? POS_COLORS.long : POS_COLORS.short
          : band.side === "long" ? POS_COLORS.retailLong : POS_COLORS.retailShort,
      dashed: cohort !== "smart",
      pain: painNote,
      label:
        `${cohort} ${band.side} ${fmtPrice(band.entry_vwap)} (${fmtMoney(band.notional_usd)}` +
        `${painNote ? ` · ${painNote}` : ""})`,
    };
  };
  const levels = [
    ...defense.map((band) => bandLevel(band, "smart")),
    ...pain.map((band) => bandLevel(band, "retail")),
  ].filter((level) => Number.isFinite(level.value));
  if (mark > 0) levels.push({ value: mark, color: POS_COLORS.mark, dashed: true, label: `mark ${fmtPrice(mark)}` });
  if (!allCandles.length && !levels.length) {
    drawOnchainEmptyChart(ctx, width, height, "No candles or levels for this coin", colors);
    renderPositioningLegend(els.positioningPriceLegend, []);
    return;
  }
  const window_ = positioningZoomWindow(allCandles.length);
  const candles = allCandles.slice(window_.start, window_.end);
  const fuelBins = layers.liquidation_fuel || [];
  const wallBins = (layers.stop_tp_walls || {}).bins || [];
  const margin = { top: 12, right: 64, bottom: 24, left: 10 };
  const plotW = Math.max(1, width - margin.left - margin.right);
  const plotH = Math.max(1, height - margin.top - margin.bottom);
  // Depth overlays live inside the plot, anchored to its edges.
  const depthW = Math.max(70, Math.min(200, plotW * 0.2));
  // Y domain: the visible candles, plus any level near enough to matter at
  // this zoom (far-away levels would flatten the candles into a line).
  const candleValues = candles.flatMap((candle) => [Number(candle.low), Number(candle.high)]).filter(Number.isFinite);
  let low;
  let high;
  if (candleValues.length) {
    low = Math.min(...candleValues);
    high = Math.max(...candleValues);
    const reach = (high - low) * 0.6 || high * 0.05;
    levels.forEach((level) => {
      if (level.value >= low - reach && level.value <= high + reach) {
        low = Math.min(low, level.value);
        high = Math.max(high, level.value);
      }
    });
  } else {
    const values = levels.map((level) => level.value);
    low = Math.min(...values);
    high = Math.max(...values);
  }
  if (!(high > low)) {
    low -= 1;
    high += 1;
  }
  const pad = (high - low) * 0.05;
  low -= pad;
  high += pad;
  const yAt = (value) => margin.top + (1 - (value - low) / (high - low)) * plotH;
  const inDomain = (value) => value >= low && value <= high;
  // Text labels stack up fast around clustered levels/bins; claim y slots so
  // later labels skip instead of overprinting earlier ones.
  const claimLabelSlot = (used, y, minGap = 11) => {
    if (used.some((prev) => Math.abs(prev - y) < minGap)) return false;
    used.push(y);
    return true;
  };
  // Left-edge labels (fuel $ + cohort pain) share one slot list so the two
  // kinds of text cannot overprint each other.
  const leftLabelYs = [];
  const rightLabelYs = [];
  // Y grid + price labels at the right.
  ctx.font = CHART.font11;
  ctx.textAlign = "left";
  ctx.textBaseline = "middle";
  for (let i = 0; i <= 4; i += 1) {
    const value = low + ((high - low) * i) / 4;
    const y = yAt(value);
    ctx.strokeStyle = colors.line;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(margin.left, y);
    ctx.lineTo(width - margin.right, y);
    ctx.stroke();
    ctx.fillStyle = colors.faint;
    ctx.fillText(fmtPrice(value), width - margin.right + 6, y);
  }
  // Candles.
  if (candles.length) {
    const slot = plotW / candles.length;
    const bodyW = Math.max(2, Math.min(14, slot * 0.6));
    candles.forEach((candle, index) => {
      const x = margin.left + slot * (index + 0.5);
      const open = Number(candle.open);
      const close = Number(candle.close);
      const up = close >= open;
      const color = up ? POS_COLORS.long : POS_COLORS.short;
      ctx.strokeStyle = color;
      ctx.fillStyle = color;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(x, yAt(Number(candle.high)));
      ctx.lineTo(x, yAt(Number(candle.low)));
      ctx.stroke();
      const top = yAt(Math.max(open, close));
      const bottom = yAt(Math.min(open, close));
      ctx.fillRect(x - bodyW / 2, top, bodyW, Math.max(1, bottom - top));
    });
    // Sparse date labels along the x axis.
    ctx.fillStyle = colors.faint;
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    const every = Math.max(1, Math.round(candles.length / 5));
    candles.forEach((candle, index) => {
      if (index % every !== 0) return;
      const x = margin.left + (plotW / candles.length) * (index + 0.5);
      ctx.fillText(String(candle.time || "").slice(5), x, height - margin.bottom + 6);
    });
  }
  // Depth overlays inside the plot, like an exchange order-book ladder:
  // liquidation fuel anchored to the left edge (red = long liqs below mark,
  // green = short liqs above), stop/TP walls anchored to the right edge
  // (sell stops red, buy stops green, take-profits blue). Bar length is $.
  if (fuelBins.length) {
    const rows = fuelBins
      .map((row) => ({
        price: (Number(row.price_low) + Number(row.price_high)) / 2,
        value: Number(row.liquidation_usd || 0),
        color: row.side === "below" ? POS_COLORS.short : POS_COLORS.long,
      }))
      .filter((row) => row.value > 0 && inDomain(row.price));
    const maxValue = Math.max(...rows.map((row) => row.value), 1);
    const barH = Math.max(2, Math.min(8, plotH / Math.max(rows.length, 1) - 1));
    ctx.globalAlpha = 0.45;
    rows.forEach((row) => {
      const y = yAt(row.price);
      const barW = Math.max(1.5, (row.value / maxValue) * (depthW - 44));
      ctx.fillStyle = row.color;
      ctx.fillRect(margin.left, y - barH / 2, barW, barH);
    });
    ctx.globalAlpha = 1;
    // Label the biggest bars first so smaller neighbours yield the slot.
    ctx.fillStyle = colors.muted;
    ctx.textAlign = "left";
    [...rows].sort((a, b) => b.value - a.value).slice(0, 6).forEach((row) => {
      const y = yAt(row.price);
      if (row.value < maxValue * 0.35 || !claimLabelSlot(leftLabelYs, y)) return;
      const barW = Math.max(1.5, (row.value / maxValue) * (depthW - 44));
      ctx.fillText(fmtMoney(row.value), margin.left + barW + 5, y);
    });
  }
  if (wallBins.length) {
    const anchor = width - margin.right; // bars grow leftward from here
    const rows = wallBins
      .map((row) => ({
        price: (Number(row.price_low) + Number(row.price_high)) / 2,
        parts: [
          { value: Number(row.stop_sell_usd || 0), color: POS_COLORS.short },
          { value: Number(row.stop_buy_usd || 0), color: POS_COLORS.long },
          { value: Number(row.tp_sell_usd || 0) + Number(row.tp_buy_usd || 0), color: POS_COLORS.tp },
        ],
      }))
      .map((row) => ({ ...row, total: row.parts.reduce((sum, part) => sum + part.value, 0) }))
      .filter((row) => row.total > 0 && inDomain(row.price));
    const maxValue = Math.max(...rows.map((row) => row.total), 1);
    const barH = Math.max(2, Math.min(8, plotH / Math.max(rows.length, 1) - 1));
    ctx.globalAlpha = 0.45;
    rows.forEach((row) => {
      const y = yAt(row.price);
      const barW = Math.max(1.5, (row.total / maxValue) * (depthW - 44));
      let x = anchor;
      row.parts.forEach((part) => {
        if (part.value <= 0) return;
        const w = (part.value / row.total) * barW;
        ctx.fillStyle = part.color;
        ctx.fillRect(x - w, y - barH / 2, w, barH);
        x -= w;
      });
    });
    ctx.globalAlpha = 1;
    ctx.fillStyle = colors.muted;
    ctx.textAlign = "right";
    [...rows].sort((a, b) => b.total - a.total).slice(0, 6).forEach((row) => {
      const y = yAt(row.price);
      if (row.total < maxValue * 0.35 || !claimLabelSlot(rightLabelYs, y)) return;
      const barW = Math.max(1.5, (row.total / maxValue) * (depthW - 44));
      ctx.fillText(fmtMoney(row.total), anchor - barW - 5, y);
    });
  }
  // Levels over the candles, with each cohort's pain readable on the line.
  // Pain reads sit in the middle of the plot — the left edge belongs to the
  // fuel ladder — and use a larger font so the percentages read at a glance.
  ctx.textBaseline = "middle";
  const centerLabelYs = [];
  const centerX = margin.left + plotW / 2;
  levels.forEach((level) => {
    if (!inDomain(level.value)) return;
    const y = yAt(level.value);
    ctx.strokeStyle = level.color;
    ctx.lineWidth = 1.4;
    ctx.setLineDash(level.dashed ? [5, 4] : []);
    ctx.beginPath();
    ctx.moveTo(margin.left, y);
    ctx.lineTo(width - margin.right, y);
    ctx.stroke();
    ctx.setLineDash([]);
    if (level.pain) {
      // Above the line first; fall to below it when another label already
      // claimed that slot.
      let labelY = y - 10;
      if (!claimLabelSlot(centerLabelYs, labelY, 16)) {
        labelY = y + 12;
        if (!claimLabelSlot(centerLabelYs, labelY, 16)) labelY = null;
      }
      if (labelY !== null) {
        ctx.font = POS_PAIN_FONT;
        ctx.fillStyle = level.color;
        ctx.textAlign = "center";
        ctx.fillText(`${level.pain} (${level.cohort} ${level.side})`, centerX, labelY);
        ctx.font = CHART.font11;
      }
    }
  });
  const legend = levels.map((level) => ({ color: level.color, label: level.label }));
  if (fuelBins.length) legend.push({ color: POS_COLORS.neutral, label: "left gutter: liquidation fuel $ by price" });
  if (wallBins.length) legend.push({ color: POS_COLORS.tp, label: "right gutter: stop/TP walls $ by price" });
  if (allCandles.length) {
    legend.push({ color: POS_COLORS.neutral, label: "scroll to zoom · drag to pan · double-click resets" });
  }
  renderPositioningLegend(els.positioningPriceLegend, legend);
}

// Compact positioning read on the Setups page: the cohort engine's take on
// today's potential trades (rank runs check exactly these coins after the
// BTC/ETH regime pass).
async function renderTodayPositioning() {
  const host = els.todayPositioning;
  if (!host) return;
  if (!app.positioningRankings) {
    try {
      app.positioningRankings = await api("/api/positioning/rankings");
    } catch (_) {
      return; // keep the placeholder; the next scan poll retries
    }
  }
  const data = app.positioningRankings;
  if (!data || !data.available) {
    host.innerHTML =
      '<p class="pos-muted">No positioning read yet — open Positioning and run rank to check today’s setups.</p>';
    return;
  }
  const stamp = String(data.generated_at || "?").slice(0, 16).replace("T", " ");
  const todayCoins = app.todayCoins || [];
  const ranked = new Map((data.rankings || []).map((row) => [row.coin, row]));
  const regime = data.regime || {};
  const caps = [];
  if (regime.cap_alt_longs) caps.push("alt LONGS capped");
  if (regime.cap_alt_shorts) caps.push("alt SHORTS capped");
  const capLine = caps.length
    ? `<p class="pos-cap-flag">Regime: ${escapeAttr(caps.join(" · "))}</p>`
    : "";
  if (!todayCoins.length) {
    host.innerHTML = `<p class="pos-muted">No setups in today's scan yet.</p>${capLine}`;
    return;
  }
  // Every potential trade gets a row; coins the last rank run didn't cover
  // show as "not ranked" instead of silently disappearing. A coin with an HL
  // read has a Hyperliquid perp — its only gap is that the last rank run
  // predates it (or the candidate cap cut it), so say that instead of wrongly
  // blaming a missing perp.
  const candidatesByCoin = new Map(
    (app.todayCandidates || []).map((candidate) => [candidate.coin, candidate])
  );
  const missing = todayCoins.filter((coin) => !ranked.has(coin));
  const body = todayCoins
    .map((coin) => {
      const row = ranked.get(coin);
      if (!row) {
        const onHyperliquid = !!candidatesByCoin.get(coin)?.hl;
        const note = onHyperliquid
          ? "Not covered by the last rank run — run rank to include it."
          : "No Hyperliquid perp, so the cohort engine cannot read it.";
        return `
          <tr>
            <td><b>${escapeAttr(coin)}</b></td>
            <td>${positioningDirectionBadge("")}</td>
            <td class="pos-muted">not in last rank</td>
            <td class="pos-factor-cell pos-muted">${note}</td>
          </tr>`;
      }
      const conviction = Number(row.conviction || 0);
      const filled = Math.max(0, Math.min(100, conviction));
      const capped = row.regime_capped ? ' <span class="pos-capped" title="Capped by the BTC/ETH regime layer">⛔</span>' : "";
      return `
        <tr>
          <td><b>${escapeAttr(row.coin)}</b></td>
          <td>${positioningDirectionBadge(row.direction)}</td>
          <td>
            <span class="pos-conviction">
              <span class="pos-conviction-bar"><i style="width:${filled}%"></i></span>
              <span class="pos-conviction-value">${conviction.toFixed(1)}</span>${capped}
            </span>
          </td>
          <td class="pos-factor-cell">${escapeAttr((row.top_factors || [])[0] || "—")}</td>
        </tr>`;
    })
    .join("");
  const staleNote = missing.length
    ? `<p class="pos-muted">Last rank predates this scan — ${escapeAttr(missing.join(", "))} not covered yet.</p>`
    : "";
  host.innerHTML = `
    <p class="pos-muted pos-dateline">Cohort engine read on today's setups · last rank ${escapeAttr(stamp)}</p>
    ${capLine}${staleNote}
    <div class="table-wrap">
      <table class="today-positioning-table">
        <thead><tr><th>Coin</th><th>Direction</th><th>Conviction /100</th><th>Top factor</th></tr></thead>
        <tbody>${body}</tbody>
      </table>
    </div>`;
}

// Wheel-zoom / drag-pan / double-click-reset for the positioning price map.
function setupPositioningMapInteractions() {
  const canvas = els.positioningPriceCanvas;
  if (!canvas) return;
  const total = () => (app.positioningMap?.candles || []).length;
  canvas.addEventListener("wheel", (event) => {
    const count = total();
    if (!count) return;
    event.preventDefault();
    const window_ = positioningZoomWindow(count);
    const size = window_.end - window_.start;
    const rect = canvas.getBoundingClientRect();
    const anchorRatio = Math.min(1, Math.max(0, (event.clientX - rect.left) / rect.width));
    const anchor = window_.start + anchorRatio * size;
    const nextSize = Math.round(Math.min(count, Math.max(8, size * (event.deltaY > 0 ? 1.25 : 0.8))));
    let start = Math.round(anchor - anchorRatio * nextSize);
    start = Math.max(0, Math.min(start, count - nextSize));
    app.positioningMapZoom = { start, end: start + nextSize };
    positioningMapRedraw();
  }, { passive: false });
  canvas.addEventListener("pointerdown", (event) => {
    const count = total();
    if (!count) return;
    canvas.setPointerCapture(event.pointerId);
    const window_ = positioningZoomWindow(count);
    app.positioningMapDrag = { startX: event.clientX, start: window_.start, size: window_.end - window_.start };
  });
  canvas.addEventListener("pointermove", (event) => {
    const drag = app.positioningMapDrag;
    const count = total();
    if (!drag || !count) return;
    const rect = canvas.getBoundingClientRect();
    const perCandle = rect.width / drag.size;
    const shift = Math.round((drag.startX - event.clientX) / perCandle);
    let start = Math.max(0, Math.min(drag.start + shift, count - drag.size));
    app.positioningMapZoom = { start, end: start + drag.size };
    positioningMapRedraw();
  });
  const endDrag = () => { app.positioningMapDrag = null; };
  canvas.addEventListener("pointerup", endDrag);
  canvas.addEventListener("pointercancel", endDrag);
  canvas.addEventListener("dblclick", () => {
    app.positioningMapZoom = null;
    positioningMapRedraw();
  });
}
setupPositioningMapInteractions();

// Shared bar renderer for the fuel / walls / cascade panels. Bars sit at real
// price positions; `grouped` splits each price slot between the series.
function drawPositioningBars(canvas, legendHost, series, options = {}) {
  const frame = onchainCanvas(canvas);
  if (!frame) return;
  const { ctx, width, height } = frame;
  const colors = onchainChartColors();
  ctx.fillStyle = colors.paper;
  ctx.fillRect(0, 0, width, height);
  const active = (series || []).filter((entry) => entry.points && entry.points.length);
  renderPositioningLegend(legendHost, (series || []).map((entry) => ({ color: entry.color, label: entry.label })));
  if (!active.length) {
    drawOnchainEmptyChart(ctx, width, height, options.emptyText || "No data", colors);
    canvas._posHover = null;
    return;
  }
  const xs = [...new Set(active.flatMap((entry) => entry.points.map((point) => point.x)))].sort((a, b) => a - b);
  let xMin = xs[0];
  let xMax = xs[xs.length - 1];
  if (Number.isFinite(options.markX)) {
    xMin = Math.min(xMin, options.markX);
    xMax = Math.max(xMax, options.markX);
  }
  if (!(xMax > xMin)) {
    xMin -= 1;
    xMax += 1;
  }
  let slot = xMax - xMin;
  for (let i = 1; i < xs.length; i += 1) slot = Math.min(slot, xs[i] - xs[i - 1]);
  const span = xMax - xMin + slot;
  const yMax = Math.max(...active.flatMap((entry) => entry.points.map((point) => point.y)), 1e-9);
  const margin = { top: 12, right: 16, bottom: 24, left: 46 };
  const plotW = Math.max(1, width - margin.left - margin.right);
  const plotH = Math.max(1, height - margin.top - margin.bottom);
  const xAt = (value) => margin.left + ((value - xMin + slot / 2) / span) * plotW;
  const yAt = (value) => margin.top + (1 - value / yMax) * plotH;
  ctx.font = CHART.font11;
  ctx.textAlign = "right";
  ctx.textBaseline = "middle";
  // Values are $M; small books need extra decimals to stay distinguishable.
  const yDigits = yMax >= 100 ? 0 : yMax >= 10 ? 1 : yMax >= 1 ? 2 : 3;
  for (let i = 0; i <= 3; i += 1) {
    const value = (yMax * i) / 3;
    const y = yAt(value);
    ctx.strokeStyle = colors.line;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(margin.left, y);
    ctx.lineTo(width - margin.right, y);
    ctx.stroke();
    ctx.fillStyle = colors.faint;
    ctx.fillText(value.toFixed(yDigits), margin.left - 5, y);
  }
  const slotPx = Math.max(2, (slot / span) * plotW);
  const groups = options.grouped ? active.length : 1;
  const barW = Math.max(1.5, (slotPx * 0.72) / groups);
  active.forEach((entry, seriesIndex) => {
    ctx.fillStyle = entry.color;
    entry.points.forEach((point) => {
      const center = xAt(point.x);
      const offset = options.grouped ? (seriesIndex - (groups - 1) / 2) * barW : 0;
      const y = yAt(point.y);
      ctx.fillRect(center + offset - barW / 2, y, barW, Math.max(1, height - margin.bottom - y));
    });
  });
  if (Number.isFinite(options.markX)) {
    const x = xAt(options.markX);
    ctx.strokeStyle = POS_COLORS.mark;
    ctx.lineWidth = 1.4;
    ctx.setLineDash([5, 4]);
    ctx.beginPath();
    ctx.moveTo(x, margin.top);
    ctx.lineTo(x, height - margin.bottom);
    ctx.stroke();
    ctx.setLineDash([]);
  }
  ctx.fillStyle = colors.faint;
  ctx.textAlign = "center";
  ctx.textBaseline = "top";
  for (let i = 0; i <= 4; i += 1) {
    const value = xMin + ((xMax - xMin) * i) / 4;
    ctx.fillText(fmtPrice(value), xAt(value), height - margin.bottom + 6);
  }
  // Hover model: one entry per price bin with every series' $ amount, so the
  // tooltip can answer "how much money sits at this price".
  canvas._posHover = {
    radius: Math.max(slotPx / 2 + 2, 8),
    points: xs.map((x) => ({
      px: xAt(x),
      price: x,
      entries: active
        .map((entry) => {
          const point = entry.points.find((candidate) => candidate.x === x);
          return point ? { label: entry.label, color: entry.color, usd: point.y * 1e6 } : null;
        })
        .filter(Boolean),
    })),
  };
  attachPositioningBarTooltip(canvas);
}

// Lazily bind the shared tooltip to a bar-chart canvas (fuel/walls/cascade).
function attachPositioningBarTooltip(canvas) {
  if (!canvas || canvas._posHoverBound || !els.positioningTooltip) return;
  canvas._posHoverBound = true;
  const tooltip = els.positioningTooltip;
  const hide = () => { tooltip.hidden = true; };
  canvas.addEventListener("mouseleave", hide);
  canvas.addEventListener("mousemove", (event) => {
    const model = canvas._posHover;
    if (!model) return hide();
    const rect = canvas.getBoundingClientRect();
    const x = event.clientX - rect.left;
    let best = null;
    model.points.forEach((point) => {
      const distance = Math.abs(point.px - x);
      if (distance <= model.radius && (!best || distance < best.distance)) best = { ...point, distance };
    });
    if (!best || !best.entries.length) return hide();
    tooltip.innerHTML = `
      <b>${fmtPrice(best.price)}</b>
      ${best.entries
        .map(
          (entry) =>
            `<span class="pos-legend-item"><i style="background:${escapeAttr(entry.color)}"></i>${escapeAttr(entry.label)}: <b>&nbsp;${fmtMoney(entry.usd)}</b></span>`
        )
        .join("")}`;
    tooltip.hidden = false;
    const pad = 14;
    const tw = tooltip.offsetWidth;
    const th = tooltip.offsetHeight;
    let left = event.clientX + pad;
    if (left + tw > window.innerWidth - 8) left = event.clientX - tw - pad;
    let top = event.clientY - th / 2;
    top = Math.max(8, Math.min(top, window.innerHeight - th - 8));
    tooltip.style.left = `${left}px`;
    tooltip.style.top = `${top}px`;
  });
}

function drawPositioningFuel(canvas, payload) {
  const bins = (payload.layers || {}).liquidation_fuel || [];
  const point = (row) => ({
    x: (Number(row.price_low) + Number(row.price_high)) / 2,
    y: Number(row.liquidation_usd || 0) / 1e6,
  });
  drawPositioningBars(
    canvas,
    els.positioningFuelLegend,
    [
      { label: "below mark (long liqs)", color: POS_COLORS.short, points: bins.filter((row) => row.side === "below").map(point) },
      { label: "above mark (short liqs)", color: POS_COLORS.long, points: bins.filter((row) => row.side !== "below").map(point) },
    ],
    { markX: Number(payload.mark_px || 0) || undefined, emptyText: "No liquidation fuel data" }
  );
}

function drawPositioningWalls(canvas, payload) {
  const walls = (payload.layers || {}).stop_tp_walls || {};
  const bins = walls.bins || [];
  const center = (row) => (Number(row.price_low) + Number(row.price_high)) / 2;
  const series = [
    {
      label: "sell stops",
      color: POS_COLORS.short,
      points: bins.map((row) => ({ x: center(row), y: Number(row.stop_sell_usd || 0) / 1e6 })).filter((p) => p.y > 0),
    },
    {
      label: "buy stops",
      color: POS_COLORS.long,
      points: bins.map((row) => ({ x: center(row), y: Number(row.stop_buy_usd || 0) / 1e6 })).filter((p) => p.y > 0),
    },
    {
      label: "take profits",
      color: POS_COLORS.tp,
      points: bins
        .map((row) => ({ x: center(row), y: (Number(row.tp_sell_usd || 0) + Number(row.tp_buy_usd || 0)) / 1e6 }))
        .filter((p) => p.y > 0),
    },
  ];
  const unsized = walls.unsized_position_tpsl_counts || {};
  if (els.positioningWallsTitle) {
    els.positioningWallsTitle.textContent = `Stop / take-profit walls ($M) · unsized TP/SL: ${unsized.stop || 0}s/${unsized.take_profit || 0}tp`;
  }
  drawPositioningBars(canvas, els.positioningWallsLegend, series, {
    markX: Number(payload.mark_px || 0) || undefined,
    grouped: true,
    emptyText: "No stop/TP wall data",
  });
}

function drawPositioningCascade(canvas, ladder) {
  const series = [];
  const absorbed = [];
  [["down", POS_COLORS.short, "down CASCADE"], ["up", POS_COLORS.long, "up CASCADE"]].forEach(([direction, color, label]) => {
    const steps = ((ladder || {})[direction] || {}).steps || [];
    const activePoints = [];
    steps.forEach((step) => {
      const value = Number(step.triggered_usd || 0) / 1e6;
      if (!(value > 0)) return;
      const point = { x: Number(step.price), y: value };
      if (step.self_sustaining) activePoints.push(point);
      else absorbed.push(point);
    });
    series.push({ label, color, points: activePoints });
  });
  series.unshift({ label: "absorbed", color: POS_COLORS.neutral, points: absorbed });
  drawPositioningBars(canvas, els.positioningCascadeLegend, series, {
    markX: Number((ladder || {}).mark_px || 0) || undefined,
    emptyText: "No cascade ladder — run flow",
  });
}

init().catch((error) => {
  console.error(error);
  els.chartTitle.textContent = "UI error";
  els.selectedTrade.textContent = error.message;
});

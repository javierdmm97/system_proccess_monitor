/**
 * Main dashboard entrypoint.
 * Wires WebSocket live feed and REST polling to all chart/widget updaters.
 */

import {
  initCharts,
  loadHistoryIntoChart,
  updateCoreChart,
  updateGlobalCpu,
  updateHeatmap,
  updateIrqCtxChart,
} from "./charts.js";
import { exportPDF } from "./pdf_export.js";
import {
  updateEvents,
  updateInterruptSources,
  updatePeaks,
  updateSampleCount,
  updateSynthesis,
  updateTopBar,
  updateTopProcesses,
} from "./widgets.js";

const WS_URL = `ws://${location.host}/ws/live`;
const API_BASE = "/api";

let currentInterval = "5m";
let ws = null;
let autoRefresh = true;
let restPollTimer = null;

// ── Bootstrap ──────────────────────────────────────────────────────────────

document.addEventListener("DOMContentLoaded", () => {
  // Chart init is optional — if CDN fails, live data and REST still work
  try {
    initCharts();
  } catch (e) {
    console.warn("Chart init failed (CDN unavailable?):", e);
  }
  setupControls();
  // Always connect WS and start polling regardless of chart state
  connectWS();
  startRestPolling();
});

// ── Controls ───────────────────────────────────────────────────────────────

function setupControls() {
  const select = document.getElementById("interval-select");
  const checkbox = document.getElementById("auto-refresh");
  const exportBtn = document.getElementById("export-btn");

  select?.addEventListener("change", e => {
    currentInterval = e.target.value;
    fetchHistory();
    fetchAnalysis();
    fetchEvents();
    fetchInterruptSources();
  });

  checkbox?.addEventListener("change", e => {
    autoRefresh = e.target.checked;
    if (autoRefresh) {
      connectWS();
      startRestPolling();
    } else {
      ws?.close();
      clearInterval(restPollTimer);
    }
  });

  exportBtn?.addEventListener("click", exportPDF);
}

// ── WebSocket ──────────────────────────────────────────────────────────────

function connectWS() {
  if (ws && ws.readyState <= WebSocket.OPEN) return;

  ws = new WebSocket(WS_URL);

  ws.onmessage = e => {
    const data = JSON.parse(e.data);
    if (data.type === "ping") return;
    handleLiveSnapshot(data);
  };

  ws.onerror = () => setTimeout(connectWS, 3000);
  ws.onclose = () => { if (autoRefresh) setTimeout(connectWS, 3000); };
}

function handleLiveSnapshot(s) {
  updateTopBar(s);
  updateTopProcesses(s.top_processes);
  try {
    updateGlobalCpu(s);
    updateHeatmap(s.cores);
    updateCoreChart(s.cores);
    updateIrqCtxChart(s.irqs_per_sec, s.ctx_switches_s);
  } catch (e) {
    console.warn("Chart update error:", e);
  }
}

// ── REST polling ───────────────────────────────────────────────────────────

function startRestPolling() {
  fetchHistory();
  fetchAnalysis();
  fetchEvents();
  fetchSampleCount();
  fetchInterruptSources();

  // Refresh slow-moving data every 10 seconds
  clearInterval(restPollTimer);
  restPollTimer = setInterval(() => {
    if (!autoRefresh) return;
    fetchAnalysis();
    fetchEvents();
    fetchSampleCount();
    fetchPeaks();
    fetchInterruptSources();
  }, 10_000);
}

async function fetchHistory() {
  try {
    const res = await fetch(`${API_BASE}/metrics/history?interval=${currentInterval}`);
    const data = await res.json();
    loadHistoryIntoChart(data.points);
  } catch (e) { /* ignore */ }
}

async function fetchAnalysis() {
  try {
    const res = await fetch(`${API_BASE}/analysis/report?interval=${currentInterval}`);
    const data = await res.json();
    updateSynthesis(data);
  } catch (e) { /* ignore */ }
  fetchPeaks();
}

async function fetchPeaks() {
  try {
    const res = await fetch(`${API_BASE}/analysis/peaks?limit=10&threshold=3.0`);
    const data = await res.json();
    updatePeaks(data);
  } catch (e) { /* ignore */ }
}

async function fetchEvents() {
  try {
    const res = await fetch(`${API_BASE}/events?interval=${currentInterval}&limit=50`);
    const data = await res.json();
    updateEvents(data);
  } catch (e) { /* ignore */ }
}

async function fetchSampleCount() {
  try {
    const res = await fetch(`${API_BASE}/stats/sample_count`);
    const data = await res.json();
    updateSampleCount(data.total_samples);
  } catch (e) { /* ignore */ }
}

async function fetchInterruptSources() {
  try {
    const res = await fetch(`${API_BASE}/processes/interrupts?interval=${currentInterval}&limit=5`);
    const data = await res.json();
    updateInterruptSources(data);
  } catch (e) { /* ignore */ }
}

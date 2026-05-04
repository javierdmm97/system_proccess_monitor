/**
 * Chart.js instances and update functions.
 * All charts are module-level singletons initialized once.
 */

const CHART_OPTS = {
  animation: false,
  responsive: true,
  maintainAspectRatio: true,
  plugins: { legend: { labels: { color: "#8b949e", font: { size: 11 } } } },
  scales: {
    x: { ticks: { color: "#8b949e", font: { size: 10 }, maxTicksLimit: 8 }, grid: { color: "#21262d" } },
    y: { ticks: { color: "#8b949e", font: { size: 10 } }, grid: { color: "#21262d" }, min: 0, max: 100 },
  },
};

let globalCpuChart = null;
let coresChart = null;
let irqCtxChart = null;

// Rolling data buffers for the global CPU line chart
const MAX_POINTS = 120;
const tsLabels = [];
const cpuUserData = [];
const cpuSystemData = [];
const cpuIowaitData = [];
const cpuSoftirqData = [];

export function initCharts() {
  const globalCtx = document.getElementById("chart-global-cpu")?.getContext("2d");
  if (globalCtx) {
    globalCpuChart = new Chart(globalCtx, {
      type: "line",
      data: {
        labels: tsLabels,
        datasets: [
          { label: "User", data: cpuUserData, borderColor: "#388bfd", backgroundColor: "#388bfd22", fill: true, borderWidth: 1.5, pointRadius: 0 },
          { label: "System", data: cpuSystemData, borderColor: "#f0883e", backgroundColor: "#f0883e22", fill: true, borderWidth: 1.5, pointRadius: 0 },
          { label: "IOWait", data: cpuIowaitData, borderColor: "#d29922", backgroundColor: "#d2992222", fill: true, borderWidth: 1.5, pointRadius: 0 },
          { label: "SoftIRQ", data: cpuSoftirqData, borderColor: "#bc8cff", backgroundColor: "#bc8cff22", fill: true, borderWidth: 1.5, pointRadius: 0 },
        ],
      },
      options: { ...CHART_OPTS, scales: { ...CHART_OPTS.scales, y: { ...CHART_OPTS.scales.y, stacked: false } } },
    });
  }

  const coresCtx = document.getElementById("chart-cpu-cores")?.getContext("2d");
  if (coresCtx) {
    coresChart = new Chart(coresCtx, {
      type: "bar",
      data: { labels: [], datasets: [{ label: "Core %", data: [], backgroundColor: "#388bfd88", borderColor: "#388bfd", borderWidth: 1 }] },
      options: { ...CHART_OPTS, plugins: { ...CHART_OPTS.plugins, legend: { display: false } } },
    });
  }

  const irqCtx = document.getElementById("chart-irq-ctx")?.getContext("2d");
  if (irqCtx) {
    irqCtxChart = new Chart(irqCtx, {
      type: "bar",
      data: {
        labels: ["IRQs/s", "Ctx Sw/s (÷100)"],
        datasets: [{ label: "Rate", data: [0, 0], backgroundColor: ["#f0883e88", "#d2992288"], borderColor: ["#f0883e", "#d29922"], borderWidth: 1 }],
      },
      options: {
        ...CHART_OPTS,
        scales: {
          x: { ticks: { color: "#8b949e" }, grid: { color: "#21262d" } },
          y: { ticks: { color: "#8b949e" }, grid: { color: "#21262d" }, min: 0 },
        },
        plugins: { ...CHART_OPTS.plugins, legend: { display: false } },
      },
    });
  }
}

export function updateGlobalCpu(snapshot) {
  if (!globalCpuChart) return;

  const label = new Date(snapshot.ts * 1000).toLocaleTimeString();
  tsLabels.push(label);
  cpuUserData.push(snapshot.cpu_user_pct);
  cpuSystemData.push(snapshot.cpu_system_pct);
  cpuIowaitData.push(snapshot.cpu_iowait_pct);
  cpuSoftirqData.push(snapshot.cpu_softirq_pct);

  if (tsLabels.length > MAX_POINTS) {
    tsLabels.shift(); cpuUserData.shift(); cpuSystemData.shift();
    cpuIowaitData.shift(); cpuSoftirqData.shift();
  }

  globalCpuChart.update("none");
}

export function loadHistoryIntoChart(points) {
  if (!globalCpuChart || !points?.length) return;

  tsLabels.length = 0; cpuUserData.length = 0; cpuSystemData.length = 0;
  cpuIowaitData.length = 0; cpuSoftirqData.length = 0;

  points.forEach(p => {
    tsLabels.push(new Date(p.ts * 1000).toLocaleTimeString());
    cpuUserData.push(p.cpu_user_pct);
    cpuSystemData.push(p.cpu_system_pct);
    cpuIowaitData.push(p.cpu_iowait_pct);
    cpuSoftirqData.push(p.cpu_softirq_pct);
  });

  globalCpuChart.update("none");
}

export function updateCoreChart(cores) {
  if (!coresChart || !cores?.length) return;
  coresChart.data.labels = cores.map(c => `C${c.core_id}`);
  coresChart.data.datasets[0].data = cores.map(c => c.usage_pct);
  coresChart.data.datasets[0].backgroundColor = cores.map(c => _coreColor(c.usage_pct, "44"));
  coresChart.data.datasets[0].borderColor = cores.map(c => _coreColor(c.usage_pct, "ff"));
  coresChart.update("none");
}

export function updateIrqCtxChart(irqs, ctx) {
  if (!irqCtxChart) return;
  irqCtxChart.data.datasets[0].data = [irqs, ctx / 100];
  irqCtxChart.update("none");
}

/** Interpolate green→yellow→red based on cpu % */
function _coreColor(pct, alpha = "ff") {
  const t = Math.min(pct / 100, 1);
  if (t < 0.5) {
    const r = Math.round(t * 2 * 240);
    return `rgba(${r},200,50,0.${alpha === "ff" ? "9" : "3"})`;
  }
  const r = 240;
  const g = Math.round((1 - (t - 0.5) * 2) * 200);
  return `rgba(${r},${g},50,0.${alpha === "ff" ? "9" : "3"})`;
}

/** Update CPU heatmap cells */
export function updateHeatmap(cores) {
  const container = document.getElementById("heatmap-container");
  if (!container || !cores?.length) return;

  if (container.children.length !== cores.length) {
    container.innerHTML = "";
    cores.forEach((c, i) => {
      const wrapper = document.createElement("div");
      wrapper.className = "heatmap-core";
      wrapper.innerHTML = `<div class="heatmap-cell" id="hm-${i}"></div><span class="heatmap-label">C${i}</span>`;
      container.appendChild(wrapper);
    });
  }

  cores.forEach((c, i) => {
    const cell = document.getElementById(`hm-${i}`);
    if (cell) cell.style.backgroundColor = _heatmapColor(c.usage_pct);
  });
}

function _heatmapColor(pct) {
  const t = Math.min(pct / 100, 1);
  const r = Math.round(t * 248);
  const g = Math.round((1 - t) * 180);
  return `rgb(${r},${g},40)`;
}

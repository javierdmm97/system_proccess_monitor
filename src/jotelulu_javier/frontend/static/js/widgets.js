/** DOM update helpers for the top metrics bar and list widgets. */

function fmt(v, decimals = 1, unit = "%") {
  if (v == null || isNaN(v)) return "—";
  return `${Number(v).toFixed(decimals)}${unit}`;
}

function fmtBytes(bytes) {
  if (!bytes) return "—";
  const gb = bytes / 1_073_741_824;
  return gb >= 1 ? `${gb.toFixed(1)} GB` : `${(bytes / 1_048_576).toFixed(0)} MB`;
}

function fmtRate(v) {
  if (v == null) return "—";
  if (v >= 1_000_000) return `${(v / 1_000_000).toFixed(1)}M`;
  if (v >= 1_000) return `${(v / 1_000).toFixed(1)}K`;
  return v.toFixed(0);
}

function fmtTs(ts) {
  return new Date(ts * 1000).toLocaleTimeString();
}

export function updateTopBar(s) {
  setText("m-cpu-total", fmt(s.cpu_total_pct));
  setText("m-irqs", fmtRate(s.irqs_per_sec) + "/s");
  setText("m-ctx", fmtRate(s.ctx_switches_s) + "/s");
  setText("m-load", fmt(s.load_avg_1m));
  setText("m-iowait", fmt(s.cpu_iowait_pct));
  setText("m-ram", fmtBytes(s.ram_used_bytes) + " / " + fmtBytes(s.ram_total_bytes));
  setText("m-procs", `${s.processes_run}R / ${s.processes_disk}D`);
}

export function updateTopProcesses(procs) {
  const el = document.getElementById("top-processes-list");
  if (!el) return;
  el.innerHTML = (procs || []).map(p => `
    <div class="proc-row">
      <span class="proc-name" title="${p.name}">${p.name}</span>
      <div class="proc-bar"><div class="proc-bar-fill" style="width:${Math.min(p.cpu_pct, 100)}%"></div></div>
      <span class="proc-cpu">${fmt(p.cpu_pct)}</span>
    </div>`).join("") || "<div style='color:#8b949e;padding:8px'>No process data yet</div>";
}

export function updateInterruptSources(sources) {
  const el = document.getElementById("interrupt-sources-list");
  if (!el) return;
  el.innerHTML = (sources || []).map(s => `
    <div class="irq-row">
      <span class="proc-name" title="${s.source_name}">${s.source_name}</span>
      <span class="proc-cpu">${fmtRate(s.total_count)}</span>
    </div>`).join("") || "<div style='color:#8b949e;padding:8px'>No interrupt data</div>";
}

export function updateSynthesis(report) {
  setText("synthesis-summary", report?.summary || "Collecting data...");

  const causesList = document.getElementById("causes-list");
  if (causesList && report?.causes) {
    causesList.innerHTML = report.causes.map(c => `
      <li class="${c.severity}">
        <strong>${c.category}</strong><br>
        <span style="color:#8b949e">${c.description}</span>
      </li>`).join("") || "<li>No issues detected</li>";
  }

  const solutionsList = document.getElementById("solutions-list");
  if (solutionsList && report?.solutions) {
    solutionsList.innerHTML = report.solutions.map(s => `
      <li class="low">
        <strong>${s.title}</strong><br>
        <span style="color:#8b949e">${s.description}</span>
      </li>`).join("");
  }
}

export function updatePeaks(data) {
  setText("peaks-count", `${data.total_count} total`);
  const tbody = document.getElementById("peaks-body");
  if (!tbody) return;
  tbody.innerHTML = (data.peaks || []).map((p, i) => `
    <tr>
      <td>${i + 1}</td>
      <td>${fmtTs(p.ts)}</td>
      <td class="${p.cpu_pct >= 50 ? "peak-cpu-high" : ""}">${fmt(p.cpu_pct)}</td>
      <td>${p.duration_s?.toFixed(1) ?? "—"}s</td>
      <td>${p.proc_name || "—"}</td>
    </tr>`).join("") || '<tr><td colspan="5" style="color:#8b949e;text-align:center">No peaks recorded yet</td></tr>';
}

export function updateSampleCount(count) {
  setText("sample-count", `${count.toLocaleString()} samples`);
}

export function updateEvents(events) {
  const el = document.getElementById("events-list");
  if (!el) return;
  el.innerHTML = (events || []).map(e => `
    <div class="event-row ${e.level}">
      <span class="event-ts">${fmtTs(e.ts)}</span>
      <span class="event-source">${e.source}</span>
      <span class="event-msg" title="${escHtml(e.message)}">${escHtml(e.message)}</span>
    </div>`).join("") || "<div style='color:#8b949e;padding:8px'>No events</div>";
}

function setText(id, text) {
  const el = document.getElementById(id);
  if (el) el.textContent = text;
}

function escHtml(str) {
  return String(str).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

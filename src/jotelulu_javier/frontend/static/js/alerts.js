/**
 * Alerts page — manages alert rules and displays triggered alerts.
 */

const API_RULES = "/api/alerts/rules";
const API_ALERTS = "/api/alerts";

document.addEventListener("DOMContentLoaded", () => {
  loadRules();
  loadAlerts();
  setupForm();
  document.getElementById("refresh-alerts-btn")?.addEventListener("click", loadAlerts);
});

// ── Rules ──────────────────────────────────────────────────────────────────

async function loadRules() {
  try {
    const res = await fetch(API_RULES);
    const rules = await res.json();
    renderRules(rules);
  } catch { /* ignore */ }
}

function renderRules(rules) {
  const tbody = document.getElementById("rules-body");
  const empty = document.getElementById("rules-empty");
  tbody.innerHTML = "";

  if (rules.length === 0) {
    empty.style.display = "block";
    return;
  }
  empty.style.display = "none";

  for (const r of rules) {
    const tr = document.createElement("tr");
    const opLabel = { gt: ">", gte: "≥", lt: "<", lte: "≤" }[r.operator] || r.operator;
    tr.innerHTML = `
      <td>${r.id}</td>
      <td>${escHtml(r.name)}</td>
      <td>${escHtml(r.metric)}</td>
      <td>${opLabel} ${r.threshold}</td>
      <td>${r.cooldown_s}s</td>
      <td>${r.webhook_url ? '<span title="' + escHtml(r.webhook_url) + '">✓</span>' : '—'}</td>
      <td class="${r.enabled ? 'rule-enabled' : 'rule-disabled'}">${r.enabled ? "enabled" : "disabled"}</td>
      <td>
        <button class="btn-toggle" data-id="${r.id}" data-enabled="${r.enabled}">
          ${r.enabled ? "Disable" : "Enable"}
        </button>
        <button class="btn-delete-rule" data-id="${r.id}">Delete</button>
      </td>
    `;
    tbody.appendChild(tr);
  }

  tbody.querySelectorAll(".btn-toggle").forEach(btn => {
    btn.addEventListener("click", () => toggleRule(btn.dataset.id, btn.dataset.enabled === "true"));
  });
  tbody.querySelectorAll(".btn-delete-rule").forEach(btn => {
    btn.addEventListener("click", () => deleteRule(btn.dataset.id));
  });
}

async function toggleRule(id, currentlyEnabled) {
  try {
    await fetch(`${API_RULES}/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ enabled: !currentlyEnabled }),
    });
    loadRules();
  } catch { /* ignore */ }
}

async function deleteRule(id) {
  if (!confirm("Delete this alert rule?")) return;
  try {
    await fetch(`${API_RULES}/${id}`, { method: "DELETE" });
    loadRules();
    loadAlerts();
  } catch { /* ignore */ }
}

// ── Triggered alerts ────────────────────────────────────────────────────────

async function loadAlerts() {
  try {
    const res = await fetch(`${API_ALERTS}?limit=50`);
    const alerts = await res.json();
    renderAlerts(alerts);
  } catch { /* ignore */ }
}

function renderAlerts(alerts) {
  const tbody = document.getElementById("alerts-body");
  const empty = document.getElementById("alerts-empty");
  tbody.innerHTML = "";

  if (alerts.length === 0) {
    empty.style.display = "block";
    return;
  }
  empty.style.display = "none";

  for (const a of alerts) {
    const tr = document.createElement("tr");
    const dt = new Date(a.ts * 1000).toLocaleString();
    tr.innerHTML = `
      <td>${dt}</td>
      <td>${escHtml(a.name || String(a.rule_id))}</td>
      <td>${a.metric_value.toFixed(2)}</td>
      <td>${escHtml(a.message)}</td>
    `;
    tbody.appendChild(tr);
  }
}

// ── Create rule form ────────────────────────────────────────────────────────

function setupForm() {
  document.getElementById("rule-form")?.addEventListener("submit", async e => {
    e.preventDefault();
    const body = {
      name: document.getElementById("rule-name").value.trim(),
      metric: document.getElementById("rule-metric").value,
      operator: document.getElementById("rule-operator").value,
      threshold: parseFloat(document.getElementById("rule-threshold").value),
      cooldown_s: parseInt(document.getElementById("rule-cooldown").value, 10),
      webhook_url: document.getElementById("rule-webhook").value.trim(),
    };
    try {
      const res = await fetch(API_RULES, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      if (res.ok) {
        document.getElementById("rule-form").reset();
        loadRules();
      }
    } catch { /* ignore */ }
  });
}

// ── Helpers ─────────────────────────────────────────────────────────────────

function escHtml(s) {
  return String(s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

"use strict";

const statusNode = document.getElementById("status");
const outputNode = document.getElementById("output");
const statusDot = document.getElementById("status-dot");
const buttons = Array.from(document.querySelectorAll("[data-check]"));
let refreshingReports = false;
let latestState = { active: null, history: [], reports: [] };

function byId(id) { return document.getElementById(id); }
function formatMs(value) { return `${Number(value).toLocaleString("es-ES", { maximumFractionDigits: 1 })} ms`; }
function formatDuration(value) {
  const milliseconds = Number(value || 0);
  return milliseconds >= 1000
    ? `${(milliseconds / 1000).toLocaleString("es-ES", { maximumFractionDigits: 1 })} s`
    : `${milliseconds.toLocaleString("es-ES")} ms`;
}
function formatDate(value) {
  if (!value) return "—";
  return new Date(value).toLocaleString("es-ES", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    day: "2-digit",
    month: "short",
  });
}
function setText(id, value) { byId(id).textContent = value; }

function setBusy(running) {
  buttons.forEach((button) => {
    button.disabled = running;
    button.setAttribute("aria-disabled", String(running));
  });
}

function setGate(name, status, detail) {
  const gate = document.querySelector(`[data-gate="${name}"]`);
  if (!gate) return;
  const label = status === "passed" ? "Superada" : status === "running" ? "En curso" : status === "failed" ? "Revisar" : "Pendiente";
  gate.dataset.status = status;
  gate.querySelector("strong").textContent = label;
  gate.querySelector("small").textContent = detail;
}

function latestJob(history, check) {
  return history.find((job) => job.check === check)
    || (check !== "all" ? history.find((job) => job.check === "all") : null);
}

function renderQaMatrix(state) {
  ["backend", "quality", "frontend"].forEach((name) => {
    const job = latestJob(state.history, name);
    setGate(
      name,
      job ? job.status : "pending",
      job ? `${job.totalSteps} paso${job.totalSteps === 1 ? "" : "s"} · ${formatDate(job.startedAt)}` : "Sin ejecutar",
    );
  });
  const coverage = state.reports.find((report) => report.name === "coverage.json");
  setGate(
    "coverage",
    coverage && coverage.available ? "passed" : "pending",
    coverage && coverage.available ? `Informe ${formatDate(coverage.generatedAt)}` : "Sin informe",
  );
  const performanceJob = latestJob(state.history, "performance");
  const performance = state.reports.find((report) => report.name === "performance.json");
  setGate(
    "performance",
    performanceJob ? performanceJob.status : performance && performance.available ? "passed" : "pending",
    performance && performance.available ? `Informe ${formatDate(performance.generatedAt)}` : "Sin medir",
  );
}

function renderProgress(active) {
  const progress = byId("execution-progress");
  if (!active || active.status !== "running") {
    progress.value = active ? 100 : 0;
    setText("progress-label", active ? `${active.label} finalizada` : "Sin ejecución activa");
    setText("progress-value", active ? "100%" : "0%");
    return;
  }
  const percent = Math.max(4, Math.round((Math.max(active.step, 1) / active.totalSteps) * 100));
  progress.value = percent;
  setText("progress-label", `${active.label} · paso ${active.step} de ${active.totalSteps}`);
  setText("progress-value", `${percent}%`);
}

function renderCoverage(report) {
  const total = Number(report.totals.percent_covered);
  const covered = Number(report.totals.covered_lines);
  const statements = Number(report.totals.num_statements);
  const missing = Number(report.totals.missing_lines);
  byId("coverage-ring").style.setProperty("--coverage", `${total}%`);
  setText("coverage-percent", `${total.toFixed(1)}%`);
  setText("coverage-kpi", `${total.toFixed(1)}%`);
  setText("coverage-detail", `${covered}/${statements} líneas`);
  setText("covered-lines", covered.toLocaleString("es-ES"));
  setText("missing-lines", missing.toLocaleString("es-ES"));
  setText("total-lines", statements.toLocaleString("es-ES"));
  const badge = byId("coverage-badge");
  badge.textContent = total >= 95 ? "Excelente" : total >= 85 ? "Saludable" : "Mejorable";
  badge.className = `badge ${total >= 95 ? "" : "badge-amber"}`;

  const groups = {};
  Object.entries(report.files).forEach(([name, file]) => {
    const normalized = name.replaceAll("\\", "/");
    const match = normalized.match(/^app\/([^/]+)(?:\/|$)/);
    const group = match ? (match[1].includes(".py") ? "base" : match[1]) : "otros";
    if (!groups[group]) groups[group] = { covered: 0, total: 0 };
    groups[group].covered += file.summary.covered_lines;
    groups[group].total += file.summary.num_statements;
  });
  const modules = Object.entries(groups)
    .filter(([, value]) => value.total > 0)
    .map(([name, value]) => ({ name, value: value.covered / value.total * 100 }))
    .sort((a, b) => b.value - a.value);
  const container = byId("module-bars");
  container.textContent = "";
  modules.forEach((module) => {
    const row = document.createElement("div");
    row.className = "module-row";
    const label = document.createElement("span");
    label.textContent = module.name;
    const track = document.createElement("div");
    track.className = "mini-track";
    const fill = document.createElement("i");
    fill.style.width = `${module.value}%`;
    fill.classList.toggle("warning", module.value < 90);
    track.appendChild(fill);
    const value = document.createElement("strong");
    value.textContent = `${module.value.toFixed(1)}%`;
    row.append(label, track, value);
    container.appendChild(row);
  });
}

function renderPerformance(report) {
  const fixtures = report.fixtures;
  setText("fixtures-kpi", fixtures.length);
  const mean = fixtures.reduce((sum, item) => sum + item.average_ms, 0) / fixtures.length;
  const median = fixtures.reduce((sum, item) => sum + item.median_ms, 0) / fixtures.length;
  const maximum = Math.max(...fixtures.map((item) => item.maximum_ms));
  const throughput = fixtures.reduce((sum, item) => sum + item.throughput_mib_s, 0) / fixtures.length;
  setText("performance-kpi", formatMs(mean));
  setText("performance-median", formatMs(median));
  setText("performance-maximum", formatMs(maximum));
  setText("performance-throughput", `${throughput.toLocaleString("es-ES", { maximumFractionDigits: 2 })} MiB/s`);
  const chartMaximum = Math.max(...fixtures.map((item) => item.average_ms));
  const container = byId("performance-chart");
  container.textContent = "";
  fixtures.forEach((fixture, index) => {
    const row = document.createElement("div");
    row.className = "bar-row";
    const label = document.createElement("div");
    label.className = "bar-label";
    label.innerHTML = `<strong></strong><small></small>`;
    label.querySelector("strong").textContent = fixture.fixture;
    label.querySelector("small").textContent = `${fixture.events} eventos · ${(fixture.bytes / 1024).toFixed(1)} KiB`;
    const bar = document.createElement("div");
    bar.className = "bar-track";
    bar.setAttribute("aria-label", `${fixture.fixture}: ${formatMs(fixture.average_ms)}`);
    const fill = document.createElement("i");
    fill.style.width = `${Math.max(4, fixture.average_ms / chartMaximum * 100)}%`;
    fill.style.animationDelay = `${index * 80}ms`;
    bar.appendChild(fill);
    const value = document.createElement("strong");
    value.className = "bar-value";
    value.textContent = formatMs(fixture.average_ms);
    row.append(label, bar, value);
    container.appendChild(row);
  });

  const rows = byId("performance-rows");
  rows.textContent = "";
  fixtures.forEach((fixture) => {
    const row = document.createElement("tr");
    [
      fixture.fixture,
      fixture.events,
      formatMs(fixture.average_ms),
      formatMs(fixture.median_ms),
      formatMs(fixture.maximum_ms),
      fixture.throughput_mib_s.toLocaleString("es-ES", { maximumFractionDigits: 2 }),
    ].forEach((value) => {
      const cell = document.createElement("td");
      cell.textContent = value;
      row.appendChild(cell);
    });
    rows.appendChild(row);
  });
  setText("performance-notice", report.notice);
}

function renderHistory(history) {
  const container = byId("history-list");
  setText("history-count", `${history.length} REGISTROS`);
  container.textContent = "";
  if (!history.length) {
    container.innerHTML = '<p class="empty-chart">Todavía no hay ejecuciones en esta sesión.</p>';
    return;
  }
  history.slice(0, 10).forEach((job) => {
    const row = document.createElement("div");
    row.className = "history-row";
    row.innerHTML = `
      <span class="history-check"><i></i><strong></strong></span>
      <time></time>
      <span class="history-duration"></span>
      <b></b>
    `;
    row.querySelector("i").classList.add(job.status);
    row.querySelector("strong").textContent = job.label;
    const date = row.querySelector("time");
    date.dateTime = job.startedAt;
    date.textContent = formatDate(job.startedAt);
    row.querySelector(".history-duration").textContent = job.finishedAt ? formatDuration(job.durationMs) : "En curso";
    row.querySelector("b").textContent = job.status === "running" ? "En curso" : job.status === "passed" ? "Correcto" : "Con errores";
    row.querySelector("b").className = job.status;
    container.appendChild(row);
  });
}

function renderSummary(job) {
  const panel = byId("result-summary");
  if (!job || !job.summary) {
    panel.hidden = true;
    return;
  }
  const summary = job.summary;
  panel.hidden = false;
  panel.classList.toggle("failed", summary.status === "failed");
  setText("result-icon", summary.status === "passed" ? "✓" : "!");
  setText("result-title", summary.title);
  setText("result-description", `${summary.description} Duración: ${formatDuration(summary.durationMs)}.`);
  const metrics = byId("result-metrics");
  metrics.textContent = "";
  summary.metrics.forEach((metric) => {
    const item = document.createElement("div");
    item.innerHTML = "<small></small><strong></strong>";
    item.querySelector("small").textContent = metric.label;
    item.querySelector("strong").textContent = metric.value;
    metrics.appendChild(item);
  });
}

async function refreshReports() {
  if (refreshingReports) return;
  refreshingReports = true;
  try {
    const coverageResponse = await fetch("/api/report/coverage");
    if (coverageResponse.ok) renderCoverage(await coverageResponse.json());
    const performanceResponse = await fetch("/api/report/performance");
    if (performanceResponse.ok) renderPerformance(await performanceResponse.json());
  } finally {
    refreshingReports = false;
  }
}

async function refresh() {
  const response = await fetch("/api/status");
  if (!response.ok) throw new Error("No se pudo consultar el estado.");
  const state = await response.json();
  latestState = state;
  const active = state.active;
  const running = Boolean(active && active.status === "running");
  setBusy(running);
  renderHistory(state.history);
  renderQaMatrix(state);
  renderProgress(active);
  setText("environment-label", `${state.environment.mode} · ${state.environment.host}:${state.environment.port}`);
  setText("footer-updated", `Actualizado ${formatDate(new Date().toISOString())}`);

  buttons.forEach((button) => {
    const job = latestJob(state.history, button.dataset.check);
    button.dataset.status = job ? job.status : "pending";
  });
  if (active) {
    setText("status", `${active.label}: ${active.status === "passed" ? "correcto" : active.status === "failed" ? "falló" : "en ejecución"} (${active.step}/${active.totalSteps})`);
    statusDot.className = `status-dot ${running ? "running" : active.status}`;
    outputNode.textContent = active.output || "Iniciando…";
    setText("last-check-kpi", active.status === "running" ? "En curso" : active.status === "passed" ? "Correcta" : "Fallida");
    setText("last-check-detail", active.label);
    renderSummary(active);
    if (!running) await refreshReports();
  } else {
    setText("status", "Listo para ejecutar una comprobación.");
    statusDot.className = "status-dot ready";
    renderSummary(null);
  }
}

buttons.forEach((button) => {
  button.addEventListener("click", async () => {
    setBusy(true);
    setText("status", `Iniciando ${button.querySelector("strong").textContent}…`);
    statusDot.className = "status-dot running";
    outputNode.textContent = "Preparando proceso local…";
    byId("result-summary").hidden = true;
    try {
      const response = await fetch(`/api/run/${button.dataset.check}`, { method: "POST" });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || "No se pudo iniciar.");
      await refresh();
    } catch (error) {
      setText("status", error.message);
      statusDot.className = "status-dot failed";
      setBusy(false);
    }
  });
});

byId("clear-output").addEventListener("click", () => {
  outputNode.textContent = "Salida visual limpiada. La ejecución sigue disponible en el servidor.";
});

byId("copy-output").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(outputNode.textContent);
    setText("status", "Salida técnica copiada al portapapeles.");
  } catch {
    setText("status", "No se pudo copiar la salida. Usa Exportar para descargarla.");
  }
});

byId("download-output").addEventListener("click", () => {
  const evidence = {
    exportedAt: new Date().toISOString(),
    environment: latestState.environment,
    active: latestState.active,
    reports: latestState.reports,
  };
  const blob = new Blob([JSON.stringify(evidence, null, 2)], { type: "application/json" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = `loganalyzer-qa-evidence-${new Date().toISOString().replaceAll(":", "-")}.json`;
  link.click();
  URL.revokeObjectURL(link.href);
});

async function loop() {
  try { await refresh(); } catch (error) {
    setText("status", `Desconectado: ${error.message}`);
    statusDot.className = "status-dot failed";
  }
  window.setTimeout(loop, 1200);
}

refreshReports();
loop();

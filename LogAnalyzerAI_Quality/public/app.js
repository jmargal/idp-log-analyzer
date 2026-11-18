"use strict";

const statusNode = document.getElementById("status");
const outputNode = document.getElementById("output");
const buttons = Array.from(document.querySelectorAll("[data-check]"));
let activeId = null;

function setBusy(running) {
  buttons.forEach((button) => { button.disabled = running; });
}

async function refreshReports() {
  const coverageResponse = await fetch("/api/report/coverage");
  if (coverageResponse.ok) {
    const report = await coverageResponse.json();
    const total = report.totals.percent_covered;
    document.getElementById("coverage-summary").textContent =
      `${total.toFixed(2)} % · ${report.totals.covered_lines}/${report.totals.num_statements} líneas`;
    document.getElementById("coverage-meter").value = total;
  }
  const performanceResponse = await fetch("/api/report/performance");
  if (performanceResponse.ok) {
    const report = await performanceResponse.json();
    const container = document.getElementById("performance-summary");
    container.textContent = "";
    report.fixtures.forEach((fixture) => {
      const row = document.createElement("p");
      row.textContent = `${fixture.fixture}: ${fixture.average_ms} ms · ${fixture.throughput_mib_s} MiB/s`;
      container.appendChild(row);
    });
  }
}

async function refresh() {
  const response = await fetch("/api/status");
  if (!response.ok) throw new Error("No se pudo consultar el estado.");
  const state = await response.json();
  const active = state.active;
  const running = active && active.status === "running";
  setBusy(Boolean(running));
  if (active) {
    activeId = active.id;
    statusNode.textContent =
      `${active.label}: ${active.status} (${active.step}/${active.totalSteps})`;
    outputNode.textContent = active.output || "Iniciando…";
    if (!running) await refreshReports();
  } else {
    statusNode.textContent = "Listo para ejecutar una comprobación.";
  }
}

buttons.forEach((button) => {
  button.addEventListener("click", async () => {
    setBusy(true);
    statusNode.textContent = `Iniciando ${button.textContent}…`;
    outputNode.textContent = "";
    const response = await fetch(`/api/run/${button.dataset.check}`, { method: "POST" });
    const result = await response.json();
    if (!response.ok) {
      statusNode.textContent = result.error || "No se pudo iniciar.";
      setBusy(false);
      return;
    }
    activeId = result.id;
    await refresh();
  });
});

async function loop() {
  try { await refresh(); } catch (error) { statusNode.textContent = error.message; }
  window.setTimeout(loop, 1500);
}

refreshReports();
loop();

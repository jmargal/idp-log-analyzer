"use strict";

const byId = (id) => document.getElementById(id);
const apiBaseUrl = globalThis.LOGANALYZER_CONFIG.apiBaseUrl;
const api = globalThis.createLogAnalyzerAPI(apiBaseUrl);
byId("api-docs").href = `${apiBaseUrl}/docs`;
const fileInput = byId("log-file");
const form = byId("upload-form");
const dropzone = byId("dropzone");
const levels = ["TRACE", "DEBUG", "INFO", "WARN", "ERROR", "CRITICAL", "UNKNOWN"];
const formatNames = { SPRING_BOOT: "Spring Boot", PYTHON_LOGGING: "Python logging", NGINX_ACCESS: "Nginx access", JSON_LINES: "JSON Lines", GENERIC: "Texto generico" };
const pageSize = 25;
let selectedFile = null;
let selectedContext = null;
let previewData = null;
let currentPage = 1;
let groupPage = 1;
let timelinePage = 1;
let busy = false;
let analysisData = null;
let activeAnalysisId = null;
let issueData = null;
let reportData = null;
let historyPage = 1;
let selectionRevision = 0;
let issuesRevision = 0;
let historyRevision = 0;
let reportRevision = 0;
let groupTimer = null;
let saveLocked = false;
let pendingDelete = null;
let deleting = false;
let accountRevision = 0;
let diagnosisState = "NOT_REQUESTED";
let diagnosisRequest = null;
let pendingDiagnosis = null;
let followUpTurns = [];
let followUpRequest = null;
let followUpRevision = 0;
const diagnosisNames = { NOT_REQUESTED: "No solicitado", IN_PROGRESS: "En curso", COMPLETED: "Completado", FAILED: "Fallido", UNCONFIRMED: "Sin confirmar" };

function refreshIcons() {
  if (globalThis.lucide) globalThis.lucide.createIcons({ attrs: { "stroke-width": 1.7 } });
}

function setStatus(message) { byId("upload-status").textContent = message; }
function clearError() { byId("error-banner").hidden = true; }
function showError(title, message, reference = "") {
  byId("error-title").textContent = title;
  byId("error-message").textContent = message;
  byId("error-reference").textContent = reference ? `Referencia: ${reference}` : "";
  byId("error-reference").hidden = !reference;
  byId("error-banner").hidden = false;
}

function clearResults() {
  selectionRevision += 1;
  issuesRevision += 1;
  reportRevision += 1;
  clearTimeout(groupTimer);
  analysisData = null;
  activeAnalysisId = null;
  issueData = null;
  reportData = null;
  previewData = null;
  diagnosisState = "NOT_REQUESTED";
  pendingDiagnosis = null;
  clearFollowUp();
  byId("diagnosis-dialog").close();
  byId("diagnosis-feedback").textContent = "";
  byId("report-diagnosis-meta").replaceChildren();
  byId("report-diagnosis").setAttribute("aria-busy", "false");
  updateDiagnosisControls();
  byId("stored-actions").hidden = true;
  byId("storage-state").textContent = "Sin guardar";
  byId("diagnosis-state").textContent = "IA no solicitada";
  byId("tab-events").hidden = false;
  byId("tab-report").hidden = true;
  byId("groups-status").textContent = "";
  byId("report-status").textContent = "";
  byId("report-table").hidden = true;
  byId("report-empty").hidden = true;
  byId("report-diagnosis-status").textContent = "";
  byId("download").title = "Descargar respuesta JSON";
  byId("download").setAttribute("aria-label", "Descargar respuesta JSON");
  for (const id of ["report-details", "report-rows", "report-diagnosis"]) byId(id).replaceChildren();
  configureGroupControls(false);
  currentPage = 1;
  for (const id of ["metric-lines", "metric-events", "metric-issues", "metric-unparsed"]) byId(id).textContent = "\u2014";
  byId("metric-unparsed").classList.remove("has-warning");
  byId("result-format").textContent = "Sin procesar";
  byId("severity-strip").hidden = true;
  byId("empty-state").hidden = false;
  byId("empty-title").textContent = "Sin resultados";
  byId("empty-subtitle").textContent = selectedFile ? "Pendiente de analisis" : "Esperando archivo";
  for (const id of ["table-container", "pagination", "no-matches"]) byId(id).hidden = true;
  byId("event-rows").replaceChildren();
  byId("event-count").textContent = "0";
  byId("search").value = "";
  byId("severity-filter").value = "ALL";
  for (const id of ["search", "severity-filter", "download"]) byId(id).disabled = true;
  byId("event-dialog").close();
  resetExtendedResults();
}

function chooseFile(file) {
  if (busy || !file) return;
  clearError();
  selectedFile = file;
  saveLocked = false;
  clearResults();
  byId("file-name").textContent = file.name;
  byId("file-name").title = file.name;
  byId("file-meta").textContent = `${(file.size / 1024).toLocaleString("es-ES", { maximumFractionDigits: 1 })} KiB`;
  dropzone.classList.add("has-file");
  const error = inputError();
  updateUploadButtons();
  if (error) {
    setStatus("Archivo no valido");
    showError("No se puede procesar el archivo", error);
  } else setStatus("Listo para analizar");
}

function updateUploadButtons() {
  const unavailable = busy || !selectedFile || Boolean(inputError());
  byId("submit-button").disabled = unavailable || saveLocked;
  byId("preview-button").disabled = unavailable;
}

function setBusy(value) {
  busy = value;
  fileInput.disabled = value;
  for (const id of ["choose-file", "format", "choose-context", "remove-context", "context-file", "application", "saved-context"]) byId(id).disabled = value;
  updateUploadButtons();
  for (const id of ["workspace-tab", "history-tab", "library-tab", "new-analysis", "reload-analysis", "delete-analysis"]) byId(id).disabled = value;
  byId("submit-button").querySelector("span").textContent = value ? "Procesando..." : "Analizar y guardar";
  byId("upload-status").classList.toggle("busy", value);
  document.querySelector(".results").setAttribute("aria-busy", String(value));
  if (value && selectedFile) {
    byId("empty-title").textContent = "Procesando archivo";
    byId("empty-subtitle").textContent = selectedFile.name;
  }
  updateDiagnosisControls();
}

function displayTime(value) {
  return value ? value.replace("T", " ").replace(/Z$|\+00:00$/, " UTC") : "Sin fecha";
}

function showEvent(event) {
  const details = byId("event-details");
  details.replaceChildren();
  const fields = [
    ["Nivel", event.level], ["Fecha y hora", displayTime(event.timestamp)],
    ["Formato", formatNames[event.source_format] || event.source_format],
    ["Servicio", event.service], ["Logger", event.logger], ["Excepcion", event.exception_type],
    ["Metodo HTTP", event.http_method], ["Ruta", event.http_path], ["Estado HTTP", event.http_status],
    ["Lineas", `${event.line_start}\u2013${event.line_end}`],
  ];
  for (const [label, value] of fields) {
    const term = document.createElement("dt");
    const definition = document.createElement("dd");
    term.textContent = label;
    definition.textContent = value === null || value === undefined ? "\u2014" : value;
    details.append(term, definition);
  }
  byId("event-message").textContent = event.message;
  byId("event-dialog").showModal();
}

function renderEvents() {
  if (!previewData) return;
  const query = byId("search").value.trim().toLocaleLowerCase("es");
  const level = byId("severity-filter").value;
  const filtered = previewData.events.filter((event) => {
    const text = [event.message, event.logger, event.service, event.exception_type, event.http_path].filter(Boolean).join(" ").toLocaleLowerCase("es");
    return (level === "ALL" || event.level === level) && (!query || text.includes(query));
  });
  const pages = Math.ceil(filtered.length / pageSize);
  currentPage = Math.max(1, Math.min(currentPage, pages || 1));
  const start = (currentPage - 1) * pageSize;
  const rows = byId("event-rows");
  rows.replaceChildren();
  for (const event of filtered.slice(start, start + pageSize)) {
    const row = document.createElement("tr");
    const levelCell = document.createElement("td");
    const badge = document.createElement("span");
    badge.className = `level-badge level-${event.level.toLowerCase()}`;
    badge.textContent = event.level;
    levelCell.append(badge);
    row.append(levelCell);
    const values = [
      [displayTime(event.timestamp), "time-cell"],
      [event.logger || event.service || "\u2014", "source-cell"],
      [event.message, "message-cell"],
      [event.line_start === event.line_end ? String(event.line_start) : `${event.line_start}\u2013${event.line_end}`, "lines-cell"],
    ];
    for (const [value, className] of values) {
      const cell = document.createElement("td");
      cell.className = className;
      cell.textContent = value;
      cell.title = value;
      row.append(cell);
    }
    const action = document.createElement("td");
    const button = document.createElement("button");
    button.className = "icon-button row-detail";
    button.type = "button";
    button.title = `Ver evento de lineas ${event.line_start}\u2013${event.line_end}`;
    button.setAttribute("aria-label", button.title);
    const icon = document.createElement("i");
    icon.setAttribute("data-lucide", "arrow-up-right");
    button.append(icon);
    button.addEventListener("click", () => showEvent(event));
    action.append(button);
    row.append(action);
    rows.append(row);
  }
  byId("table-container").hidden = filtered.length === 0;
  byId("no-matches").hidden = filtered.length !== 0;
  byId("pagination").hidden = false;
  byId("pagination-label").textContent = filtered.length ? `${start + 1}\u2013${Math.min(start + pageSize, filtered.length)} de ${filtered.length} eventos` : "0 eventos";
  byId("page-label").textContent = `${pages ? currentPage : 0} / ${pages}`;
  byId("previous-page").disabled = currentPage <= 1;
  byId("next-page").disabled = currentPage >= pages;
  refreshIcons();
}

function renderMetrics(data, format) {
  byId("metric-lines").textContent = data.total_lines.toLocaleString("es-ES");
  byId("metric-events").textContent = data.total_events.toLocaleString("es-ES");
  byId("metric-issues").textContent = (data.severity_counts.WARN + data.severity_counts.ERROR + data.severity_counts.CRITICAL).toLocaleString("es-ES");
  byId("metric-unparsed").textContent = data.unparsed_lines.toLocaleString("es-ES");
  byId("metric-unparsed").classList.toggle("has-warning", data.unparsed_lines > 0);
  byId("result-format").textContent = formatNames[format] || format;
  const strip = byId("severity-strip");
  strip.replaceChildren();
  for (const level of levels) {
    const item = document.createElement("div");
    item.className = `severity-item level-${level.toLowerCase()}`;
    const label = document.createElement("span");
    label.textContent = level;
    const count = document.createElement("strong");
    count.textContent = data.severity_counts[level];
    const meter = document.createElement("meter");
    meter.min = 0;
    meter.max = Math.max(1, data.total_events);
    meter.value = data.severity_counts[level];
    meter.setAttribute("aria-label", `${level}: ${data.severity_counts[level]} de ${data.total_events}`);
    item.append(label, count, meter);
    strip.append(item);
  }
  strip.hidden = false;
  byId("empty-state").hidden = true;
}

function renderResult(data) {
  previewData = data;
  renderMetrics(data, data.detected_format);
  byId("storage-state").textContent = "Vista previa / sin guardar";
  byId("event-count").textContent = data.events_truncated ? `${data.events.length} de ${data.total_events}` : String(data.total_events);
  for (const id of ["search", "severity-filter", "download"]) byId(id).disabled = false;
  currentPage = 1;
  renderEvents();
  renderExtendedResult(data);
}

byId("choose-file").addEventListener("click", () => { fileInput.value = ""; fileInput.click(); });
fileInput.addEventListener("change", () => chooseFile(fileInput.files[0]));
for (const name of ["dragenter", "dragover"]) dropzone.addEventListener(name, (event) => { event.preventDefault(); if (!busy) dropzone.classList.add("drag-over"); });
dropzone.addEventListener("dragleave", (event) => { if (!dropzone.contains(event.relatedTarget)) dropzone.classList.remove("drag-over"); });
dropzone.addEventListener("drop", (event) => {
  event.preventDefault();
  dropzone.classList.remove("drag-over");
  if (busy) return;
  if (event.dataTransfer.files.length !== 1) {
    showError("Un solo archivo", "Selecciona un unico log para la vista previa.");
    return;
  }
  chooseFile(event.dataTransfer.files[0]);
});
for (const name of ["dragover", "drop"]) document.addEventListener(name, (event) => event.preventDefault());
byId("format").addEventListener("change", () => { saveLocked = false; if (selectedFile) { clearError(); clearResults(); setStatus("Formato actualizado"); } updateUploadButtons(); });

async function submitUpload(persist) {
  if (!selectedFile || busy || inputError() || (persist && saveLocked)) return;
  clearError();
  clearResults();
  setBusy(true);
  setStatus("Procesando archivo...");
  const accountVersion = accountRevision;
  const body = new FormData();
  body.append("log_file", selectedFile);
  body.append("format", byId("format").value);
  if (selectedContext) body.append("context_file", selectedContext);
  const application = byId("application").value.trim();
  if (application) body.append("application", application);
  try {
    const data = await (persist ? api.create(body) : api.preview(body));
    if (accountVersion !== accountRevision) return;
    if (persist) {
      saveLocked = true;
      await openAnalysis(data.id, data);
    } else {
      renderResult(data);
      setStatus(data.warnings.some((warning) => warning.code !== "REDACTION_APPLIED") ? "Completado con advertencias" : "Completado");
    }
  } catch (error) {
    if (accountVersion !== accountRevision) return;
    const uncertain = persist && ["TIMEOUT", "NETWORK_ERROR", "INVALID_RESPONSE"].includes(error.code);
    saveLocked = uncertain;
    if (uncertain) byId("storage-state").textContent = "Guardado no confirmado";
    showAPIError(error, uncertain ? "Guardado no confirmado" : "No se pudo procesar");
    setStatus(uncertain ? "Estado de guardado desconocido" : "Solicitud interrumpida");
    byId("empty-title").textContent = "Sin resultados";
    byId("empty-subtitle").textContent = "Solicitud no completada";
  } finally {
    if (accountVersion === accountRevision) setBusy(false);
  }
}
form.addEventListener("submit", (event) => { event.preventDefault(); submitUpload(true); });
byId("preview-button").addEventListener("click", () => submitUpload(false));

for (const id of ["search", "severity-filter"]) byId(id).addEventListener(id === "search" ? "input" : "change", () => { currentPage = 1; renderEvents(); });
byId("previous-page").addEventListener("click", () => { currentPage -= 1; renderEvents(); });
byId("next-page").addEventListener("click", () => { currentPage += 1; renderEvents(); });
byId("close-dialog").addEventListener("click", () => byId("event-dialog").close());
byId("download").addEventListener("click", () => {
  if (analysisData) {
    if (reportData) downloadText(JSON.stringify(reportData, null, 2), `${analysisData.filename.replace(/\.[^.]*$/, "")}-informe.json`, "application/json");
    return;
  }
  if (!previewData) return;
  const url = URL.createObjectURL(new Blob([JSON.stringify(previewData, null, 2)], { type: "application/json" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = `${previewData.filename.replace(/\.[^.]*$/, "")}-preview.json`;
  link.hidden = true;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});
function inputError() {
  if (selectedFile) {
    if (!/\.(log|txt|jsonl)$/i.test(selectedFile.name)) return "El log debe tener extension .log, .txt o .jsonl.";
    if (!selectedFile.size) return "El log esta vacio.";
    if (selectedFile.size > 2097152) return "El log supera el limite de 2 MiB.";
  }
  if (selectedContext) {
    if (!/\.md$/i.test(selectedContext.name)) return "El contexto debe tener extension .md.";
    if (!selectedContext.size) return "El contexto esta vacio.";
    if (selectedContext.size > 20480) return "El contexto supera el limite de 20 KiB.";
  }
  return "";
}

function chooseContext(file, savedId = "") {
  if (busy) return;
  byId("saved-context").value = savedId;
  selectedContext = file || null;
  saveLocked = false;
  clearError();
  clearResults();
  byId("context-file-name").textContent = file ? file.name : "Sin adjuntar";
  byId("context-file-name").title = file ? file.name : "";
  byId("remove-context").hidden = !file;
  const error = inputError();
  updateUploadButtons();
  if (error) showError("Entrada no valida", error);
  setStatus(error ? "Archivo no valido" : selectedFile ? "Listo para analizar" : "Pendiente de log");
}

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== null && text !== undefined) node.textContent = String(text);
  if (className) node.className = className;
  return node;
}

function fillDetails(target, fields) {
  target.replaceChildren();
  for (const [label, value] of fields) target.append(element("dt", label), element("dd", value === null || value === undefined ? "\u2014" : value));
}

function selectView(view) {
  const selectedTab = byId(`tab-${view}`);
  if (selectedTab && (selectedTab.hidden || selectedTab.disabled)) return;
  for (const tab of document.querySelectorAll("[data-view]")) {
    const active = tab.dataset.view === view;
    tab.setAttribute("aria-selected", String(active));
    tab.tabIndex = active ? 0 : -1;
    byId(`panel-${tab.dataset.view}`).hidden = !active;
  }
  if (analysisData && view === "report" && !reportData && !diagnosisRequest) loadReport();
}

function resetExtendedResults() {
  groupPage = 1;
  timelinePage = 1;
  byId("tab-events").disabled = false;
  selectView("events");
  for (const tab of document.querySelectorAll("[data-view]")) tab.disabled = true;
  for (const id of ["analysis-meta", "quality-warnings"]) byId(id).hidden = true;
  for (const id of ["warning-list", "group-rows", "timeline-rows", "http-route-rows", "context-details"]) byId(id).replaceChildren();
  byId("context-markdown").textContent = "";
  byId("group-total").textContent = "0";
  byId("group-search").value = "";
  byId("group-severity").value = "ALL";
  byId("group-sort").value = "frequency";
  byId("group-dialog").close();
}

function renderExtendedResult(data) {
  for (const tab of document.querySelectorAll("[data-view]")) tab.disabled = tab.hidden;
  byId("analysis-meta").hidden = false;
  byId("result-application").textContent = data.application || data.filename;
  byId("sanitization-summary").textContent = `Saneado ${data.sanitization.version} / ${data.sanitization.redaction_count} sustituciones / ${data.sanitization.truncated_texts} recortes`;
  byId("group-total").textContent = data.groups.length;
  renderWarnings(data.warnings);
  renderGroups();
  renderStatistics();
  const context = data.context;
  byId("context-empty").hidden = Boolean(context);
  for (const id of ["context-details", "context-markdown"]) byId(id).hidden = !context;
  byId("download-context").disabled = !context;
  byId("context-title").textContent = context ? context.filename : "Contexto";
  if (context) {
    fillDetails(byId("context-details"), [["Tamano original", `${context.original_size_bytes} bytes`], ["Saneador", context.sanitizer_version]]);
    byId("context-markdown").textContent = context.sanitized_markdown;
  }
  refreshIcons();
}

function renderWarnings(warnings) {
  byId("warning-list").replaceChildren();
  byId("quality-warnings").hidden = !warnings.length;
  byId("quality-warnings").open = warnings.some((warning) => warning.code !== "REDACTION_APPLIED");
  byId("warnings-summary").textContent = `Advertencias (${warnings.length})`;
  for (const warning of warnings) {
    const item = element("li");
    item.append(element("code", warning.code), element("span", warning.message));
    if (warning.affected_lines !== null) item.append(element("small", `${warning.affected_lines} lineas`));
    byId("warning-list").append(item);
  }
}

function renderGroups() {
  if (!previewData && !issueData) return;
  const query = byId("group-search").value.trim().toLocaleLowerCase("es");
  const severity = byId("group-severity").value;
  const groups = analysisData ? issueData.items : previewData.groups.filter((group) => (severity === "ALL" || group.severity === severity) && (!query || [group.normalized_message, group.logger, group.exception_type, group.http_path, group.fingerprint].filter(Boolean).join(" ").toLocaleLowerCase("es").includes(query)));
  const sort = byId("group-sort").value;
  const rank = { CRITICAL: 3, ERROR: 2, WARN: 1 };
  if (!analysisData && sort !== "source") groups.sort((first, second) => (sort === "severity" ? rank[second.severity] - rank[first.severity] : second.occurrences - first.occurrences) || first.fingerprint.localeCompare(second.fingerprint));
  const total = analysisData ? issueData.pagination.total : groups.length;
  const limit = analysisData ? issueData.pagination.page_size : pageSize;
  const pages = analysisData ? issueData.pagination.total_pages : Math.ceil(total / limit);
  groupPage = Math.max(1, Math.min(groupPage, pages || 1));
  const start = (groupPage - 1) * limit;
  const rows = byId("group-rows");
  rows.replaceChildren();
  for (const group of analysisData ? groups : groups.slice(start, start + limit)) {
    const row = element("tr");
    const severityCell = element("td");
    severityCell.append(element("span", group.severity, `level-badge level-${group.severity.toLowerCase()}`));
    row.append(severityCell, element("td", group.occurrences, "numeric-cell"), element("td", group.logger || "\u2014", "source-cell"), element("td", group.normalized_message, "message-cell"), element("td", displayTime(group.last_seen), "time-cell"));
    const action = element("td");
    const button = element("button", null, "icon-button row-detail");
    button.type = "button";
    button.title = `Ver incidencia: ${group.occurrences} ocurrencias`;
    button.setAttribute("aria-label", button.title);
    const icon = element("i");
    icon.setAttribute("data-lucide", "arrow-up-right");
    button.append(icon);
    button.addEventListener("click", () => showGroup(group));
    action.append(button);
    row.append(action);
    rows.append(row);
  }
  const allGroups = analysisData ? analysisData.statistics.unique_issue_groups : previewData.groups.length;
  byId("group-count").textContent = `${total} de ${allGroups}`;
  byId("group-table").hidden = !groups.length;
  byId("groups-empty").hidden = Boolean(groups.length);
  const statistics = analysisData ? analysisData.statistics : previewData.statistics;
  byId("groups-empty").textContent = allGroups ? "Sin coincidencias" : statistics.severity_counts.UNKNOWN === statistics.total_events ? "Registros sin nivel: incidencias no clasificadas" : "Sin incidencias WARN, ERROR o CRITICAL";
  byId("group-pagination-label").textContent = groups.length ? `${start + 1}\u2013${Math.min(start + limit, total)} de ${total} incidencias` : "0 incidencias";
  byId("group-page-label").textContent = `${pages ? groupPage : 0} / ${pages}`;
  byId("group-previous").disabled = groupPage <= 1;
  byId("group-next").disabled = groupPage >= pages;
  refreshIcons();
}

function showGroup(group) {
  const fields = [["Nivel", group.severity], ["Ocurrencias", group.occurrences], ["Primera vez", displayTime(group.first_seen)], ["Ultima vez", displayTime(group.last_seen)], ["Logger", group.logger], ["Excepcion", group.exception_type], ["Metodo", group.http_method], ["Ruta", group.http_path], ["Estado HTTP", group.http_status], ["Patron", group.normalized_message]];
  fields.push(analysisData ? ["Identificador", group.id] : ["Version de huella", group.fingerprint_version]);
  fillDetails(byId("group-details"), fields);
  byId("group-fingerprint").textContent = group.fingerprint;
  byId("copy-status").textContent = "";
  byId("group-samples").replaceChildren();
  for (const sample of group.samples) {
    const section = element("section", null, "sample");
    section.append(element("p", `Lineas ${sample.line_start}\u2013${sample.line_end}${analysisData ? "" : ` / ${displayTime(sample.occurred_at)}${sample.truncated ? " / Recortada" : ""}`}`), element("pre", sample.excerpt));
    byId("group-samples").append(section);
  }
  byId("group-dialog").showModal();
}

function renderStatistics() {
  const stats = (analysisData || previewData).statistics;
  const qualities = { ZONED: "Con zona horaria", UNZONED: "Hora local sin zona", MIXED: "Fechas mixtas", NONE: "Sin fechas" };
  const fields = [["Calidad temporal", qualities[stats.temporal_quality] || stats.temporal_quality], ["Primer evento", displayTime(stats.first_event_at)], ["Ultimo evento", displayTime(stats.last_event_at)], ["Grupos de incidencia", stats.unique_issue_groups]];
  if (previewData) fields.push(["Lineas vacias", previewData.blank_lines], ["Esquema de estadisticas", stats.stats_schema_version]);
  if (analysisData) {
    fields.push(["Creado", displayTime(analysisData.created_at)], ["Completado", displayTime(analysisData.completed_at)], ["Estado", analysisData.status], ["Formato solicitado", analysisData.requested_format]);
    if (analysisData.parser_version) fields.push(["Parser", analysisData.parser_version], ["Tamano del log", `${analysisData.file_size_bytes} bytes`], ["SHA-256 del log", analysisData.file_sha256]);
  }
  fillDetails(byId("statistics-details"), fields);
  renderTimeline();
  const http = stats.http_summary;
  byId("http-empty").hidden = Boolean(http);
  byId("http-classes").hidden = !http;
  byId("http-routes").hidden = !http;
  byId("http-total").textContent = http ? `${http.total_requests} peticiones` : "";
  byId("http-classes").replaceChildren();
  byId("http-route-rows").replaceChildren();
  if (http) {
    for (const key of ["1xx", "2xx", "3xx", "4xx", "5xx"]) {
      const item = element("div");
      item.append(element("span", key), element("strong", http.status_classes[key]));
      byId("http-classes").append(item);
    }
    for (const route of http.top_error_routes) {
      const row = element("tr");
      for (const value of [route.method, route.path, route.status, route.count]) row.append(element("td", value));
      byId("http-route-rows").append(row);
    }
    byId("http-routes-empty").hidden = Boolean(http.top_error_routes.length);
    byId("http-route-rows").closest(".table-container").hidden = !http.top_error_routes.length;
  }
}

function renderTimeline() {
  if (!previewData && !analysisData) return;
  const timeline = (analysisData || previewData).statistics.timeline;
  byId("timeline-empty").hidden = Boolean(timeline);
  byId("timeline-table").hidden = !timeline;
  byId("timeline-pagination").hidden = !timeline;
  byId("timeline-meta").textContent = timeline ? `${timeline.bucket_minutes} min / ${timeline.timezone_mode === "UTC" ? "UTC" : "Hora local"}` : "";
  byId("timeline-rows").replaceChildren();
  if (!timeline) return;
  const points = timeline.points;
  const pages = Math.ceil(points.length / pageSize);
  timelinePage = Math.max(1, Math.min(timelinePage, pages));
  const start = (timelinePage - 1) * pageSize;
  const peak = points.reduce((largest, point) => Math.max(largest, point.events), 1);
  for (const point of points.slice(start, start + pageSize)) {
    const row = element("tr");
    row.append(element("td", displayTime(point.start), "time-cell"));
    for (const key of ["events", "issues"]) {
      const cell = element("td");
      const meter = element("meter", null, key === "issues" ? "timeline-meter level-error" : "timeline-meter level-info");
      meter.min = 0;
      meter.max = peak;
      meter.value = point[key];
      meter.setAttribute("aria-label", `${key === "issues" ? "Incidencias" : "Eventos"}: ${point[key]}`);
      cell.append(element("strong", point[key]), meter);
      row.append(cell);
    }
    byId("timeline-rows").append(row);
  }
  byId("timeline-pagination-label").textContent = `${start + 1}\u2013${Math.min(start + pageSize, points.length)} de ${points.length} intervalos`;
  byId("timeline-page-label").textContent = `${timelinePage} / ${pages}`;
  byId("timeline-previous").disabled = timelinePage <= 1;
  byId("timeline-next").disabled = timelinePage >= pages;
}

function downloadText(text, filename, contentType) {
  const url = URL.createObjectURL(new Blob([text], { type: contentType }));
  const link = element("a");
  link.href = url;
  link.download = filename;
  link.hidden = true;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

byId("choose-context").addEventListener("click", () => { byId("context-file").value = ""; byId("context-file").click(); });
byId("context-file").addEventListener("change", () => { if (byId("context-file").files[0]) chooseContext(byId("context-file").files[0]); });
byId("remove-context").addEventListener("click", () => { byId("context-file").value = ""; chooseContext(null); });
byId("context-dropzone").addEventListener("dragover", (event) => event.preventDefault());
byId("context-dropzone").addEventListener("drop", (event) => { event.preventDefault(); if (event.dataTransfer.files.length === 1) chooseContext(event.dataTransfer.files[0]); else showError("Un solo contexto", "Selecciona un unico archivo Markdown."); });
byId("application").addEventListener("input", () => { saveLocked = false; if (previewData) { clearResults(); setStatus("Aplicacion actualizada"); } updateUploadButtons(); });
for (const tab of document.querySelectorAll("[data-view]")) {
  tab.addEventListener("click", () => selectView(tab.dataset.view));
  tab.addEventListener("keydown", (event) => {
    const tabs = Array.from(document.querySelectorAll("[data-view]")).filter((item) => !item.disabled && !item.hidden);
    let index = tabs.indexOf(tab);
    if (event.key === "ArrowRight") index = (index + 1) % tabs.length;
    else if (event.key === "ArrowLeft") index = (index + tabs.length - 1) % tabs.length;
    else if (event.key === "Home") index = 0;
    else if (event.key === "End") index = tabs.length - 1;
    else return;
    event.preventDefault();
    selectView(tabs[index].dataset.view);
    tabs[index].focus();
  });
}
for (const id of ["group-search", "group-severity", "group-sort", "group-page-size"]) byId(id).addEventListener(id === "group-search" ? "input" : "change", () => {
  groupPage = 1;
  clearTimeout(groupTimer);
  if (analysisData) {
    issuesRevision += 1;
    if (id === "group-search") groupTimer = setTimeout(loadIssues, 300);
    else loadIssues();
  } else renderGroups();
});
byId("group-previous").addEventListener("click", () => { groupPage -= 1; if (analysisData) loadIssues(); else renderGroups(); });
byId("group-next").addEventListener("click", () => { groupPage += 1; if (analysisData) loadIssues(); else renderGroups(); });
byId("timeline-previous").addEventListener("click", () => { timelinePage -= 1; renderTimeline(); });
byId("timeline-next").addEventListener("click", () => { timelinePage += 1; renderTimeline(); });
byId("close-group-dialog").addEventListener("click", () => byId("group-dialog").close());
byId("copy-fingerprint").addEventListener("click", async () => { try { await navigator.clipboard.writeText(byId("group-fingerprint").textContent); byId("copy-status").textContent = "Copiada"; } catch (error) { byId("copy-status").textContent = "No se pudo copiar"; } });
byId("download-context").addEventListener("click", () => { if (previewData && previewData.context) downloadText(previewData.context.sanitized_markdown, previewData.context.filename, "text/markdown;charset=utf-8"); });
function showAPIError(error, title) {
  showError(title || error.code || "Solicitud no completada", error.message || "La solicitud no se ha completado.", error.requestId);
}

function configureGroupControls(saved) {
  const search = byId("group-search");
  search.placeholder = saved ? "Excepcion exacta" : "Buscar patron o excepcion";
  search.setAttribute("aria-label", saved ? "Filtrar por excepcion exacta" : "Buscar incidencias");
  search.maxLength = saved ? 200 : 10000;
  for (const option of byId("group-sort").options) {
    const serverOnly = ["first_seen_asc", "last_seen_desc"].includes(option.value);
    const previewOnly = ["severity", "source"].includes(option.value);
    option.hidden = saved ? previewOnly : serverOnly;
    option.disabled = option.hidden;
  }
  for (const id of ["group-page-size", "retry-issues"]) byId(id).hidden = !saved;
}

function selectWorkspace(view) {
  byId("workspace-panel").hidden = view !== "analysis";
  byId("history-panel").hidden = view !== "history";
  byId("library-panel").hidden = view !== "library";
  for (const tab of document.querySelectorAll("[data-workspace]")) {
    const active = tab.dataset.workspace === view;
    tab.setAttribute("aria-selected", String(active));
    tab.tabIndex = active ? 0 : -1;
  }
}

function renderSaved(data) {
  analysisData = data;
  activeAnalysisId = data.id;
  renderMetrics(data.statistics, data.format);
  byId("storage-state").textContent = "Guardado";
  diagnosisState = (data.diagnosis ? data.diagnosis.status : data.diagnosis_status) || "NOT_REQUESTED";
  updateDiagnosisControls();
  byId("analysis-meta").hidden = false;
  byId("result-application").textContent = data.application ? `${data.application} / ${data.filename}` : data.filename;
  byId("sanitization-summary").textContent = "Datos persistidos";
  byId("stored-status").textContent = data.status === "COMPLETED_WITH_WARNINGS" ? "Guardado con advertencias" : "Guardado";
  byId("analysis-id").textContent = data.id;
  byId("tab-events").hidden = true;
  byId("tab-report").hidden = false;
  for (const tab of document.querySelectorAll("[data-view]")) tab.disabled = tab.hidden;
  byId("group-total").textContent = data.statistics.unique_issue_groups;
  byId("download").title = "Descargar informe JSON";
  byId("download").setAttribute("aria-label", "Descargar informe JSON");
  byId("download").disabled = true;
  configureGroupControls(true);
  renderWarnings(data.warnings);
  renderStatistics();
  const context = data.context;
  byId("context-empty").hidden = context.provided;
  byId("context-details").hidden = !context.provided;
  byId("context-markdown").hidden = true;
  byId("download-context").disabled = true;
  byId("context-title").textContent = context.filename || "Contexto";
  if (context.provided) fillDetails(byId("context-details"), [["Archivo", context.filename], ["Tamano original", `${context.size_bytes} bytes`], ["Estado", context.status]]);
  selectView("groups");
}

async function openAnalysis(id, created) {
  clearError();
  clearResults();
  const revision = selectionRevision;
  activeAnalysisId = id;
  selectWorkspace("analysis");
  byId("intake-section").hidden = true;
  byId("stored-actions").hidden = false;
  byId("analysis-id").textContent = id;
  byId("stored-status").textContent = created ? "Guardado; cargando detalle..." : "Cargando detalle...";
  setBusy(true);
  try {
    const data = await api.detail(id);
    if (revision !== selectionRevision) return;
    renderSaved(data);
    await loadIssues();
    setStatus("Analisis guardado");
  } catch (error) {
    if (revision !== selectionRevision) return;
    if (created) { renderSaved(created); await loadIssues(); }
    byId("stored-status").textContent = created ? "Guardado; detalle pendiente" : "Detalle no disponible";
    showAPIError(error, created ? "Analisis guardado; no se pudo consultar el detalle" : "No se pudo abrir el analisis");
  } finally { if (revision === selectionRevision) setBusy(false); }
}

async function loadIssues() {
  if (!analysisData) return;
  const revision = ++issuesRevision;
  const id = activeAnalysisId;
  issueData = null;
  byId("group-rows").replaceChildren();
  byId("group-table").hidden = true;
  byId("groups-empty").hidden = true;
  byId("groups-status").textContent = "Cargando incidencias...";
  for (const control of ["group-previous", "group-next", "retry-issues"]) byId(control).disabled = true;
  try {
    const data = await api.issues(id, {
      page: groupPage, page_size: byId("group-page-size").value,
      severity: byId("group-severity").value === "ALL" ? "" : byId("group-severity").value,
      exception_type: byId("group-search").value.trim(),
      sort: byId("group-sort").value === "frequency" ? "occurrences_desc" : byId("group-sort").value,
    });
    if (revision !== issuesRevision || id !== activeAnalysisId) return;
    if (data.pagination.total_pages && groupPage > data.pagination.total_pages) { groupPage = data.pagination.total_pages; return loadIssues(); }
    issueData = data;
    renderGroups();
    byId("groups-status").textContent = "";
  } catch (error) {
    if (revision !== issuesRevision || id !== activeAnalysisId) return;
    byId("groups-status").textContent = "No se pudieron cargar las incidencias";
    showAPIError(error);
  } finally { if (revision === issuesRevision && id === activeAnalysisId) byId("retry-issues").disabled = false; }
}

function historyParameters() {
  const from = byId("history-from").value;
  const to = byId("history-to").value;
  return {
    page: historyPage, page_size: byId("history-page-size").value,
    application: byId("history-application").value.trim(), format: byId("history-format").value,
    status: byId("history-status").value, sort: byId("history-sort").value,
    created_from: from ? new Date(from).toISOString() : "",
    created_to: to ? new Date(to).toISOString() : "",
  };
}

function actionButton(iconName, label, action, danger) {
  const button = element("button", null, `icon-button row-detail${danger ? " danger-icon" : ""}`);
  button.type = "button";
  button.title = label;
  button.setAttribute("aria-label", label);
  const icon = element("i");
  icon.setAttribute("data-lucide", iconName);
  button.append(icon);
  button.addEventListener("click", action);
  return button;
}

async function loadHistory() {
  const revision = ++historyRevision;
  byId("history-panel").setAttribute("aria-busy", "true");
  byId("history-loading").textContent = "Cargando historial...";
  byId("history-rows").replaceChildren();
  byId("history-table").hidden = true;
  byId("history-empty").hidden = true;
  for (const id of ["history-previous", "history-next"]) byId(id).disabled = true;
  try {
    const data = await api.history(historyParameters());
    if (revision !== historyRevision) return;
    if (data.pagination.total_pages && historyPage > data.pagination.total_pages) { historyPage = data.pagination.total_pages; return loadHistory(); }
    for (const item of data.items) {
      const row = element("tr");
      const name = element("td");
      name.append(element("strong", item.filename, "history-name"), element("span", item.application || "Sin aplicacion", "history-application"));
      name.title = `${item.application || ""} / ${item.filename} / ${item.id}`;
      row.append(name, element("td", formatNames[item.format] || item.format), element("td", displayTime(item.created_at), "time-cell"), element("td", item.total_events, "numeric-cell"), element("td", `${item.error_count} / ${item.warning_count}`, "numeric-cell"), element("td", item.status === "COMPLETED_WITH_WARNINGS" ? "Con advertencias" : "Completado"), element("td", diagnosisNames[item.diagnosis_status] || item.diagnosis_status));
      const cell = element("td");
      const actions = element("div", null, "row-actions");
      actions.append(actionButton("arrow-up-right", `Abrir ${item.filename}`, () => openAnalysis(item.id)), actionButton("trash-2", `Eliminar ${item.filename}`, () => confirmDelete(item), true));
      cell.append(actions);
      row.append(cell);
      byId("history-rows").append(row);
    }
    const pagination = data.pagination;
    byId("history-table").hidden = !data.items.length;
    byId("history-empty").hidden = Boolean(data.items.length);
    byId("history-empty").textContent = ["history-application", "history-format", "history-status", "history-from", "history-to"].some((id) => byId(id).value) ? "Sin coincidencias" : "Sin analisis guardados";
    const start = (pagination.page - 1) * pagination.page_size;
    byId("history-pagination-label").textContent = data.items.length ? `${start + 1}\u2013${start + data.items.length} de ${pagination.total} analisis` : "0 analisis";
    byId("history-page-label").textContent = `${pagination.total_pages ? pagination.page : 0} / ${pagination.total_pages}`;
    byId("history-previous").disabled = pagination.page <= 1;
    byId("history-next").disabled = !pagination.has_next;
    byId("history-loading").textContent = "";
    refreshIcons();
  } catch (error) {
    if (revision !== historyRevision) return;
    byId("history-loading").textContent = "Historial no disponible";
    showAPIError(error);
  } finally { if (revision === historyRevision) byId("history-panel").setAttribute("aria-busy", "false"); }
}

function updateDiagnosisControls() {
  const unavailable = busy || !analysisData || !activeAnalysisId || Boolean(diagnosisRequest) || Boolean(followUpRequest);
  const waiting = ["IN_PROGRESS", "UNCONFIRMED"].includes(diagnosisState);
  byId("diagnose-analysis").disabled = unavailable || waiting;
  byId("diagnose-analysis").querySelector("span").textContent = diagnosisState === "COMPLETED" ? "Ver diagnostico IA" : diagnosisState === "FAILED" ? "Reintentar diagnostico" : diagnosisState === "IN_PROGRESS" ? "Diagnostico en curso" : diagnosisState === "UNCONFIRMED" ? "Resultado sin confirmar" : "Diagnosticar con IA";
  byId("regenerate-diagnosis").hidden = diagnosisState !== "COMPLETED";
  byId("regenerate-diagnosis").disabled = unavailable;
  byId("delete-analysis").disabled = busy || Boolean(diagnosisRequest) || Boolean(followUpRequest) || waiting;
  byId("diagnosis-state").textContent = analysisData ? `IA: ${diagnosisNames[diagnosisState] || "No solicitado"}` : "IA no solicitada";
  byId("report-diagnosis-status").textContent = analysisData ? diagnosisNames[diagnosisState] || diagnosisState : "";
}

function renderDiagnosis(diagnosis, status) {
  diagnosisState = status || "NOT_REQUESTED";
  const target = byId("report-diagnosis");
  target.replaceChildren();
  byId("report-diagnosis-meta").replaceChildren();
  if (diagnosis) {
    fillDetails(byId("report-diagnosis-meta"), [["Proveedor", diagnosis.provider], ["Modelo", diagnosis.model], ["Generado", displayTime(diagnosis.generated_at)], ["Evaluacion", diagnosis.assessment], ["Contexto utilizado", diagnosis.used_context ? "Si" : "No"], ["Origen", diagnosis.cached ? "Cache" : "Generacion"]]);
    target.append(element("p", diagnosis.summary));
    for (const hypothesis of diagnosis.hypotheses) target.append(element("h3", `${hypothesis.title} / ${hypothesis.confidence}`), element("p", hypothesis.reasoning), element("p", hypothesis.evidence_group_ids.join(", ")));
    target.append(element("h3", "Recomendaciones"));
    const recommendations = element("ol");
    for (const item of diagnosis.recommendations) recommendations.append(element("li", `${item.priority}. ${item.action}`));
    target.append(recommendations, element("h3", "Limitaciones"));
    const limitations = element("ul");
    for (const limitation of diagnosis.limitations) limitations.append(element("li", limitation));
    target.append(limitations);
  }
  byId("follow-up-section").hidden = !diagnosis || status !== "COMPLETED";
  byId("follow-up-submit").disabled = !diagnosis || status !== "COMPLETED" || Boolean(followUpRequest);
  updateDiagnosisControls();
}

function clearFollowUp(preservePending = false) {
  followUpRevision += 1;
  followUpTurns = [];
  if (!preservePending) followUpRequest = null;
  const messages = byId("follow-up-messages");
  if (messages) messages.replaceChildren();
  if (byId("follow-up-form")) byId("follow-up-form").reset();
  if (byId("follow-up-question")) byId("follow-up-question").disabled = false;
  if (byId("follow-up-submit")) byId("follow-up-submit").disabled = diagnosisState !== "COMPLETED" || !reportData || !reportData.diagnosis || Boolean(followUpRequest);
  if (byId("follow-up-status")) byId("follow-up-status").textContent = "";
  updateDiagnosisControls();
}

function appendFollowUpMessage(role, content) {
  const message = element("li", content);
  message.dataset.role = role;
  byId("follow-up-messages").append(message);
}

async function submitFollowUp(event) {
  event.preventDefault();
  const question = byId("follow-up-question").value.trim();
  if (!question || !reportData || !reportData.diagnosis || diagnosisState !== "COMPLETED" || followUpRequest) return;
  const attempt = { id: activeAnalysisId, revision: selectionRevision, accountVersion: accountRevision, followUpRevision };
  const current = () => attempt.id === activeAnalysisId && attempt.revision === selectionRevision && attempt.accountVersion === accountRevision && attempt.followUpRevision === followUpRevision;
  followUpRequest = attempt;
  byId("follow-up-submit").disabled = true;
  byId("follow-up-question").disabled = true;
  updateDiagnosisControls();
  byId("follow-up-status").textContent = "Consultando al proveedor de IA...";
  try {
    const result = await api.followUp(attempt.id, { question, history: followUpTurns.slice(-8) });
    if (!current()) return;
    if (typeof result.answer !== "string" || !result.answer.trim() || result.answer.length > 4000) throw new Error("La API devolvio una respuesta no valida.");
    appendFollowUpMessage("user", question);
    appendFollowUpMessage("assistant", result.answer);
    followUpTurns.push({ role: "user", content: question }, { role: "assistant", content: result.answer });
    followUpTurns = followUpTurns.slice(-8);
    while (byId("follow-up-messages").children.length > 8) byId("follow-up-messages").firstElementChild.remove();
    byId("follow-up-question").value = "";
    byId("follow-up-status").textContent = "Respuesta recibida.";
  } catch (error) {
    if (!current()) return;
    byId("follow-up-status").textContent = error.code === "DIAGNOSIS_REQUIRED" ? "Actualiza el informe antes de continuar." : "No se pudo responder a la pregunta.";
    showAPIError(error, "No se pudo completar el seguimiento IA");
  } finally {
    if (followUpRequest === attempt) followUpRequest = null;
    if (current()) {
      byId("follow-up-question").disabled = false;
    }
    byId("follow-up-submit").disabled = diagnosisState !== "COMPLETED" || !reportData || !reportData.diagnosis || Boolean(followUpRequest);
    updateDiagnosisControls();
  }
}

function prepareDiagnosis(force = false) {
  if (!analysisData || !activeAnalysisId || busy || diagnosisRequest || ["IN_PROGRESS", "UNCONFIRMED"].includes(diagnosisState)) return;
  if (!force && diagnosisState === "COMPLETED") { selectView("report"); return; }
  pendingDiagnosis = { id: activeAnalysisId, revision: selectionRevision, accountVersion: accountRevision, force };
  byId("diagnosis-dialog-title").textContent = force ? "Regenerar diagnostico IA" : "Solicitar diagnostico IA";
  byId("diagnosis-analysis-name").textContent = `${analysisData.filename} / ${activeAnalysisId}`;
  byId("diagnosis-warning").textContent = force ? "Se sustituira el diagnostico guardado y se enviaran evidencias depuradas al proveedor de IA. Puede tener coste. Si falla, no se restaura el resultado anterior." : "Se enviaran evidencias depuradas del analisis y su contexto al proveedor de IA configurado. El saneado no garantiza anonimato. Puede tener coste.";
  byId("confirm-diagnosis").querySelector("span").textContent = force ? "Regenerar" : "Solicitar";
  byId("diagnosis-dialog").showModal();
}

async function submitDiagnosis() {
  const attempt = pendingDiagnosis;
  if (!attempt || diagnosisRequest) return;
  pendingDiagnosis = null;
  byId("diagnosis-dialog").close();
  const current = () => attempt.id === activeAnalysisId && attempt.revision === selectionRevision && attempt.accountVersion === accountRevision;
  if (!current() || busy || !analysisData) return;
  clearError();
  diagnosisRequest = attempt;
  clearFollowUp();
  reportRevision += 1;
  reportData = null;
  byId("download").disabled = true;
  renderDiagnosis(null, "IN_PROGRESS");
  byId("report-diagnosis").setAttribute("aria-busy", "true");
  byId("diagnosis-feedback").textContent = "Consultando al proveedor de IA...";
  selectView("report");
  try {
    const result = await api.diagnose(attempt.id, attempt.force);
    if (!current()) return;
    if (result.analysis_id !== attempt.id || !result.diagnosis || result.diagnosis.status !== "COMPLETED") throw new Error("La API devolvio un diagnostico no valido.");
    await loadReport();
    if (!current()) return;
    renderDiagnosis(result.diagnosis, "COMPLETED");
    if (reportData) { reportData.diagnosis = result.diagnosis; reportData.diagnosis_status = "COMPLETED"; }
    byId("diagnosis-feedback").textContent = result.diagnosis.cached ? "Diagnostico recuperado de cache." : "Diagnostico guardado.";
  } catch (error) {
    if (!current()) return;
    const state = error.code === "DIAGNOSIS_IN_PROGRESS" ? "IN_PROGRESS" : ["AI_NOT_CONFIGURED", "AI_PROVIDER_UNAVAILABLE", "AI_INVALID_RESPONSE", "AI_TIMEOUT"].includes(error.code) ? "FAILED" : "UNCONFIRMED";
    renderDiagnosis(null, state);
    byId("diagnosis-feedback").textContent = state === "UNCONFIRMED" ? "Resultado sin confirmar. Actualiza el analisis antes de repetir la solicitud." : state === "IN_PROGRESS" ? "Ya hay un diagnostico en curso." : "La solicitud de diagnostico ha fallado.";
    showAPIError(error, "No se pudo completar el diagnostico IA");
  } finally {
    if (diagnosisRequest === attempt) diagnosisRequest = null;
    if (current()) byId("report-diagnosis").setAttribute("aria-busy", "false");
    updateDiagnosisControls();
  }
}

async function loadReport() {
  if (!activeAnalysisId) return;
  clearFollowUp();
  const id = activeAnalysisId;
  const revision = ++reportRevision;
  reportData = null;
  byId("download").disabled = true;
  for (const target of ["report-details", "report-rows", "report-diagnosis"]) byId(target).replaceChildren();
  byId("report-table").hidden = true;
  byId("report-empty").hidden = true;
  byId("report-diagnosis-status").textContent = "";
  byId("report-diagnosis-meta").replaceChildren();
  byId("follow-up-section").hidden = true;
  byId("report-status").textContent = "Cargando informe...";
  byId("refresh-report").disabled = true;
  try {
    const data = await api.report(id);
    if (revision !== reportRevision || id !== activeAnalysisId) return;
    reportData = data;
    fillDetails(byId("report-details"), [["Aplicacion", data.analysis.application], ["Archivo", data.analysis.filename], ["Estado", data.analysis.status], ["Formato", formatNames[data.analysis.format]], ["Version de informe", data.report_version], ["Consultado", displayTime(data.generated_from_stored_data_at)], ["Grupos incluidos", `${data.top_issues.length} de ${data.issue_groups_total}`], ["Informe recortado", data.issues_truncated ? "Si" : "No"]]);
    byId("report-rows").replaceChildren();
    for (const group of data.top_issues) {
      const row = element("tr");
      const level = element("td");
      level.append(element("span", group.severity, `level-badge level-${group.severity.toLowerCase()}`));
      row.append(level, element("td", group.occurrences, "numeric-cell"), element("td", group.normalized_message), element("td", group.exception_type || "\u2014"));
      byId("report-rows").append(row);
    }
    byId("report-table").hidden = !data.top_issues.length;
    byId("report-empty").hidden = Boolean(data.top_issues.length);
    byId("report-empty").textContent = data.analysis.format === "GENERIC" ? "Registros sin nivel: incidencias no clasificadas" : "Sin incidencias WARN, ERROR o CRITICAL";
    renderDiagnosis(data.diagnosis, data.diagnosis_status);
    byId("diagnosis-feedback").textContent = "";
    byId("report-status").textContent = "Informe disponible";
    byId("download").disabled = false;
  } catch (error) {
    if (revision !== reportRevision || id !== activeAnalysisId) return;
    byId("report-status").textContent = "Informe no disponible";
    showAPIError(error);
  } finally { if (revision === reportRevision && id === activeAnalysisId) byId("refresh-report").disabled = false; }
}

function confirmDelete(item) {
  pendingDelete = item;
  byId("delete-name").textContent = `${item.application || item.filename} / ${item.id}`;
  byId("delete-error").hidden = true;
  byId("delete-dialog").showModal();
}

async function deleteSelected() {
  if (!pendingDelete || deleting) return;
  const item = pendingDelete;
  const accountVersion = accountRevision;
  deleting = true;
  for (const id of ["confirm-delete", "cancel-delete", "close-delete"]) byId(id).disabled = true;
  byId("delete-error").hidden = true;
  try {
    await api.remove(item.id);
    if (accountVersion !== accountRevision) return;
    if (activeAnalysisId === item.id) { clearResults(); byId("intake-section").hidden = false; saveLocked = false; updateUploadButtons(); }
    byId("delete-dialog").close();
    pendingDelete = null;
    selectWorkspace("history");
    clearError();
    await loadHistory();
  } catch (error) {
    if (accountVersion !== accountRevision) return;
    byId("delete-error").textContent = `${error.message}${error.requestId ? ` / Referencia: ${error.requestId}` : ""}`;
    byId("delete-error").hidden = false;
  } finally {
    deleting = false;
    for (const id of ["confirm-delete", "cancel-delete", "close-delete"]) byId(id).disabled = false;
  }
}

function newAnalysis() {
  if (busy) return;
  clearError();
  form.reset();
  selectedFile = null;
  selectedContext = null;
  saveLocked = false;
  clearResults();
  byId("intake-section").hidden = false;
  byId("file-name").textContent = "Seleccionar archivo de log";
  byId("file-meta").textContent = "Hasta 2 MiB";
  byId("context-file-name").textContent = "Sin adjuntar";
  byId("remove-context").hidden = true;
  dropzone.classList.remove("has-file");
  updateUploadButtons();
  setStatus("Pendiente de archivo");
  selectWorkspace("analysis");
  byId("choose-file").focus();
}

for (const tab of document.querySelectorAll("[data-workspace]")) {
  tab.addEventListener("click", () => { selectWorkspace(tab.dataset.workspace); clearError(); if (tab.dataset.workspace === "history") loadHistory(); if (tab.dataset.workspace === "library") loadLibrary(); });
  tab.addEventListener("keydown", (event) => {
    if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
    event.preventDefault();
    const tabs = Array.from(document.querySelectorAll("[data-workspace]")).filter((item) => !item.hidden && !item.disabled);
    const position = tabs.indexOf(tab);
    const next = event.key === "Home" ? 0 : event.key === "End" ? tabs.length - 1 : (position + (event.key === "ArrowLeft" ? -1 : 1) + tabs.length) % tabs.length;
    tabs[next].click();
    tabs[next].focus();
  });
}
byId("history-filters").addEventListener("submit", (event) => { event.preventDefault(); clearError(); historyPage = 1; loadHistory(); });
byId("reset-history").addEventListener("click", () => { byId("history-filters").reset(); clearError(); historyPage = 1; loadHistory(); });
byId("refresh-history").addEventListener("click", () => { clearError(); loadHistory(); });
byId("history-previous").addEventListener("click", () => { historyPage -= 1; loadHistory(); });
byId("history-next").addEventListener("click", () => { historyPage += 1; loadHistory(); });
byId("reload-analysis").addEventListener("click", () => { if (activeAnalysisId) openAnalysis(activeAnalysisId); });
byId("retry-issues").addEventListener("click", () => { clearError(); loadIssues(); });
byId("refresh-report").addEventListener("click", () => { if (!diagnosisRequest) { clearError(); loadReport(); } });
byId("follow-up-form").addEventListener("submit", submitFollowUp);
byId("clear-follow-up").addEventListener("click", () => clearFollowUp(true));
byId("diagnose-analysis").addEventListener("click", () => prepareDiagnosis());
byId("regenerate-diagnosis").addEventListener("click", () => prepareDiagnosis(true));
byId("confirm-diagnosis").addEventListener("click", submitDiagnosis);
for (const id of ["close-diagnosis", "cancel-diagnosis"]) byId(id).addEventListener("click", () => { pendingDiagnosis = null; byId("diagnosis-dialog").close(); });
byId("diagnosis-dialog").addEventListener("cancel", () => { pendingDiagnosis = null; });
byId("delete-analysis").addEventListener("click", () => { if (activeAnalysisId) confirmDelete({ id: activeAnalysisId, application: analysisData && analysisData.application, filename: analysisData && analysisData.filename || activeAnalysisId }); });
byId("confirm-delete").addEventListener("click", deleteSelected);
for (const id of ["close-delete", "cancel-delete"]) byId(id).addEventListener("click", () => { if (!deleting) { pendingDelete = null; byId("delete-dialog").close(); } });
byId("delete-dialog").addEventListener("cancel", (event) => { if (deleting) event.preventDefault(); else pendingDelete = null; });
byId("new-analysis").addEventListener("click", newAnalysis);
configureGroupControls(false);
refreshIcons();

let authMode = "login";
let currentAccount = null;
let libraryPage = 1;
let libraryRevision = 0;
let editingLibrary = null;
let deletingLibrary = null;
let libraryPending = false;
let applicationTimer = null;

function accountError(id, error) {
  byId(id).textContent = `${error.message}${error.requestId ? ` / Referencia: ${error.requestId}` : ""}`;
  byId(id).hidden = false;
}

function resetAccountWorkspace() {
  accountRevision += 1;
  historyRevision += 1;
  libraryRevision += 1;
  clearTimeout(applicationTimer);
  setBusy(false);
  newAnalysis();
  pendingDelete = null;
  editingLibrary = null;
  deletingLibrary = null;
  historyPage = 1;
  libraryPage = 1;
  for (const id of ["password-dialog", "library-dialog", "library-delete-dialog", "delete-dialog"]) byId(id).close();
  for (const id of ["auth-form", "password-form", "library-form", "history-filters", "library-filters"]) byId(id).reset();
  for (const id of ["history-rows", "library-items", "saved-applications", "event-details", "event-message", "group-details", "group-samples", "group-fingerprint", "analysis-id", "result-application", "delete-name", "library-delete-name"]) byId(id).replaceChildren();
  byId("saved-context").replaceChildren(element("option", "Sin seleccionar"));
  byId("saved-context").firstChild.value = "";
  byId("history-table").hidden = true;
  byId("history-loading").textContent = "";
}

function showSession(session) {
  resetAccountWorkspace();
  currentAccount = session.user;
  const access = !session.enabled || Boolean(session.user);
  byId("auth-panel").hidden = access;
  byId("authenticated-workspace").hidden = !access;
  byId("account-controls").hidden = !session.user;
  byId("account-name").textContent = session.user ? session.user.username : "";
  byId("library-tab").hidden = !session.user;
  byId("saved-context-field").hidden = !session.user;
  byId("auth-status").textContent = "";
  byId("auth-error").hidden = true;
  byId("auth-retry").hidden = true;
  byId("auth-modes").hidden = access;
  byId("auth-form").hidden = access;
  if (session.user) refreshSavedResources();
  if (!access) byId("auth-username").focus();
}

async function restoreSession() {
  byId("auth-retry").hidden = true;
  byId("auth-status").textContent = "Comprobando sesion...";
  try { showSession(await api.session()); }
  catch (error) { byId("auth-status").textContent = "Conexion no disponible"; accountError("auth-error", error); byId("auth-retry").hidden = false; }
}

api.onExpired(() => { showSession({ enabled: true, user: null }); byId("auth-status").textContent = "La sesion ha finalizado."; });
function localizePasswordValidation(input) {
  input.addEventListener("invalid", () => {
    if (input.validity.tooShort) input.setCustomValidity("La contraseña debe tener al menos 8 caracteres.");
    else if (input.validity.valueMissing) input.setCustomValidity("Completa este campo.");
  });
  input.addEventListener("input", () => input.setCustomValidity(""));
}
for (const id of ["auth-password", "password-current", "password-new", "password-confirm"]) {
  localizePasswordValidation(byId(id));
}
byId("password-new").minLength = 8;
byId("password-confirm").minLength = 8;
byId("password-form").addEventListener("reset", () => {
  for (const id of ["password-current", "password-new", "password-confirm"]) {
    byId(id).setCustomValidity("");
  }
});
for (const tab of document.querySelectorAll("[data-auth-mode]")) tab.addEventListener("click", () => {
  authMode = tab.dataset.authMode;
  for (const item of document.querySelectorAll("[data-auth-mode]")) item.setAttribute("aria-selected", String(item === tab));
  const registering = authMode === "register";
  byId("auth-confirm-label").hidden = !registering;
  byId("auth-confirm").required = registering;
  byId("auth-password").minLength = registering ? 8 : 1;
  byId("auth-password").autocomplete = registering ? "new-password" : "current-password";
  byId("auth-password").value = "";
  byId("auth-password").setCustomValidity("");
  byId("auth-confirm").value = "";
  byId("auth-submit").querySelector("span").textContent = registering ? "Crear cuenta" : "Acceder";
  byId("auth-error").hidden = true;
});
byId("auth-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  byId("auth-error").hidden = true;
  if (authMode === "register" && byId("auth-password").value !== byId("auth-confirm").value) { accountError("auth-error", new Error("Las contraseñas no coinciden.")); return; }
  byId("auth-submit").disabled = true;
  try { showSession(await api[authMode]({ username: byId("auth-username").value.trim(), password: byId("auth-password").value })); }
  catch (error) { accountError("auth-error", error); }
  finally { byId("auth-submit").disabled = false; byId("auth-password").value = ""; byId("auth-confirm").value = ""; }
});
byId("auth-retry").addEventListener("click", restoreSession);
byId("account-logout").addEventListener("click", async () => {
  byId("account-logout").disabled = true;
  try { await api.logout(); showSession({ enabled: true, user: null }); }
  catch (error) { showAPIError(error); }
  finally { byId("account-logout").disabled = false; }
});
byId("account-password").addEventListener("click", () => { byId("password-form").reset(); byId("password-error").hidden = true; byId("password-dialog").showModal(); });
byId("password-close").addEventListener("click", () => byId("password-dialog").close());
byId("password-dialog").addEventListener("close", () => byId("password-form").reset());
byId("password-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (byId("password-new").value !== byId("password-confirm").value) { accountError("password-error", new Error("Las contraseñas no coinciden.")); return; }
  byId("password-submit").disabled = true;
  try { await api.changePassword({ current_password: byId("password-current").value, new_password: byId("password-new").value }); showSession({ enabled: true, user: null }); byId("auth-status").textContent = "Contraseña actualizada. Inicia sesión de nuevo."; }
  catch (error) { accountError("password-error", error); }
  finally { byId("password-submit").disabled = false; byId("password-form").reset(); }
});

async function refreshSavedResources() {
  if (!currentAccount) return;
  const version = accountRevision;
  try {
    const responses = await Promise.all([api.library("applications", { page_size: 100, search: byId("application").value }), api.library("contexts", { page_size: 100 })]);
    if (version !== accountRevision) return;
    byId("saved-applications").replaceChildren();
    for (const item of responses[0].items) { const option = element("option"); option.value = item.name; byId("saved-applications").append(option); }
    const selected = byId("saved-context").value;
    byId("saved-context").replaceChildren(element("option", "Sin seleccionar"));
    byId("saved-context").firstChild.value = "";
    for (const item of responses[1].items) { const option = element("option", item.name); option.value = item.id; byId("saved-context").append(option); }
    const browse = element("option", "Biblioteca de contextos"); browse.value = "library"; byId("saved-context").append(browse);
    byId("saved-context").value = selected;
  } catch (error) { if (version === accountRevision) showAPIError(error); }
}
byId("application").addEventListener("input", () => { clearTimeout(applicationTimer); applicationTimer = setTimeout(refreshSavedResources, 250); });
byId("saved-context").addEventListener("change", async () => {
  const id = byId("saved-context").value;
  if (!id) { chooseContext(null); return; }
  if (id === "library") { byId("library-kind").value = "contexts"; byId("library-tab").click(); return; }
  const version = accountRevision;
  try { const context = await api.libraryDetail("contexts", id); if (version === accountRevision) chooseContext(new File([context.sanitized_markdown], "contexto.md", { type: "text/markdown" }), id); }
  catch (error) { if (version === accountRevision) showAPIError(error); }
});

function libraryAction(icon, label, action) {
  const button = element("button", "", "icon-button");
  button.type = "button"; button.title = label; button.setAttribute("aria-label", label);
  const symbol = element("i"); symbol.dataset.lucide = icon; button.append(symbol);
  button.addEventListener("click", action);
  return button;
}

async function loadLibrary() {
  const revision = ++libraryRevision;
  const kind = byId("library-kind").value;
  byId("library-new").querySelector("span").textContent = kind === "applications" ? "Nueva aplicacion" : "Nuevo contexto";
  byId("library-status").textContent = "Cargando...";
  byId("library-items").replaceChildren();
  byId("library-panel").setAttribute("aria-busy", "true");
  for (const id of ["library-previous", "library-next"]) byId(id).disabled = true;
  try {
    const data = await api.library(kind, { page: libraryPage, page_size: 20, search: byId("library-search").value.trim() });
    if (revision !== libraryRevision) return;
    if (!data.items.length && libraryPage > 1) { libraryPage = Math.max(1, data.pagination.total_pages); loadLibrary(); return; }
    for (const item of data.items) {
      const row = element("article", "", "library-item");
      const copy = element("div", "", "library-item-copy");
      copy.append(element("h3", item.name), element("p", kind === "applications" ? item.description : `Version ${item.version} / ${displayTime(item.updated_at)}`));
      const actions = element("div", "", "library-item-actions");
      actions.append(libraryAction("corner-up-left", `Usar ${item.name}`, async () => {
        if (busy) return;
        const version = accountRevision;
        try {
          const value = kind === "contexts" ? await api.libraryDetail(kind, item.id) : item;
          if (version !== accountRevision) return;
          if (activeAnalysisId) newAnalysis();
          if (kind === "applications") { byId("application").value = value.name; saveLocked = false; clearResults(); updateUploadButtons(); }
          else chooseContext(new File([value.sanitized_markdown], "contexto.md", { type: "text/markdown" }), value.id);
          selectWorkspace("analysis");
        } catch (error) { if (version === accountRevision) showAPIError(error); }
      }), libraryAction("pencil", `Editar ${item.name}`, () => editLibrary(kind, item)), libraryAction("trash-2", `Eliminar ${item.name}`, () => {
        deletingLibrary = { kind, item }; byId("library-delete-name").textContent = item.name; byId("library-delete-error").hidden = true; byId("library-delete-dialog").showModal();
      }));
      row.append(copy, actions); byId("library-items").append(row);
    }
    byId("library-status").textContent = data.items.length ? "" : "Sin recursos guardados";
    byId("library-pagination").textContent = `${data.pagination.total} recursos`;
    byId("library-page").textContent = `${data.pagination.total ? libraryPage : 0} / ${data.pagination.total_pages}`;
    byId("library-previous").disabled = libraryPage <= 1;
    byId("library-next").disabled = !data.pagination.has_next;
    refreshIcons();
  } catch (error) { if (revision === libraryRevision) { byId("library-status").textContent = "Biblioteca no disponible"; showAPIError(error); } }
  finally { if (revision === libraryRevision) byId("library-panel").setAttribute("aria-busy", "false"); }
}

async function editLibrary(kind, item) {
  const version = accountRevision;
  try {
    const value = item && kind === "contexts" ? await api.libraryDetail(kind, item.id) : item;
    if (version !== accountRevision) return;
    editingLibrary = { kind, id: item ? item.id : null };
    byId("library-form").reset();
    byId("library-dialog-title").textContent = `${item ? "Editar" : "Nueva"} ${kind === "applications" ? "aplicacion" : "contexto"}`;
    byId("library-content-label").textContent = kind === "applications" ? "Descripcion" : "Markdown";
    byId("library-content").maxLength = kind === "applications" ? 2000 : 20480;
    byId("library-content").required = kind === "contexts";
    byId("library-name").value = value ? value.name : "";
    byId("library-content").value = value ? kind === "applications" ? value.description : value.sanitized_markdown : "";
    byId("library-error").hidden = true; byId("library-dialog").showModal();
  } catch (error) { if (version === accountRevision) showAPIError(error); }
}
byId("library-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!editingLibrary || libraryPending) return;
  const target = editingLibrary;
  const version = accountRevision;
  const payload = { name: byId("library-name").value.trim() };
  payload[target.kind === "applications" ? "description" : "markdown"] = byId("library-content").value;
  libraryPending = true; byId("library-save").disabled = true;
  try { await api.saveLibrary(target.kind, payload, target.id); if (version !== accountRevision) return; byId("library-dialog").close(); await loadLibrary(); refreshSavedResources(); }
  catch (error) { if (version === accountRevision) accountError("library-error", error); }
  finally { libraryPending = false; byId("library-save").disabled = false; }
});
byId("library-delete-confirm").addEventListener("click", async () => {
  if (!deletingLibrary || libraryPending) return;
  const target = deletingLibrary;
  const version = accountRevision;
  libraryPending = true; byId("library-delete-confirm").disabled = true;
  try { await api.deleteLibrary(target.kind, target.item.id); if (version !== accountRevision) return; byId("library-delete-dialog").close(); await loadLibrary(); refreshSavedResources(); }
  catch (error) { if (version === accountRevision) accountError("library-delete-error", error); }
  finally { libraryPending = false; byId("library-delete-confirm").disabled = false; }
});
byId("library-new").addEventListener("click", () => editLibrary(byId("library-kind").value, null));
byId("library-kind").addEventListener("change", () => { libraryPage = 1; loadLibrary(); });
byId("library-filters").addEventListener("submit", (event) => { event.preventDefault(); libraryPage = 1; loadLibrary(); });
byId("library-refresh").addEventListener("click", loadLibrary);
byId("library-previous").addEventListener("click", () => { libraryPage -= 1; loadLibrary(); });
byId("library-next").addEventListener("click", () => { libraryPage += 1; loadLibrary(); });
byId("library-close").addEventListener("click", () => { if (!libraryPending) byId("library-dialog").close(); });
for (const id of ["library-delete-close", "library-delete-cancel"]) byId(id).addEventListener("click", () => { if (!libraryPending) byId("library-delete-dialog").close(); });
for (const id of ["library-dialog", "library-delete-dialog"]) byId(id).addEventListener("cancel", (event) => { if (libraryPending) event.preventDefault(); });
byId("library-dialog").addEventListener("close", () => { byId("library-form").reset(); editingLibrary = null; });
restoreSession();

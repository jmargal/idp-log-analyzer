"use strict";

const assert = require("assert").strict;
const http = require("http");
const vm = require("vm");
const { URLSearchParams } = require("url");
const { createFrontendServer } = require("../server");

function request(server, resource, method = "GET", host = "127.0.0.1") {
  return new Promise((resolve, reject) => {
    const call = http.request({
      hostname: "127.0.0.1", port: server.address().port, path: resource, method,
      headers: { Host: `${host}:${server.address().port}` },
    }, (response) => {
      let body = "";
      response.setEncoding("utf8");
      response.on("data", (chunk) => { body += chunk; });
      response.on("end", () => resolve({ status: response.statusCode, headers: response.headers, body }));
    });
    call.on("error", reject);
    call.end();
  });
}

async function main() {
  for (const invalid of [
    "invalid", "javascript:alert(1)", "ftp://127.0.0.1", "http://user:secret@localhost",
    "http://localhost:8000?token=test", "http://localhost:8000/#fragment", "http://*.example",
  ]) assert.throws(() => createFrontendServer(invalid));

  const server = createFrontendServer("http://127.0.0.1:8123/service/");
  await new Promise((resolve, reject) => {
    server.once("error", reject);
    server.listen(0, "127.0.0.1", resolve);
  });
  try {
    const index = await request(server, "/");
    assert.equal(index.status, 200);
    assert.ok(index.body.includes("LogAnalyzer AI"));
    assert.ok(index.body.includes('src="/config.js"'));
    assert.ok(index.body.includes('src="/api.js?v=stored-1"'));
    assert.equal((index.body.match(/<option value="GENERIC">Texto generico<\/option>/g) || []).length, 1);
    for (const control of ["application", "context-file", "tab-groups", "tab-statistics", "tab-context", "group-dialog", "timeline-rows", "context-markdown"]) {
      assert.ok(index.body.includes(`id="${control}"`), control);
    }
    for (const control of ["history-panel", "history-filters", "history-rows", "preview-button", "tab-report", "delete-dialog", "stored-actions"]) {
      assert.ok(index.body.includes(`id="${control}"`), control);
    }
    assert.equal((index.body.match(/role="combobox"/g) || []).length, 5);
    assert.ok(index.body.includes('id="history-application-options"'));
    assert.ok(index.body.includes('id="history-application-toggle"'));
    assert.ok(!index.body.includes('list="history-applications"'));
    assert.ok(!index.body.includes('id="history-applications"'));
    for (const control of ["diagnose-analysis", "regenerate-diagnosis", "diagnosis-dialog", "confirm-diagnosis", "diagnosis-feedback", "report-diagnosis-meta", "follow-up-section", "follow-up-form", "follow-up-messages", "follow-up-question"]) {
      assert.ok(index.body.includes(`id="${control}"`), control);
    }
    assert.ok(index.body.includes('id="report-export-format"'));
    assert.ok(index.body.includes('src="/app.js?v=collapsible-tables-1"'));
    assert.ok(index.body.includes('href="/app.css?v=collapsible-tables-1"'));
    assert.ok(index.body.includes('id="export-report"'));
    assert.ok(index.body.includes('<option value="html">HTML</option>'));
    assert.ok(index.body.includes('<option value="pdf">PDF</option>'));
    assert.ok(index.body.includes('<option value="csv">CSV</option>'));
    assert.equal(index.headers["cache-control"], "no-store");
    assert.equal(index.headers["x-content-type-options"], "nosniff");
    assert.ok(index.headers["content-security-policy"].includes("connect-src 'self' http://127.0.0.1:8123"));
    assert.ok(index.headers["content-security-policy"].includes("frame-ancestors 'none'"));

    const config = await request(server, "/config.js");
    const sandbox = {};
    vm.runInNewContext(config.body, sandbox);
    assert.equal(config.status, 200);
    assert.ok(config.headers["content-type"].startsWith("application/javascript"));
    assert.equal(sandbox.LOGANALYZER_CONFIG.apiBaseUrl, "http://127.0.0.1:8123/service");
    assert.ok(Object.isFrozen(sandbox.LOGANALYZER_CONFIG));
    const localhostConfig = await request(server, "/config.js", "GET", "localhost");
    const localhostSandbox = {};
    vm.runInNewContext(localhostConfig.body, localhostSandbox);
    assert.equal(localhostSandbox.LOGANALYZER_CONFIG.apiBaseUrl, "http://localhost:8123/service");

    for (const asset of ["app.js", "api.js", "app.css", "lucide.min.js", "lucide.LICENSE", "favicon.svg"]) {
      const result = await request(server, `/${asset}`);
      assert.equal(result.status, 200, asset);
      assert.equal(result.headers["cache-control"], "no-store", asset);
      if (asset === "app.js") {
        new vm.Script(result.body);
        assert.ok(result.body.includes('byId("auth-password").minLength = registering ? 8 : 1'));
        assert.ok(result.body.includes('byId("password-new").minLength = 8'));
        assert.ok(result.body.includes("La contraseña debe tener al menos ${control.minLength} caracteres."));
        assert.ok(result.body.includes("Escribe una pregunta sobre el diagnóstico."));
        assert.ok(result.body.includes("Completa este campo obligatorio."));
      }
    }
    const apiScript = await request(server, "/api.js");
    const chartsScript = await request(server, "/charts.js");
    assert.equal(chartsScript.status, 200);
    assert.ok(index.body.includes('src="/charts.js?v=demo-1"'));
    assert.ok(index.body.includes('href="/app.css?v=collapsible-tables-1"'));
    assert.ok(index.body.includes('class="auth-intro"'));
    assert.ok(index.body.includes('class="auth-benefits"'));
    assert.ok(index.body.includes('placeholder="tu.nombre"'));
    for (const control of ["dashboard-tab", "dashboard-panel", "dashboard-kpis", "dashboard-trend", "dashboard-skeleton", "severity-donut", "timeline-chart", "heatmap-chart", "http-chart", "compare-trend", "compare-chart", "theme-toggle", "toast-region"]) {
      assert.ok(index.body.includes(`id="${control}"`), control);
    }
    // theme.js se carga sin defer para aplicar el tema antes del primer pintado.
    assert.ok(index.body.includes('<script src="/theme.js?v=demo-1"></script>'));
    const themeScript = await request(server, "/theme.js");
    assert.equal(themeScript.status, 200);
    for (const [stored, prefersDark, expected] of [["dark", false, "dark"], ["light", true, "light"], [null, true, "dark"], [null, false, "light"], ["otro", false, "light"]]) {
      const documentElement = { dataset: {} };
      vm.runInNewContext(themeScript.body, {
        document: { documentElement },
        localStorage: { getItem: () => stored },
        matchMedia: () => ({ matches: prefersDark }),
      });
      assert.equal(documentElement.dataset.theme, expected);
    }
    const blockedStorage = { dataset: {} };
    vm.runInNewContext(themeScript.body, { document: { documentElement: blockedStorage }, localStorage: { getItem: () => { throw new Error("bloqueado"); } } });
    assert.equal(blockedStorage.dataset.theme, "light");
    const styles = await request(server, "/app.css");
    assert.equal(styles.status, 200);
    assert.ok(styles.body.includes(".auth-panel { width:100%;"));
    assert.ok(styles.body.includes(".table-container.table-collapsed"));
    const chartsSandbox = {};
    vm.runInNewContext(chartsScript.body, chartsSandbox);
    const chartsApi = chartsSandbox.LogAnalyzerCharts;
    assert.ok(Object.isFrozen(chartsApi));
    assert.deepEqual([0, 1, 7, 12, 20, 380].map(chartsApi.niceMax), [1, 1, 10, 20, 20, 500]);
    const summary = (values) => Object.assign({ new: 0, increased: 0, resolved: 0, decreased: 0, error_count_delta: 0 }, values);
    assert.equal(chartsApi.comparisonTrend(summary({ new: 2, decreased: 1 })), "WORSE");
    assert.equal(chartsApi.comparisonTrend(summary({ resolved: 1, decreased: 3, increased: 1 })), "BETTER");
    assert.equal(chartsApi.comparisonTrend(summary({ new: 1, resolved: 1, error_count_delta: 2 })), "WORSE");
    assert.equal(chartsApi.comparisonTrend(summary({ new: 1, resolved: 1, error_count_delta: -1 })), "BETTER");
    assert.equal(chartsApi.comparisonTrend(summary({ increased: 1, decreased: 1 })), "STABLE");
    const heatPoints = [
      { start: "2026-10-29T10:15:00Z", events: 4, issues: 1 },
      { start: "2026-10-28T10:00:00Z", events: 3, issues: 2 },
      { start: "2026-10-28T10:45:00Z", events: 1, issues: 1 },
      { start: "2026-10-28T23:45:00", events: 2, issues: 0 },
      { start: "sin-fecha", events: 9, issues: 9 },
    ];
    const heat = chartsApi.heatmapMatrix(heatPoints, "issues");
    assert.deepEqual(Array.from(heat.rows, (row) => row.day), ["2026-10-28", "2026-10-29"]);
    assert.equal(heat.rows[0].label, "mie 28/10");
    assert.equal(heat.rows[0].values[10], 3, "suma los intervalos de 15 minutos de la misma hora");
    assert.equal(heat.rows[0].events[23], 2, "la hora local sin zona no se desplaza");
    assert.equal(heat.total, 4, "ignora intervalos sin fecha reconocible");
    assert.deepEqual([heat.max, heat.peak.day, heat.peak.hour], [3, "2026-10-28", 10]);
    assert.equal(chartsApi.heatmapMatrix(heatPoints, "events").peak.value, 4);
    const limited = chartsApi.heatmapMatrix(heatPoints, "issues", 1);
    assert.deepEqual([limited.rows.length, limited.rows[0].day, limited.hiddenDays], [1, "2026-10-29", 1]);
    assert.equal(chartsApi.heatmapMatrix([], "issues").peak.day, null);
    assert.deepEqual([0, 1, 2, 3, 4, 5].map((value) => chartsApi.heatLevel(value, 16)), [0, 1, 2, 2, 2, 3]);
    assert.deepEqual([9, 10, 16, 99].map((value) => chartsApi.heatLevel(value, 16)), [3, 4, 4, 4]);
    assert.equal(chartsApi.heatLevel(1, 100), 1, "un valor positivo nunca parece vacio");
    assert.equal(chartsApi.heatLevel(3, 0), 0);
    const calls = [];
    let response = { ok: true, status: 200, json: async () => ({ items: [] }) };
    const timeouts = [];
    const apiSandbox = {
      URLSearchParams, setTimeout: (callback, delay) => { timeouts.push(delay); return setTimeout(callback, delay); }, clearTimeout,
      AbortController: class { constructor() { this.signal = {}; } abort() { this.signal.aborted = true; } },
    };
    vm.runInNewContext(apiScript.body, apiSandbox);
    const api = apiSandbox.createLogAnalyzerAPI("http://localhost:8123/service/", async (url, options) => {
      calls.push({ url, options });
      return response;
    });
    const upload = { multipart: true };
    await api.preview(upload);
    await api.create(upload);
    await api.history({ application: "Pedidos & cobros", page: 2, page_size: 20, format: "", status: null, sort: "created_at_asc" });
    await api.detail("id demo");
    await api.issues("id demo", { severity: "ERROR", exception_type: "o.demo.Error", page: 3, sort: "first_seen_asc" });
    await api.report("id demo");
    const followUpBody = { question: "Pregunta sintetica", history: [] };
    const followUpAnswer = { answer: "Respuesta sintetica" };
    response = { ok: true, status: 200, json: async () => followUpAnswer };
    assert.equal(await api.followUp("id demo", followUpBody), followUpAnswer);
    response = { ok: true, status: 204, json: async () => { throw new Error("204 no contiene JSON"); } };
    assert.equal(await api.remove("id demo"), null);
    assert.equal(calls[0].url, "http://localhost:8123/service/preview/logs");
    assert.equal(calls[1].url, "http://localhost:8123/service/api/v1/analyses");
    assert.equal(calls[1].options.body, upload);
    assert.ok(calls[2].url.includes("application=Pedidos+%26+cobros&page=2&page_size=20"));
    assert.ok(!calls[2].url.includes("format="));
    assert.ok(calls[3].url.endsWith("/id%20demo"));
    assert.ok(calls[4].url.includes("/id%20demo/issues?severity=ERROR&exception_type=o.demo.Error&page=3&sort=first_seen_asc"));
    assert.ok(calls[5].url.endsWith("/id%20demo/report"));
    assert.ok(calls[6].url.endsWith("/id%20demo/follow-up"));
    assert.equal(calls[6].options.method, "POST");
    assert.equal(calls[6].options.body, JSON.stringify(followUpBody));
    assert.equal(calls[6].options.headers["Content-Type"], "application/json");
    assert.equal(timeouts[6], 300000);
    assert.equal(calls[7].options.method, "DELETE");
    for (const call of calls.filter((item) => item !== calls[6])) {
      assert.equal(call.options.credentials, "omit");
      assert.equal(call.options.cache, "no-store");
      assert.ok(!call.options.headers["Content-Type"]);
    }
    assert.equal(calls[6].options.credentials, "omit");
    assert.equal(calls[6].options.cache, "no-store");
    response = { ok: false, status: 409, json: async () => ({ error: { code: "DIAGNOSIS_IN_PROGRESS", message: "Hay un diagnostico en curso.", request_id: "referencia" } }) };
    await assert.rejects(api.remove("id demo"), (error) => error.code === "DIAGNOSIS_IN_PROGRESS" && error.requestId === "referencia");
    assert.equal(calls.length, 9);
    assert.ok(calls.every((call) => !call.url.includes("/diagnose")));
    assert.equal(calls.filter((call) => call.url.includes("/follow-up")).length, 1);
    const diagnosis = { analysis_id: "id demo", diagnosis: { status: "COMPLETED", cached: false, summary: "Diagnostico sintetico" } };
    response = { ok: true, status: 200, json: async () => diagnosis };
    assert.equal(await api.diagnose("id demo"), diagnosis);
    assert.equal(timeouts[timeouts.length - 1], 300000);
    let diagnosisCall = calls[calls.length - 1];
    assert.ok(diagnosisCall.url.endsWith("/id%20demo/diagnose?force=false"));
    assert.equal(diagnosisCall.options.method, "POST");
    assert.equal(diagnosisCall.options.body, undefined);
    assert.equal(diagnosisCall.options.headers["Content-Type"], undefined);
    assert.equal(diagnosisCall.options.credentials, "omit");
    await api.diagnose("id demo", true);
    assert.ok(calls[calls.length - 1].url.endsWith("/diagnose?force=true"));
    for (const [status, code] of [[503, "AI_NOT_CONFIGURED"], [503, "AI_PROVIDER_UNAVAILABLE"], [502, "AI_INVALID_RESPONSE"], [504, "AI_TIMEOUT"], [409, "DIAGNOSIS_IN_PROGRESS"]]) {
      response = { ok: false, status, json: async () => ({ error: { code, message: "No se completo el diagnostico.", request_id: "ia-sintetica" } }) };
      const before = calls.length;
      await assert.rejects(api.diagnose("id demo"), (error) => error.code === code && error.requestId === "ia-sintetica");
      assert.equal(calls.length, before + 1);
    }
    response = { ok: true, status: 200, json: async () => { throw new Error("contenido privado"); } };
    await assert.rejects(api.history(), (error) => error.code === "INVALID_RESPONSE" && !error.message.includes("privado"));
    const offline = apiSandbox.createLogAnalyzerAPI("http://localhost", async () => { const error = new Error("detalle privado"); error.code = "ECONNREFUSED"; throw error; });
    await assert.rejects(offline.create(upload), (error) => error.code === "NETWORK_ERROR" && !error.message.includes("privado"));
    const timedOut = apiSandbox.createLogAnalyzerAPI("http://localhost", async () => { const error = new Error(); error.name = "AbortError"; error.code = 20; throw error; });
    await assert.rejects(timedOut.history(), (error) => error.code === "TIMEOUT");
    response = { ok: true, status: 200, json: async () => { const error = new Error(); error.name = "AbortError"; error.code = 20; throw error; } };
    await assert.rejects(api.history(), (error) => error.code === "TIMEOUT");
    response = { ok: true, status: 200, json: async () => ({ enabled: true, user: { username: "demo" }, csrf_token: "csrf-sintetico" }) };
    await api.session();
    await api.saveLibrary("applications", { name: "Pedidos" });
    let authenticated = calls[calls.length - 1];
    assert.equal(authenticated.options.credentials, "include");
    assert.equal(authenticated.options.headers["X-CSRF-Token"], "csrf-sintetico");
    assert.equal(authenticated.options.headers["Content-Type"], "application/json");
    await api.create(upload);
    authenticated = calls[calls.length - 1];
    assert.equal(authenticated.options.headers["Content-Type"], undefined);
    await api.diagnose("id demo");
    diagnosisCall = calls[calls.length - 1];
    assert.equal(diagnosisCall.options.credentials, "include");
    assert.equal(diagnosisCall.options.headers["X-CSRF-Token"], "csrf-sintetico");
    assert.equal(diagnosisCall.options.headers["Content-Type"], undefined);
    await api.followUp("id demo", followUpBody);
    const followUpCall = calls[calls.length - 1];
    assert.equal(followUpCall.options.credentials, "include");
    assert.equal(followUpCall.options.headers["X-CSRF-Token"], "csrf-sintetico");
    assert.equal(followUpCall.options.headers["Content-Type"], "application/json");
    let expired = false;
    api.onExpired(() => { expired = true; });
    response = { ok: false, status: 401, json: async () => ({ error: { code: "AUTH_REQUIRED" } }) };
    await assert.rejects(api.history(), (error) => error.code === "AUTH_REQUIRED");
    assert.equal(expired, true);
    const binary = { kind: "pdf" };
    response = {
      ok: true,
      status: 200,
      headers: { get: (name) => name === "Content-Disposition" ? 'attachment; filename="analysis-demo.pdf"' : null },
      blob: async () => binary,
    };
    const downloaded = await api.exportReport("id demo", "pdf");
    assert.equal(downloaded.blob, binary);
    assert.equal(downloaded.filename, "analysis-demo.pdf");
    assert.ok(calls[calls.length - 1].url.endsWith("/id%20demo/report/export?format=pdf"));
    assert.equal(calls[calls.length - 1].options.headers.Accept, "*/*");
    const comparison = { summary: { new: 1 }, items: [] };
    response = { ok: true, status: 200, json: async () => comparison };
    assert.equal(await api.compare("id demo", "referencia demo"), comparison);
    const compareCall = calls[calls.length - 1];
    assert.ok(compareCall.url.endsWith("/id%20demo/compare?baseline_id=referencia+demo"));
    assert.equal(compareCall.options.method, undefined);
    assert.equal(compareCall.options.headers["X-CSRF-Token"], undefined);
    response = { ok: false, status: 404, json: async () => ({ error: { code: "ANALYSIS_NOT_FOUND", message: "No existe.", request_id: "cmp" } }) };
    await assert.rejects(api.compare("id demo", "otro"), (error) => error.code === "ANALYSIS_NOT_FOUND" && error.requestId === "cmp");
    assert.equal((await request(server, "/config.js", "HEAD")).body, "");
    assert.equal((await request(server, "/docs")).status, 404);
    assert.equal((await request(server, "/package.json")).status, 404);
    assert.notEqual((await request(server, "/../server.js")).status, 200);
    assert.equal((await request(server, "/preview/logs", "POST")).status, 405);
    console.log("Pruebas del frontal: recursos, configuracion, CSP y aislamiento correctos.");
  } finally {
    await new Promise((resolve) => server.close(resolve));
  }
}

main().catch((error) => { console.error(error); process.exitCode = 1; });
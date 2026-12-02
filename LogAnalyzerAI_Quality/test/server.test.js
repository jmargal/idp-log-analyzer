"use strict";

const assert = require("assert").strict;
const EventEmitter = require("events");
const fs = require("fs");
const http = require("http");
const os = require("os");
const path = require("path");
const { createQualityServer } = require("../server");
const traceability = require("../traceability");

function testTraceabilityModule() {
  const requirements = traceability.parseRequirements([
    "## 6.1. Recepción",
    "**RB-001 — Archivo obligatorio.** Requiere un log.",
    "texto libre",
    "## 6.2. Formato",
    "**RB-002 — Detección.** Sin inventar formato.",
  ].join("\r\n"));
  assert.deepEqual(requirements.map((item) => [item.id, item.title, item.sectionCode, item.description]), [
    ["RB-001", "Archivo obligatorio", "6.1", "Requiere un log."],
    ["RB-002", "Detección", "6.2", "Sin inventar formato."],
  ]);

  const junit = traceability.parseJunit([
    '<testsuite><testcase classname="tests.unit.test_a" name="test_ok[1]" time="0.1" />',
    '<testcase classname="tests.unit.test_a" name="test_ok[2]" time="0.1"></testcase>',
    '<testcase classname="tests.unit.test_a" name="test_bad" time="0.1"><failure message="x">t</failure></testcase>',
    '<testcase classname="tests.unit.test_a" name="test_error"><error message="e" /></testcase>',
    '<testcase classname="tests.unit.sub.test_b" name="test_skip"><skipped message="s" /></testcase></testsuite>',
  ].join(""));
  assert.deepEqual(junit.get("tests/unit/test_a.py::test_ok"), { passed: 2, failed: 0, skipped: 0 });
  assert.equal(junit.get("tests/unit/test_a.py::test_bad").failed, 1);
  assert.equal(junit.get("tests/unit/test_a.py::test_error").failed, 1);
  assert.equal(junit.get("tests/unit/sub/test_b.py::test_skip").skipped, 1);

  const root = fs.mkdtempSync(path.join(os.tmpdir(), "loganalyzer-trace-"));
  try {
    fs.mkdirSync(path.join(root, "docs"));
    fs.mkdirSync(path.join(root, "tests", "unit"), { recursive: true });
    fs.writeFileSync(path.join(root, "docs", "spec.md"), [
      "## 6.1. Área",
      ...["001", "002", "003", "004", "005", "006"].map((id) => `**RB-${id} — Regla ${id}.** Detalle.`),
    ].join("\n"));
    fs.writeFileSync(path.join(root, "tests", "unit", "test_a.py"), [
      "def test_ok(): pass", "async def test_bad(): pass", "def test_unrun(): pass",
    ].join("\n"));
    const mappingPath = path.join(root, "traceability.json");
    fs.writeFileSync(mappingPath, JSON.stringify({
      specification: "docs/spec.md",
      manual: { "RB-004": "Revisión manual." },
      requirements: {
        "RB-001": ["tests/unit/test_a.py::test_ok"],
        "RB-002": ["tests/unit/test_a.py::test_ok", "tests/unit/test_a.py::test_bad"],
        "RB-003": ["tests/unit/test_a.py::test_ok", "tests/unit/test_a.py::test_missing"],
        "RB-004": [],
        "RB-006": ["tests/unit/test_a.py::test_unrun"],
        "RB-999": ["tests/unit/test_a.py::test_ok"],
      },
    }));
    const junitPath = path.join(root, "junit.xml");
    const pending = traceability.buildTraceability({ backendRoot: root, mappingPath, junitPath });
    assert.equal(pending.junit.available, false);
    assert.equal(pending.summary.pending, 3);
    fs.writeFileSync(junitPath, [
      '<testcase classname="tests.unit.test_a" name="test_ok[x]" />',
      '<testcase classname="tests.unit.test_a" name="test_ok[y]" />',
      '<testcase classname="tests.unit.test_a" name="test_bad"><failure /></testcase>',
    ].join(""));
    const matrix = traceability.buildTraceability({ backendRoot: root, mappingPath, junitPath });
    const statuses = {};
    matrix.sections[0].requirements.forEach((item) => { statuses[item.id] = item.status; });
    assert.deepEqual(statuses, {
      "RB-001": "passed", "RB-002": "failed", "RB-003": "broken",
      "RB-004": "manual", "RB-005": "uncovered", "RB-006": "pending",
    });
    assert.deepEqual(matrix.summary.cases, { passed: 2, failed: 1, skipped: 0 }, "cada prueba se cuenta una vez");
    assert.deepEqual(matrix.unknownRequirements, ["RB-999"]);
    assert.deepEqual(traceability.selection({ backendRoot: root, mappingPath }).missing, ["tests/unit/test_a.py::test_missing"]);
    assert.deepEqual(
      traceability.selectionForRequirement({
        backendRoot: root, mappingPath, requirementId: "RB-001",
      }).runnable,
      ["tests/unit/test_a.py::test_ok"],
    );
  } finally {
    fs.rmdirSync(root, { recursive: true });
  }
}

function request(server, resource, method = "GET", headers = {}) {
  return new Promise((resolve, reject) => {
    const call = http.request({
      hostname: "127.0.0.1",
      port: server.address().port,
      path: resource,
      method,
      headers,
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
  testTraceabilityModule();
  const reportsRoot = fs.mkdtempSync(path.join(os.tmpdir(), "loganalyzer-quality-"));
  const executions = [];
  const runner = (command, args, cwd) => {
    executions.push({ command, args, cwd });
    const processHandle = new EventEmitter();
    processHandle.stdout = new EventEmitter();
    processHandle.stderr = new EventEmitter();
    setImmediate(() => {
      processHandle.stdout.emit("data", "resultado sintetico");
      processHandle.emit("close", 0);
    });
    return processHandle;
  };
  const server = createQualityServer({ runner, reportsRoot });
  await new Promise((resolve, reject) => {
    server.once("error", reject);
    server.listen(0, "127.0.0.1", resolve);
  });
  try {
    const index = await request(server, "/");
    assert.equal(index.status, 200);
    assert.ok(index.body.includes("Calidad de <span>LogAnalyzer AI</span>"));
    assert.ok(index.body.includes('id="coverage-ring"'));
    assert.ok(index.body.includes('id="performance-chart"'));
    assert.ok(index.body.includes('id="history-list"'));
    assert.ok(index.body.includes('id="result-summary"'));
    assert.ok(index.body.includes("Ejecutar suite completa"));
    assert.ok(index.body.includes('id="qa-matrix"'));
    assert.ok(index.body.includes('id="performance-rows"'));
    assert.ok(index.body.includes('id="trace-grid"'));
    assert.ok(index.body.includes('data-check="traceability"'));
    assert.ok(index.body.includes('data-gate="traceability"'));
    assert.ok(index.body.includes('id="trace-detail-run"'));
    assert.ok(index.headers["content-security-policy"].includes("frame-ancestors 'none'"));
    assert.equal((await request(server, "/package.json")).status, 404);
    assert.equal((await request(server, "/api/run/desconocido", "POST")).status, 404);
    assert.equal((await request(server, "/api/run/frontend", "POST", {
      Origin: "http://evil.example",
    })).status, 403);

    const started = await request(server, "/api/run/frontend", "POST");
    assert.equal(started.status, 202);
    await new Promise((resolve) => setTimeout(resolve, 20));
    const status = JSON.parse((await request(server, "/api/status")).body);
    assert.equal(status.active.status, "passed");
    assert.equal(status.active.totalSteps, 2);
    assert.equal(executions.length, 2);
    assert.ok(executions[0].args.includes("test"));
    assert.equal(status.active.output, "resultado sinteticoresultado sintetico");
    assert.equal(status.active.summary.status, "passed");
    assert.ok(status.active.summary.description.includes("2 de 2 pasos"));
    assert.ok(status.active.summary.metrics.some((metric) => metric.label === "Validaciones"));
    assert.ok(status.checks.some((check) => check.name === "all" && check.steps === 7));
    assert.equal(status.environment.host, "127.0.0.1");
    assert.equal(status.reports.length, 3);
    assert.equal((await request(server, "/api/report/coverage")).status, 404);

    // La matriz real debe citar solo pruebas que existen en el backend.
    const matrixResponse = await request(server, "/api/report/traceability");
    assert.equal(matrixResponse.status, 200);
    const matrix = JSON.parse(matrixResponse.body);
    assert.equal(matrix.summary.total, 67);
    assert.equal(matrix.summary.broken, 0);
    assert.equal(matrix.summary.uncovered, 0);
    assert.equal(matrix.summary.manual, 2);
    assert.equal(matrix.summary.pending, matrix.summary.automated, "sin JUnit nada figura como verificado");
    assert.deepEqual(matrix.unknownRequirements, []);

    const trace = await request(server, "/api/run/traceability", "POST");
    assert.equal(trace.status, 202);
    await new Promise((resolve) => setTimeout(resolve, 20));
    const traceRun = executions[executions.length - 1];
    const selectionFile = path.join(reportsRoot, "traceability-selection.txt");
    assert.ok(traceRun.args.includes(`@${selectionFile}`));
    assert.ok(traceRun.args.includes(`--junitxml=${path.join(reportsRoot, "junit.xml")}`));
    const selected = fs.readFileSync(selectionFile, "utf8").trim().split("\n");
    assert.equal(selected.length, matrix.summary.tests);
    assert.equal(JSON.parse((await request(server, "/api/status")).body).active.status, "passed");
    const requirement = await request(server, "/api/run/requirement/RB-001", "POST");
    assert.equal(requirement.status, 202);
    await new Promise((resolve) => setTimeout(resolve, 20));
    const requirementRun = executions[executions.length - 1];
    const requirementSelection = path.join(reportsRoot, "RB-001-selection.txt");
    assert.ok(requirementRun.args.includes(`@${requirementSelection}`));
    assert.ok(requirementRun.args.includes(`--junitxml=${path.join(reportsRoot, "RB-001-junit.xml")}`));
    assert.ok(fs.readFileSync(requirementSelection, "utf8").includes("test_missing_log_cannot_be_replaced_by_context"));
    assert.equal((await request(server, "/api/run/requirement/RB-036", "POST")).status, 409);
    assert.equal((await request(server, "/api/run/requirement/RB-999", "POST")).status, 404);
    console.log("Pruebas de la consola de calidad correctas.");
  } finally {
    await new Promise((resolve) => server.close(resolve));
    fs.rmdirSync(reportsRoot, { recursive: true });
  }
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});

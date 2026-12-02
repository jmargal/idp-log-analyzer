"use strict";

const assert = require("assert").strict;
const EventEmitter = require("events");
const fs = require("fs");
const http = require("http");
const os = require("os");
const path = require("path");
const { createQualityServer } = require("../server");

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
    assert.equal(status.reports.length, 2);
    assert.equal((await request(server, "/api/report/coverage")).status, 404);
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

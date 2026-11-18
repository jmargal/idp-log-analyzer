"use strict";

const assert = require("assert").strict;
const EventEmitter = require("events");
const http = require("http");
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
  const server = createQualityServer({ runner });
  await new Promise((resolve, reject) => {
    server.once("error", reject);
    server.listen(0, "127.0.0.1", resolve);
  });
  try {
    const index = await request(server, "/");
    assert.equal(index.status, 200);
    assert.ok(index.body.includes("Calidad de LogAnalyzer AI"));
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
    assert.equal((await request(server, "/api/report/coverage")).status, 404);
    console.log("Pruebas de la consola de calidad correctas.");
  } finally {
    await new Promise((resolve) => server.close(resolve));
  }
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});

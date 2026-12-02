"use strict";

const childProcess = require("child_process");
const EventEmitter = require("events");
const fs = require("fs");
const http = require("http");
const path = require("path");
const traceability = require("./traceability");

const QUALITY_ROOT = __dirname;
const DEFAULT_BACKEND_ROOT = path.resolve(QUALITY_ROOT, "..", "LogAnalyzerAI_Copilot_Starter");
const DEFAULT_FRONTEND_ROOT = path.resolve(QUALITY_ROOT, "..", "LogAnalyzerAI_Frontend");
const REPORTS_ROOT = path.join(QUALITY_ROOT, "reports");
const TRACEABILITY_PATH = path.join(QUALITY_ROOT, "traceability.json");
const MAX_OUTPUT = 500000;

function createQualityServer(options = {}) {
  const backendRoot = options.backendRoot || DEFAULT_BACKEND_ROOT;
  const frontendRoot = options.frontendRoot || DEFAULT_FRONTEND_ROOT;
  const reportsRoot = options.reportsRoot || REPORTS_ROOT;
  const mappingPath = options.traceabilityPath || TRACEABILITY_PATH;
  const junitPath = path.join(reportsRoot, "junit.xml");
  const selectionPath = path.join(reportsRoot, "traceability-selection.txt");
  const junitArg = `--junitxml=${junitPath}`;
  const python = options.pythonExecutable || path.join(
    backendRoot, ".venv", process.platform === "win32" ? "Scripts\\python.exe" : "bin/python"
  );
  const runner = options.runner || ((command, args, cwd) => childProcess.spawn(
    command, args, { cwd, windowsHide: true, env: process.env }
  ));
  const state = { active: null, history: [] };

  const checks = {
    all: {
      label: "Suite completa QA",
      reports: ["coverage.json", "performance.json", "junit.xml"],
      steps: [
        {
          command: python,
          args: [
            "-m", "pytest", "tests", "-q", "--cov=app",
            `--cov-report=json:${path.join(reportsRoot, "coverage.json")}`, junitArg,
          ],
          cwd: backendRoot,
        },
        { command: python, args: ["-m", "ruff", "check", "."], cwd: backendRoot },
        { command: python, args: ["-m", "ruff", "format", "--check", "."], cwd: backendRoot },
        { command: python, args: ["-m", "mypy"], cwd: backendRoot },
        { command: process.platform === "win32" ? "npm.cmd" : "npm", args: ["test"], cwd: frontendRoot },
        { command: process.platform === "win32" ? "npm.cmd" : "npm", args: ["run", "check"], cwd: frontendRoot },
        {
          command: python,
          args: [path.join("tools", "performance_probe.py"), "--iterations", "10"],
          cwd: backendRoot,
        },
      ],
    },
    backend: {
      label: "Tests backend",
      report: "junit.xml",
      steps: [{ command: python, args: ["-m", "pytest", "-q", junitArg], cwd: backendRoot }],
    },
    coverage: {
      label: "Cobertura backend",
      reports: ["coverage.json", "junit.xml"],
      steps: [{
        command: python,
        args: [
          "-m", "pytest", "tests", "-q", "--cov=app",
          `--cov-report=json:${path.join(reportsRoot, "coverage.json")}`, junitArg,
        ],
        cwd: backendRoot,
      }],
    },
    traceability: {
      label: "Trazabilidad RB",
      report: "junit.xml",
      // Escribe la selección en un archivo @ de pytest para no exceder la longitud de línea de Windows.
      prepare: () => {
        const selected = traceability.selection({ backendRoot, mappingPath });
        fs.writeFileSync(selectionPath, `${selected.runnable.join("\n")}\n`);
        return selected.missing.length
          ? `Aviso: ${selected.missing.length} referencias de la matriz no existen y se marcarán como traza rota.\n`
          : "";
      },
      steps: [{
        command: python,
        args: ["-m", "pytest", "-q", `@${selectionPath}`, junitArg],
        cwd: backendRoot,
      }],
    },
    quality: {
      label: "Lint y tipos",
      steps: [
        { command: python, args: ["-m", "ruff", "check", "."], cwd: backendRoot },
        { command: python, args: ["-m", "ruff", "format", "--check", "."], cwd: backendRoot },
        { command: python, args: ["-m", "mypy"], cwd: backendRoot },
      ],
    },
    frontend: {
      label: "Tests frontal",
      steps: [
        { command: process.platform === "win32" ? "npm.cmd" : "npm", args: ["test"], cwd: frontendRoot },
        { command: process.platform === "win32" ? "npm.cmd" : "npm", args: ["run", "check"], cwd: frontendRoot },
      ],
    },
    performance: {
      label: "Rendimiento sintético",
      report: "performance.json",
      steps: [{
        command: python,
        args: [path.join("tools", "performance_probe.py"), "--iterations", "10"],
        cwd: backendRoot,
      }],
    },
  };

  function json(response, status, body) {
    response.writeHead(status, { "Content-Type": "application/json; charset=utf-8" });
    response.end(JSON.stringify(body));
  }

  function safeOutput(job, chunk) {
    const text = String(chunk);
    job.output += text;
    if (job.output.length > MAX_OUTPUT) {
      job.output = job.output.slice(-MAX_OUTPUT);
      job.outputTruncated = true;
    }
  }

  function duration(job) {
    return Math.max(0, new Date(job.finishedAt).getTime() - new Date(job.startedAt).getTime());
  }

  function parsedTestCount(output) {
    const match = output.match(/(\d+)\s+passed(?:,\s*\d+\s+\w+)*(?:\s+in\s+[\d.]+s)?/);
    return match ? Number(match[1]) : null;
  }

  function reportGeneratedFor(job, name) {
    const reportPath = path.join(reportsRoot, name);
    return fs.existsSync(reportPath)
      && fs.statSync(reportPath).mtimeMs >= new Date(job.startedAt).getTime() - 1000;
  }

  function finishJob(job, definition, status, exitCode = 0) {
    job.finishedAt = new Date().toISOString();
    job.status = status;
    job.exitCode = exitCode;
    job.durationMs = duration(job);
    const metrics = [];
    const tested = parsedTestCount(job.output);
    if (tested !== null) metrics.push({ label: "Pruebas superadas", value: String(tested) });

    const reports = definition.reports || (definition.report ? [definition.report] : []);
    if (reports.includes("coverage.json") && reportGeneratedFor(job, "coverage.json")) {
      try {
        const coverage = JSON.parse(fs.readFileSync(path.join(reportsRoot, "coverage.json"), "utf8"));
        metrics.unshift(
          { label: "Cobertura", value: `${Number(coverage.totals.percent_covered).toFixed(1)} %` },
          {
            label: "Líneas cubiertas",
            value: `${coverage.totals.covered_lines}/${coverage.totals.num_statements}`,
          }
        );
      } catch (error) {
        job.output += `\nNo se pudo interpretar el informe de cobertura: ${error.message}\n`;
      }
    }
    if (reports.includes("performance.json") && reportGeneratedFor(job, "performance.json")) {
      const reportPath = path.join(reportsRoot, "performance.json");
      if (fs.existsSync(reportPath)) {
        try {
          const performance = JSON.parse(fs.readFileSync(reportPath, "utf8"));
          const average = performance.fixtures.reduce((sum, item) => sum + item.average_ms, 0)
            / performance.fixtures.length;
          metrics.push(
            { label: "Fixtures medidos", value: String(performance.fixtures.length) },
            { label: "Tiempo medio", value: `${average.toFixed(1)} ms` }
          );
        } catch (error) {
          job.output += `\nNo se pudo interpretar el informe de rendimiento: ${error.message}\n`;
        }
      }
    }
    if (reports.includes("junit.xml") && reportGeneratedFor(job, "junit.xml")) {
      try {
        const matrix = buildMatrix();
        metrics.push(
          { label: "Requisitos verificados", value: `${matrix.summary.passed}/${matrix.summary.total}` },
          { label: "Verificación manual", value: String(matrix.summary.manual) }
        );
      } catch (error) {
        job.output += `\nNo se pudo construir la matriz de trazabilidad: ${error.message}\n`;
      }
    }
    if (job.check === "quality") {
      metrics.push({ label: "Controles", value: "Ruff, formato y mypy" });
    }
    if (job.check === "frontend") {
      metrics.push({ label: "Validaciones", value: "Pruebas Node y sintaxis" });
    }
    job.summary = {
      status,
      title: status === "passed" ? `${job.label} finalizado correctamente` : `${job.label} finalizado con errores`,
      description: status === "passed"
        ? `Se completaron ${job.totalSteps} de ${job.totalSteps} pasos sin errores.`
        : `Se detuvo con código ${exitCode}. Revisa la salida técnica para localizar el problema.`,
      durationMs: job.durationMs,
      metrics,
    };
  }

  function runStep(job, definition, index) {
    const step = definition.steps[index];
    job.step = index + 1;
    let processHandle;
    try {
      processHandle = runner(step.command, step.args, step.cwd);
    } catch (error) {
      job.output += `\nNo se pudo iniciar el proceso: ${error.message}\n`;
      finishJob(job, definition, "failed", 1);
      return;
    }
    const stdout = processHandle.stdout || new EventEmitter();
    const stderr = processHandle.stderr || new EventEmitter();
    stdout.on("data", (chunk) => safeOutput(job, chunk));
    stderr.on("data", (chunk) => safeOutput(job, chunk));
    processHandle.on("error", (error) => {
      job.output += `\nError al ejecutar: ${error.message}\n`;
      finishJob(job, definition, "failed", 1);
    });
    processHandle.on("close", (code) => {
      if (job.status === "failed") return;
      if (code !== 0) {
        finishJob(job, definition, "failed", code);
        return;
      }
      if (index + 1 < definition.steps.length) {
        runStep(job, definition, index + 1);
        return;
      }
      const reports = definition.reports || (definition.report ? [definition.report] : []);
      if (reports.includes("performance.json")) {
        const match = job.output.match(/(\{\s*"kind":\s*"local-performance-probe"[\s\S]*\})\s*$/);
        if (match) fs.writeFileSync(path.join(reportsRoot, "performance.json"), match[1]);
      }
      finishJob(job, definition, "passed", 0);
    });
  }

  function startCheck(name) {
    const definition = checks[name];
    if (!definition) return null;
    if (state.active && state.active.status === "running") return false;
    fs.mkdirSync(reportsRoot, { recursive: true });
    const job = {
      id: `${Date.now()}-${Math.random().toString(16).slice(2)}`,
      check: name,
      label: definition.label,
      status: "running",
      startedAt: new Date().toISOString(),
      finishedAt: null,
      exitCode: null,
      step: 0,
      totalSteps: definition.steps.length,
      output: "",
      outputTruncated: false,
      summary: null,
    };
    state.active = job;
    state.history.unshift(job);
    state.history = state.history.slice(0, 10);
    if (definition.prepare) {
      try {
        job.output += definition.prepare();
      } catch (error) {
        job.output += `No se pudo preparar la comprobación: ${error.message}\n`;
        finishJob(job, definition, "failed", 1);
        return job;
      }
    }
    runStep(job, definition, 0);
    return job;
  }

  function startRequirement(requirementId) {
    if (!/^RB-\d{3}$/.test(requirementId)) return null;
    const requirement = traceability.selectionForRequirement({
      backendRoot, mappingPath, requirementId,
    });
    if (!requirement.known) return null;
    if (!requirement.runnable.length) {
      return { manual: true, requirementId };
    }
    if (state.active && state.active.status === "running") return false;
    fs.mkdirSync(reportsRoot, { recursive: true });
    const safeSelectionPath = path.join(reportsRoot, `${requirementId}-selection.txt`);
    const safeJunitPath = path.join(reportsRoot, `${requirementId}-junit.xml`);
    fs.writeFileSync(safeSelectionPath, `${requirement.runnable.join("\n")}\n`);
    const definition = {
      label: `Pruebas ${requirementId}`,
      reports: [`${requirementId}-junit.xml`],
      steps: [{
        command: python,
        args: ["-m", "pytest", "-q", `@${safeSelectionPath}`, `--junitxml=${safeJunitPath}`],
        cwd: backendRoot,
      }],
    };
    const job = {
      id: `${Date.now()}-${Math.random().toString(16).slice(2)}`,
      check: `requirement:${requirementId}`,
      requirementId,
      label: definition.label,
      status: "running",
      startedAt: new Date().toISOString(),
      finishedAt: null,
      exitCode: null,
      step: 0,
      totalSteps: definition.steps.length,
      output: requirement.missing.length
        ? `Aviso: ${requirement.missing.length} referencias no existen.\n`
        : "",
      outputTruncated: false,
      summary: null,
    };
    state.active = job;
    state.history.unshift(job);
    state.history = state.history.slice(0, 10);
    runStep(job, definition, 0);
    return job;
  }

  function buildMatrix() {
    const junitOverlays = {};
    const globalJunitTime = fs.existsSync(junitPath) ? fs.statSync(junitPath).mtimeMs : 0;
    if (fs.existsSync(reportsRoot)) {
      for (const entry of fs.readdirSync(reportsRoot)) {
        const match = /^(RB-\d{3})-junit\.xml$/.exec(entry);
        if (!match) continue;
        const overlayPath = path.join(reportsRoot, entry);
        if (fs.statSync(overlayPath).mtimeMs >= globalJunitTime) {
          junitOverlays[match[1]] = overlayPath;
        }
      }
    }
    return traceability.buildTraceability({
      backendRoot,
      mappingPath,
      junitPath,
      junitOverlays,
    });
  }

  function reportStatus() {
    return ["coverage.json", "performance.json", "junit.xml"].map((name) => {
      const reportPath = path.join(reportsRoot, name);
      if (!fs.existsSync(reportPath)) return { name, available: false, generatedAt: null };
      return {
        name,
        available: true,
        generatedAt: fs.statSync(reportPath).mtime.toISOString(),
      };
    });
  }

  return http.createServer((request, response) => {
    response.setHeader("Content-Security-Policy", [
      "default-src 'self'",
      "script-src 'self'",
      "style-src 'self'",
      "connect-src 'self'",
      "object-src 'none'",
      "base-uri 'none'",
      "frame-ancestors 'none'",
      "form-action 'self'",
    ].join("; "));
    response.setHeader("X-Content-Type-Options", "nosniff");
    response.setHeader("Cache-Control", "no-store");
    const url = new URL(request.url, "http://127.0.0.1");

    if (request.method === "GET" && url.pathname === "/api/status") {
      json(response, 200, {
        active: state.active,
        history: state.history,
        checks: Object.keys(checks).map((name) => ({
          name,
          label: checks[name].label,
          steps: checks[name].steps.length,
        })),
        reports: reportStatus(),
        environment: {
          host: "127.0.0.1",
          port: Number(process.env.PORT || 5174),
          mode: "Desarrollo local",
        },
      });
      return;
    }
    if (request.method === "GET" && url.pathname === "/api/report/coverage") {
      const report = path.join(reportsRoot, "coverage.json");
      if (!fs.existsSync(report)) return json(response, 404, { error: "Cobertura no generada." });
      response.setHeader("Content-Type", "application/json; charset=utf-8");
      response.end(fs.readFileSync(report));
      return;
    }
    if (request.method === "GET" && url.pathname === "/api/report/performance") {
      const report = path.join(reportsRoot, "performance.json");
      if (!fs.existsSync(report)) return json(response, 404, { error: "Rendimiento no medido." });
      response.setHeader("Content-Type", "application/json; charset=utf-8");
      response.end(fs.readFileSync(report));
      return;
    }
    if (request.method === "GET" && url.pathname === "/api/report/traceability") {
      try {
        return json(response, 200, buildMatrix());
      } catch (error) {
        return json(response, 500, { error: "No se pudo construir la matriz de trazabilidad." });
      }
    }
    if (request.method === "POST" && url.pathname.startsWith("/api/run/")) {
      const origin = request.headers.origin;
      const host = request.headers.host;
      if (origin) {
        try {
          if (!["http:", "https:"].includes(new URL(origin).protocol) || new URL(origin).host !== host) {
            return json(response, 403, { error: "Origen no permitido." });
          }
        } catch (error) {
          if (error instanceof TypeError) {
            return json(response, 403, { error: "Origen no permitido." });
          }
          throw error;
        }
      }
      const requested = url.pathname.slice("/api/run/".length);
      const requirementId = /^requirement\/(RB-\d{3})$/.exec(requested);
      const result = requirementId
        ? startRequirement(requirementId[1])
        : startCheck(requested);
      if (result === null) return json(response, 404, { error: "Comprobación no válida." });
      if (result === false) return json(response, 409, { error: "Ya hay una comprobación activa." });
      if (result.manual) return json(response, 409, {
        error: `${result.requirementId} requiere verificación manual o no tiene pruebas ejecutables.`,
      });
      return json(response, 202, result);
    }
    if (!["GET", "HEAD"].includes(request.method)) {
      response.writeHead(405, { Allow: "GET, HEAD, POST" });
      response.end();
      return;
    }

    const resource = url.pathname === "/" ? "/index.html" : url.pathname;
    const filename = path.resolve(QUALITY_ROOT, "public", `.${resource}`);
    const publicRoot = path.join(QUALITY_ROOT, "public");
    if (!filename.startsWith(`${publicRoot}${path.sep}`)) {
      response.writeHead(404);
      response.end();
      return;
    }
    fs.readFile(filename, (error, content) => {
      if (error) {
        response.writeHead(404);
        response.end();
        return;
      }
      const types = { ".html": "text/html", ".js": "application/javascript", ".css": "text/css" };
      response.setHeader("Content-Type", `${types[path.extname(filename)] || "text/plain"}; charset=utf-8`);
      response.end(request.method === "HEAD" ? undefined : content);
    });
  });
}

module.exports = { createQualityServer };

if (require.main === module) {
  const port = Number(process.env.PORT || 5174);
  if (!Number.isInteger(port) || port < 1 || port > 65535) {
    console.error("PORT no valido.");
    process.exitCode = 1;
  } else {
    const server = createQualityServer();
    server.on("error", () => {
      console.error("No se pudo iniciar la consola. Comprueba si el puerto esta ocupado.");
      process.exitCode = 1;
    });
    server.listen(port, "127.0.0.1", () => {
      console.log(`Consola de calidad disponible en http://127.0.0.1:${port}/`);
    });
  }
}

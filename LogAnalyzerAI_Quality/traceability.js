"use strict";

const fs = require("fs");
const path = require("path");

const SELECTOR_PATTERN = /^(tests\/[\w/]+\.py)::(test_\w+)$/;

// Extrae las reglas RB y su apartado del documento funcional, sin duplicar títulos en la matriz.
function parseRequirements(markdown) {
  const requirements = [];
  let section = { code: "", title: "Sin apartado" };
  markdown.split(/\r?\n/).forEach((line) => {
    const heading = /^##\s+(\d+\.\d+)\.\s+(.+?)\s*$/.exec(line);
    if (heading) {
      section = { code: heading[1], title: heading[2] };
      return;
    }
    const rule = /^\*\*(RB-\d{3})\s+[—-]\s+(.+?)\.\*\*\s*(.*)$/.exec(line);
    if (rule) {
      requirements.push({
        id: rule[1],
        title: rule[2],
        description: rule[3].trim(),
        sectionCode: section.code,
        section: section.title,
      });
    }
  });
  return requirements;
}

// Agrupa los casos JUnit de pytest por función de prueba; los parámetros cuentan como casos.
function parseJunit(xml) {
  const results = new Map();
  const pattern = /<testcase\b([^>]*?)(?:\/>|>([\s\S]*?)<\/testcase>)/g;
  let match = pattern.exec(xml);
  while (match !== null) {
    const classname = /\bclassname="([^"]*)"/.exec(match[1]);
    const name = /\bname="([^"]*)"/.exec(match[1]);
    if (classname && name) {
      const key = `${classname[1].split(".").join("/")}.py::${name[1].split("[")[0]}`;
      const body = match[2] || "";
      const entry = results.get(key) || { passed: 0, failed: 0, skipped: 0 };
      if (/<(failure|error)\b/.test(body)) entry.failed += 1;
      else if (/<skipped\b/.test(body)) entry.skipped += 1;
      else entry.passed += 1;
      results.set(key, entry);
    }
    match = pattern.exec(xml);
  }
  return results;
}

function readMapping(mappingPath) {
  const mapping = JSON.parse(fs.readFileSync(mappingPath, "utf8"));
  if (!mapping || typeof mapping.requirements !== "object" || typeof mapping.specification !== "string") {
    throw new Error("La matriz de trazabilidad no tiene el formato esperado.");
  }
  return mapping;
}

function createSelectorChecker(backendRoot) {
  const sources = new Map();
  return (selector) => {
    const parts = SELECTOR_PATTERN.exec(selector);
    if (!parts) return false;
    if (!sources.has(parts[1])) {
      const file = path.join(backendRoot, ...parts[1].split("/"));
      sources.set(parts[1], fs.existsSync(file) ? fs.readFileSync(file, "utf8") : null);
    }
    const source = sources.get(parts[1]);
    return source !== null && new RegExp(`^\\s*(?:async\\s+)?def ${parts[2]}\\(`, "m").test(source);
  };
}

function uniqueSelectors(mapping) {
  const selectors = [];
  Object.keys(mapping.requirements).forEach((id) => {
    mapping.requirements[id].forEach((selector) => {
      if (!selectors.includes(selector)) selectors.push(selector);
    });
  });
  return selectors;
}

// Selección ejecutable: solo referencias existentes, para que una traza rota no aborte pytest.
function selection({ backendRoot, mappingPath }) {
  const exists = createSelectorChecker(backendRoot);
  const selectors = uniqueSelectors(readMapping(mappingPath));
  return {
    runnable: selectors.filter(exists),
    missing: selectors.filter((selector) => !exists(selector)),
  };
}

function selectionForRequirement({ backendRoot, mappingPath, requirementId }) {
  const mapping = readMapping(mappingPath);
  const exists = createSelectorChecker(backendRoot);
  const selectors = [...new Set(mapping.requirements[requirementId] || [])];
  return {
    runnable: selectors.filter(exists),
    missing: selectors.filter((selector) => !exists(selector)),
    known: Object.prototype.hasOwnProperty.call(mapping.requirements, requirementId)
      || Object.prototype.hasOwnProperty.call(mapping.manual || {}, requirementId),
  };
}

function testStatus(exists, counts) {
  if (!exists) return "broken";
  if (!counts) return "pending";
  if (counts.failed) return "failed";
  return counts.passed ? "passed" : "pending";
}

function requirementStatus(tests, manual) {
  if (!tests.length) return manual ? "manual" : "uncovered";
  for (const status of ["broken", "failed", "pending"]) {
    if (tests.some((test) => test.status === status)) return status;
  }
  return "passed";
}

function buildTraceability({ backendRoot, mappingPath, junitPath, junitOverlays = {} }) {
  const mapping = readMapping(mappingPath);
  const requirements = parseRequirements(
    fs.readFileSync(path.join(backendRoot, ...mapping.specification.split("/")), "utf8")
  );
  const junitAvailable = fs.existsSync(junitPath);
  const junit = junitAvailable ? parseJunit(fs.readFileSync(junitPath, "utf8")) : null;
  const overlays = {};
  let latestOverlayTime = 0;
  Object.keys(junitOverlays).forEach((id) => {
    const overlayPath = junitOverlays[id];
    if (overlayPath && fs.existsSync(overlayPath)) {
      overlays[id] = parseJunit(fs.readFileSync(overlayPath, "utf8"));
      latestOverlayTime = Math.max(latestOverlayTime, fs.statSync(overlayPath).mtimeMs);
    }
  });
  const exists = createSelectorChecker(backendRoot);
  const manualNotes = mapping.manual || {};
  const summary = {
    total: requirements.length,
    automated: 0,
    passed: 0,
    failed: 0,
    broken: 0,
    pending: 0,
    manual: 0,
    uncovered: 0,
    tests: uniqueSelectors(mapping).length,
    cases: { passed: 0, failed: 0, skipped: 0 },
  };
  const countedSelectors = new Set();
  const sections = [];

  requirements.forEach((requirement) => {
    const requirementJunit = overlays[requirement.id] || junit;
    const tests = (mapping.requirements[requirement.id] || []).map((selector) => {
      const counts = requirementJunit ? requirementJunit.get(selector) || null : null;
      if (counts && !countedSelectors.has(selector)) {
        countedSelectors.add(selector);
        summary.cases.passed += counts.passed;
        summary.cases.failed += counts.failed;
        summary.cases.skipped += counts.skipped;
      }
      return {
        selector,
        status: testStatus(exists(selector), counts),
        cases: counts || { passed: 0, failed: 0, skipped: 0 },
      };
    });
    const manual = manualNotes[requirement.id] || null;
    const status = requirementStatus(tests, manual);
    summary[status] += 1;
    if (tests.length) summary.automated += 1;

    let section = sections[sections.length - 1];
    if (!section || section.code !== requirement.sectionCode) {
      section = { code: requirement.sectionCode, title: requirement.section, requirements: [] };
      sections.push(section);
    }
    section.requirements.push(Object.assign({}, requirement, { status, manual, tests }));
  });

  const known = new Set(requirements.map((requirement) => requirement.id));
  return {
    generatedAt: new Date().toISOString(),
    specification: mapping.specification,
    junit: {
      available: junitAvailable || latestOverlayTime > 0,
      generatedAt: latestOverlayTime > 0
        ? new Date(Math.max(latestOverlayTime, junitAvailable ? fs.statSync(junitPath).mtimeMs : 0)).toISOString()
        : junitAvailable ? fs.statSync(junitPath).mtime.toISOString() : null,
    },
    summary,
    sections,
    unknownRequirements: Object.keys(mapping.requirements)
      .concat(Object.keys(manualNotes))
      .filter((id, index, list) => !known.has(id) && list.indexOf(id) === index),
  };
}

module.exports = {
  parseRequirements,
  parseJunit,
  selection,
  selectionForRequirement,
  buildTraceability,
};

"use strict";

const http = require("http");
const path = require("path");
const serve = require("serve-handler");

function createFrontendServer(apiBaseUrl = "http://127.0.0.1:8000") {
  const apiUrl = new URL(apiBaseUrl);
  if (
    !["http:", "https:"].includes(apiUrl.protocol) ||
    apiUrl.hostname.includes("*") || apiUrl.username || apiUrl.password ||
    apiUrl.search || apiUrl.hash
  ) {
    throw new Error("API_BASE_URL debe ser HTTP(S), sin credenciales, consulta ni fragmento.");
  }
  function apiUrlFor(request) {
    const pageHost = (() => {
      try { return new URL(`http://${request.headers.host || ""}`).hostname; }
      catch (error) { return ""; }
    })();
    const configuredHost = apiUrl.hostname;
    const resolved = new URL(apiUrl);
    if (
      (configuredHost === "127.0.0.1" && pageHost === "localhost") ||
      (configuredHost === "localhost" && pageHost === "127.0.0.1")
    ) resolved.hostname = pageHost;
    return resolved.href.replace(/\/+$/, "");
  }
  const alternateApiUrl = new URL(apiUrl);
  if (apiUrl.hostname === "127.0.0.1") alternateApiUrl.hostname = "localhost";
  else if (apiUrl.hostname === "localhost") alternateApiUrl.hostname = "127.0.0.1";
  const allowedConnections = [...new Set([apiUrl.origin, alternateApiUrl.origin])];
  const policy = [
    "default-src 'self'", "script-src 'self'", "style-src 'self'",
    "img-src 'self' data:", `connect-src 'self' ${allowedConnections.join(" ")}`,
    "object-src 'none'", "base-uri 'none'", "frame-ancestors 'none'", "form-action 'self'",
  ].join("; ");

  return http.createServer((request, response) => {
    response.setHeader("Content-Security-Policy", policy);
    response.setHeader("X-Content-Type-Options", "nosniff");
    response.setHeader("Cache-Control", "no-store");
    if (!["GET", "HEAD"].includes(request.method)) {
      response.writeHead(405, { Allow: "GET, HEAD" });
      response.end();
      return;
    }
    if (new URL(request.url, "http://127.0.0.1").pathname === "/config.js") {
      const configuration = JSON.stringify({ apiBaseUrl: apiUrlFor(request) });
      response.setHeader("Content-Type", "application/javascript; charset=utf-8");
      response.end(request.method === "HEAD" ? undefined :
        `globalThis.LOGANALYZER_CONFIG = Object.freeze(${configuration});\n`);
      return;
    }
    serve(request, response, {
      public: path.join(__dirname, "public"),
      directoryListing: false,
      cleanUrls: false,
      rewrites: [{ source: "/", destination: "/index.html" }],
      headers: [{ source: "**", headers: [{ key: "Cache-Control", value: "no-store" }] }],
    }).catch(() => {
      if (response.headersSent) response.destroy();
      else {
        response.writeHead(500, { "Content-Type": "text/plain; charset=utf-8" });
        response.end("No se pudo servir el recurso.");
      }
    });
  });
}

module.exports = { createFrontendServer };

if (require.main === module) {
  try {
    const port = Number(process.env.PORT || 5173);
    if (!Number.isInteger(port) || port < 1 || port > 65535) throw new Error("Puerto no valido.");
    const server = createFrontendServer(process.env.API_BASE_URL);
    server.on("error", () => {
      console.error("No se pudo iniciar el frontal. Comprueba si el puerto esta ocupado.");
      process.exitCode = 1;
    });
    server.listen(port, "127.0.0.1", () => {
      console.log(`Frontal disponible en http://127.0.0.1:${port}/`);
    });
  } catch (error) {
    console.error("Configuracion no valida: revisa PORT y API_BASE_URL (HTTP(S), sin credenciales).");
    process.exitCode = 1;
  }
}
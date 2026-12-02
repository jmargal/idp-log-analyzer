"use strict";

globalThis.createLogAnalyzerAPI = function createLogAnalyzerAPI(baseUrl, fetcher = globalThis.fetch) {
  const base = baseUrl.replace(/\/$/, "");
  const analyses = "/api/v1/analyses";
  let session = { enabled: false, user: null, csrf_token: null };
  let onExpired = () => {};

  function remember(value) { session = value; return value; }
  function json(method, body) {
    return { method, body: JSON.stringify(body), headers: { "Content-Type": "application/json" } };
  }

  function failure(code, message, requestId) {
    const error = new Error(message);
    error.code = code;
    error.requestId = requestId || "";
    error.apiFailure = true;
    return error;
  }

  function query(parameters) {
    const values = new URLSearchParams();
    for (const [name, value] of Object.entries(parameters || {})) {
      if (value !== "" && value !== null && value !== undefined) values.set(name, String(value));
    }
    const encoded = values.toString();
    return encoded ? `?${encoded}` : "";
  }

  async function request(path, options = {}, timeoutMilliseconds = 30000) {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), timeoutMilliseconds);
    try {
      const headers = Object.assign({ Accept: "application/json" }, options.headers);
      if (session.enabled && session.csrf_token && options.method && options.method !== "GET") headers["X-CSRF-Token"] = session.csrf_token;
      const response = await fetcher(base + path, Object.assign({}, options, {
        signal: controller.signal, credentials: session.enabled || path.indexOf("/api/v1/auth/") === 0 ? "include" : "omit", cache: "no-store",
        headers,
      }));
      if (response.status === 204 && response.ok) return null;
      let payload;
      try { payload = await response.json(); }
      catch (error) {
        if (error.name === "AbortError") throw error;
        throw failure("INVALID_RESPONSE", "La API no devolvio una respuesta JSON valida.");
      }
      if (!response.ok) {
        const detail = payload && payload.error || {};
        if (detail.code === "AUTH_REQUIRED") { session = { enabled: true, user: null, csrf_token: null }; onExpired(); }
        throw failure(detail.code || "REQUEST_FAILED", detail.message || "La solicitud no se ha completado.", detail.request_id);
      }
      return payload;
    } catch (error) {
      if (error.apiFailure) throw error;
      if (error.name === "AbortError") throw failure("TIMEOUT", `La solicitud ha superado los ${timeoutMilliseconds / 1000} segundos.`);
      throw failure("NETWORK_ERROR", "No se pudo conectar con la API.");
    } finally { clearTimeout(timeout); }
  }

  const resource = (id) => `${analyses}/${encodeURIComponent(id)}`;
  async function download(path) {
    const response = await fetcher(base + path, {
      credentials: session.enabled ? "include" : "omit",
      cache: "no-store",
      headers: { Accept: "*/*" },
    });
    if (!response.ok) {
      const payload = await response.json().catch(() => null);
      const detail = payload && payload.error || {};
      if (detail.code === "AUTH_REQUIRED") { session = { enabled: true, user: null, csrf_token: null }; onExpired(); }
      throw failure(detail.code || "REQUEST_FAILED", detail.message || "No se pudo descargar el informe.", detail.request_id);
    }
    const blob = await response.blob();
    const disposition = response.headers.get("Content-Disposition") || "";
    const match = disposition.match(/filename="([^"]+)"/);
    return { blob, filename: match ? match[1] : "informe" };
  }
  return Object.freeze({
    session: async () => remember(await request("/api/v1/auth/session")),
    login: async (body) => remember(await request("/api/v1/auth/login", json("POST", body))),
    register: async (body) => remember(await request("/api/v1/auth/register", json("POST", body))),
    logout: async () => { await request("/api/v1/auth/logout", { method: "POST" }); remember({ enabled: true, user: null, csrf_token: null }); },
    changePassword: async (body) => { await request("/api/v1/auth/password", json("POST", body)); remember({ enabled: true, user: null, csrf_token: null }); },
    onExpired: (callback) => { onExpired = callback; },
    library: (kind, parameters) => request(`/api/v1/${kind}` + query(parameters)),
    libraryDetail: (kind, id) => request(`/api/v1/${kind}/${encodeURIComponent(id)}`),
    saveLibrary: (kind, body, id) => request(`/api/v1/${kind}${id ? "/" + encodeURIComponent(id) : ""}`, json(id ? "PUT" : "POST", body)),
    deleteLibrary: (kind, id) => request(`/api/v1/${kind}/${encodeURIComponent(id)}`, { method: "DELETE" }),
    preview: (body) => request("/preview/logs", { method: "POST", body }),
    create: (body) => request(analyses, { method: "POST", body }),
    history: (parameters) => request(analyses + query(parameters)),
    detail: (id) => request(resource(id)),
    issues: (id, parameters) => request(resource(id) + "/issues" + query(parameters)),
    report: (id) => request(resource(id) + "/report"),
    exportReport: (id, format) => download(resource(id) + "/report/export" + query({ format })),
    compare: (id, baselineId) => request(resource(id) + "/compare" + query({ baseline_id: baselineId })),
    diagnose: (id, force = false) => request(resource(id) + "/diagnose" + query({ force }), { method: "POST" }, 300000),
    followUp: (id, body) => request(resource(id) + "/follow-up", json("POST", body), 300000),
    remove: (id) => request(resource(id), { method: "DELETE" }),
  });
};
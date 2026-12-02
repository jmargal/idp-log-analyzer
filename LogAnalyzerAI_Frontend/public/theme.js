"use strict";

// Se carga sin defer en <head> para aplicar el tema antes del primer pintado.
(function applyStoredTheme() {
  let theme = null;
  try { theme = localStorage.getItem("loganalyzer-theme"); } catch (error) { theme = null; }
  if (theme !== "dark" && theme !== "light") {
    theme = globalThis.matchMedia && globalThis.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }
  document.documentElement.dataset.theme = theme;
})();

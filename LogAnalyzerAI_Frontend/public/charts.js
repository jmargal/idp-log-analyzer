"use strict";

// Graficos SVG sin dependencias: la CSP impide cargar librerias externas.
// Los colores se asignan con clases CSS; los anchos con CSSOM (permitido por la CSP).
globalThis.LogAnalyzerCharts = (function createCharts() {
  const svgNamespace = "http://www.w3.org/2000/svg";
  const numberFormat = new Intl.NumberFormat("es-ES");

  function svg(tag, attributes, className) {
    const node = document.createElementNS(svgNamespace, tag);
    for (const [name, value] of Object.entries(attributes || {})) node.setAttribute(name, String(value));
    if (className) node.setAttribute("class", className);
    return node;
  }

  function tooltip(node, text) {
    const title = svg("title");
    title.textContent = text;
    node.append(title);
    return node;
  }

  function html(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== null && text !== undefined) node.textContent = String(text);
    if (className) node.className = className;
    return node;
  }

  function format(value) { return numberFormat.format(value); }

  // Maximo "redondo" para que el eje Y tenga marcas legibles (1, 2, 5 x 10^n).
  function niceMax(value) {
    if (!(value > 0)) return 1;
    const magnitude = 10 ** Math.floor(Math.log10(value));
    const step = [1, 2, 2.5, 5, 10].find((factor) => factor * magnitude >= value);
    return step * magnitude;
  }

  // Tendencia de una comparacion: deterministica y explicable al usuario.
  function comparisonTrend(summary) {
    const worse = summary.new + summary.increased;
    const better = summary.resolved + summary.decreased;
    if (worse > better || (worse === better && summary.error_count_delta > 0)) return "WORSE";
    if (better > worse || (worse === better && summary.error_count_delta < 0)) return "BETTER";
    return "STABLE";
  }

  function legend(items) {
    const list = html("ul", null, "chart-legend");
    for (const item of items) {
      const entry = html("li", null, item.className);
      entry.append(html("span", null, "legend-swatch"), html("span", item.label));
      if (item.value !== undefined) entry.append(html("strong", format(item.value)));
      list.append(entry);
    }
    return list;
  }

  function donut(target, segments, options = {}) {
    target.replaceChildren();
    const total = segments.reduce((sum, item) => sum + item.value, 0);
    const radius = 54;
    const circumference = 2 * Math.PI * radius;
    const chart = svg("svg", { viewBox: "0 0 140 140", role: "img", "aria-label": options.label || "Grafico circular" }, "donut-chart");
    chart.append(svg("circle", { cx: 70, cy: 70, r: radius }, "donut-track"));
    let offset = 0;
    for (const item of segments) {
      if (!item.value) continue;
      const length = (item.value / total) * circumference;
      const arc = svg("circle", {
        cx: 70, cy: 70, r: radius,
        "stroke-dasharray": `${length} ${circumference - length}`,
        "stroke-dashoffset": -offset,
        transform: "rotate(-90 70 70)",
      }, `donut-segment ${item.className}`);
      tooltip(arc, `${item.label}: ${format(item.value)} (${Math.round((item.value / total) * 100)} %)`);
      chart.append(arc);
      offset += length;
    }
    const center = svg("text", { x: 70, y: 68, "text-anchor": "middle" }, "donut-value");
    center.textContent = format(options.centerValue !== undefined ? options.centerValue : total);
    const caption = svg("text", { x: 70, y: 86, "text-anchor": "middle" }, "donut-caption");
    caption.textContent = options.centerLabel || "total";
    chart.append(center, caption);
    const wrapper = html("div", null, "donut-wrapper");
    wrapper.append(chart, legend(segments));
    target.append(wrapper);
  }

  // series: [{ label, className, points: [{ y, label }] }]; X por indice compartido.
  function lineChart(target, series, options = {}) {
    target.replaceChildren();
    // Ancho real del contenedor: evita que el texto del SVG se agrande al escalar.
    const width = Math.max(320, Math.round(target.clientWidth || 640));
    const height = options.height || 220;
    const margin = { top: 14, right: 16, bottom: 30, left: 44 };
    const length = Math.max(...series.map((item) => item.points.length), 0);
    const peak = niceMax(Math.max(0, ...series.flatMap((item) => item.points.map((point) => point.y))));
    const plotWidth = width - margin.left - margin.right;
    const plotHeight = height - margin.top - margin.bottom;
    const x = (index) => margin.left + (length <= 1 ? plotWidth / 2 : (index / (length - 1)) * plotWidth);
    const y = (value) => margin.top + plotHeight - (value / peak) * plotHeight;
    const chart = svg("svg", { viewBox: `0 0 ${width} ${height}`, role: "img", "aria-label": options.label || "Grafico de lineas" }, "line-chart");
    for (let tick = 0; tick <= 4; tick += 1) {
      const value = (peak / 4) * tick;
      chart.append(svg("line", { x1: margin.left, x2: width - margin.right, y1: y(value), y2: y(value) }, "chart-grid"));
      const label = svg("text", { x: margin.left - 8, y: y(value) + 4, "text-anchor": "end" }, "chart-axis");
      label.textContent = format(Math.round(value * 10) / 10);
      chart.append(label);
    }
    const xLabels = options.xLabels || [];
    const step = Math.max(1, Math.ceil(xLabels.length / 6));
    xLabels.forEach((text, index) => {
      if (index % step && index !== xLabels.length - 1) return;
      const anchor = index === xLabels.length - 1 && xLabels.length > 1 ? "end" : index === 0 && xLabels.length > 1 ? "start" : "middle";
      const label = svg("text", { x: x(index), y: height - 8, "text-anchor": anchor }, "chart-axis");
      label.textContent = text;
      chart.append(label);
    });
    for (const item of series) {
      if (!item.points.length) continue;
      const coordinates = item.points.map((point, index) => `${x(index).toFixed(1)},${y(point.y).toFixed(1)}`);
      if (item.area) {
        const base = `${x(item.points.length - 1).toFixed(1)},${y(0)} ${x(0).toFixed(1)},${y(0)}`;
        chart.append(svg("polygon", { points: `${coordinates.join(" ")} ${base}` }, `chart-area ${item.className}`));
      }
      chart.append(svg("polyline", { points: coordinates.join(" "), pathLength: 1 }, `chart-line ${item.className}`));
      if (item.points.length <= 40) {
        item.points.forEach((point, index) => {
          const dot = svg("circle", { cx: x(index), cy: y(point.y), r: 3.5 }, `chart-dot ${item.className}`);
          chart.append(tooltip(dot, point.label || `${item.label}: ${format(point.y)}`));
        });
      }
    }
    target.append(chart, legend(series.map((item) => ({ label: item.label, className: item.className }))));
  }

  // rows: [{ label, segments: [{ value, className, label }], note }]
  function stackedBars(target, rows, options = {}) {
    target.replaceChildren();
    const peak = Math.max(1, ...rows.map((row) => row.segments.reduce((sum, item) => sum + item.value, 0)));
    const list = html("div", null, "bar-list");
    for (const row of rows) {
      const line = html(row.onClick ? "button" : "div", null, "bar-row");
      if (row.onClick) { line.type = "button"; line.addEventListener("click", row.onClick); }
      const name = html("span", null, "bar-label");
      name.append(html("strong", row.label));
      if (row.note) name.append(html("small", row.note, row.noteClass || ""));
      const track = html("span", null, "bar-track");
      for (const item of row.segments) {
        if (!item.value) continue;
        const bar = html("span", null, `bar-fill ${item.className}`);
        bar.style.width = `${(item.value / peak) * 100}%`;
        bar.title = `${item.label}: ${format(item.value)}`;
        track.append(bar);
      }
      const total = row.segments.reduce((sum, item) => sum + item.value, 0);
      line.append(name, track, html("span", format(total), "bar-total"));
      list.append(line);
    }
    target.append(list);
    if (options.legend) target.append(legend(options.legend));
  }

  // Barras emparejadas antes/ahora para cada incidencia comparada.
  function pairedBars(target, rows) {
    target.replaceChildren();
    const peak = Math.max(1, ...rows.flatMap((row) => [row.before, row.after]));
    const list = html("div", null, "paired-list");
    for (const row of rows) {
      const line = html("div", null, `paired-row ${row.className || ""}`);
      const name = html("span", row.label, "paired-label");
      name.title = row.label;
      const bars = html("span", null, "paired-bars");
      for (const [key, value, className] of [["Antes", row.before, "paired-before"], ["Ahora", row.after, "paired-after"]]) {
        const track = html("span", null, "paired-track");
        const bar = html("span", null, `paired-fill ${className}`);
        bar.style.width = `${(value / peak) * 100}%`;
        track.title = `${key}: ${format(value)}`;
        track.append(bar, html("small", format(value)));
        bars.append(track);
      }
      line.append(name, bars, html("strong", row.delta > 0 ? `+${row.delta}` : String(row.delta), "paired-delta"));
      list.append(line);
    }
    target.append(list);
  }

  // Cifras que "cuentan" hasta su valor; respeta prefers-reduced-motion.
  function animateNumber(node, value) {
    const reduced = globalThis.matchMedia && globalThis.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduced || !globalThis.requestAnimationFrame || value <= 0) { node.textContent = format(value); return; }
    const started = performance.now();
    const step = (now) => {
      const progress = Math.min(1, (now - started) / 700);
      node.textContent = format(Math.round(value * (1 - (1 - progress) ** 3)));
      if (progress < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }

  const weekdays = ["dom", "lun", "mar", "mie", "jue", "vie", "sab"];

  // Agrega los intervalos del timeline en dia x hora. Lee la fecha del texto ISO para no
  // reinterpretar la zona: UTC sigue en UTC y la hora local sin zona sigue siendo local.
  function heatmapMatrix(points, metric, maxDays) {
    const limit = maxDays || 14;
    const days = new Map();
    for (const point of points || []) {
      const match = /^(\d{4})-(\d{2})-(\d{2})T(\d{2})/.exec(point.start || "");
      if (!match) continue;
      const key = `${match[1]}-${match[2]}-${match[3]}`;
      if (!days.has(key)) days.set(key, { events: new Array(24).fill(0), issues: new Array(24).fill(0) });
      const hour = Number(match[4]);
      days.get(key).events[hour] += point.events || 0;
      days.get(key).issues[hour] += point.issues || 0;
    }
    const ordered = Array.from(days.keys()).sort();
    const visible = ordered.slice(-limit);
    const peak = { value: 0, day: null, hour: null };
    let total = 0;
    const rows = visible.map((day) => {
      const [year, month, date] = day.split("-").map(Number);
      const values = days.get(day)[metric];
      values.forEach((value, hour) => {
        total += value;
        if (value > peak.value) Object.assign(peak, { value, day, hour });
      });
      return {
        day,
        label: `${weekdays[new Date(Date.UTC(year, month - 1, date)).getUTCDay()]} ${String(date).padStart(2, "0")}/${String(month).padStart(2, "0")}`,
        values,
        events: days.get(day).events,
        issues: days.get(day).issues,
        total: values.reduce((sum, value) => sum + value, 0),
      };
    });
    return { rows, hiddenDays: ordered.length - visible.length, max: peak.value, peak, total };
  }

  // Intensidad 0..4 con escala de raiz cuadrada: un pico extremo no aplana el resto de la
  // rejilla. Cualquier valor positivo es al menos nivel 1.
  function heatLevel(value, max) {
    if (!(value > 0) || !(max > 0)) return 0;
    return Math.max(1, Math.min(4, Math.ceil(Math.sqrt(value / max) * 4)));
  }

  function heatmap(target, matrix, options = {}) {
    target.replaceChildren();
    const unit = options.unit || "valores";
    const hourLabel = (hour) => `${String(hour).padStart(2, "0")}:00`;
    const grid = html("div", null, "heatmap-grid");
    grid.setAttribute("role", "img");
    grid.setAttribute("aria-label", options.label || "Mapa de calor por dia y hora");
    grid.append(html("span", null, "heatmap-corner"));
    for (let hour = 0; hour < 24; hour += 1) grid.append(html("span", hour % 3 ? "" : String(hour).padStart(2, "0"), "heatmap-hour"));
    grid.append(html("span", "Total", "heatmap-hour heatmap-total-head"));
    matrix.rows.forEach((row, rowIndex) => {
      grid.append(html("span", row.label, "heatmap-day"));
      row.values.forEach((value, hour) => {
        const cell = html("span", null, `heatmap-cell heat-${heatLevel(value, matrix.max)}`);
        cell.title = `${row.label} ${hourLabel(hour)}\u2013${hourLabel((hour + 1) % 24)}: ${format(value)} ${unit} (${format(row.events[hour])} eventos, ${format(row.issues[hour])} incidencias)`;
        cell.style.animationDelay = `${rowIndex * 40 + hour * 8}ms`;
        grid.append(cell);
      });
      grid.append(html("strong", format(row.total), "heatmap-row-total"));
    });
    const scale = html("div", null, "heatmap-scale");
    scale.append(html("span", "Menos"));
    for (let level = 0; level <= 4; level += 1) scale.append(html("i", null, `heatmap-cell heat-${level}`));
    scale.append(html("span", "Mas"));
    const footer = html("div", null, "heatmap-footer");
    const peak = matrix.peak.day
      ? `Hora pico: ${matrix.rows.find((row) => row.day === matrix.peak.day).label}, ${hourLabel(matrix.peak.hour)}\u2013${hourLabel((matrix.peak.hour + 1) % 24)} con ${format(matrix.peak.value)} ${unit}`
      : `Sin ${unit} en el periodo`;
    footer.append(html("p", matrix.hiddenDays ? `${peak}. Se muestran los ultimos ${matrix.rows.length} dias.` : `${peak}.`, "heatmap-peak"), scale);
    const scroller = html("div", null, "heatmap-scroll");
    scroller.append(grid);
    target.append(scroller, footer);
  }

  return Object.freeze({ niceMax, comparisonTrend, heatmapMatrix, heatLevel, donut, lineChart, stackedBars, pairedBars, heatmap, animateNumber, format });
})();

"""Exportación segura de informes guardados, sin reprocesar ni llamar a IA."""

from __future__ import annotations

import csv
import html
import io
import json
import re
import unicodedata
from typing import Literal

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.schemas.analyses import ReportDTO

ExportFormat = Literal["html", "csv", "pdf"]


def _display(value: object) -> str:
    if value is None:
        return "—"
    if isinstance(value, bool):
        return "Sí" if value else "No"
    if isinstance(value, (list, tuple)):
        return ", ".join(str(item) for item in value)
    return str(value)


def _spreadsheet_safe(value: object) -> str:
    text = _display(value)
    return "'" + text if text.startswith(("=", "+", "-", "@")) else text


def _value(value: object) -> str:
    raw = getattr(value, "value", value)
    return _display(raw)


def export_filename(report: ReportDTO, format_name: ExportFormat) -> str:
    source = report.analysis.application or report.analysis.filename.rsplit(".", 1)[0]
    normalized = unicodedata.normalize("NFKD", source).encode("ascii", "ignore").decode()
    label = re.sub(r"[^a-z0-9]+", "-", normalized.lower()).strip("-") or "analisis"
    day = report.generated_from_stored_data_at.date().isoformat()
    return f"informe-{label}-{day}.{format_name}"


def export_csv(report: ReportDTO) -> bytes:
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["seccion", "campo", "valor", "detalle"])
    analysis = report.analysis
    rows: list[tuple[object, object, object, object]] = [
        ("analisis", "aplicacion", analysis.application, ""),
        ("analisis", "archivo", analysis.filename, ""),
        ("analisis", "formato", _value(analysis.format), ""),
        ("analisis", "estado", _value(analysis.status), ""),
        ("analisis", "generado_desde_datos_guardados", report.generated_from_stored_data_at, ""),
        ("contexto", "proporcionado", report.context.provided, ""),
        ("contexto", "archivo", report.context.filename, ""),
        ("estadisticas", "lineas", report.statistics.total_lines, ""),
        ("estadisticas", "eventos", report.statistics.total_events, ""),
        ("estadisticas", "incidencias", report.statistics.issue_events, ""),
        ("estadisticas", "grupos", report.statistics.unique_issue_groups, ""),
        ("estadisticas", "lineas_no_interpretadas", report.statistics.unparsed_lines, ""),
        ("estadisticas", "calidad_temporal", _value(report.statistics.temporal_quality), ""),
        (
            "estadisticas",
            "severidades",
            json.dumps(
                report.statistics.severity_counts.model_dump(mode="json"), ensure_ascii=False
            ),
            "",
        ),
    ]
    rows.extend(
        ("advertencia", _value(warning.code), warning.message, warning.affected_lines)
        for warning in report.warnings
    )
    rows.extend(
        (
            "incidencia",
            issue.normalized_message,
            issue.normalized_message,
            json.dumps(
                {
                    "severidad": _value(issue.severity),
                    "ocurrencias": issue.occurrences,
                    "excepcion": issue.exception_type,
                },
                ensure_ascii=False,
            ),
        )
        for issue in report.top_issues
    )
    diagnosis = report.diagnosis
    if diagnosis is not None:
        rows.extend(
            (
                ("diagnostico", "estado", diagnosis.status, ""),
                ("diagnostico", "evaluacion", diagnosis.assessment, ""),
                ("diagnostico", "resumen", diagnosis.summary, ""),
                ("diagnostico", "proveedor", diagnosis.provider, ""),
                ("diagnostico", "modelo", diagnosis.model, ""),
            )
        )
        rows.extend(
            (
                "hipotesis",
                hypothesis.title,
                hypothesis.reasoning,
                json.dumps(
                    {
                        "confianza": hypothesis.confidence,
                        "solo_contexto": hypothesis.context_only,
                    },
                    ensure_ascii=False,
                ),
            )
            for hypothesis in diagnosis.hypotheses
        )
        rows.extend(
            (
                "recomendacion",
                recommendation.priority,
                recommendation.action,
                "",
            )
            for recommendation in diagnosis.recommendations
        )
        rows.extend(
            ("limitacion", "diagnostico", limitation, "") for limitation in diagnosis.limitations
        )
    for row in rows:
        writer.writerow([_spreadsheet_safe(value) for value in row])
    return b"\xef\xbb\xbf" + output.getvalue().encode("utf-8")


def export_html(report: ReportDTO) -> bytes:
    escaped = html.escape
    issues = "".join(
        "<tr>"
        f"<td>{escaped(_value(issue.severity))}</td>"
        f"<td>{issue.occurrences}</td>"
        f"<td>{escaped(issue.normalized_message)}</td>"
        f"<td>{escaped(_display(issue.exception_type))}</td>"
        "</tr>"
        for issue in report.top_issues
    )
    warnings = "".join(
        f"<li><strong>{escaped(_value(warning.code))}</strong>: {escaped(warning.message)}</li>"
        for warning in report.warnings
    )
    diagnosis = "<p>No se ha solicitado un diagnóstico.</p>"
    if report.diagnosis is not None:
        hypotheses = "".join(
            "<li>"
            f"<strong>{escaped(item.title)}</strong> ({escaped(item.confidence)}): "
            f"{escaped(item.reasoning)}"
            "</li>"
            for item in report.diagnosis.hypotheses
        )
        recommendations = "".join(
            f"<li><strong>Prioridad {item.priority}:</strong> {escaped(item.action)}</li>"
            for item in report.diagnosis.recommendations
        )
        limitations = "".join(f"<li>{escaped(item)}</li>" for item in report.diagnosis.limitations)
        diagnosis = (
            f"<p><strong>Resumen:</strong> {escaped(report.diagnosis.summary)}</p>"
            f"<p>Proveedor: {escaped(report.diagnosis.provider)} · "
            f"Modelo: {escaped(report.diagnosis.model)}</p>"
            f"<h3>Hipótesis</h3><ul>{hypotheses or '<li>Sin hipótesis.</li>'}</ul>"
            f"<h3>Recomendaciones</h3>"
            f"<ul>{recommendations or '<li>Sin recomendaciones.</li>'}</ul>"
            f"<h3>Limitaciones</h3><ul>{limitations or '<li>Sin limitaciones.</li>'}</ul>"
        )
    content = f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Informe {escaped(_display(report.analysis.application))}</title>
<style>
body{{
font:15px/1.55 system-ui,sans-serif;max-width:980px;margin:40px auto;
padding:0 24px;color:#172033
}}
h1{{margin-bottom:4px}}.meta{{color:#64748b}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}}
.card{{padding:16px;border:1px solid #cbd5e1;border-radius:10px;background:#f8fafc}}
.card strong{{display:block;font-size:1.7rem}}
table{{width:100%;border-collapse:collapse;margin:14px 0}}
th,td{{padding:9px;border:1px solid #cbd5e1;text-align:left;vertical-align:top}}
th{{background:#eaf2f8}}.notice{{padding:12px;border-left:4px solid #f59e0b;background:#fffbeb}}
@media print{{body{{margin:0}}}}
</style>
</head>
<body>
<h1>Informe de análisis</h1>
<p class="meta">{escaped(_display(report.analysis.application))} ·
{escaped(report.analysis.filename)}</p>
<h2>Resumen</h2>
<div class="cards">
<div class="card">Líneas<strong>{report.statistics.total_lines}</strong></div>
<div class="card">Eventos<strong>{report.statistics.total_events}</strong></div>
<div class="card">Incidencias<strong>{report.statistics.issue_events}</strong></div>
<div class="card">Grupos<strong>{report.issue_groups_total}</strong></div>
</div>
<p>Aplicación: {escaped(_display(report.analysis.application))} · Formato:
{escaped(_value(report.analysis.format))} · Estado:
{escaped(_value(report.analysis.status))}</p>
<h2>Advertencias</h2><ul>{warnings or "<li>Sin advertencias.</li>"}</ul>
<h2>Incidencias</h2>
{
        "<p class='notice'>El informe guardado muestra las 50 incidencias principales.</p>"
        if report.issues_truncated
        else ""
    }
<table><thead><tr><th>Nivel</th><th>Ocurrencias</th><th>Patrón</th><th>Excepción</th></tr></thead>
<tbody>{issues or '<tr><td colspan="4">Sin incidencias.</td></tr>'}</tbody></table>
<h2>Diagnóstico IA</h2>{diagnosis}
<hr><p class="meta">Generado desde datos guardados el
{escaped(report.generated_from_stored_data_at.isoformat())}. No contiene el log original.</p>
</body></html>"""
    return content.encode("utf-8")


def export_pdf(report: ReportDTO) -> bytes:
    output = io.BytesIO()
    document = SimpleDocTemplate(
        output,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
    )
    styles = getSampleStyleSheet()
    story = [
        Paragraph("Informe de analisis", styles["Title"]),
        Paragraph(html.escape(_display(report.analysis.application)), styles["Normal"]),
        Paragraph(
            f"Archivo: {html.escape(report.analysis.filename)} · "
            f"Generado: {report.generated_from_stored_data_at.date().isoformat()}",
            styles["BodyText"],
        ),
        Spacer(1, 8 * mm),
        Paragraph("Resumen", styles["Heading2"]),
    ]
    summary = [
        [
            "Líneas",
            str(report.statistics.total_lines),
            "Eventos",
            str(report.statistics.total_events),
        ],
        [
            "Incidencias",
            str(report.statistics.issue_events),
            "Grupos",
            str(report.issue_groups_total),
        ],
    ]
    table = Table(summary, colWidths=[35 * mm, 40 * mm, 35 * mm, 40 * mm])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#eef5fa")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#94a3b8")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.extend([table, Spacer(1, 5 * mm), Paragraph("Incidencias", styles["Heading2"])])
    issue_rows: list[list[object]] = [["Nivel", "Ocurrencias", "Patrón", "Excepción"]]
    issue_rows.extend(
        [
            _value(issue.severity),
            str(issue.occurrences),
            Paragraph(html.escape(issue.normalized_message), styles["BodyText"]),
            html.escape(_display(issue.exception_type)),
        ]
        for issue in report.top_issues
    )
    issue_table = Table(issue_rows, colWidths=[20 * mm, 22 * mm, 88 * mm, 40 * mm], repeatRows=1)
    issue_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dbeafe")),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#94a3b8")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("FONTSIZE", (0, 0), (-1, -1), 7),
                ("PADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.extend([issue_table, Spacer(1, 5 * mm), Paragraph("Diagnóstico IA", styles["Heading2"])])
    if report.diagnosis is None:
        story.append(Paragraph("No se ha solicitado un diagnóstico.", styles["Normal"]))
    else:
        story.extend(
            [
                Paragraph(html.escape(report.diagnosis.summary), styles["Normal"]),
                Spacer(1, 3 * mm),
                Paragraph(
                    f"Proveedor: {html.escape(report.diagnosis.provider)} · "
                    f"Modelo: {html.escape(report.diagnosis.model)}",
                    styles["BodyText"],
                ),
                Paragraph("Recomendaciones", styles["Heading3"]),
                *[
                    Paragraph(
                        f"Prioridad {item.priority}: {html.escape(item.action)}", styles["Normal"]
                    )
                    for item in report.diagnosis.recommendations
                ],
                Paragraph("Hipótesis", styles["Heading3"]),
                *[
                    Paragraph(
                        f"{html.escape(item.title)} ({html.escape(item.confidence)}): "
                        f"{html.escape(item.reasoning)}",
                        styles["Normal"],
                    )
                    for item in report.diagnosis.hypotheses
                ],
                Paragraph("Limitaciones", styles["Heading3"]),
                *[
                    Paragraph(html.escape(item), styles["Normal"])
                    for item in report.diagnosis.limitations
                ],
            ]
        )
    document.build(story)
    return output.getvalue()


def export_report(report: ReportDTO, format_name: ExportFormat) -> tuple[bytes, str]:
    if format_name == "html":
        return export_html(report), "text/html; charset=utf-8"
    if format_name == "csv":
        return export_csv(report), "text/csv; charset=utf-8"
    return export_pdf(report), "application/pdf"

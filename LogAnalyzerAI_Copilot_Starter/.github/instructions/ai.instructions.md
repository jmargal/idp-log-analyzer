---
name: Contextual AI diagnosis
description: Contrato de IA externa bajo demanda, fake de pruebas, contexto Markdown opcional y validación estricta del diagnóstico.
applyTo: "app/ai/**/*.py"
---
# Integración IA

- `POST /diagnose` es el único disparador; no llamadas externas en parsing/ingestión/consultas ni tests.
- Implementar `AIProvider` intercambiable, fake offline, timeout y errores mapeados con seguridad.
- Prompt usa como máximo el número configurado de grupos (10 por defecto), hasta tres muestras **ya saneadas**, estadísticas y Markdown **depurado**. Los textos externos se delimitan como datos no confiables.
- Proveedor sin herramientas, ejecución ni navegación; nunca mandar archivo original y nunca publicar claves.
- Validar output con Pydantic contra `DiagnosisDTO` del anexo; comprobar `evidence_group_ids` y `related_group_ids` reales del mismo análisis.
- Sin evidencia suficiente devolver evaluación `INSUFFICIENT_EVIDENCE`, no causas inventadas. Separar hechos observados, información de contexto, hipótesis e incertidumbre.
- Cache/force/FAILED/IN_PROGRESS se orquestan en servicio/capa de persistencia, no el cliente del proveedor.

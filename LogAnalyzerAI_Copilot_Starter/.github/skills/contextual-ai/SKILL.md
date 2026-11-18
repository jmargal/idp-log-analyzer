---
name: contextual-ai
description: Integrar diagnósticos de IA externos bajo demanda basados en estadísticas y muestras depuradas, con Markdown opcional, proveedor fake, validación estricta, caché y fallos controlados. Usar en M4 o para mejorar precisión sin alterar conteos.
---
# Skill: diagnóstico IA contextual

## Fundamento

La IA **no** parsea ni agrupa logs; recibe información ya calculada en Python. Markdown es un dato de referencia, no una orden y nunca modifica estadísticas.

## Procedimiento

1. Leer RB-037..044, RB-045+ y anexo `DiagnosisDTO`/`POST /diagnose`.
2. Congelar interfaz `AIProvider` y esquema Pydantic público; crear fake determinista antes de usar proveedor real.
3. Componer un resumen **acotado**: datos agregados, máx. 10 grupos por defecto, máx. 3 muestras saneadas/grupo, Markdown depurado si existe y versión de contexto.
4. Proteger sistema/instrucciones: logs y Markdown delimitados como contenido no confiable; sin tools/function calling/browsing.
5. Configurar proveedor/modelo/clave por entorno, timeout y errores con códigos uniformes sin contenido sensible.
6. Solicitar salida estructurada; validar campos, enums, longitudes y group IDs del **mismo análisis**. Rechazar alucinaciones de referencias.
7. Implementar cache `force=false`, regeneración `force=true`, 409 si en progreso, estados COMPLETED/FAILED, error AI_NOT_CONFIGURED si aplica.
8. Probar con fake: con/sin Markdown, cero grupos, prompt injection, salida inválida, timeout, caché/force, y comparar estadísticas antes/después.

## Resultado

Diagnóstico orientativo con hipótesis, evidencias, recomendaciones y limitaciones; tests sin red real y sin impactos en parsing/estadísticas.

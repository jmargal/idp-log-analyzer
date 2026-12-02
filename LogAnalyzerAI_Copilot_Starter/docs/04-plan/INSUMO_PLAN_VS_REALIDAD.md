# Insumo: lo planeado frente a lo construido

> ⚠️ **Documento de trabajo, no normativo.** Es el borrador de análisis que sirve de entrada para redactar
> `RETROSPECTIVA_PLAN_VS_REALIDAD.md`. Las cifras se tomaron el 02/12/2026 y **deben volver a verificarse**
> contra el código y la documentación antes de publicarlas. No sustituye a la especificación funcional,
> al anexo técnico ni al `DECISION_LOG`.

> **Plan inicial:** `00_PROMPT_INICIAL.md`, `PROJECT_BRIEF_FOR_AGENTS.md` y la especificación funcional v1.0 (§3 stack, §5 alcance, exclusiones, ampliaciones y entregas).
> **Realidad:** código, pruebas, `DECISION_LOG.md` (44 ADR, de ADR-000 a ADR-043) y la verificación del 02/12/2026.

---

## 1. Resumen en una frase

> **Se cumplió el MVP completo sin romper sus principios, y después creció hasta ser un producto con interfaz web, cuentas, exportaciones, comparación y consola de calidad, casi todo lo que el plan había dejado fuera a propósito.** Cada ampliación quedó registrada en un ADR autorizado.

---

## 2. Las cifras: plan frente a realidad

| Aspecto | Plan inicial | Realidad | Lectura |
|---|---|---|---|
| Usuario objetivo | Una persona desarrolladora usando **Swagger** | Interfaz web + Swagger + cuentas opcionales multiusuario | Cambió el público |
| Operaciones HTTP | **Exactamente 7** | **25**: 10 de análisis, 1 de preview, 5 de cuentas y 9 de bibliotecas | ×3,5, todas con ADR |
| Tablas SQLite | **Exactamente 7** | **11**: las 7 contractuales + 4 de cuentas y bibliotecas | Las 7 originales intactas |
| Migraciones | Inicial | 3: `0001_initial`, `0002_accounts`, `0003_generic_format` | Evolución controlada |
| Perfiles de log | 4 | 4 + cabecera Java personalizada (ADR-019) + **texto genérico** (ADR-037) | Ampliado con cautelas |
| Proveedor IA | «Uno configurable, p. ej. OpenAI o Gemini» | Gemini principal + OpenAI de respaldo opcional + proveedor fake | Dos proveedores |
| Proyectos | 1 (API Python) | 3: API, frontal Node y consola de calidad | Arquitectura distinta |
| Código de aplicación | — | ≈ 7.900 líneas Python, ≈ 2.800 del frontal y ≈ 1.750 de la consola | — |
| Pruebas | «Flujos representativos» | **1773 pruebas** (≈ 11.100 líneas), cobertura **96,5 %**, mypy estricto | Muy por encima |
| Decisiones | ADR solo ante discrepancias | **44 ADR** | Gobierno riguroso |
| Entregas | 5 entregas funcionales | M0–M5 + UI01–UI08 + ACC + AI01–AI05 + FMT01 + SEC01 + FUP01 + matriz/heatmap | Iterativo |

---

## 3. Alcance del MVP (§5.1): ¿se cumplió?

| Compromiso del MVP | Estado | Evidencia |
|---|---|---|
| Un log por análisis, `.log/.txt/.jsonl`, 2 MiB, UTF-8/BOM | ✅ | Pruebas de límite exacto y +1 byte (RB-001…005) |
| Detección automática o selección manual | ✅ | Sin cambiar de parser en silencio: `FORMAT_MISMATCH` / `AMBIGUOUS_LOG_FORMAT` |
| Markdown opcional de 20 KiB | ✅ | La prueba metamórfica con y sin contexto da resultados idénticos (RB-042) |
| 4 perfiles: Spring Boot, Python, Nginx combined, JSON Lines | ✅ | Oráculos en `TEST_DATA_MATRIX.md` |
| Multilínea Java/Python | ✅ | RB-013 |
| Agrupación determinista con huella versionada | ✅ | C3, RB-024…031 |
| Estadísticas generales y HTTP | ✅ | RB-032…035 |
| Historial persistente e informe JSON | ✅ | SQLite + Alembic |
| Diagnóstico IA bajo demanda, estructurado y con caché | ✅ | `force=false/true`, 409 por concurrencia y FAILED con reintento |
| Pruebas con archivos sintéticos de los 4 perfiles | ✅ | E2E multiformato T30 (20 casos) |
| Control de secretos y contenido no confiable | ✅ | Auditoría T31 con 4 hallazgos, todos corregidos (SEC01) |
| **Criterio de éxito §2.7:** «diagnóstico con y sin contexto» | ⚠️ Parcial | Validado con fake/mock. La **generación real con Gemini sigue aplazada (AI03)**: el modelo devolvió 503/404 |

**Veredicto:** el MVP está completo en lo determinista. La IA está completa como integración y contrato, pero **no validada contra un modelo real**.

---

## 4. Exclusiones explícitas (§5.2) que acabaron construyéndose

La especificación decía: *«No se desarrollarán inicialmente…»*.

| Exclusión del plan | ¿Se hizo? | Cómo y cuándo |
|---|---|---|
| Interfaz frontend propia | ✅ **Sí** | ADR-014: primero servida por FastAPI. ADR-015: proyecto independiente en Node. **Se adelantó a M2** para probar parsers en el navegador |
| Usuarios, roles o autenticación | ✅ **Sí, opcional** | ADR-027: registro, sesiones revocables, CSRF y propiedad de análisis. `AUTH_ENABLED=false` por defecto |
| Exportación PDF | ✅ **Sí** | ADR-042: HTML, PDF (ReportLab) y CSV |
| Cuadros de mando avanzados | 🟡 **Ligero** | UI07: panel con KPI, gráficos SVG propios y ahora el mapa de calor |
| Detección genérica de cualquier formato | 🟡 **Matizado** | ADR-037 `GENERIC`: acepta texto desconocido, pero **sin interpretarlo** (nivel UNKNOWN, sin fechas inventadas y con aviso). No contradice el espíritu de la exclusión |
| Análisis en tiempo real | ❌ No | Sigue fuera |
| Lectura de servidores remotos u observabilidad | ❌ No | Sigue fuera |
| Varios archivos por petición | ❌ No | Sigue fuera |
| Correlación entre aplicaciones | ❌ No | (La comparación entre ejecuciones de ADR-043 no es correlación) |
| Archivos comprimidos | ❌ No | — |
| Búsqueda sobre todos los registros originales | ❌ No | Coherente con no guardar eventos crudos |
| Comandos de reparación, conexión a sistemas productivos | ❌ No | Prohibido por diseño (RB-067) |
| Predicción, auditoría de vulnerabilidades | ❌ No | — |
| Despliegue cloud y escalado | ❌ No | Solo `127.0.0.1` |

**5 de las 16 exclusiones se implementaron, total o parcialmente** (en la tabla, algunas aparecen agrupadas por parejas). Las de mayor riesgo (tiempo real, conexión a producción, reparación automática, cloud) se respetaron.

---

## 5. Ampliaciones previstas (§5.3): cuáles se adelantaron

| Prioridad del plan | Ampliación | Estado |
|---|---|---|
| **Alta** | Contextos Markdown reutilizables por aplicación | ✅ Bibliotecas privadas de aplicaciones y contextos versionados (ADR-027 / UI05) |
| **Alta** | Nuevos perfiles de parser | 🟡 Cabecera Java personalizada y texto genérico. Faltan Nginx error, Log4j y variantes JSON |
| Media | Frontend ligero **en React** | ✅ Hecho, pero **sin React**: HTML/CSS/JS nativo con CSP estricta y sin dependencias |
| Media | Exportación Markdown/PDF | ✅ HTML/PDF/CSV (no Markdown) |
| Media | Comparación entre análisis | ✅ ADR-043: NEW, INCREASED, DECREASED, RESOLVED y UNCHANGED por huella |
| Media | Análisis conjunto de varios archivos | ❌ |
| Media | Búsqueda y filtros avanzados de eventos | 🟡 Solo en preview (200 eventos), por la política de no retener eventos |
| Baja | Varios proveedores IA o IA local | 🟡 Gemini + OpenAI de respaldo; sin IA local |
| Baja | Autenticación multiusuario | ✅ Opcional y solo en local |
| Baja | Procesamiento asíncrono / archivos grandes | ❌ |
| Baja | Correlación con trazas y métricas | ❌ |

**Además se hicieron cosas que no figuraban en ningún plan:**
- **Preguntas de seguimiento sobre el diagnóstico** (ADR-041): un chat efímero, no persistido y saneado.
- **Consola de calidad** con cobertura por módulo, benchmark y **matriz requisito → prueba ejecutable**.
- Modo oscuro, animaciones, **mapa de calor por día y hora**, semilla de datos de demostración y auditoría de seguridad formal.

---

## 6. Cambios de rumbo técnicos

| Decisión | Plan | Qué pasó | Por qué |
|---|---|---|---|
| **Proveedor IA** | «OpenAI o Gemini», a decidir | ADR-006/030: **OpenAI** → ADR-033/034: **Gemini como único** → ADR-039: **Gemini + OpenAI de respaldo** | Disponibilidad real: Gemini respondió 503/404 |
| **Frontal** | Excluido; si acaso React en el futuro | Adelantado a M1, primero dentro de FastAPI y después proyecto Node independiente | Probar parsers en el navegador antes de tener persistencia |
| **Orden de entregas** | Núcleo → multiformato → persistencia → IA → calidad | Se intercaló la UI antes de M2 y las cuentas antes de M4 | Peticiones del propietario, cada una con su ADR |
| **Contrato de 7 operaciones** | «Exactamente siete», regla no negociable | 7 + `preview` + `export` + `compare` + `follow-up` + cuentas/bibliotecas | Cada excepción documentada; las 7 originales **no cambiaron** |
| **Versión de Python** | Especificación: 3.12+; brief: 3.11+ | `requires-python >=3.11`; entorno real **3.14** | Compatibilidad hacia delante |
| **Node** | No previsto | Node 12 (fuera de soporte) por el entorno local | Deuda técnica conocida |
| **Herramientas de calidad** | pytest + Ruff | + **mypy estricto**, pytest-cov, benchmark, consola gráfica y trazabilidad RB | Rigor creciente |

---

## 7. Lo que NO cambió (principios mantenidos)

1. **El análisis es determinista.** La IA nunca decide grupos ni cifras (RB-025).
2. **La IA solo se ejecuta bajo petición explícita.** Ni subir, ni previsualizar, ni consultar la invocan (RB-045); hay pruebas que fallan si se llama.
3. **No se retienen logs originales ni eventos crudos** (RB-055). Ni siquiera el texto genérico se guarda.
4. **Las 7 tablas y los 7 endpoints originales** conservan su contrato. Todo lo nuevo se suma sin modificarlos.
5. **Ninguna prueba usa IA real ni red**: un bloqueo de DNS y sockets hace fallar cualquier intento.
6. **Solo funciona en localhost con datos sintéticos.** Las advertencias de saneado heurístico se mantienen.
7. **Cada desviación tiene su ADR y autorización.** No hubo cambios de contrato silenciosos.
   - **Excepción pendiente (02/12/2026):** la matriz requisito → prueba de la consola de calidad, el mapa de calor
     de Estadísticas y el ejemplo `examples/nginx_semana.log` se implementaron a petición del propietario,
     **todavía sin ADR ni entrada en `TASK_BOARD`**. No cambian rutas, DTO, SQL ni contratos C1-C6: la matriz vive
     en `LogAnalyzerAI_Quality` (`traceability.json`, `traceability.js`, endpoint local `/api/report/traceability`)
     y el mapa de calor se calcula en el navegador a partir de `statistics.timeline`.
     Hasta registrarlos, esta afirmación no es completa.

---

## 8. Lectura crítica (prepárala, porque te la pueden preguntar)

- **Crecimiento del alcance:** el plan insistía en un MVP pequeño y el producto final triplica las operaciones HTTP.
  - *Defensa:* el MVP se cerró primero (M0–M5) y las ampliaciones vinieron después, autorizadas y con pruebas.
- **El objetivo diferencial (la IA) no está validado con un modelo real.** Todo pasa con fake/mock; el modelo Gemini real falló por disponibilidad.
  - Es **la principal deuda** respecto al criterio de éxito §2.7.
- **Las cuentas contradicen RB-060 si se interpretan como «listo para red pública».** No lo están: siguen limitadas a localhost y la auditoría T31 no es una certificación.
- **Superficie de mantenimiento:** 3 proyectos, 25 rutas, 11 tablas, Node 12 sin soporte y un aviso de deprecación de httpx/Starlette.
- **Lo positivo:** el rigor de pruebas superó con creces lo pedido («flujos representativos» frente a 1773 pruebas, 96,5 % de cobertura y 65/67 RB trazadas y verificadas).

---

## 9. Fuentes y cómo verificar cada cifra

| Cifra | Valor el 02/12/2026 | Cómo comprobarla |
|---|---|---|
| Operaciones HTTP | 25 | Decoradores `@router.get/post/put/delete` en `app/api/*.py` |
| Tablas | 11 | `__tablename__` en `app/db/models.py` |
| Migraciones | 3 | `migrations/versions/` |
| ADR | 44 (ADR-000…ADR-043) | Encabezados `## ADR-NNN` en `docs/03-arquitectura/DECISION_LOG.md` |
| Pruebas backend | 1773 | `python -m pytest --collect-only -q` |
| Cobertura | 96,5 % (3899/4041) | `LogAnalyzerAI_Quality/reports/coverage.json`, campo `totals` (informe local, excluido de Git) |
| Trazabilidad RB | 65/67 verificadas, 2 manuales, 233 pruebas, 641 casos | Consola de calidad → «Trazabilidad RB», o `GET http://127.0.0.1:5174/api/report/traceability` |
| Exclusiones del plan | 16 enumeradas en §5.2 | Especificación funcional, §5.2 |
| Historial Git | 3 commits desde 2026-11-18 | `git rev-list --count HEAD`. **No sirve para reconstruir la cronología**: usar fechas de ADR y `TASK_BOARD` |

---

## 10. Cómo contarlo en la presentación (≈ 1 minuto)

> *«El plan era un MVP de API para usar desde Swagger: 7 endpoints, 7 tablas, 4 parsers e IA bajo demanda. Eso se cumplió entero y sin tocar sus principios: análisis determinista, IA solo explícita y sin guardar logs originales.*
>
> *Después el producto creció: interfaz web, cuentas, exportación PDF, comparación entre ejecuciones y una consola de calidad, varias de ellas cosas que el plan excluía a propósito. Cada una tiene un ADR (44 en total), así que el crecimiento está trazado, no improvisado.*
>
> *La deuda principal es honesta: el diagnóstico IA está probado de punta a punta con dobles, pero no validado con un modelo real por la disponibilidad del proveedor.»*

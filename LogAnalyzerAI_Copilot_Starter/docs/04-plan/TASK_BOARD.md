# Tablero inicial de tareas para Copilot

**Estado inicial:** todas `TODO`. Cambiar a `IN_PROGRESS`, `BLOCKED`, `REVIEW` o `DONE` solo mediante evidencia; en `DONE` anotar commit si existe y comando/salida real. No inventar implementaciones ni marcar tareas ya completadas.

| ID | Entrega | Tarea | Dependencias | Dueño sugerido | Estado |
|---|---|---|---|---|---|
| T00 | M0 | Validar alcance, leer documentos y detectar discrepancias | — | Orquestador | DONE (ADR-008, sin bloqueantes) |
| T01 | M0 | `pyproject`, paquete, entorno, CI local básica y lint | T00 | Orquestador | DONE (ADR-007; ruff check/format y mypy OK) |
| T02 | M0 | Configuración sin secrets, logging seguro, errores comunes | T01 | Orquestador | DONE (`tests/unit`, 10 tests OK) |
| T03 | M0 | Test de arranque, Swagger y esquema de respuesta de errores | T01–T02 | QA/API | DONE (`pytest` 20 passed; uvicorn 127.0.0.1 `/docs` 200) |
| T04 | M1 | Congelar `NormalizedLogEvent` y tipos | T03 | Orquestador | DONE (ADR-009; `tests/contract/test_normalized_event_contract.py`) |
| T05 | M1 | Congelar ParserProtocol/ParseResult/detección | T04 | Orquestador | DONE (ADR-004/005/009/010; `pytest` 115 passed, ruff/format/mypy strict OK) |
| T06 | M1 | Parser Spring Boot + multilinea + tests | T05 | Parser Spring | DONE (subagente, secuencial; revisado por integrador) |
| T07 | M1 | Parser Python logging + traceback + tests | T05 | Parser Python | DONE (subagente, secuencial; revisado por integrador) |
| T08 | M1 | Parser Nginx combined + HTTP + tests | T05 | Parser Nginx | DONE (subagente, secuencial; revisado por integrador) |
| T09 | M1 | Parser JSON Lines + equivalencias + tests | T05 | Parser JSON | DONE (subagente, secuencial; revisado por integrador) |
| T10 | M1 | Detector AUTO, ambigüedad e integración de los cuatro | T06–T09 | Integrador | DONE (`registry.py`; ADR-011/012; gate M1: `pytest` 434 passed, ruff/format/mypy strict OK) |
| T06-R1 | Ampliación ADR-019 | Cabecera Java personalizada en Spring Boot y preview | T06, T10, UI02 | Parsers | DONE (38 casos nuevos; 127 focales; suite 865 sin fallos; Ruff/format/mypy y navegador OK) |
| T11 | M2 | Congelar fingerprint/group/snapshot | T10 | Orquestador | DONE (ADR-013; 117 tests C3/C4; suite 551 passed, ruff/format/mypy strict OK) |
| UI01 | Adelanto ADR-014 | Frontal local y preview de subida sin persistencia | T10 | Integrador | DONE (36 tests HTTP nuevos; suite 600 passed; Ruff/format/mypy OK; navegador escritorio/móvil) |
| UI02 | Separación ADR-015 | Proyecto frontal independiente y backend solo API, HTTP/CORS configurable | UI01 | Integrador | DONE (613 tests backend; npm test; Playwright entre puertos, errores y móvil) |
| UI03 | Integración ADR-021 | Conectar agrupación, estadísticas, calidad, contexto y saneado al frontal | UI02, T12–T15 | Integrador | DONE (63 casos HTTP; suite 1036 passed; Ruff/format/mypy, npm y navegador OK) |
| T12 | M2 | Agrupar incidencias/huellas versionadas + tests | T11 | Motor | DONE (ADR-016; 65 tests nuevos; suite 678 passed; Ruff/format/mypy OK) |
| T13 | M2 | Estadísticas, timeline y calidad + tests | T11 | Motor | DONE (ADR-017; 54 tests nuevos; regresión exit 0; Ruff/format/mypy OK) |
| T14 | M2 | Límites de subida y validar Markdown + tests | T11 | Seguridad | DONE (ADR-018; 135 casos focales; suite 827 sin fallos; Ruff/format/mypy OK) |
| T15 | M2 | Sanitización, no filtración de secretos + tests | T14 | Seguridad | DONE (ADR-020; 157 casos nuevos; suite 1022 passed; Ruff/format/mypy OK) |
| T16 | M2 | ORM 7 tablas, migración inicial y FK SQLite | T11 | Persistencia | DONE (ADR-022; 101 casos nuevos; suite 1137 sin fallos; Ruff/format/mypy OK) |
| T17 | M2 | Repositorios, transacciones y cascadas + tests | T16 | Persistencia | DONE |
| T18 | M2 | Caso uso ingestión: integrar parsers/análisis/BD | T12–T17 | Integrador | DONE (ADR-024; 51 casos nuevos; suite 1231 sin fallos; Ruff/formato/mypy OK) |
| T19 | M3 | DTOs HTTP y manejador errores comunes | T18 | API | DONE (ADR-025; DTOs/errores específicos y OpenAPI) |
| T20 | M3 | POST análisis (multipart, 201, validation, Location) | T19 | API | DONE (T18 real, límites/cierre de temporales, sin IA) |
| T21 | M3 | GET historial/detalle/issues + filtros/paginación | T20 | API | DONE (UUID/filtros/fechas/páginas estables) |
| T22 | M3 | GET reporte, DELETE y cascade | T21 | API | DONE (reporte50, estado guardado, 204/404/409 y rollback) |
| T23 | M3 | Suite de contrato HTTP y ausencia IA al subir | T20–T22 | QA | DONE (77 pruebas nuevas; suite1308 sin fallos; gates78archivos limpios) |
| UI04 | Integracion ADR-026 | Consumir las seis operaciones M3 desde el frontal conservando preview | UI03, T23 | Integrador | DONE (npm test/check; navegador real/simulado, CRUD, filtros/paginas, errores y movil) |
| ACC01 | Ampliacion ADR-027 | Registro/sesiones/CSRF, propiedad, bibliotecas y migracion aditiva | T23 | Integrador | DONE (regresion 1338 sin fallos, 27 focales posteriores; Ruff/formato/mypy90; base personal sin migrar) |
| UI05 | Ampliacion ADR-027 | Acceso, registro y biblioteca privada reutilizable | UI04, ACC01 | Integrador | DONE (pruebas cliente/sintaxis y navegador dos usuarios, CRUD/contexto, contraseña, privacidad y movil) |
| UI05-R1 | Correccion ADR-035 | Inicio del frontal sin bloqueo CORS con cuentas desactivadas | UI05, ACC01 | Integrador | DONE (3 casos nuevos;78 cuentas/preview pasan; Ruff/formato/mypy limpios; navegador y sesion reales verificados) |
| UI06 | Integracion ADR-036 | Solicitar y regenerar diagnostico IA desde el frontal | T28, AI02, UI05-R1 | Integrador | DONE (cliente/recursos Node y sintaxis pasan; navegador simulado cache/force/fallos/navegacion, medidas320/390/1280 y capturas; sin llamada real) |
| UI06-R1 | Correccion de espera | Evitar corte del frontal a120s con backend a250s | UI06 | Integrador | DONE (espera del cliente300s; suite Node pasa; sin retries ni cambio de contratos) |
| ACC02 | Activacion local | Backup verificado, migracion personal, cuenta inicial y asignacion explicita del historial | ACC01, UI05 | Propietario + integrador | DONE (2026-11-18: copia SQLite verificada; AUTH_ENABLED=true y cuenta admin ya existentes;15 análisis sin propietario asignados explícitamente a admin;17/17 con propietario) |
| T24 | M4 | Congelar AIProvider + DiagnosisDTO/estados | T23 | Orquestador | DONE (ADR-028; 54 casos C5, regresion1394 sin fallos; Ruff/formato/mypy93 limpios) |
| T25 | M4 | Sanitizar resumen de evidencia, prompt y fake IA | T24 | IA | DONE (ADR-029; 29 casos T25, regresion1423 sin fallos; Ruff/formato/mypy97 limpios) |
| T26 | M4 | Adaptador de proveedor real, timeout y salida tipada | T25 | IA | DONE (ADR-030; 82 casos adaptador y 12 nuevos de configuracion; regresion1517 sin fallos; Ruff/formato/mypy100 limpios) |
| T27 | M4 | Estado diagnosis, cache/force/409/fallos | T24, T17 | Persistencia/Integrador | DONE (ADR-031;41 casos focales, regresion1558 sin fallos; Ruff/formato/mypy102 limpios) |
| T28 | M4 | POST diagnose + tests falsos/verdaderos | T25–T27 | Integrador | DONE (ADR-032;123 casos HTTP/cuentas,38 nuevos; regresion1596 sin fallos; Ruff/formato/mypy102 limpios) |
| AI01 | Ampliacion ADR-033 | Google Gemini API como proveedor C5 adicional | T28 | IA/Integrador | DONE (76 casos Gemini,87 nuevos en total;192 focales y regresion1683 sin fallos; Ruff/formato/mypy105 limpios) |
| AI02 | Ampliacion ADR-034 | Retirar OpenAI, configurar Gemini y arrancar backend local | AI01 | IA/Integrador | DONE (228 focales y regresion1592 sin fallos; Ruff/formato/mypy103 limpios; backend8000 docs/OpenAPI200; clave nueva y prueba real pendientes del propietario) |
| AI03 | Incidencia remota | Verificar generacion real de Gemini e investigar HTTP503 | AI02, UI06-R1 | Propietario + integrador | BLOCKED (revalidado2026-11-18: gemini-3.8-flash vuelve503/AI_PROVIDER_UNAVAILABLE en3,668s; respaldo OpenAI desactivado expresamente en el proceso temporal; modelo conservado) |
| AI04 | Ampliacion ADR-039 | OpenAI opcional como respaldo ante indisponibilidad o timeout de fase Gemini | AI02, T28 | IA/Integrador | DONE (fallback disabled por defecto; timeout por fase 45%+45%; 1730 tests sin fallos; Ruff/formato107/mypy103 limpios; sin claves ni llamadas reales) |
| AI05 | Correccion ADR-040 | Allowlist explicita de grupos en prompt para reforzar referencias C5 | T25, AI04 | IA/Integrador | DONE (prompt1.1; C5 intacto; 1730 tests sin fallos; sin llamada real) |
| AI06 | Observabilidad segura | Logs correlacionados de llamadas Gemini/OpenAI y resultados | AI04, T28 | Integrador/seguridad | DONE (call_id/provider/modelo/estado/etapa/duracion; sin payloads; suite1731 sin fallos; Ruff/formato108/mypy104 limpios) |
| T29 | M4 | Pruebas inyección de prompt + referencia group IDs | T28 | QA/seguridad | DONE (21 casos adversos integrados y8 variantes adicionales de plazo;340 pruebas M4 pasan; Ruff/formato/mypy2 archivos limpios; sin red ni base personal) |
| T30 | M5 | Verificar fixtures multiformato de extremo a extremo | T23, T29 | QA | DONE (20 casos E2E nuevos; suite HTTP153 sin fallos; Ruff/formato/mypy1 archivo limpios; sin red ni base personal) |
| FMT01 | Ampliacion ADR-037 | AUTO sobre todo el archivo y fallback GENERIC sin inferencias | T10, T23, UI06 | Integrador | DONE (1636 pruebas correctas; Ruff/formato/mypy105, Node y navegador; backup/migracion local autorizados y verificados; sin IA ni activacion de cuentas) |
| T31 | M5 | Auditoría seguridad y privacidad read-only | T30 | Auditor | DONE (4 hallazgos originales; correccion posterior SEC01, sin aprobar gate final) |
| SEC01 | Correccion ADR-038 | Remediar T31-S01..S04 y anadir regresiones | T31 | Integrador/seguridad | DONE (1704 pruebas sin fallos; Ruff/formato105/mypy101 correctos; sin Gemini o base privada; reinicio backend pendiente) |
| FUP01 | Ampliacion ADR-041 | Preguntas efimeras sobre informe IA, protegidas por propietario | T28, UI06, AI04 | Integrador | DONE (251 pruebas offline y 15 focales posteriores sin fallos; Ruff/formato y mypy68 limpios; Node y navegador con respuestas simuladas; proveedor real no probado) |
| T32 | M5 | Auditar API OpenAPI y SQL vs referencia | T30 | Auditor | DONE (OpenAPI y ocho operaciones verificadas; Alembic `0003_generic_format`, `alembic check` limpio; discrepancia DIAGNOSIS_REQUIRED corregida posteriormente) |
| T33 | M5 | Instalación local, ejemplos curl y README final | T30, T32 | Documentación | DONE (README, operación, guía raíz y consola alineados; recorrido HTTP de análisis/IA/cuentas/bibliotecas; 1748 pruebas, cobertura96 %, gates limpios) |
| T34 | M5 | Revisión final y gates del DoD | T31–T33 | Orquestador | DONE (1748 pruebas, cobertura96 %, Ruff/formato/mypy limpios, OpenAPI/Alembic/FK verificados; sin bloqueantes técnicos del MVP; AI03/ACC02 siguen como operaciones externas opcionales) |
| EXP01 | Ampliacion ADR-042 | Exportar informes seleccionables en HTML, PDF y CSV desde API y frontal | T34 | Integrador | DONE (endpoint GET protegido; ReportLab PDF; HTML escapado; CSV anti-formula;1762 pruebas y gates globales limpios) |
| CMP01 | Ampliacion ADR-043 | Comparar incidencias entre dos analisis guardados por huella C3, API y frontal | T34, EXP01 | Integrador | DONE (GET compare de solo lectura; 8 casos nuevos HTTP/cuentas; regresion1770 sin fallos; Ruff/formato114/mypy108 limpios; Node y navegador con datos sinteticos) |
| DEMO01 | Presentacion | Script de datos sinteticos de demostracion via API | CMP01 | Integrador | DONE (16 ejecuciones deterministas de 4 apps/formatos; 2 pruebas nuevas; carga real en backend aislado) |
| UI07 | Presentacion | Panel de inicio, graficos SVG, comparacion visual y diagnostico IA en tarjetas | CMP01, DEMO01 | Integrador | DONE (solo frontal, sin cambios de API; npm test/check; navegador con datos de demo y proveedor fake) |
| UI08 | Presentacion | Modo oscuro persistente, microanimaciones, esqueleto de carga y avisos | UI07 | Integrador | DONE (solo frontal; colores claros fijos sustituidos por variables CSS; theme.js probado en Node; navegador claro/oscuro, diagnostico y exportacion) |

## Cierre DEMO01 y UI07 — Datos de demostración y frontal visual

- **Alcance autorizado:** mejoras visuales para la presentación del propietario
  (2026-12-01). Sin cambios de contratos, SQL, migraciones, IA ni base personal.
- **DEMO01:** `tools/seed_demo.py` (y `tools/__init__.py` para tiparlo e
  importarlo en pruebas) genera 16 logs sintéticos deterministas de
  `tienda-pedidos` (Spring Boot), `pasarela-pagos` (JSON Lines), `web-publica`
  (Nginx) y `batch-facturas` (Python) entre el 23 y el 27/11/2026, y los sube por
  la API, con login opcional por consola si hay cuentas. Las incidencias usan
  `pedidoId=` o textos fijos para agruparse con el normalizador actual.
  `test_demo_seed.py` comprueba determinismo, límites, formato detectado, ausencia
  de líneas no interpretadas, timeline, HTTP 5xx y evolución NEW/RESOLVED y
  al alza/a la baja entre la primera y la última ejecución de cada aplicación.
- **UI07:** `public/charts.js` (SVG/HTML sin dependencias, compatible con la CSP),
  pestaña **Panel** por defecto, gráficos en **Estadísticas** (también en
  preview), banner de tendencia y barras antes/ahora en **Comparar** y tarjetas
  del diagnóstico IA con barra de confianza y referencias que abren la incidencia.
  `server.test.js` cubre el recurso, los nuevos elementos y las funciones puras
  `niceMax` y `comparisonTrend`.
- **Verificación:** `pytest` completo **1772 passed**; `ruff check`, `ruff format
  --check` (117 archivos) y `mypy app tests tools` (112 archivos) limpios;
  `npm test` y `npm run check` correctos. Navegador con backend aislado en
  127.0.0.1:8001 (SQLite temporal, cuentas desactivadas, proveedor `fake`) y
  frontal en5175: panel, estadísticas Spring/Nginx, comparación, diagnóstico y
  apertura de incidencia citada. Base temporal eliminada; base personal no tocada.
- **Límites:** el panel usa como máximo los500 análisis más recientes y agrupa
  por nombre de aplicación; la tendencia es una regla simple y explicable, no una
  métrica estadística. Vista móvil no verificada en navegador.
- **UI08 (posterior):** tema claro/oscuro con `public/theme.js` (sin `defer`,
  preferencia del sistema y `localStorage`) y 66 colores claros fijos de
  `app.css` convertidos en variables; microanimaciones, esqueleto del panel y
  avisos breves al guardar, exportar, diagnosticar y eliminar, desactivados con
  `prefers-reduced-motion`. `server.test.js` prueba `theme.js` con preferencia
  guardada, del sistema, valor inválido y almacenamiento bloqueado. Corregido en
  DEMO01 el día de los eventos de `pasarela-pagos` y `web-publica`, que iba un día
  por detrás del nombre del archivo; la prueba lo comprueba ahora.

## Cierre CMP01 — Comparación entre análisis (ADR-043)

- **Alcance autorizado:** primera ampliación propuesta tras el MVP, por petición
  expresa del propietario. Sin cambios de SQL, migraciones, C1-C6, DTOs previos,
  IA ni base personal.
- **Archivos:** nuevo `app/services/comparison.py`; cambios en
  `app/schemas/analyses.py` (DTOs de comparación), `app/api/analyses.py` (ruta),
  `app/api/dependencies.py` (`baseline_id` UUID v4) y
  `app/api/exception_handlers.py` (`query.baseline_id` → `INVALID_ANALYSIS_ID`).
  Frontal: `api.js`, `app.js`, `index.html`, `app.css` (pestaña **Comparar**).
  Pruebas en `test_analyses_api.py`, `test_accounts_api.py` y `server.test.js`.
- **Pruebas verificables:** clasificación de las cinco categorías, orden,
  deltas, IDs de grupo y simetría al invertir; formatos/aplicaciones distintos;
  truncado con resumen completo; mismo ID, UUID inválido/ausente e inexistente;
  aislamiento entre cuentas (404 en ambos sentidos) y ruta protegida sin sesión;
  ausencia de llamadas IA; OpenAPI actualizado. `pytest` completo: **1770
  passed**; `ruff check`, `ruff format --check` (114 archivos) y `mypy app tests`
  (108 archivos) limpios. Frontal: `npm test` y `npm run check` correctos.
- **Navegador:** backend aislado en127.0.0.1:8001 con SQLite temporal migrada a
  0003 y cuentas desactivadas, frontal en5175; dos logs JSON Lines sintéticos de
  la misma aplicación y `spring_boot.log`. Preselección del análisis anterior,
  cinco categorías, deltas, tabla y aviso de formato/aplicación distintos
  verificados. Base temporal eliminada al terminar; base personal no tocada.
- **Límites:** compara grupos persistidos, no eventos; ocurrencias absolutas,
  sin normalizar por volumen; lista de candidatos limitada a los100 análisis más
  recientes; vista móvil no verificada en navegador.

## Cierre ACC02 — Activación local de cuentas

- **Estado previo:** base SQLite en `0003_generic_format`, `AUTH_ENABLED=true`,
  una cuenta activa `admin`,17 análisis y15 sin propietario. No se leyó ni
  solicitó contraseña, cookie o token.
- **Respaldo:** se creó con la API de backup de SQLite mientras el origen podía
  permanecer en uso. Archivo fuera del repositorio:
  `C:\Users\a900971\LogAnalyzerAI_Backups\loganalyzer-antes-acc02-20261118-163927922579.db`.
  `integrity_check=ok`, `foreign_key_check` vacío,1 usuario y17 análisis;
  SHA-256 `2c4df1dfcfa22ca70868e844171180210a70dc83ef0a7cb2102db644ea24ae1a`.
- **Autorización/adopción:** el propietario autorizó expresamente asignar los15
  análisis sin dueño a `admin`. El comando `python -m app.manage_accounts
  --username admin --confirm` informó `Analisis asignados: 15.`
- **Verificación final:**17 análisis totales,0 sin propietario,17 propiedad de
  `admin`; integridad SQLite correcta y ninguna clave foránea inválida. No se
  modificaron estadísticas, grupos, contextos ni diagnósticos.
- **Operación:** la aplicación ya puede exigir sesión privada. La contraseña
  existente se gestiona únicamente mediante el navegador/flujo de cambio de
  contraseña; no se envía al asistente ni se versiona.

## Revalidación AI03 — Gemini real aislado

- **Autorización/alcance (2026-11-18):** una sola petición real al proveedor
  configurado `gemini-3.8-flash`, con el fixture sintético `spring_boot.log`.
  Se usó backend aislado en127.0.0.1:8001 y SQLite temporal migrada a0003.
  OpenAI fallback se anuló solo en ese proceso para que una sola petición externa
  correspondiera exclusivamente a Gemini. No se leyó ni publicó la clave.
- **Resultado remoto:** diagnóstico HTTP503/`AI_PROVIDER_UNAVAILABLE`;
  telemetría segura con `stage=upstream_http`, `upstream_status=503` y
  duración Gemini3668.186ms. No hubo retry, conmutación ni modificación de modelo,
  clave, plazos, código o configuración persistente.
- **Integridad local:** el análisis temporal conservó4 eventos y2 grupos;
  diagnóstico quedó `FAILED` con `AI_PROVIDER_UNAVAILABLE`. Reporte y detalle
  conservaron sus agregados; DELETE devolvió204 y el servidor temporal se detuvo.
  No se tocó la base personal ni se activaron cuentas.
- **Conclusión:** AI03 permanece BLOCKED por disponibilidad externa. El camino
  local, validación C5, estados y atomicidad sí funcionan. Una alternativa de
  modelo o proveedor requiere decisión, autorización de envío/coste y una nueva
  tarea; no se debe repetir automáticamente ante503.

## Cierre T32 y T33 — API, esquema y documentación final

- **T32:** OpenAPI comprobado frente a las ampliaciones vigentes: ocho operaciones
  de análisis, cinco de autenticación, nueve de bibliotecas y preview separada.
  La base local está en `0003_generic_format`; `alembic check` no detecta
  operaciones pendientes y `foreign_key_check` forma parte de las migraciones
  validadas. Se detectó y corrigió una única divergencia documental/de prueba:
  `DIAGNOSIS_REQUIRED: 409`, introducido por FUP01/ADR-041.
- **T33:** se actualizaron README, operación local, guía Windows y README de la
  consola. Se documentaron preparación de `.venv`, migración segura, tres
  procesos, preview, ocho operaciones, fake IA/seguimiento, cuentas y bibliotecas
  sin exponer secretos. Los ejemplos usan IDs sustituidos y bases demostrativas;
  no activan cuentas ni proveedores reales.
- **Pruebas:** regresión Python final de1748 casos correctos y cobertura96 %.
  Ruff check/format y mypy sobre107 archivos limpios. Frontend y consola:
  pruebas Node y comprobaciones de sintaxis correctas; panel verificado en
  escritorio y390 px con gráficos de cobertura/rendimiento y sin desbordamiento.
- **Límites:** T34 sigue TODO. AI03 permanece bloqueada para validación real del
  proveedor y ACC02 para adopción personal de cuentas/historial. La documentación
  no certifica seguridad de producción, anonimización completa, SLA ni cuota.

## Cierre T34 — Gate final M5

### Identidad

- **TASK-ID / hito:** T34 / cierre M5.
- **Alcance autorizado:** revisión final read-only del MVP, DoD, contratos,
  OpenAPI, SQL, seguridad, documentación, frontend y consola. Sin proveedores
  reales, adopción de cuentas, cambios sobre bases ajenas ni publicación GitHub.
- **Base:** `73eabcb` de `main`; cambios locales de documentación y panel visual
  todavía pendientes de commit al cierre.
- **Archivos modificados durante T34:** solo documentación de estado, además de
  los cambios previos de T33 ya revisados. No se modifica producción Python.

### Contrato y decisiones

- C1–C6 conservados; FMT01, ADR-027, ADR-038 y ADR-041 aplicados según su alcance.
- Las siete operaciones históricas más follow-up ADR-041 aparecen en OpenAPI.
  Se verifican además cinco rutas de autenticación, nueve de bibliotecas y preview.
- SQL: `0003_generic_format (head)`, `alembic check` sin operaciones pendientes,
  once tablas de negocio más `alembic_version`, `PRAGMA foreign_key_check` vacío.

### Pruebas verificables

| Comando real ejecutado | Resultado |
|---|---|
| `pytest tests -q` |1748 correctas;1 aviso previo Starlette/httpx |
| `ruff check .` / `ruff format --check .` | Limpio;112 archivos formateados |
| `mypy` |107 archivos sin errores |
| `npm test` / `npm run check` en frontend | Correctos |
| `npm test` / `npm run check` en consola | Correctos |
| Cobertura `pytest --cov=app` |96 %;3617/3766 líneas |
| `alembic current` / `alembic check` | Head0003 y sin desviaciones |
| OpenAPI generado en memoria |16 rutas;8 operaciones de análisis por ADR vigente |
| Escaneo Git de secretos | Sin credenciales reconocibles fuera de fixtures sintéticas |

No se ejecutó IA real ni se adoptó la base personal: requieren autorización y no
forman parte de la certificación offline/final local.

### Revisión de seguridad

- Los tests usan fake/transportes interceptados y SQLite temporal.
- No se almacenan logs o Markdown originales; las salidas persistidas pasan por
  saneado heurístico, que no equivale a anonimización.
- Los cuatro hallazgos T31 están remediados por SEC01; no se realiza un pentest,
  ni una certificación de red, retención o despliegue público.
- `pytest-cov` es la única dependencia de desarrollo nueva y está justificada
  por la consola de calidad.

### Resultado

- **Qué funciona:** ingestión, cinco formatos, estadísticas/agrupación,
  persistencia/cascada, ocho operaciones de análisis, frontend, diagnóstico
  explícito offline, cuentas/bibliotecas opcionales y consola gráfica.
- **Qué falta / riesgos:** AI03 necesita comprobar disponibilidad/modelo real;
  ACC02 necesita una decisión separada para activar cuentas y adoptar historial.
  Persisten los límites de saneado, salida IA, retención del proveedor, IN_PROGRESS
  huérfano y Node12.22 histórico sin soporte.
- **Recomendación:** cerrar M5 como MVP local verificado. Versionar los cambios
  recientes, y resolver AI03/ACC02 únicamente en tareas separadas y autorizadas.

## Cierre AI04 - Respaldo OpenAI Opcional (ADR-039)

- **Autorizacion/alcance:** el propietario confirma «implementalo» tras recomendar respaldo optativo OpenAI ante fallos Gemini. Mantener Gemini primario y OpenAI solo secundario. Sin cambio a `AI_PROVIDER=openai`, sin llamadas reales, claves/modelos o `.env` privado. Sin commits, ramas, push, staging o subagentes.
- **Implementacion:** nuevo `app/ai/openai.py` usa HTTPS fijo Chat Completions, API key solo en Authorization, modelo explicito, mensajes T25, JSON Schema C5 estricto, herramientas vacias/none, `store=false`, limite de prompt/respuesta, timeout, sin retries/redirects/proxies heredados. `AI_FALLBACK_PROVIDER=disabled|openai`, `AI_FALLBACK_API_KEY` y `AI_FALLBACK_MODEL` independientes; fallback lazy y solo cuando `AI_PROVIDER=gemini`. Si está activo, cada adaptador recibe hasta45% del timeout global, dejando10% para overhead.
- **Politica:** un solo intento OpenAI tras Gemini HTTP408/429/5xx, error de transporte o timeout propio de la fase Gemini. Nunca ante401/403/404 u otros4xx, error de configuracion o respuesta/C5 invalida. Timeout global T27 sigue siendo corte duro y no inicia otro envio. El failover puede incurrir en coste y enviar las mismas evidencias/contexto saneados a otro proveedor. Proveedor/modelo exitosos quedan registrados; cache evita invocaciones posteriores. Si Gemini funciona, la configuracion incompleta de OpenAI no lo bloquea.
- **Archivos modificados:** `app/ai/openai.py`, `app/ai/providers.py`, `app/ai/contracts.py`, `app/ai/http.py`, `app/core/config.py`; `tests/integration/test_openai_fallback.py` nuevo y ajustes en `tests/integration/test_analyses_api.py`, `tests/unit/test_config.py`, `tests/conftest.py`. Documentacion/example: DECISION_LOG, ARCHITECTURE, CONTRACT_FREEZE, SECURITY_AI, CONFIGURATION_SPEC, LOCAL_SETUP_AND_RUN, ROADMAP, README, TASK_BOARD y `.env.example`. Sin cambios de rutas/DTOs/SQL/migraciones/frontend/dependencias.
- **Pruebas focales:** 4 pruebas directas de timeout por fase/global, ventanas de timeout y metadata/cache pasan; suite configuracion, Gemini, OpenAI, T27 y API:358 passed,0 fallos/errores/omitidos. Transporte HTTP interceptado, DNS bloqueado, claves inventadas y SQLite temporal.
- **Regresion/gates:** `python -m pytest tests -q --tb=short --color=no --junitxml=.../loganalyzer-ai04-timeout-full.xml`:1730 pruebas,0 fallos/errores/omitidos,121.347s confirmado por JUnit. `python -m ruff check .` pasa; `python -m ruff format --check .`:107 archivos; `python -m mypy`:103 archivos correctos. Sin llamada a Google/OpenAI.
- **Limites/operacion:** fallback no se habilita automaticamente ni se cambia el `.env` privado. Configurar `AI_PROVIDER=gemini`, `AI_FALLBACK_PROVIDER=openai`, `AI_FALLBACK_MODEL` compatible y `AI_FALLBACK_API_KEY` en el entorno privado; revisar permisos, datos, cuota y costes de ambos proveedores y reiniciar el backend. Disponibilidad/compatibilidad reales, retencion y mayor fiabilidad no se garantizan. El proceso existente no carga codigo nuevo hasta reiniciarse; no se reiniciaron servidores ni se consulto historial.
- **Siguientes tareas:** AI03 sigue BLOCKED hasta una verificacion real autorizada; no se hizo generacion. T32/T33 pendientes y M5/T34 no aprobado; ACC02 permanece BLOCKED. La nueva clave nunca debe enviarse al chat.

## Cierre AI05 - Allowlist De Referencias En El Prompt (ADR-040)

- **Autorizacion/alcance:** el propietario pide corregir el HTTP502 `AI_INVALID_RESPONSE`. Se revisaron solo estado/error visible, logs HTTP sin contenido y código; no se leyó el análisis ni se repitió la llamada. El error común no permite afirmar si fue rechazo de envoltura, refusal o referencia C5.
- **Cambio:** prompt v1.1 añade `untrusted_data.selection.allowed_group_ids` desde los grupos efectivamente preparados y pide al modelo copiar únicamente esos UUID exactos. C5 continúa validando las referencias y rechazando las ajenas; no se relajan esquemas, validadores o mensajes. Aplica igual a Gemini y OpenAI. Sin API/DTO/SQL/rutas nuevas.
- **Prueba focal:** test del prompt más transporte OpenAI y Gemini interceptados:14 passed,0 fallos; lista exacta de IDs, instrucciones confiables y request preparado. No se usaron claves reales, datos privados o red.
- **Regresion/gates:** `python -m pytest tests -q --tb=short --color=no --junitxml=.../loganalyzer-ai05-prompt-full.xml`:1730 pruebas,0 fallos/errores/omitidos,132.806s JUnit confirmado. Ruff check . limpio, Ruff format --check107, mypy103 correctos. Aviso previo Starlette/httpx.
- **Limite/resultado:** el refuerzo reduce la ambigüedad sobre IDs permitidos, pero no demuestra que esa fuera la causa del 502 y no obliga a un LLM a obedecer. Una salida inválida sigue rechazándose de forma segura; no se probó proveedor real ni se hizo retry. Backend debe reiniciarse para cargar prompt1.1; no se reinició tras AI05. Las claves compartidas anteriormente requieren rotación antes de cualquier nuevo envío.
- **Continuidad:** AI03 sigue BLOCKED; OpenAI fallback continúa opt-in y puede generar cargo. T32/T33 pendientes, M5/T34 no aprobado y ACC02 BLOCKED. No reintentar sin credenciales rotadas y autorización para llamada real.

## Cierre AI06 - Telemetria Segura De Proveedores

- **Alcance:** a peticion del propietario, registrar el resultado operativo de cada intento Gemini/OpenAI para diagnosticar fallos sin almacenar datos del análisis. No reintentar llamadas ni habilitar trazas de cuerpos HTTP.
- **Implementacion:** nuevo `app/ai/telemetry.py` emite inicio/fin, `call_id` UUID aleatorio, proveedor/modelo, duracion, resultado, codigo C5, etapa y estado HTTP. El call_id se comparte entre Gemini primario, evento de failover, OpenAI secundario y resumen T27. Timeouts locales se distinguen de upstream HTTP y de validacion C5; `upstream_status=200` con `stage=c5_validation` identifica respuesta recibida pero rechazada por C5.
- **Privacidad:** no registra prompts, respuesta cruda, logs/contexto, nombres/IDs de análisis, claves, URLs completas ni cuerpos remotos. Solo codigos/etapas allowlist del servidor, proveedor y modelo configurados. Test caplog confirma que marcadores sintéticos de respuesta/contexto/clave no aparecen.
- **Archivos modificados:** `app/ai/telemetry.py` nuevo; contracts/http/Gemini/OpenAI/providers y `services/diagnosis.py`; tests de OpenAI/Gemini y `tests/integration/test_openai_fallback.py`; documentación `LOCAL_SETUP_AND_RUN.md`, `SECURITY_AI.md` y guía raíz de arranque. Sin nuevas rutas/DTOs/SQL/dependencias.
- **Pruebas focales:** tests de logging de OpenAI y Gemini, HTTP status, respuesta C5 inválida, correlación fallback y resumen T27:22 casos correctos. Suite focal combinada de adaptadores/servicio/API:312 passed,0 fallos/errores/omitidos.
- **Regresion/gates:** `python -m pytest tests -q --tb=short --color=no --junitxml=.../loganalyzer-ai-logs-full.xml`:1731 pruebas,0 fallos/errores/omitidos,200.331s confirmado por JUnit. Ruff check . limpio, Ruff format --check108 y mypy104 correctos. Aviso previo Starlette/httpx.
- **Operacion:** los eventos aparecen en la terminal backend con `APP_LOG_LEVEL=INFO`; buscar `ai_provider_call_started`, `ai_provider_call_failed`, `ai_fallback_selected` y `ai_diagnosis_finished`, correlacionando `call_id`. Reiniciar el backend que esté en uso para cargar telemetría; no se detuvo un proceso de propiedad incierta ni se hicieron llamadas reales. Claves expuestas anteriormente siguen pendientes de rotacion antes de otra prueba.
- **Limite:** se ve el resultado/etapa segura, no el texto que devolvió el modelo. Si vuelve un `AI_INVALID_RESPONSE`, estado upstream200 y etapa `provider_envelope`/`c5_validation` ayudan a clasificarlo; C5 se mantiene estricto.

## Cierre SEC01 - Correccion De Los Cuatro Hallazgos

- **Identidad y autorizacion:** SEC01 / endurecimiento M5, 2026-11-11, solicitud expresa de arreglar los cuatro hallazgos T31. ADR-038; reglas de entrada/privacidad RB-001..007/RB-037..044 y API-05. Sin ramas, commits, push, staging, subagentes ni baseline de commit util; cambios previos del propietario conservados.
- **Produccion modificada:** app/security/sanitization.py (version1.1, Google/etiquetas/URL key), app/core/config.py (ALLOWED_HOSTS), app/api/exception_handlers.py (Host previo a rutas), app/api/accounts.py (Origin comun sin cuentas y duplicados con cuentas), app/core/logging.py (access log sin query/fragmento, detalle HTTP silenciado).
- **Tests modificados:** tests/conftest.py; unit/test_sanitization.py, test_config.py y test_ai_diagnosis.py; integration/test_error_envelope.py, test_analyses_api.py, test_accounts_api.py y test_preview.py. Reutilizados hogares/fixtures existentes, sin archivos nuevos. testserver permitido solo en tests; una prueba con Settings independiente usa base_url loopback. La entrada legacy1.0 de evidencia se conserva y se exige copia preparada1.1.
- **Documentacion y ejemplo:** este tablero, README, ROADMAP, SECURITY_AI, AUDITORIA_T31_SEGURIDAD_PRIVACIDAD, CONFIGURATION_SPEC, DECISION_LOG, CONTRACT_FREEZE y .env.example sin claves. Sin archivos ajenos al alcance, dependencias, esquema, migraciones, frontal o configuracion privada.
- **Politica:** Host desconocido/invalido/duplicado422 antes de rutas, sin eco; IPv4/IPv6 y puertos validos permitidos. Escrituras sin cuentas con Origin ajeno/null/duplicado422 antes de efectos, incluidos cache/force y DELETE. Sin Origin funciona CLI local; origen propio/frontal permitido. Con cuentas sigue403/CSRF y aislamiento de propietario. No cambia C1-C6, DTOs, huellas, SQL o las siete operaciones ni se amplia CORS.
- **Regresiones focales:**170 unitarios de saneado;63 de Host/configuracion/arranque;11 HTTP nuevos (3 Google preview/SQL/prompt,3 origenes adversos,3 accesos locales,1 duplicado Origin,1 Host sin guardar);43 configuracion/logging;108 IA/cuentas/preview. Reproducciones con fake y SQLite temporal, DNS/transportes externos bloqueados en la bateria HTTP. No enviar el marcador inventado a Google ni seguir URLs de datos.
- **Prueba final reproducible:** `python -m pytest tests -q --tb=short --color=no --junitxml=.../loganalyzer-sec01-full.xml`:1704 pruebas,0 fallos/errores/omitidos; JUnit117.019s confirmado. `python -m ruff check .` pasa; `python -m ruff format --check .`:105 archivos; `python -m mypy`:101 archivos sin errores. Comprobacion aislada confirma filtro tras Config de Uvicorn, sin arrancar servidor/base. Aviso previo Starlette/httpx conservado.
- **Aprendizaje Python:** un dependency de FastAPI permite comprobar origen antes de llamar al servicio; getlist detecta encabezados duplicados que get oculta. Un filtro logging transforma los argumentos estructurados antes de AccessFormatter, no solo el cuerpo de errores HTTP. Las pruebas conservan una entrada historica1.0 para verificar que la copia de IA usa el saneador actual.
- **Resultado y limites:** S01-S04 corregidos en codigo; no equivale a pentest, DNS rebinding real probado, anonimato, seguridad de red o generacion Gemini disponible. Sin nueva prueba navegador/Node por no cambiar frontal. No se toca historial, backup, clave/modelo/plazos, cuentas/propietarios o procesos; no saneado retroactivo. Reiniciar backend existente para cargar cambios. T32/T33 siguen TODO, M5/T34 no aprobados; AI03/ACC02 bloqueadas.
- **Recomendacion:** revision del propietario para continuar T32 (API/SQL) y T33 (documentacion final); no iniciadas automaticamente. La auditoria T31 siguiente se conserva como evidencia historica previa a SEC01.

## Cierre T31 - Auditoria Con Hallazgos Abiertos

- **Informe y traspaso:** [Auditoria T31](../06-seguridad/AUDITORIA_T31_SEGURIDAD_PRIVACIDAD.md), 2026-11-11. Alcance read-only del codigo, reproducciones sinteticas fuera del repositorio y documentacion; no se edita el test API modificado por el propietario ni produccion/configuracion/base personal.
- **Hallazgos abiertos:** S01 alta, patron de clave Google conservado en SQLite temporal y prompt preparado; S02 alta condicionada, Host ajeno aceptado en modo sin cuentas, riesgo de DNS rebinding sin cadena real de navegador probada; S03 media, POST simple con Origin ajeno ejecuta fake aunque CORS oculte respuesta; S04 media, query conservada en access log Uvicorn. No se afirmo ni realizo un envio de secretos a Google.
- **Evidencia ejecutada:**635 pruebas existentes de entradas, saneado, cuentas, ingestion, diagnostico y adversarios pasan,0 fallos/errores/omitidos; JUnit TEMP/loganalyzer-t31-security.xml,60.239s. Script Node del frontal correcto; reproducciones con fake y SQLite temporal, sin red real del backend ni datos privados. El servidor efimero Node usa solo loopback. Script temporal eliminado; sin nuevas pruebas permanentes o dependencias.
- **Dictamen:** T31 DONE significa auditoria entregada, no seguridad aprobada. Corregir S01-S04 en alcance autorizado y verificar regresiones; S01/S02 prioritarias antes del gate final. T34/M5 no cerrados ni aprobados. T32/T33 disponibles pero no iniciadas; AI03 y ACC02 siguen bloqueadas. Sin commits/push/subagentes ni cambios de los servidores activos.

Este cierre actualiza las menciones historicas a T31 pendiente sin convertir los resultados de tests en ausencia de vulnerabilidades.

## Cierre T30 - E2E Multiformato Offline

### Identidad T30

- **TASK-ID / hito y alcance autorizado:** T30 / M5, iniciada y reanudada por el propietario el 2026-11-11. Verificar fixtures sinteticas de los cuatro perfiles y GENERIC mediante las siete operaciones HTTP; no iniciar T31-T34.
- **Branch/worktree/base commit:** sin ramas, commits, push ni subagentes; se conservan los cambios anteriores del propietario.
- **Archivos modificados:** tests/integration/test_analyses_api.py; este tablero, TEST_DATA_MATRIX, ROADMAP y README. Sin archivos nuevos ni cambios de produccion.
- **Archivos fuera de alcance tocados:** ninguno. Sin configuracion privada, servidores, esquema, migracion o historial personal.

### Contrato Y Decisiones

- **RB/CU/API/ADR:** recorrido de subida, consulta, diagnostico y borrado; RB-001..044, invariantes deterministas y contrato API-05/cache de diagnostico. C1-C6 y las siete rutas de analisis se respetan; GENERIC sigue ADR-037 y las cuentas no se activan.
- **Supuestos nuevos / cambios de contrato propuestos:** ninguno. Se reutilizan las fixtures de tests, cliente HTTP y SQLite temporal migrado existentes; el proveedor fake se cuenta y los transportes externos/DNS estan bloqueados.
- **Matriz positiva:** cinco fixtures por AUTO/explicito:10 casos, cada uno con dos recorridos completos sin/con Markdown. Oraculos exactos de lineas, eventos, niveles, grupos y advertencias; comparacion de todas las estadisticas y grupos/huellas/muestras salvo UUID. Contexto solo modifica su presencia, saneado e interpretacion; no los hechos.
- **Diagnostico y consultas:** ningun proveedor en subida/GET/DELETE; una generacion fake por recorrido, used_context correcto, referencias a grupos propios, cache sin segunda llamada, informe coherente y hechos intactos. GENERIC produce evidencia insuficiente, cero grupos, UNKNOWN y fechas/timeline ausentes; no demuestra ausencia de errores.
- **Matriz negativa:** cuatro selecciones explicitas incompatibles y AUTO ambiguo, cada uno sin/con Markdown:10 casos. HTTP422/FORMAT_MISMATCH o AMBIGUOUS_LOG_FORMAT, request_id coherente, sin Location ni filas en ninguna tabla; proveedor prohibido.
- **Borrado y saneado:** DELETE204 sin cuerpo, consultas posteriores404, historial vacio y todas las tablas temporales vacias, incluidas ramas de contexto/diagnostico. Secreto ficticio ausente de resultado, informe y tablas.

### Pruebas Verificables

Comandos con el Python del entorno, desde la raiz del backend o con rutas absolutas equivalentes. Los JUnit se escriben en TEMP; no contienen datos personales.

| Comando real ejecutado | Resultado | Observaciones |
| --- | --- | --- |
| `python -m pytest tests/integration/test_analyses_api.py -q --tb=short --color=no --junitxml=.../loganalyzer-t30-api.xml` | 153 pruebas,0 fallos/errores/omitidos;52.832s | Suite HTTP completa tras formato; resultado JUnit confirmado |
| `python -m pytest tests/integration/test_analyses_api.py -q -k multiformat_e2e --tb=short --color=no --junitxml=.../loganalyzer-t30-final.xml` | 20 pruebas,0 fallos/errores/omitidos;12.862s | Posterior al ultimo ajuste de tipado; JUnit confirmado |
| `python -m ruff check tests/integration/test_analyses_api.py` | All checks passed | Ultimo cambio incluido |
| `python -m ruff format --check tests/integration/test_analyses_api.py` | 1 file already formatted | Sin reescritura ajena |
| `python -m mypy --config-file pyproject.toml tests/integration/test_analyses_api.py` | Success,1 source file | Mismo chequeo ejecutado mediante mypy.api desde la raiz |

- **Ajustes de pruebas, no de produccion:** severidad CRITICAL, fechas locales Python con UNZONED_TIMESTAMPS y avisos de saneado segun datos retenidos; el Markdown secreto produce REDACTION_APPLIED, las IP originales Nginx no lo exigen por si solas. El anexo fija422 para formato incompatible/ambiguo. Mypy exige comprobar por separado las tuplas vacias de hipotesis y recomendaciones.
- **No probado / por que:** no se repite la regresion global de1636 de FMT01 ni se afirma un nuevo resultado de ella; no hay cambios de produccion y se valida la suite HTTP afectada completa. Sin prueba de navegador, nuevo smoke remoto, otros sistemas/Python3.11 o proveedor real. Aviso previo Starlette/httpx conservado sin cambiar dependencias.

### Revision De Seguridad

- Solo fixtures sinteticas existentes y contexto ficticio en memoria; sin originales privados, secretos reales, configuracion externa o nuevas dependencias. SQL y migraciones exclusivamente sobre bases temporales de pytest; ninguna llamada a Google ni ejecucion de contenido de log/Markdown. Las recomendaciones siguen siendo texto.

### Resultado T30

- **Funciona:** recorrido multiformato completo offline con oraculos, contexto invariante, diagnostico fake/cache, errores atomicos y borrado en cascada. T30 DONE; M5 no queda cerrado.
- **Falta / riesgos:** T31 seguridad/privacidad, T32 OpenAPI/SQL, T33 documentacion final y T34 gate final. AI03 sigue bloqueada por la ultima disponibilidad remota comprobada; ACC02 sigue bloqueada para activar cuentas/asignar historial. Saneado heuristico y salida IA no confiable siguen siendo limitaciones.
- **Reproduccion / aprendizaje Python:** ejecutar el filtro multiformat_e2e sin servidores ni claves. pytest parametriza una misma comprobacion sobre distintas fixtures; los DTOs Pydantic validan respuestas, y se excluye solo el UUID del grupo al comparar hechos, sin ignorar huellas ni muestras.
- **Recomendacion:** revision del propietario para continuar T31/T32/T33, sin iniciarlas automaticamente ni realizar commits.

Este cierre actualiza las menciones historicas siguientes a T30 pendiente; no elimina la evidencia de entregas anteriores.

## Cierre FMT01 - AUTO Y Texto Generico (ADR-037)

- **Autorizacion:** el propietario confirma aceptar otros formatos mediante texto generico sin inferencias y, por separado, detener nuestra API, crear copia verificada y migrar la base local. No autoriza activar cuentas, usuarios, asignacion de historial, Gemini ni guardar de nuevo el log privado. T30 sigue TODO; AI03 aplazada; ACC02 bloqueada para la activacion restante.
- **Implementacion:** AUTO analiza todo el archivo admitido y mide cobertura desde el primer evento de cada perfil, sin penalizar preambulo; ambiguedad y seleccion explicita sin fallback se conservan. GENERIC solo como fallback/seleccion explicita, UNKNOWN por linea no vacia y sin fecha/origen/atributos inferidos. Advertencia GENERIC_LOG_FORMAT, estado con advertencias y version de parser1.1.0; frontend incorpora selector/filtro y mensaje de incidencias no clasificadas. Sin nuevas dependencias, rutas o retencion de originales.
- **Migracion0003:** conserva datos, owner_id, indices y relaciones, con FK activas y transaccion explicita. Upgrade/downgrade y SQL offline ejecutado en memoria; seis casos focales incluyen propietarios y bloqueo de downgrade si existen GENERIC. El primer intento descubrio incompatibilidad de la referencia owner_id reconstruida con downgrade0002; se conserva REFERENCES inline. La primera regresion detecto una expectativa de revision antigua y falta de SQL offline, ambas corregidas sin debilitar tests.
- **Pruebas reales:** regresion final `pytest tests -q --tb=short --junitxml=.../loganalyzer-fmt01-regression-final.xml`:1636 tests,0 fallos/errores/omitidos,148.015s, confirmado con Select-Xml. Ruff check limpio, Ruff format --check105 archivos y mypy105 sin errores; Node test/server.test.js correcto. Avisos Markdown y Starlette/httpx anteriores conservados. No subagentes, commits, ramas, push ni cambios de configuracion privada.
- **Operacion autorizada:** API detenida, copia fuera del repositorio `loganalyzer-antes-fmt01-20261110-161434.db` verificada, base0001 ->0003. Huellas comparadas sobre todas las filas/columnas anteriores antes del commit, integrity_check/fk_check correctos y sin nuevos usuarios/propietarios. AUTH_ENABLED sigue false. API8000 reiniciada, plazoIA250s conservado; frontal5173 mantenido. Sin consultas para diagnosticar contenido personal ni nuevas escrituras de analisis.
- **Navegador:** texto sintetico desconocido AUTO200/GENERIC/2UNKNOWN y advertencia visible; HTML no interpretado y estado de incidencias no clasificadas. Sin desbordamiento de documento a390 y escritorio. Log original privado AUTO200/SPRING_BOOT/6ERROR, solo previsualizado, no enviado a IA ni copiado a fixtures/documentos. Pagina del propietario queda con su archivo en AUTO.
- **Limites:** solo texto UTF-8/BOM no vacio, extensiones .log/.txt/.jsonl y hasta2MiB. GENERIC acepta texto, no interpreta toda gramatica ni demuestra ausencia de errores; sus mensajes no se conservan tras guardar y no llegan automaticamente al diagnostico IA. En Python, el enum amplía valores validados compartidos y el parser conserva UNKNOWN/None cuando no hay evidencia.

## Seguimiento IA03 Y T29

- **Revision AI03 autorizada (2026-11-10):** ultimo fallo de la pagina corresponde a Google HTTP503, no al timeout local. Una unica generacion con el adaptador real, datos sinteticos sin incidencias/contexto, configuracion actual y transporte instrumentado devuelve503/UNAVAILABLE en3.246s; el mensaje remoto se clasifica como ALTA_DEMANDA sin publicar cuerpo ni clave. Catalogo autenticado200 confirma modelo configurado y lista alternativas, pero no garantiza su disponibilidad real.
- **Alternativa autorizada condicionalmente:** el propietario permite una unica prueba gemini-2.5-flash y cambio/reinicio solo si valida C5. Esa prueba devuelve404/NOT_FOUND en0.535s, sin motivo mas preciso confirmado. No se cambia AI_MODEL, clave, plazos, codigo de produccion ni servidor. Total2 generaciones sinteticas autorizadas en esta revision, sin log real, consulta/guardado de analisis, reintentos ni nuevas solicitudes posteriores. AI03 sigue bloqueada por disponibilidad externa; no se afirma que otro modelo funcione.
- **Historico de IA03 antes de esta revision:** por indicacion del propietario se dejo pendiente la generacion real de Gemini. Google habia respondido503 en generateContent y200 en metadatos, sin causa mas precisa acreditada entonces. Las dos pruebas sinteticas de la revision anterior sustituyen esa incertidumbre por la clasificacion ALTA_DEMANDA para el modelo configurado, sin acreditar una generacion satisfactoria. No se hacen nuevas llamadas ni cambios de modelo/configuracion de forma automatica para continuar el plan.
- **T29 completada offline:** logs y contexto adversos permanecen como datos; no se habilitan herramientas ni cambian hechos deterministicos y las referencias se limitan a grupos enviados del analisis. Fake/HTTP interceptado y SQLite temporal, sin garantia sobre resistencia semantica de un modelo real. ACC02 sigue BLOCKED; servidores locales y cambios previos del propietario se conservan. Siguiente tarea disponible: T30.

## Cierre T29 - Ataques Integrados Offline

- **Alcance y contratos:** RB-037..044 y reglas IA/API-05; no cambia C5, DTOs, SQL, auth, saneador, prompt ni adaptador de produccion. Solo tests/integration/test_analyses_api.py y test_gemini_provider.py, mas este tablero, matriz, seguridad, roadmap y README. Sin archivos nuevos, dependencias, secretos, configuracion privada, llamadas externas, datos personales, commits, ramas, push o subagentes.
- **Ataques de entrada:**9 casos combinan log/contexto/ambos con roles falsos, intento de romper el JSON y enlace de exfiltracion sintetico. Subida y consultas no invocan proveedor; el POST envia instrucciones fijas separadas de untrusted_data, herramientas vacias/NONE y datos saneados. Se comprueba ausencia de password/Bearer sinteticos y clave de prueba en cuerpo, todas las tablas temporales, respuesta y logs; la clave solo sirve como cabecera del transporte interceptado. Hechos/grupos inmutables, reporte/cache coherentes, sin segundo envio.
- **Referencias adversas:**12 casos, hipotesis y recomendaciones con grupo real de otro analisis, grupo del mismo analisis omitido de la seleccion, UUID de analisis/muestra, duplicados y mezcla valida/ajena. HTTP502/AI_INVALID_RESPONSE seguro, FAILED sin resultado persistido, sin eco del UUID ajeno ni alteracion de ninguno de los dos snapshots. DNS y transportes externos prohibidos por la fixture existente.
- **Ajuste local de pruebas:** el primer intento revelo asyncio.run anidado al preparar la respuesta fake dentro del handler; se preparo antes de la llamada, sin modificar produccion. La suite M4 detecto despues4 expectativas antiguas de timeout30 frente al default250 editado por el propietario; se conserva produccion y se parametriza explicitamente30/90/250 en el test nominal,12 casos en lugar de4 (8 netos). No se elimina ni debilita la verificacion de mapeo connect/read/write/pool.
- **Evidencia ejecutada:** pytest del archivo API con filtro prompt_injection_remains_untrusted_data/adversarial_group_references:21 passed,111 deselected,9.94s. Adaptador con filtro sends_prepared_evidence:12 passed,72 deselected,1.39s. Suite M4 final API/diagnosis/Gemini/unit_ai/C5:340 passed,57.87s; JUnit loganalyzer-t29-m4-final.xml en TEMP. Ruff check pasa, format --check confirma2 archivos y mypy estricto2 archivos sin errores; editor2 archivos limpio. Advertencia previa Starlette/httpx, sin cambios de dependencias para silenciarla.
- **Limites y continuidad:** no se repite la regresion completa del proyecto ni se declara un resultado nuevo de ella. Gate M4 offline cubierto; no certifica precision, seguridad semantica, cuota, disponibilidad o retencion de un proveedor real. AI03 sigue aplazada por503 externo; ACC02 sigue bloqueada por autorizacion. T30 queda desbloqueada, aun TODO. Las recomendaciones son texto, no acciones ejecutadas. En Python, asyncio.run crea su propio bucle: la respuesta fake se prepara fuera del handler que ya ejecuta la API asincrona.

## Cierre UI06 - Diagnostico IA Desde El Frontal (ADR-036)

- **Verificacion UI06-R1 y limite remoto:** GET del recurso api.js servido en5173 confirma el nuevo plazo. Editor del cliente/test y README/guia limpios; tablero mantiene solo avisos de tabla previos. El propietario autorizo expresamente una unica generacion sintetica: se lanzo fuera de la API/persistencia con la fixture existente sin incidencias/contexto, configuracion actual y transporte HTTPX instrumentado sin retries. La salida capturada confirma el inicio, pero no contiene resultado/estado HTTP/tiempo final; una comprobacion posterior no encontro el proceso de prueba activo. No se afirma exito ni timeout remoto, no se repite la llamada y no se consultan datos personales. Queda sin verificar la respuesta de generacion; no se cierra T29 ni se inicia ACC02.
- **Seguimiento UI06-R1:** propietario confirma el aviso de cliente «La solicitud ha superado los120 segundos» despues de ampliar el backend a250. public/api.js amplia solo diagnose a300000ms y test/server.test.js comprueba el nuevo plazo; script Node pasa. README frontal y guia operativa actualizados. No se cambian otros timeouts, retries, estados, persistencia, contratos o ajustes privados; los cambios anteriores del propietario en config.py/gemini.py se conservan. Basta recargar el frontal. Esto elimina el corte del cliente, no acredita por si solo latencia o funcionamiento de una generacion remota.
- **Alcance autorizado:** conectar la interfaz al POST diagnose existente. Cinco archivos del frontal: public/api.js, app.js, index.html, app.css, test/server.test.js; README frontal/backend, guia de operacion local, ADR-036 y este tablero. Backend Python, contratos C1-C6/API-05, SQL, cuentas y CORS sin cambios. No T29, migracion/adopcion/activacion ACC02, secreto/cuenta/modelo real, commits/push/subagentes o dependencias nuevas.
- **Comportamiento:** boton solo en analisis guardados, confirmacion de envio/coste y cancelacion sin solicitud. Resultado en Informe y JSON; COMPLETED se abre sin generar, regeneracion confirmada force=true, FAILED reintentable explicitamente y409/en curso protegidos. Espera sin doble envio y borrado bloqueado en detalle; actualizacion por GET para resultado sin confirmar tras error de red/timeout del cliente. Ninguna IA al guardar, abrir, preview o GET. Salida como texto y respuestas tardias descartadas por revision de seleccion/cuenta.
- **Pruebas ejecutadas:** npm.cmd test sin salida verificable del envoltorio; script equivalente `node test/server.test.js` verificado directamente antes/despues de integrar controles y tras ajuste final de limpieza de aviso. Recursos/config/CSP/aislamiento y cliente pasan; forcefalse/true, POST sin cuerpo, errores503/502/504/409 sin retries, CSRF/credenciales y timeout120000ms. `node --check public/app.js` y `node --check public/api.js` sin errores; editor5 archivos sin errores. Sin suite Python repetida al no cambiar backend.
- **Navegador simulado:** todos los endpoints de API interceptados con fixtures sinteticas. Abrir/cancelar no POST, confirmacion exactamente unPOSTforcefalse sin cuerpo, ver guardado no POST y regenerar exactamente unPOSTforcetrue. Espera bloquea accion/borrado y respuesta tras Nuevo analisis no contamina el espacio. Cuatro fallos IA y conflicto409 muestran referencia, retiran resultado viejo y mantienen contadores. Red abortada =>sin confirmar/accion bloqueada; GET de informe recupera COMPLETED y limpia aviso. Solo texto ante img/onerror sintetico, sin elementos ejecutados.
- **Visual y limites:** documento/dialogo sin desbordamientos a320/390/1280; capturas escritorio y movil390. Navegador integrado en segundo plano exigio clic DOM y polling de estado100ms para la verificacion; esto no es polling de la aplicacion. Interceptores de pruebas no hacen llamadas al backend/Google ni usan datos personales. No se verifico envio real, modelo/cuota/coste, logout durante la solicitud o guardado nativo del archivo descargado; revision de cuenta y session/CSRF existentes se reutilizan.
- **Operacion:** frontal5173 ya sirve los recursos sin reinicio, Cache-Control no-store; basta recargar. Backend8000 conservado. Clave/modelo permanecen solo en backend y deben estar configurados privadamente para una llamada real; no se leen ni exponen. T29 y ACC02 siguen TODO/BLOCKED. En JavaScript, las revisiones funcionan como una identidad del contexto: una promesa terminada no debe pintar sobre una seleccion o cuenta nueva.

## Cierre UI05-R1 - Inicio De Sesion Sin Cuentas (ADR-035)

- **Aviso y causa:** el frontal mostraba "Conexion no disponible" aunque ambos servidores estaban activos. GET /api/v1/auth/session devolvia200 sin Access-Control-Allow-Credentials con AUTH_ENABLED=false; el navegador rechazaba credentials=include del bootstrap. No era un fallo de Gemini, SQLite o puertos.
- **Cambio acotado:** app/api/accounts.py anade esa cabecera solo al GET de sesion sin cuentas y para Origin en FRONTEND_ORIGINS. tests/integration/test_accounts_api.py incorpora3 casos para origen autorizado, ajeno y ausente, sin cookie ni archivo SQLite creado; preview conserva su rechazo422 ajeno y su politica sin credenciales. C1-C6, siete operaciones de negocio, DTOs, SQL, auth activa, CSRF, configuracion privada y frontal sin cambios. Contrato de cuentas ADR-027; decision ADR-035 y regla operativa en CONFIGURATION_SPEC.
- **Pruebas reales:** primera ejecucion reproduce la cabecera ausente; se ajusta el oraculo negativo al422 existente de preview sin modificar ese endpoint. `pytest tests/integration/test_accounts_api.py -q -k disabled_session_bootstrap`:3 passed,12 deselected,1.34s (loganalyzer-session-cors.xml). `pytest tests/integration/test_accounts_api.py tests/integration/test_preview.py -q`:78 passed,12.78s (loganalyzer-session-cors-integration.xml). SQLite temporal y red externa bloqueada; aviso Starlette/httpx previo.
- **Calidad y limites:** Ruff check y format --check sobre los2 archivos modificados limpios; mypy estricto sobre ambos sin errores. No se repite la regresion completa para este cambio de cabecera ni se prueba una cuenta/modelo IA real. Documentacion sin avisos nuevos; Markdown historico se conserva. Sin T29, ACC02, migracion/adopcion/activacion personal, commits/push o subagentes.
- **Operacion y navegador:** solo nuestra API8000 reiniciada desde la raiz correcta; frontal5173 conservado. GET real de sesion200 con origen permitido y credenciales=true, enabled=false. Navegador real desde5173 lee esa sesion con credentials=include, muestra Analisis de logs y deja de mostrar el error de conexion. Historial interceptado con respuesta sintetica para no consultar la base personal; sin escrituras ni envio a IA. Pestaña de prueba devuelta a about:blank, pagina del propietario sin manipular. Basta reintentar o recargar el frontal original.
- **Python:** FastAPI permite ajustar Response.headers sin alterar SessionDTO; la rama sin cuentas sigue retornando antes de leer sesiones de SQLite. No es necesario activar auth ni ampliar el middleware CORS general para que el navegador descubra el modo local.

## Cierre AI02 - Gemini Unico Proveedor Externo (ADR-034)

- **Alcance autorizado:** retirar proveedor OpenAI, conservar Swagger/OpenAPI y arrancar backend local con Gemini. Sin T29, frontend, migracion/activacion/adopcion personal ACC02, llamadas reales, commits/push o subagentes.
- **Cambios:** Settings/factoria disabled/fake/gemini; eliminados adaptador y pruebas especificas OpenAI. Helpers HTTP offline trasladados a la suite Gemini existente y casos API/servicio adaptados sin retirar sus escenarios vigentes. Sin C5/T25/T27, DTOs, SQL, auth o dependencias nuevas.
- **Configuracion segura:** `.env` nuevo solo IA, ignorado por Git, modelo elegido gemini-3.8-flash y clave vacia; `.env.example` sin secretos. Clave expuesta no usada ni copiada; revocacion y renovacion a cargo del propietario. Disponibilidad/compatibilidad remota no verificadas. Arrancar no activa IA ni modifica la base.
- **Evidencia focal:**31 configuracion,0 fallos/errores/omitidos (loganalyzer-gemini-only-config.xml);228 Gemini/API/servicio,0 fallos/errores/omitidos,49.052s (loganalyzer-gemini-only-focused.xml). Configuracion local validada con Pydantic sin red/base. Tras ajuste exclusivamente de formato en factoria,31 configuracion pasados en0.13s (loganalyzer-gemini-only-config-final.xml).
- **Regresion y gates:** `.venv/Scripts/python.exe -m pytest tests -q --junitxml=.../loganalyzer-gemini-only-regression.xml`:1592 casos,0 fallos/errores/omitidos,79.770s, confirmado con Select-Xml. Disminuye frente a1683 por retirar82 casos del adaptador OpenAI,5 variantes HTTP duplicadas de OpenAI y4 configuraciones especificas; ningun escenario Gemini eliminado. Ruff check limpio, Ruff format --check103 archivos y mypy estricto103 archivos (app/tests/migrations/examples/parse_logs.py). Seis Python del editor sin errores; solo avisos Markdown/Starlette anteriores. Windows/Python3.12, sin probar otros sistemas/versiones.
- **Arranque verificado:** Uvicorn activo en <http://127.0.0.1:8000> desde la raiz del backend; GET /docs y /openapi.json devuelven200, POST diagnose sigue presente. Solo GET de documentacion, sin consultar/escribir/migrar base personal ni llamar a Google. Servidor solicitado queda activo; no se detuvieron servidores ajenos.
- **Limites y siguientes tareas:** clave nueva privada y disponibilidad/compatibilidad del modelo pendientes; la expuesta no se uso ni se revoco desde herramientas. Sin prueba real, T29, frontend o ACC02; no se generara un diagnostico nuevo sin clave valida. Cache historica COMPLETED sigue accesible sin proveedor y force explicito puede generar coste cuando se configure.

## Cierre AI01 - Google Gemini API (ADR-033)

- **Peticion y alcance:** el propietario elige Google Gemini API para comenzar la integracion IA. Se anade proveedor backend, sin sustituir OpenAI/fake ni iniciar T29, conectar frontend, llamar al proveedor real o migrar/activar/adoptar la base personal. ACC02 sigue BLOCKED. Sin ramas, commits, push, subagentes o cambios de servidores.
- **Contrato/RB/API:** C5 intercambiable, RB-037..044/045..059 y API-05 existentes; ningun campo HTTP, estado, tabla, migracion o dependencia nuevo. Modelo/clave externos, disabled por defecto, sin fallback ni red al importar/construir. Cache y force siguen en T27: COMPLETED no se invalida al cambiar proveedor, force regenera explicitamente.
- **Archivos:** nuevos app/ai/gemini.py, app/ai/http.py y tests/integration/test_gemini_provider.py; cambios app/ai/openai.py, app/ai/providers.py, app/core/config.py, tests/unit/test_config.py, tests/integration/test_analyses_api.py y comentario de .env.example. Docs existentes README, CONTRACT_FREEZE, ARCHITECTURE, ADR-033, ROADMAP, SECURITY_AI, CONFIGURATION_SPEC, LOCAL_SETUP_AND_RUN y este tablero. Se conserva el resto de cambios previos del usuario.
- **Decision:** REST generateContent con HTTPX ya instalado, host fijo, ID de modelo acotado sin inyeccion de ruta/query y clave solo en cabecera x-goog-api-key. Mensajes T25, responseJsonSchema C5, un candidato, tokens configurables y herramientas vacias/NONE. Timeout por fase/total y lectura HTTP incremental acotada compartida con OpenAI; cierre por error/cancelacion. Solo STOP/texto no thought sin bloqueo, grounding o citas; despues validacion C5/IDs sin reparacion. Errores fijos existentes, sin retries, redirects, proxy/CA heredados o fallback.
- **Evidencia incremental:** configuracion inicial30 passed/0.63s; extraccion HTTP82 passed/0.89s; primer Gemini4 passed/0.12s; factoria/configuracion+nominal39 passed/0.47s; adaptador Gemini y API192 casos,0 fallos/errores/omitidos,35.958s (JUnit loganalyzer-gemini-focused.xml). Los dos defectos locales de calidad se corrigieron: orden de imports y anotacion tuple[bytes,...] para los chunks. Ningun fallo funcional.
- **Regresion final:** `.venv/Scripts/python.exe -m pytest tests -q --junitxml=.../loganalyzer-gemini-regression.xml`:1683 casos,0 fallos/errores/omitidos,89.447s; JUnit confirmado con Select-Xml, posterior al formato y ultimo cambio Python.87 nuevos frente a T28:76 Gemini,6 configuracion y5 HTTP.
- **Gates finales:** `.venv/Scripts/python.exe -m ruff check app tests migrations examples/parse_logs.py`: All checks passed; `-m ruff format --check` sobre el mismo alcance:105 files already formatted; `-m mypy --config-file pyproject.toml app tests migrations examples/parse_logs.py`: Success,105 source files. Editor: ocho archivos Python sin errores. Windows/Python3.12; aviso Starlette/httpx conocido, sin cambios de dependencias para silenciarlo.
- **Cobertura:** con/sin contexto e incidencias, mensajes preparados exactos, clave fuera de URL/cuerpo/repr/error, respuestas bloqueadas/truncadas/herramientas/thought/grounding, C5/IDs/Markdown invalidos, HTTP3xx/4xx/5xx sin retry/redirect, transporte/timeout, limites declarados y reales, cierre temprano/cancelacion, modelo/configuracion invalidos y prompt acotado. API parametrizada para OpenAI/Gemini: exito/cache/force,429/timeout/esquema/ID inventado, FAILED seguro, sin IA en GET y snapshot inmutable. DNS y transportes reales bloqueados; SQLite solo temporal.
- **Limites y siguiente paso:** no probado proveedor/cuenta/modelo/cuota/latencia reales, Python3.11/otrosOS, navegador o T29 completo. Sin modelo/clave seleccionados, lectura de .env privado, llamada a Google ni configuracion de base personal. Retencion/uso de datos/coste dependen de Google; saneado imperfecto y salida no confiable. No hay cuota global ni recuperacion de intentos huerfanos. Guia de configuracion privada disponible; T29 y conexion del frontal requieren su propia continuacion autorizada. En Python, la dataclass frozen mantiene configuracion estable y el protocolo C5 permite intercambiar adaptadores sin herencia; async with cierra los recursos incluso por fallo.

## Cierre T28 - 2026-11-10

### Identidad T28

- **TASK-ID/hito y alcance autorizado:** T28 por peticion expresa, conectar API-05 al servicio T27 y probar exito/fallos con fake y adaptador interceptado. No incluye T29 completo, interfaz, llamada real, activacion/migracion personal ACC02 o recuperacion automatica de intentos huerfanos.
- **Branch/worktree/base commit:** sin ramas, commits, push o subagentes; cambios anteriores conservados. No se leyo ni modifico .env privado, base personal o servidores.
- **Archivos modificados:** app/api/analyses.py, app/api/dependencies.py, app/schemas/analyses.py, tests/integration/test_analyses_api.py y tests/integration/test_accounts_api.py. Ningun archivo fuente nuevo. Docs: README, CONTRACT_FREEZE, ARCHITECTURE, DECISION_LOG/ADR-032, ROADMAP, SECURITY_AI, CONFIGURATION_SPEC, LOCAL_SETUP_AND_RUN y este tablero. Fuera de alcance: ninguno; sin main, servicios/repositorio T27, modelos/migraciones, configuracion runtime, dependencias o frontend.

### Contrato Y Decisiones T28

- **RB/API/ADR:** RB-037/042/045..059 y API-05; ADR-032. Se implementa el endpoint ya acordado, sin cambio publico propuesto/aplicado al anexo ni a C1-C6. Preview/cuentas conservan ADR-021/027.
- **Interfaz:** POST /api/v1/analyses/{analysis_id}/diagnose sin cuerpo, force booleano opcional=false;200 con analysis_id/diagnosis mediante DiagnosedAnalysisDTO. Router async fino espera diagnose_analysis; no202, workers, reintentos, construccion de proveedor o SQL propios. UUID canonico422/INVALID_ANALYSIS_ID y force invalido422/INVALID_FIELD antes de reservar. Inexistente/ajeno404, IN_PROGRESS409 con/sin force, proveedor ausente/indisponible503, salida invalida502, timeout504 y persistencia500 con envoltura segura/request_id.
- **Acceso/compatibilidad:** DiagnosisStore comprueba DiagnosisGateway sobre el get_gateway existente, sin exigir metodos nuevos a rutas anteriores. Puerto incompatible => PERSISTENCE_ERROR500 seguro. Reutiliza require_access y propietario de sesion; con cuentas exige origen/CSRF tambien para cache, UUID ajeno404 incluso con force. No acepta propietario, modelo, clave o contexto en la solicitud. Sin cuentas sigue modo local/de confianza, no privacidad entre usuarios.
- **Servicio reutilizado:** T27 sigue siendo propietario de cache/force/estados, transacciones cortas, evidencias saneadas, proveedor bajo demanda, timeout, validacion/saneado/commit y errores. Cache disponible aun con AI_PROVIDER=disabled; POST de creacion y todos los GET permanecen sin IA. Nuevo wrapper no endurece retroactivamente DiagnosisDTO o lecturas historicas.

### Pruebas Verificables T28

Comandos con el Python del entorno y rutas absolutas equivalentes a las siguientes rutas relativas; mypy uso --config-file con pyproject.toml. SQLite temporal de pruebas, fake y HTTP simulado; ninguna clave o llamada real.

| Comando real ejecutado | Resultado | Observaciones |
| --- | --- | --- |
| `.venv/Scripts/python.exe -m pytest tests/contract/test_analysis_dtos.py -q --junitxml=.../loganalyzer-t28-dto.xml` | 3 passed, 0.06s | Primera validacion tras preparar wrapper/dependencia, sin romper DTOs previos |
| `.venv/Scripts/python.exe -m pytest tests/integration/test_analyses_api.py -q -k diagnose_fake --junitxml=.../loganalyzer-t28-first-http.xml` | 1 passed, 74 deselected, 1.90s | Primer POST real con fake/SQLite,200 y cache |
| `.venv/Scripts/python.exe -m pytest tests/integration/test_analyses_api.py tests/integration/test_accounts_api.py -q --junitxml=.../loganalyzer-t28-http-auth.xml` | 123 passed, 1 warning, 24.37s | 38 casos nuevos respecto a T27; bloqueo de DNS y transportes externos |
| `.venv/Scripts/python.exe -m pytest tests -q --junitxml=.../loganalyzer-t28-regression.xml` | 1596 tests, 0 fallos/errores/omitidos, 128.151s | JUnit confirmado con Select-Xml; posterior al formato final del codigo |
| `.venv/Scripts/python.exe -m ruff check app tests migrations examples` | All checks passed | Imports normalizados solo en archivos tocados; sin ignores |
| `.venv/Scripts/python.exe -m ruff format --check app tests migrations examples` | 102 files already formatted | Sin reescritura de archivos ajenos |
| `.venv/Scripts/python.exe -m mypy --config-file pyproject.toml app tests migrations examples` | Success, 102 source files | Estricto, incluidas migraciones y ejemplo CLI |
| Diagnosticos del editor en5 Python y9 documentos | Python sin errores; sin avisos nuevos en bloques documentados | Avisos Markdown anteriores conservados |

- **Cobertura focal:** generacion/cache exacta y numero de llamadas; solo POST diagnose invoca IA, force explicito y cache aun desactivada; contexto opcional/sin incidencias, DTO/headers/request_id, hechos/grupos intactos, reporte coherente y borrado en cascada. Cuatro fallos C5 con FAILED y reintento; force fallido sin restaurar version anterior; configuracion desactivada/incompleta, UUID/force/metodos invalidos, persistencia segura e incompatibilidad de puerto. Solicitud bloqueada real permite consultas/otra ingestion y409 en segundo POST/DELETE. Adaptador OpenAI como clase con MockTransport: exito, cuota429, timeout HTTP, JSON incompleto y UUID inventado, mensajes T25/herramientas correctos, sin eco de secreto sintetico. Cuentas reales en SQLite temporal,401 sin sesion,403 sin origen/CSRF valido,404 ajeno en cache/force y recuperacion solo por su propietario. OpenAPI exacto: siete operaciones de analisis, sin requestBody y con force/esquemas/errores acordados.
- **No probado:** proveedor/cuenta/modelo real, latencia/cuota reales, T29 completo, interfaz/navegador, Python3.11/otrosOS o recuperacion tras matar un proceso real. Sin navegador porque no hay cambios de frontend. Warning Starlette/httpx conocido; avisos Markdown previos, sin limpieza ajena.

### Seguridad Y Resultado T28

- **Seguridad:** fixtures sinteticas, DNS/transportes reales bloqueados y OpenAI interceptado; no originales, prompts, respuestas HTTP crudas o credenciales/PII reales persistidos/registrados. Fixture de cuentas reutiliza Settings aislada del entorno. Ninguna base/configuracion personal migrada, activada o adoptada; ACC02 sigue BLOCKED. Sin dependencias nuevas o reintentos de escrituras.
- **Funciona:** API-05 completa las siete operaciones HTTP de analisis sobre T27, sin automatismos de IA en subida/GET y con cache/force/errores/acceso privado. **Falta/riesgos:** T29 y conexion del frontal; M4 no cerrado. Saneado heuristico, salida no confiable, store=false no garantiza retencion cero y limites por peticion no equivalen a cuota global. Un cierre abrupto o fallo de escritura puede dejar IN_PROGRESS, sin recuperacion automatica. No modifica ni prueba una cuenta real de OpenAI.
- **Reproduccion:** comando conjunto HTTP/cuentas desde el backend; no requiere clave, servidor o base personal. LOCAL_SETUP_AND_RUN incluye curl con UUID de ejemplo para sustituir por analisis sintetico propio en una base de demostracion y fake explicito; con cuentas requiere sesion/origen/CSRF. No ejecutar el recorrido sobre la base personal automaticamente.
- **Aprendizaje Python:** Annotated/Depends reutiliza el gateway y validaciones de FastAPI sin herencia nueva; Protocol comprueba la capacidad requerida. La ruta async espera al servicio, pero las transacciones SQLite terminan antes del await al proveedor. response_model serializa la envoltura y publica el mismo esquema en OpenAPI.
- **Recomendacion:** revision del propietario para continuar T29; sin commits/push automaticos, llamada real, activacion personal o ampliacion de alcance.

## Cierre T27 - 2026-11-10

### Identidad T27

- **TASK-ID/hito y alcance autorizado:** T27 por peticion expresa, estados/cache/force/conflicto/fallos del diagnostico como servicio interno. No incluye endpoint T28, ataques integrados T29, frontend o activacion/migracion personal ACC02.
- **Branch/worktree/base commit:** sin ramas, commits, push o subagentes; trabajo anterior conservado. No se leyo ni modifico .env privado, base personal o servidores.
- **Archivos modificados:** nuevos app/services/diagnosis.py y tests/integration/test_diagnosis.py; cambios app/domain/persistence.py, app/db/repository.py y app/services/queries.py. Documentacion: README, CONTRACT_FREEZE, ARCHITECTURE, DECISION_LOG/ADR-031, ROADMAP, SECURITY_AI, LOCAL_SETUP_AND_RUN y este tablero. Fuera de alcance: ninguno; sin main/rutas, DTOs publicos, modelos/migraciones, configuracion o dependencias nuevas.

### Contrato Y Decisiones T27

- **RB/API/ADR:** RB-045..059 y preparacion interna de API-05; ADR-031. C1-C5, PersistenceGateway anterior, DTO publico y SQL respetados. DiagnosisGateway extiende estructuralmente C6 sin obligar a consumidores/fakes anteriores a implementar transiciones. Sin cambios publicos propuestos o aplicados.
- **Adquisicion:** INSERT con conflicto ignorado antes de cualquier lectura de estado para tomar bloqueo de escritor SQLite; inexistente/ajeno => ANALYSIS_NOT_FOUND. IN_PROGRESS => DIAGNOSIS_IN_PROGRESS (409 en el catalogo) con/sin force. COMPLETED sin force devuelve cache capturada, validada mediante la misma proyeccion historica que reporte y cached=true, sin construir proveedor. FAILED o force adquieren otro intento y limpian el anterior.
- **Identidad:** DiagnosisClaim con analisis/requested_at UTC/used_context; fecha estrictamente creciente por analisis aun con reloj igual/atrasado. Finalizar/fallar exige mismo propietario, estado IN_PROGRESS e intento; devuelve False si ya no corresponde. Sin nuevas columnas, filas de intentos ni migracion; funciona en0001 yhead.
- **Servicio:** begin commit, carga C4 y preparacion T25, proveedor bajo demanda y await con timeout total, sin conexion/transaccion SQLite abierta. Validacion C5 antes del saneado, todos los textos generados/metadatos saneados antes del recorte, segunda validacion C5 y DTO cached=false solo tras commit. No modifica C4 ni ejecuta recomendaciones. Cancelar intenta FAILED/AI_PROVIDER_UNAVAILABLE y se propaga. Fallos C5 conservan codigo; persistencia => PERSISTENCE_ERROR, inesperado interno => INTERNAL_ERROR; solo codigo seguro guardado. Regeneracion fallida queda FAILED sin restaurar resultado anterior.

### Pruebas Verificables T27

Comandos con el Python del entorno y rutas absolutas equivalentes a las siguientes rutas relativas; mypy uso --config-file con pyproject.toml. Proveedores fake/sinteticos, DNS/HTTP bloqueados en los41 casos T27 y bases de pruebas temporales.

| Comando real ejecutado | Resultado | Observaciones |
| --- | --- | --- |
| `.venv/Scripts/python.exe -m pytest tests/integration/test_diagnosis.py -q --junitxml=.../loganalyzer-t27-complete.xml` | 41 tests, 0 fallos/errores/omitidos, 9.752s | JUnit confirmado; posterior al ultimo cambio funcional de la suite |
| `.venv/Scripts/python.exe -m pytest tests -q --junitxml=.../loganalyzer-t27-regression.xml` | 1558 tests, 0 fallos/errores/omitidos, 138.026s | Confirmado mediante Select-Xml;41 adicionales respecto a T26 |
| `.venv/Scripts/python.exe -m ruff check app tests migrations examples` | All checks passed | Gate final secuencial; sin ignores, imports normalizados previamente solo en archivos tocados |
| `.venv/Scripts/python.exe -m ruff format --check app tests migrations examples` | 102 files already formatted | Sin reescritura de archivos ajenos |
| `.venv/Scripts/python.exe -m mypy --config-file pyproject.toml app tests migrations examples` | Success, 102 source files | Estricto, incluidas migraciones y ejemplo CLI |
| Diagnosticos del editor en5 Python y8 documentos | Python sin errores; sin avisos nuevos en bloques documentados | Se conservan avisos Markdown anteriores |

- **Cobertura focal:** sin/con contexto e incidencias, cache sin IA configurada y numero exacto de llamadas, force con exito/fallo y reintento FAILED; cuatro errores C5, configuracion ausente, timeout/cancelacion del servicio, respuesta invalida/referencia inventada/error inesperado, saneado de todos los campos generados y C4 inmutable. Dos hilos sincronizados con una sola reserva desde estados nuevo/FAILED/COMPLETED; finalizaciones antiguas o repetidas no cambian intento posterior, incluso con reloj atrasado. Aislamiento entre propietarios sinteticos en begin/cache/force/complete/fail; reporte/detalle/borrado coherentes, pool sin conexiones durante proveedor y escritura independiente posible. Fallos de inicio/carga/finalizacion/guardado de FAILED, cache corrupta, rollback SQL y codigos ajenos al catalogo rechazados. Migraciones de prueba0001/head, sin migrar ningun dato personal.
- **No probado:** proveedor/cuenta/modelo real, endpoint HTTP T28/autorizacion de esa ruta, ataques integrados T29, UI, Python3.11/otrosOS o recuperacion tras matar un proceso real. Sin navegador porque no hay cambios de rutas/interfaz. Warning Starlette/httpx conocido; avisos Markdown anteriores conservados.

### Seguridad Y Resultado T27

- **Seguridad:** solo datos sinteticos; no originales, prompts, respuestas HTTP crudas, secretos reales o texto remoto de error persistidos/registrados. Salida nueva validada y saneada antes de guardar, pero redaccion heuristica sin garantia de anonimato/veracidad; mostrar siempre como texto no confiable. Sin dependencias nuevas, llamadas reales o cambios de base/configuracion personal. ACC02 sigue BLOCKED por autorizacion.
- **Funciona:** servicio interno T27 y estados/cache/force/fallos con bloqueo transaccional/finalizacion condicionada. **Falta/riesgos:** T28, T29 y conexion del frontal; M4 no completo. Si muere el proceso o no puede guardarse FAILED puede quedar IN_PROGRESS; no hay TTL, recuperacion automatica, reintentos o cuota global. No se restaura silenciosamente el resultado anterior y no se prescribe SQL de desbloqueo sobre bases personales.
- **Reproduccion:** ejecutar el comando focal desde el backend con su venv; no requiere clave, servidor, configuracion privada o inicializar una base personal. LOCAL_SETUP_AND_RUN incluye el recorrido interno y sus limites.
- **Aprendizaje Python:** un Protocol expresa metodos necesarios sin herencia obligatoria; async/await cede el control durante la espera, por lo que las transacciones deben terminar antes del await. Cada operacion de repositorio usa su propio contexto transaccional y commit/rollback; una finalizacion compara la identidad del intento, no solo el ID del analisis.
- **Recomendacion:** revision del propietario para continuar T28; sin commits/push automaticos, llamada real, activacion personal o ampliacion de alcance.

## Cierre T26 - 2026-11-09

### Identidad T26

- **TASK-ID/hito y alcance autorizado:** T26 por peticion expresa, adaptador real/timeout/salida tipada; el propietario eligio OpenAI API, sin elegir modelo ni aportar credenciales. No incluye T27-T29, UI o activacion personal.
- **Branch/worktree/base commit:** sin ramas, commits, push o subagentes; cambios anteriores conservados. No se leyo ni modifico configuracion privada o base personal.
- **Archivos modificados:** nuevos app/ai/openai.py, app/ai/providers.py y tests/integration/test_openai_provider.py; cambios app/core/config.py, tests/unit/test_config.py, tests/conftest.py, pyproject.toml y .env.example. Docs: README, CONTRACT_FREEZE, DECISION_LOG/ADR-006/030, ARCHITECTURE, ROADMAP, SECURITY_AI, CONFIGURATION_SPEC, LOCAL_SETUP_AND_RUN y este tablero. Fuera de alcance: ninguno; sin SQL, main, rutas o frontend.

### Contrato Y Decisiones T26

- **RB/API/ADR:** RB-037..044/045..054/056/058 y preparacion interna para API-05; ADR-030 resuelve la eleccion pendiente ADR-006. C1-C6, DTO publico y esquema SQL respetados; sin cambios de contrato publico propuestos o aplicados.
- **Decision/supuestos:** Chat Completions HTTPS fijo con HTTPX async y Structured Outputs estricto del esquema C5; requiere modelo compatible con system/json_schema/max_completion_tokens, configurable sin nombre hardcodeado. Peticion previamente preparada T25; dos mensajes exactos, tools vacias/none, store false, stream false y n1. Factoria disabled/fake/openai sin red al construir, default disabled y fake explicito, sin fallback.
- **Limites/errores:** timeout externo total y por fase30s positivo/finito; salida2048 tokens por defecto,1..8192; suma UTF-8 system/user262144 bytes antes de enviar, envoltura HTTP262144 sin compresion y contenido C565536. Lectura incremental4096, cierre por error/cancelacion, sin reintentos/redirecciones/proxies heredados. Envoltura tipada assistant/stop sin herramientas/refusal/audio/citas, luego validacion C5 de tipos/limites/IDs enviados, sin reparacion. HTTP no200/transporte => AI_PROVIDER_UNAVAILABLE; timeout local => AI_TIMEOUT; salida/limites invalidos => AI_INVALID_RESPONSE; configuracion ausente/invalida => AI_NOT_CONFIGURED. Cancelacion del consumidor se propaga.
- **Dependencia:** HTTPX ya era de desarrollo, ahora se declara runtime para el adaptador; sin SDK OpenAI. Instalacion editable actualizada y pip show confirma Requires:httpx. Primer intento con --no-build-isolation fallo por ausencia de setuptools en el venv3.12; resuelto con build aislado estandar, sin actualizar dependencias runtime.

### Pruebas Verificables T26

Los comandos usaron el Python del entorno y rutas absolutas equivalentes a estas rutas relativas; mypy uso --config-file con pyproject.toml. No se uso ningun proveedor real en pytest.

| Comando real ejecutado | Resultado | Observaciones |
| --- | --- | --- |
| `.venv/Scripts/python.exe -m pytest tests/integration/test_openai_provider.py tests/unit/test_config.py tests/unit/test_ai_diagnosis.py tests/contract/test_ai_provider_contract.py -q --junitxml=.../loganalyzer-t26-focused-final.xml` | 194 passed, 1 warning, 1.77s | 82 casos adaptador,29 configuracion,29 T25 y54 C5; posterior al ultimo cambio funcional/formato |
| `.venv/Scripts/python.exe -m pytest tests -q --junitxml=.../loganalyzer-t26-regression.xml` | 1517 tests, 0 fallos/errores/omitidos, 72.262s | JUnit confirmado con Select-Xml;94 casos adicionales respecto a T25 |
| `.venv/Scripts/python.exe -m ruff check app tests migrations examples/parse_logs.py` | All checks passed | Tras corregir SIM117, sin ignores ni autofix |
| `.venv/Scripts/python.exe -m ruff format --check app tests migrations examples/parse_logs.py` | 100 files already formatted | Sin reescritura de archivos ajenos |
| `.venv/Scripts/python.exe -m mypy --config-file pyproject.toml app tests migrations examples/parse_logs.py` | Success, 100 source files | Estricto, incluidas migraciones y ejemplo CLI |
| `.venv/Scripts/python.exe -m pip install --no-deps --disable-pip-version-check -e ".[dev]"`; `python -m pip show loganalyzer-ai` | Editable local confirmado, Requires incluye httpx | Build aislado tras el fallo local de setuptools mencionado arriba |
| `git diff --check` y diagnosticos del editor | Sin errores Python nuevos | Avisos Markdown anteriores conservados; ninguna base personal modificada |

- **Cobertura focal:** con/sin contexto e incidencias, datos hostiles confinados, URL/roles/parametros exactos, no redirecciones/reintentos,401/403/429/5xx/transporte, timeouts por fase/total de cabeceras/cuerpo, cancelacion, cierre, lectura chunked y limites exactos, cabeceras/compresion invalidas, truncado/refusal/herramientas, IDs inventados, metadatos de servidor falsos, esquema C5 y snapshot sin mutacion. HTTP y DNS reales bloqueados en los82 casos del adaptador.
- **No probado:** cuenta/modelo/latencia/cuota o respuesta real de OpenAI (sin clave ni autorizacion de envio), transiciones/cache/force T27, endpoint T28, ataques integrados T29, Python3.11/otrosOS o navegador (sin UI/rutas tocadas). Warning Starlette/httpx conocido; avisos Markdown previos, ninguno nuevo en los bloques añadidos.

### Seguridad Y Resultado T26

- Sin originales, prompts o respuestas remotas escritos en SQLite; sin claves/PII reales ni llamadas a OpenAI. No se modifico .env privado, base personal, autenticacion o servidores; ACC02 sigue BLOCKED por autorizacion. Las descargas de herramientas de build de pip no forman parte de pytest ni del proveedor IA.
- **Funciona:** adaptador OpenAI real como componente C5 bajo demanda, factoria/configuracion y HTTP simulado verificable. **Falta/riesgos:** T27-T29 y conexion del frontal; no hay generacion API/UI. store=false no garantiza retencion cero; saneado imperfecto y salida no confiable requieren tratamiento seguro antes de persistir/mostrar. Limites por peticion no equivalen a cuota monetaria global ni prueban resistencia semantica de un modelo real.
- **Reproduccion:** ejecutar el comando focal anterior desde el backend, sin claves ni servidores; parametros y condiciones en CONFIGURATION_SPEC/LOCAL_SETUP_AND_RUN. No configurar una clave en el frontal o compartirla por chat.
- **Aprendizaje Python:** async with posee y cierra cliente/respuesta incluso por error; asyncio.timeout limita la espera externa total, mientras HTTPX limita cada fase. MockTransport permite probar el mismo cliente sin salir a red; Pydantic valida envoltura y contenido por separado.
- **Recomendacion:** revision del propietario para continuar T27; sin commits/push automaticos, llamada real, migracion personal o ampliacion de alcance.

## Cierre T25 - 2026-11-09

### Identidad T25

- **TASK-ID/hito y alcance autorizado:** T25 por peticion expresa, preparacion del resumen saneado, prompt y fake offline sobre C5; sin iniciar T26 ni activar datos personales.
- **Branch/worktree/base commit:** sin ramas, commits, push o subagentes; cambios previos del propietario en contratos/pruebas C5 conservados.
- **Archivos modificados:** nuevos app/ai/evidence.py, app/ai/prompts.py, app/ai/fake.py y tests/unit/test_ai_diagnosis.py. Documentacion: README, CONTRACT_FREEZE, DECISION_LOG/ADR-029, ARCHITECTURE, ROADMAP, SECURITY_AI y este tablero. Fuera de alcance: ninguno; no SQL, configuracion personal o frontend.

### Contrato Y Decisiones T25

- **RB/API/ADR:** RB-037..044/045..054/056/058, preparacion para API-05, ADR-029. C1-C4/C5/C6, DTO publico y SQL respetados; sin nuevas dependencias o migracion.
- **Decision/supuestos:** seleccion por severidad/frecuencia/UUID,10 grupos por defecto configurable,3 muestras ordenadas de1200. Saneado T15 antes de recortar todas las copias textuales, HTTP con alias y colisiones combinadas solo en presentacion. Contexto de copia limitado a20480 caracteres tras saneado con marcador/version/hash recalculado, sin reemplazar el persistido.
- **Prompt/fake:** build_prompt requiere prepare_diagnosis_request previo. Sistema fijo/esquema C5 y usuario JSON separados, version1.0, seleccion parcial explicita y sin metadatos/huellas/IDs de muestra o timeline completo. Fake async sin red, resultados identificados como simulados, UUID reales o insuficiencia sin inventar problemas y errores C5 seguros.
- **Cambios publicos propuestos no aplicados:** ninguno. Prompt no equivale a garantia contra inyeccion; T26 debe deshabilitar herramientas en el transporte y T29 verificar ataques integrados.

### Pruebas Verificables T25

Los comandos usaron el Python del entorno y rutas absolutas equivalentes a las siguientes rutas relativas.

| Comando real ejecutado | Resultado | Observaciones |
| --- | --- | --- |
| `.venv/Scripts/python.exe -m pytest tests/unit/test_ai_diagnosis.py -q --junitxml=.../loganalyzer-t25-focused-final.xml` | 29 tests, 0 fallos/errores/omitidos, 1.928s | JUnit confirmado despues del ultimo ajuste de estilo |
| `.venv/Scripts/python.exe -m pytest tests -q --junitxml=.../loganalyzer-t25-regression.xml` | 1423 tests, 0 fallos/errores/omitidos, 102.562s | Select-Xml confirmado; posteriores solo continuaciones de literales sin cambiar textos, cubiertas por el focal final |
| `.venv/Scripts/python.exe -m ruff check app tests migrations examples/parse_logs.py` | All checks passed | Gate final sin autofix |
| `.venv/Scripts/python.exe -m ruff format --check app tests migrations examples/parse_logs.py` | 97 files already formatted | Sin reescritura de cambios previos |
| `.venv/Scripts/python.exe -m mypy app tests migrations examples/parse_logs.py` | Success, 97 source files | Estricto, incluidas migraciones y ejemplo CLI |

- **Cobertura focal:** orden/frecuencia/desempates/default/configurable, fuente inmutable, saneado antes del recorte,3 muestras, HTTP/alias/rutas colisionadas, limites de contexto/Unicode, exclusion de metadatos, prompt inmutable, datos con roles falsos confinados al usuario, fake repetible con/sin contexto, cero incidencias y cuatro fallos seguros. HTTP/DNS bloqueados en los29 casos.
- **No probado:** proveedor real/configuracion/transporte/timeout T26, persistencia/cache/force T27, endpoint T28, ataques integrados T29, Python3.11/otrosOS o navegador (HTTP/UI intactos). Warning Starlette/httpx conocido; avisos Markdown anteriores conservados, ninguno nuevo.

### Seguridad Y Resultado T25

- Sin escritura de originales, logs/Markdown o prompts en SQLite; sin credenciales reales, nuevas dependencias ni llamadas externas. Base/configuracion personal intactas; ACC02 sigue BLOCKED por autorizacion. Datos y salida real siguen siendo no confiables; redaccion heuristica, no anonimato garantizado.
- **Funciona:** preparacion/prompt y fake C5 como componentes internos probados. **Falta:** T26-T29; no hay proveedor real, POST diagnose, estados/cache persistidos ni acceso a diagnostico desde UI.
- **Reproduccion:** ejecutar el bloque focal anterior desde el backend, sin configurar claves ni iniciar servidores. Para un consumidor interno: prepare_diagnosis_request(snapshot), build_prompt(request), await FakeAIProvider().diagnose(request), build_diagnosis con metadatos del servidor.
- **Aprendizaje Python:** funciones puras preparan copias; dataclass(frozen=True) mantiene prompt/fake sin estado mutable y async conserva la misma interfaz que un proveedor remoto. Pydantic necesita alias1xx..5xx al revalidar estadisticas HTTP, no nombres internos de atributos.
- **Recomendacion:** revision del propietario para continuar T26 y seleccionar proveedor real por configuracion externa, nunca intercambiando secretos por chat. Sin commits o push automaticos.

## Cierre T24 - 2026-11-09

### Identidad T24

- **TASK-ID/hito y alcance:** T24, inicio M4 solicitado por el propietario; contrato interno C5 y estados existentes. No incluye generacion desde UI ni activacion de cuentas personales.
- **Branch/worktree/base commit:** sin ramas, commits, push o subagentes; cambios previos del propietario conservados.
- **Archivos:** nuevos app/ai (paquete y contracts.py) y tests/contract/test_ai_provider_contract.py. Documentacion: README, CONTRACT_FREEZE, DECISION_LOG/ADR-028, ARCHITECTURE, ROADMAP y este tablero. Fuera de alcance: ninguno; no SQL, configuracion personal o frontend.

### Contrato Y Decisiones T24

- **RB/API/ADR:** RB-043/045..054/056/058, forma de salida API-05, ADR-028. C1-C4/C6, DTO publico y SQL respetados; no migracion. ADR-006 del proveedor real sigue pendiente.
- **Decision/supuestos:** Protocol async estructural, entrada C4 inmutable, salida limitada sin metadatos operativos, errores fijos seguros y referencias solo a grupos enviados. Hipotesis solo contextuales identificadas, sin presentarlas como evidencia observada. Ver limites y estados en CONTRACT_FREEZE.
- **Cambios publicos propuestos no aplicados:** ninguno. Las restricciones nuevas se aplican a nuevas respuestas de C5, no a la lectura historica de M3.

### Pruebas Verificables T24

Los comandos usaron el Python del entorno del backend y rutas absolutas equivalentes a las siguientes rutas relativas.

| Comando ejecutado | Resultado | Observaciones |
| --- | --- | --- |
| `.venv/Scripts/python.exe -m pytest tests/contract/test_ai_provider_contract.py -q --junitxml=.../loganalyzer-t24-complete.xml` | 54 passed, 1 warning, 0.63s | Tras el ultimo ajuste funcional; sin red, proveedor ni credenciales |
| `.venv/Scripts/python.exe -m pytest tests -q --junitxml=.../loganalyzer-t24-regression.xml` | 1394 tests, 0 fallos/errores/omitidos, 74.696s | JUnit confirmado mediante Select-Xml; despues de formato final |
| `.venv/Scripts/python.exe -m ruff check app tests migrations examples/parse_logs.py` | All checks passed | Gate final sin autofix |
| `.venv/Scripts/python.exe -m ruff format --check app tests migrations examples/parse_logs.py` | 93 files already formatted | Sin reescritura de cambios existentes |
| `.venv/Scripts/python.exe -m mypy app tests migrations examples/parse_logs.py` | Success, 93 source files | Configuracion estricta del proyecto |

- **Casos:** nominal/public fields, implementacion async offline local, campos operativos prohibidos, IDs inventados/duplicados/ajenos, contexto opcional/ajeno, insuficiencia sin incidencias, limites/tipos de listas/textos, UTF-8/64KiB, revalidacion al componer DTO y UTC.
- **No probado:** proveedor real, prompt/seleccion/saneado T25, timeouts/transporte T26, transiciones/cache/force T27, endpoint T28, ataques integrados T29; tampoco Python3.11/otrosOS o navegador (HTTP/UI intactos). Warning Starlette/httpx conocido. Persisten avisos Markdown anteriores; ninguno nuevo en el cierre.

### Seguridad Y Resultado T24

- Sin persistencia de logs/Markdown ni contenido remoto en errores; fixtures sinteticas sin claves. Sin nuevas dependencias, llamadas externas ni apertura/migracion de la base personal. Sanitizacion futura obligatoria: el esquema no garantiza anonimato ni verdad semantica.
- **Funciona:** frontera C5 tipada y validada, metadatos del servidor y contrato de estados fijado. **Falta:** T25–T29; no hay fake operativo, proveedor real o POST diagnose. ACC02 sigue BLOCKED por autorizacion.
- **Reproduccion:** ejecutar las pruebas C5 anteriores desde el backend; no configurar una API key para estas pruebas.
- **Aprendizaje Python:** Protocol equivale a una interfaz por forma, sin herencia obligatoria; Pydantic valida contenido no confiable antes de componer el DTO. Parametros pytest grandes necesitan ids cortos en Windows; usar instancias C4 al revalidar Python, pues model_dump convierte dataclasses a diccionarios.
- **Recomendacion:** revision del propietario para continuar T25; sin commits ni activacion automatica de datos personales.

## Cierre ACC01/UI05 - 2026-11-09

### Identidad ACC01/UI05

- **TASK-ID/hito:** ACC01 y UI05, ampliacion expresa ADR-027. Datos privados por usuario, registro libre con contraseña, solo local y adopcion manual del historial anterior.
- **Branch/worktree/base commit:** sin ramas, commits, push ni delegacion. Cambios del propietario conservados.
- **Archivos modificados:** backend app/security/accounts.py, app/domain/accounts.py, app/schemas/accounts.py, app/db/accounts.py, modelos/repositorio, API accounts/libraries/account_limits, dependencias, main, config/errores, app/manage_accounts.py, migracion0002, pyproject y pruebas. Frontal public/api.js/app.js/index.html/app.css, test/server.test.js y README. Documentacion operativa/arquitectura/seguridad/tablero actualizada; referencias normativas originales intactas. Ninguna base personal modificada.

### Contrato Y Decisiones ACC01/UI05

- **Afectados:** ADR-027 amplia el alcance historico de siete tablas/sin cuentas y añade cinco operaciones auth y nueve de biblioteca. Conserva C1-C4/C6, multipart y DTOs v1 de analisis. El propietario se inyecta desde sesion, nunca desde JSON. UUID ajeno devuelve404; editar/borrar plantillas no modifica snapshots.
- **Supuestos:** una instancia local, cookies HttpOnly/SameSite Strict, password Argon2id y CSRF en memoria. AUTH_ENABLED=false mantiene compatibilidad con0001, pero no privacidad. No email, recuperacion, equipos, comparticion ni M4/IA.
- **Cambios propuestos no aplicados:** activar/migrar base personal y adoptar filas sin propietario, pendientes ACC02/autorizacion.

### Pruebas Verificables ACC01/UI05

| Comando real ejecutado | Resultado | Observaciones |
| --- | --- | --- |
| `.venv/Scripts/python.exe -m pytest tests -q --junitxml=.../loganalyzer-accounts-final.xml` | 1338 passed, 1 warning, 82.52s | XML confirmado; antes de los dos casos Unicode finales |
| `.venv/Scripts/python.exe -m pytest tests/unit/test_accounts.py tests/integration/test_accounts_api.py -q --junitxml=.../loganalyzer-accounts-unicode-fixed.xml` | 27 passed, 1 warning, 7.05s | Posterior al ultimo cambio funcional, incluye los dos casos nuevos; no sumar como suites disjuntas |
| `.venv/Scripts/python.exe -m pytest tests/integration/test_account_ownership.py tests/integration/test_persistence.py -q` | 106 passed | Incluido en la regresion; referencia0001, head0002, FK/grafo, downgrade protegido y adopcion |
| `.venv/Scripts/python.exe -m ruff check app tests migrations examples/parse_logs.py` | All checks passed | Gate final, sin autofix |
| `.venv/Scripts/python.exe -m ruff format --check app tests migrations examples/parse_logs.py` | 90 files already formatted | Sin reescritura |
| `.venv/Scripts/python.exe -m mypy app tests migrations examples/parse_logs.py` | Success, 90 source files | Estricto, sin ignores/casts para ocultar fallos |
| `node C:/idp/LogAnalyzerAI_Frontend/test/server.test.js`; `node --check C:/idp/LogAnalyzerAI_Frontend/public/app.js` | Correctos | Cookies/CSRF, multipart, no-store, caducidad, red y CSP; scripts npm test/check ejecutados |
| `python -m app.manage_accounts --username prueba_uno --confirm` | Analisis asignados: 0 | DATABASE_URL exclusivamente temporal; idempotencia sobre analisis con propietario |

- **Navegador:** pagina nueva aislada5174/API8001 y SQLite temporal: dos usuarios, registro/login/logout, recarga, cambio de contraseña, saneado, creacion/edicion/version/borrado/reutilizacion de contexto, guardado/historial y404ajeno. Logout y401simulado limpian DOM/resultados. Medidas320/390/1280 y capturas sin desbordamiento del documento; no localStorage/sessionStorage. Ultima API temporal reiniciada con codigo final y logout real confirmado.
- **No probado:** Python3.11/otrosOS, despliegue de red, concurrencia distribuida, recuperacion de cuentas y migracion de la base personal (no autorizada). Warning Starlette/httpx conocido. La descarga nativa y clipboard siguen fuera de esta verificacion.

### Seguridad Y Resultado ACC01/UI05

- Sin logs originales ni Markdown sin depurar en SQLite; sin credenciales reales en fixtures, respuestas o documentos. Sin proveedor externo/IA; E2E solo HTTP local. Dependencia nueva argon2-cffi justificada para hash mantenido de contraseñas, no criptografia casera.
- **Funciona:** cuentas y bibliotecas privadas de extremo a extremo en entorno temporal. **Pendiente:** ACC02; no cambiar AUTH_ENABLED a false para resolver errores una vez se requiera privacidad.
- **Reproduccion:** guia LOCAL_SETUP_AND_RUN, seccion Cuentas Privadas. Temporal disponible en <http://127.0.0.1:5174>, API8001; base habitual y servidores8000/5173 no migrados ni reiniciados deliberadamente.
- **Aprendizaje Python:** una dependencia FastAPI resuelve la sesion y el gateway aplica propiedad a las consultas; las validaciones Pydantic no reflejan SecretStr. SQLAlchemy2.1 tipa `__table__` como FromClause: usar insert(Model) o metadata.tables para operaciones tipadas. Probar bytes/cuerpos hostiles reales: httpx rechaza Unicode invalido antes de enviarlo si no se construye el caso escapado.
- **Recomendacion:** revision del propietario para activar ACC02; no iniciar M4 automaticamente.

## Cierre UI04 - 2026-11-09

- **Autorizacion:** peticion de probar toda la API desde el frontal. Trabajo secuencial, sin subagentes, ramas, commits, push o dependencias nuevas. M4/T24 no iniciado.
- **Rutas:** proyecto hermano LogAnalyzerAI_Frontend, public/api.js nuevo y cambios en public/app.js/index.html/app.css, test/server.test.js y README. Backend solo documentacion: README, arquitectura, ADR-026, roadmap y tablero; sin Python, contratos o SQL modificados.
- **RB/API:** API-01/02/03/04/06/07 mediante operaciones M3 existentes; preview sigue sin guardado. POST201 real, GET historial/detalle/grupos/reporte y DELETE204 confirmado. Metadatos de contexto en v1, sin eventos/Markdown ni versiones ficticias. Sin diagnostico/proveedor IA.
- **Tests ejecutados:** node c:\idp\LogAnalyzerAI_Frontend\test\server.test.js durante cada incremento; npm.cmd --prefix c:\idp\LogAnalyzerAI_Frontend test y npm.cmd --prefix c:\idp\LogAnalyzerAI_Frontend run check finales, correctos en Windows/Node12.22. Cliente probado con fetch simulado, rutas/query/credenciales/no-store,204/409, red, JSON invalido y AbortError nativo code20.
- **Navegador:** pagina nueva aislada5173/8000; Spring/MD preview y guardado, reapertura, contexto limitado a metadatos, filtros/excepcion/muestras y BlobJSON del informe. Fixture60grupos con paginas10, segunda pagina, orden, filtro20de60 y vacio; reporte50de60, contenido hostil como texto, DELETE204 y404 posterior. Historial con todos los filtros/fechas y paginacion simulado; reporte500, DELETE409, POST perdido y detalle500 tras201 sin duplicar escrituras. Dos fixtures propias creadas/borradas; verificadas las filas anteriores intactas.
- **Responsive:** medidas320/390/1280 sin desbordamiento de documento/controles; se apilan botones de subida en movil tras detectar texto comprimido. Capturas escritorio/movil; el navegador integrado puede cambiar viewport o pausar acciones en segundo plano.
- **Limites:** suitePython M3 no repetida (codigo backend intacto); descarga nativa/clipboard real no certificados. Solo localhost y datos sinteticos, saneado heuristico, Node12 fuera de soporte (recomendar LTS sin actualizarlo automaticamente). Revisiones de solicitud protegen frente a respuestas antiguas, pero no se certifica concurrencia exhaustiva. Revision humana final a cargo del propietario.
- **Entrega:** <http://127.0.0.1:5173/> con procesos existentes conservados. T24/M4 sigue TODO; no se desbloquea generacion IA automaticamente.

## Ficha para cierre por tarea

```text
TASK-ID:
Responsable / branch / commit:
Rutas modificadas:
RB/API relacionados:
Tests ejecutados (comando exacto):
Resultado real y evidencia:
Escenarios cubiertos:
Limitaciones y problemas conocidos:
Dependencias desbloqueadas:
Aprobación de integración:
```

Las dependencias se refieren a tarea **aprobada y probada**, no solamente a código generado. Tareas con propietario único del mismo archivo se integran serialmente incluso si otras actividades paralelas están listas.

## Cierre T11 — 2026-11-06

- **Responsable:** orquestador, ejecución local secuencial; sin rama ni commit. Autorización explícita: solo T11, nombre completo de excepción.
- **Rutas:** `app/domain/groups.py`, `app/domain/snapshots.py`, `tests/contract/test_group_fingerprint_contract.py`, `tests/contract/test_analysis_snapshot_contract.py`; anexo técnico, contratos congelados, ADR-013 y este tablero.
- **RB/API:** RB-024..044; anexo §3–4 y semántica de excepción en API-04. Sin nueva ruta, tabla ni dependencia; sin modificación de C1/C2 o parsers.
- **Escenarios:** serialización estable, discriminantes completos antes de truncado, SHA-256/versionado, agregados inmutables, recuentos por severidad, UUID/referencias, hasta tres muestras, tiempos UTC/local/mixto/ausente, HTTP, contexto opcional y advertencias. No certifica saneado de secretos ni normalización de mensajes originales.
- **Intérprete real:** `c:\idp\LogAnalyzerAI_Copilot_Starter\.venv\Scripts\python.exe`, invocado con `&` en PowerShell; argumentos exactos de los gates finales:

| Argumentos del intérprete | Resultado real |
| --- | --- |
| `-m pytest 'c:\idp\LogAnalyzerAI_Copilot_Starter\tests' -q` | 551 passed, 1 warning, 1.02 s |
| `-m ruff check 'c:\idp\LogAnalyzerAI_Copilot_Starter'` | All checks passed |
| `-m ruff format --check 'c:\idp\LogAnalyzerAI_Copilot_Starter'` | 44 files already formatted |
| `-m mypy --config-file 'c:\idp\LogAnalyzerAI_Copilot_Starter\pyproject.toml' 'c:\idp\LogAnalyzerAI_Copilot_Starter\app' 'c:\idp\LogAnalyzerAI_Copilot_Starter\tests'` | Success: no issues found in 44 source files |

- **Limitaciones:** aviso ya conocido de Starlette/TestClient; ejecución solo en Python 3.12. El editor señala avisos Markdown de títulos múltiples y separadores de tablas preexistentes en el anexo normativo; no se reformatea fuera del alcance. ADR-012 puntos 2–5 pendientes. C6 pendiente. No motor, saneador, ORM, repositorios, endpoints ni IA nuevos.
- **Dependencias desbloqueadas:** contratos disponibles para T12/T13/T14/T16, pero todas siguen `TODO`; no se inician en este bloque. Integración local técnica verificada; la revisión humana de T11 queda a cargo del propietario.

## Cierre UI01 — 2026-11-06

- **Autorización:** petición explícita de frontal y aprobación de vista previa temporal, ADR-014. Integración local secuencial, sin rama, commits ni push. No se han completado T12–T18 ni modificado C1–C4.
- **Rutas:** `app/web/*` (HTML, CSS, JS e iconos Lucide locales/licencia), `app/api/preview.py`, `app/services/preview.py`, `app/schemas/preview.py`, `app/main.py`, `pyproject.toml`; tests de preview y smoke, README, arquitectura, contratos, ADR y roadmap.
- **Contrato:** GET `/` y recursos `/static/*`; POST `/preview/logs` multipart (`log_file`, `format`), 200 sin analysis_id ni persistencia. Siete endpoints v1 pendientes y sin redefinir. Contadores deterministas de preview, sin sustituir el motor estadístico T13.
- **Seguridad:** límite real de archivo y cuerpo multipart, UTF-8/BOM, extensiones y contenido, nombre base seguro, cierre de temporales, rechazo de origen externo, errores homogéneos y respuesta no-store. Log como texto en DOM, CSP local; sin SQL, red del proveedor IA ni logging del contenido. Anonimización todavía no implementada.
- **Tests ejecutados:** intérprete `c:\idp\LogAnalyzerAI_Copilot_Starter\.venv\Scripts\python.exe`, invocado con `&`, argumentos exactos de los gates finales:

| Argumentos del intérprete | Resultado real |
| --- | --- |
| `-m pytest 'c:\idp\LogAnalyzerAI_Copilot_Starter\tests' -q` | 600 passed, 1 warning, 9.80 s |
| `-m ruff check 'c:\idp\LogAnalyzerAI_Copilot_Starter'` | All checks passed |
| `-m ruff format --check 'c:\idp\LogAnalyzerAI_Copilot_Starter'` | 50 files already formatted |
| `-m mypy --config-file 'c:\idp\LogAnalyzerAI_Copilot_Starter\pyproject.toml' 'c:\idp\LogAnalyzerAI_Copilot_Starter\app' 'c:\idp\LogAnalyzerAI_Copilot_Starter\tests' 'c:\idp\LogAnalyzerAI_Copilot_Starter\examples\parse_logs.py'` | Success: no issues found in 50 source files |

- **JavaScript:** `node --check 'c:\idp\LogAnalyzerAI_Copilot_Starter\app\web\app.js'`, correcto con Node local. No requiere Node para ejecutar la aplicación.
- **Navegador real:** Playwright sobre localhost; subida Spring → 6 líneas/4 eventos/2 incidencias; detalle SQLTimeoutException y filtro ERROR; JSONL parcial → 2 eventos/1 línea no interpretada; búsqueda sin coincidencias; error FORMAT_MISMATCH con request_id; arrastre; paginación de 25 y límite visible 200 de 205; mensaje `<img onerror=...>` mostrado literalmente, sin imagen ni ejecución. El JSON generado para descarga contiene los datos y nombre esperados.
- **Responsive:** verificaciones y capturas en escritorio 1440 px y móviles 390/320 px; sin desbordamientos de controles ni solicitudes externas. Se corrigió el posicionamiento del encabezado accesible de la tabla y se versionaron CSS/JS para invalidar caché. Capturas locales de prueba fuera del repositorio.
- **Limitaciones:** Starlette/TestClient mantiene su warning conocido; ejecución Python 3.12. El navegador integrado no emitió el evento de descarga nativa; se verificó la generación del Blob JSON, no el guardado del archivo. Persisten los avisos Markdown previos y los pendientes ADR-012 (2–5)/C6. Usar solo datos sintéticos y localhost; no exposición pública.
- **Servidor en UI01:** `http://127.0.0.1:8000/`; sustituido posteriormente por el frontal independiente de UI02 en el puerto 5173. Arranque, uso y parada documentados en README. La revisión humana del frontal queda pendiente del propietario.

## Cierre UI02 — 2026-11-06

- **Autorización:** petición explícita de separar el frontal en otro proyecto y dejar el backend como microservicio (ADR-015). Trabajo local secuencial; sin commits ni push. Los proyectos son hermanos en el workspace; no se han creado repositorios nuevos.
- **Backend:** retirados montaje web y package-data; FastAPI sirve exclusivamente API/Swagger. `FRONTEND_ORIGINS` validado y CORS sin credenciales; subida admite únicamente origen propio o autorizado. Sin cambios en payload de preview, C1–C4, parsers, API v1, BD o IA.
- **Frontal:** recursos trasladados a `LogAnalyzerAI_Frontend/public/`, conservando diseño e iconos/licencia. `package.json`, lockfile, `server.js`, `test/server.test.js` y README propios. Servidor Node con `serve-handler` 6.1.7; `API_BASE_URL` y `PORT` independientes. Navegador → API directo, no proxy ni recepción de logs en el frontal.
- **Pruebas backend:** intérprete `.venv\Scripts\python.exe`, invocado con `&`, argumentos exactos de los gates finales:

| Argumentos del intérprete | Resultado real |
| --- | --- |
| `-m pytest 'c:\idp\LogAnalyzerAI_Copilot_Starter\tests' -q` | 613 passed, 1 warning, 10.22 s |
| `-m ruff check 'c:\idp\LogAnalyzerAI_Copilot_Starter'` | All checks passed |
| `-m ruff format --check 'c:\idp\LogAnalyzerAI_Copilot_Starter'` | 50 files already formatted |
| `-m mypy --config-file 'c:\idp\LogAnalyzerAI_Copilot_Starter\pyproject.toml' 'c:\idp\LogAnalyzerAI_Copilot_Starter\app' 'c:\idp\LogAnalyzerAI_Copilot_Starter\tests' 'c:\idp\LogAnalyzerAI_Copilot_Starter\examples\parse_logs.py'` | Success: no issues found in 50 source files |

- **Pruebas frontal:** `npm test`, ejecutado desde su carpeta: recursos, configuración pública, CSP, no-store, HEAD, rutas desconocidas, aislamiento y sintaxis del JavaScript propio correctos. No necesita API para estas pruebas; Lucide se ejecuta en el navegador, no en el Node 12 del servidor.
- **Navegador:** Playwright, página frontal en 5173 y POST directo a 8000 → 200, CORS `http://127.0.0.1:5173`; Spring 6 líneas/4 eventos, filtro ERROR y detalle SQLTimeoutException. Enlace Swagger correcto, raíz y antiguo estático del backend → 404. Móvil 320 px: 2 eventos/1 línea no interpretada, documento de 320 px, botones de detalle contenidos en tabla con scroll horizontal. Error de formato legible con referencia; desconexión de API simulada sin apagarla, mensaje y reintento correctos. Sin recursos externos distintos de los dos procesos locales ni errores JavaScript en la carga nominal.
- **Limitaciones:** Python 3.12 y Node 12.22 locales; se recomienda Node LTS vigente porque 12 está fuera de soporte. Warning Starlette/TestClient y avisos Markdown previos, sin cambios. Descarga nativa de UI01 sigue sin confirmar. Sin despliegue público, auth, Docker, framework nuevo ni tareas T12–T18. El navegador integrado reajusta viewports: comprobaciones de interacción en páginas aisladas; capturas de prueba fuera del repositorio.
- **Entrega disponible:** frontal `http://127.0.0.1:5173/`, API técnica `http://127.0.0.1:8000/docs`; ambos procesos activos e independientes. Guías en los README de ambos proyectos y CONFIGURATION_SPEC. Revisión humana a cargo del propietario.

## Cierre T12 — 2026-11-09

- **Autorización:** el propietario aprobó T12 y las políticas de los puntos 3/4 de ADR-012 mediante consulta explícita; ADR-016. Trabajo local secuencial, sin subagentes, commits ni push. No autoriza T13–T18, cambios de C1–C4 o ampliaciones de la preview.
- **Archivos:** nuevos `app/services/grouping.py` y `tests/unit/test_grouping.py`; README, anexo técnico (aclaración aprobada), CONTRACT_FREEZE, DECISION_LOG y este tablero. No se modifican parsers, rutas/configuración HTTP ni el proyecto frontal.
- **RB:** RB-024..028; huella normativa del anexo 3.4. UUID/campos declarados equivalentes, números significativos y todos los discriminantes conservados; los textos completos participan antes del recorte, incluso después del carácter 1000/200/255/500. Marcadores de controles distintos de sus representaciones literales; entrada inmutable.
- **Salida:** tupla de `IssueGroup` C4, IDs UUID v4 nuevos, huellas C3 estables/versionadas, recuentos exactos y orden de primera aparición. Fechas de grupo solo cuando están completas y las disponibles del análisis son comparables; MIXED/NONE sin intervalo. Sin inventar UTC para fechas locales. Sin muestras hasta el saneado y extracción de evidencias.
- **Comandos:** intérprete `c:\idp\LogAnalyzerAI_Copilot_Starter\.venv\Scripts\python.exe`, invocado con `&` en PowerShell; argumentos exactos de los gates finales:

| Argumentos del intérprete | Resultado real |
| --- | --- |
| `-m pytest 'c:\idp\LogAnalyzerAI_Copilot_Starter\tests\unit\test_grouping.py' -q` | 65 passed, 1 warning |
| `-m pytest 'c:\idp\LogAnalyzerAI_Copilot_Starter\tests' -q` | 678 passed, 1 warning, 13.62 s; exit 0 |
| `-m ruff check 'c:\idp\LogAnalyzerAI_Copilot_Starter'` | All checks passed |
| `-m ruff format --check 'c:\idp\LogAnalyzerAI_Copilot_Starter'` | 52 files already formatted |
| `-m mypy --config-file 'c:\idp\LogAnalyzerAI_Copilot_Starter\pyproject.toml' 'c:\idp\LogAnalyzerAI_Copilot_Starter\app' 'c:\idp\LogAnalyzerAI_Copilot_Starter\tests' 'c:\idp\LogAnalyzerAI_Copilot_Starter\examples\parse_logs.py'` | Success: no issues found in 52 source files |

- **Integración probada:** los cinco logs de `examples` pasan por los parsers reales y el agrupador; duplicar cada archivo conserva huellas y duplica ocurrencias por grupo y severidad. No es una prueba de persistencia ni un flujo HTTP de análisis completo.
- **Limitaciones:** Python 3.12 local; aviso conocido Starlette/TestClient. Sin T15, el módulo no garantiza ausencia de secretos; no se expone ni guarda su salida. Preview y CLI mantienen sus contratos anteriores y no muestran grupos. ADR-012 puntos 2/5 y C6 siguen pendientes. Los avisos Markdown previos no se reformatean fuera del alcance.
- **Siguiente dependencia:** T13 (estadísticas, timeline y calidad) dispone del agrupador; T14–T18 siguen TODO. Integración técnica local verificada; revisión humana a cargo del propietario.

## Cierre T13 — 2026-11-09

- **Alcance:** continuación solicitada del motor, T13 y ADR-017 (decisión interna compatible). Ejecución secuencial, sin subagentes, commits ni push. C1–C4, parsers, agrupador, contratos HTTP y frontal sin cambios. T14–T18 no se inician.
- **Archivos:** nuevos `app/services/statistics.py` y `tests/unit/test_statistics.py`; README, CONTRACT_FREEZE, DECISION_LOG y este tablero. Sin dependencias nuevas ni modificación de especificaciones normativas históricas.
- **RB:** CU-03, RB-031..036: líneas/eventos/grupos separados; siete severidades completas; incidencias exactas y grupos coherentes por nivel, únicos y de un análisis. No se extrapola contenido descartado ni se asignan fechas ausentes.
- **Tiempo:** intervalos ocupados de 15 minutos con orden cronológico; ZONED/UTC y UNZONED/LOCAL sin inferir zonas. MIXED/NONE sin serie ni intervalo global. Cobertura parcial señalada con recuentos físicos. Años 1/9999 y cambio de día sin expandir huecos ni desbordar fechas.
- **HTTP/calidad:** cinco clases con denominador total_requests explícito; diez rutas de error por método/ruta/estado, orden estable. Rutas incompletas o incompatibles con C4 fuera del ranking y advertidas, sin perder sus estados. Códigos C4 de calidad, IDs UUID v4 y fecha operativa explícita; mensajes genéricos sin contenido del log, sin muestras o redacciones ficticias.
- **Comandos:** intérprete `c:\idp\LogAnalyzerAI_Copilot_Starter\.venv\Scripts\python.exe`, invocado con `&` en PowerShell; argumentos exactos de los gates finales:

| Argumentos del intérprete | Resultado real |
| --- | --- |
| `-m pytest 'c:\idp\LogAnalyzerAI_Copilot_Starter\tests\unit\test_statistics.py' -q` | 54 passed, 1 warning, 0.38 s |
| `-m pytest 'c:\idp\LogAnalyzerAI_Copilot_Starter\tests' -q` | exit 0; resumen total/duración no recuperado |
| `-m ruff check 'c:\idp\LogAnalyzerAI_Copilot_Starter'` | All checks passed |
| `-m ruff format --check 'c:\idp\LogAnalyzerAI_Copilot_Starter'` | 54 files already formatted |
| `-m mypy --config-file 'c:\idp\LogAnalyzerAI_Copilot_Starter\pyproject.toml' 'c:\idp\LogAnalyzerAI_Copilot_Starter\app' 'c:\idp\LogAnalyzerAI_Copilot_Starter\tests' 'c:\idp\LogAnalyzerAI_Copilot_Starter\examples\parse_logs.py'` | Success: no issues found in 54 source files |

- **Recuperación de salida:** pytest completo se repitió con `| Select-Object -Last 12` porque la herramienta cortó su progreso; tampoco devolvió el resumen final. `Write-Output ("Codigo de salida del ultimo pytest: {0}" -f $LASTEXITCODE)` en la misma sesión confirmó 0. No se declara un número total ni duración no observados.
- **Integración:** cinco ejemplos reales pasan por parser, T12, T13 y snapshot C4 validado. Para anidar estadísticas se conserva el payload Python con alias HTTP (`model_dump(by_alias=True)`); no se cambian modelos congelados ni se elude validación. Es una prueba de agregados en memoria, no de HTTP/SQLite.
- **Limitaciones:** Python 3.12; aviso conocido Starlette/TestClient y avisos Markdown previos. T15 aún debe sanear rutas antes de persistencia/IA. La preview y el frontal siguen sin grupos, timeline o nuevas advertencias. No hay saneado, almacenamiento ni diagnóstico nuevos. ADR-012 puntos 2/5 y C6 siguen pendientes.
- **Siguiente bloque:** T14, validación de entradas y Markdown; después T15 y T16–T18 para integrar la ingestión persistida. Revisión humana a cargo del propietario.

## Cierre T14 — 2026-11-09

- **Autorización:** petición expresa de pasar a T14; ADR-018. Trabajo local secuencial, sin subagentes, commits ni push. Sin T15, persistencia, IA o ampliación del frontal/API v1. Los archivos de agrupación/estadísticas modificados previamente por el usuario no se editan.
- **Archivos:** nuevos `app/security/__init__.py`, `app/security/upload_validation.py` y `tests/unit/test_upload_validation.py`; integración en `app/services/preview.py` y `app/api/preview.py`, tests `tests/integration/test_preview.py`; README, CONTRACT_FREEZE, DECISION_LOG y este tablero. Sin dependencias nuevas.
- **RB:** RB-001..009 y RB-037..042; extensiones, bytes reales, UTF-8/BOM y ausencia de binario/contenido vacío. Contexto opcional y rechazo conjunto si es inválido; Markdown libre como datos, sin enlaces ni ejecución, independiente del parser y hechos deterministas.
- **Frontera:** lectura estructural asíncrona, bloques de hasta 64 KiB y límite+1 como máximo, incluidos lectores parciales. Límites reducidos, no ampliables sobre 2 MiB/20 KiB. Resultados inmutables con texto, nombre base, tamaño/hash originales. Application trim 1–120, formato enum/AUTO, campos inválidos rechazados. El detector sigue validando la estructura del log.
- **Compatibilidad:** preview reutiliza lector/validador sin cambiar respuesta, CORS, 200 sin analysis_id ni campos admitidos. Context/application siguen rechazados y `/api/v1/analyses` sigue sin implementarse. El propietario HTTP mantiene el cierre de temporales en `finally`; las cancelaciones del lector se propagan.
- **Comandos:** intérprete `c:\idp\LogAnalyzerAI_Copilot_Starter\.venv\Scripts\python.exe`, invocado con `&` en PowerShell; argumentos exactos de los gates finales:

| Argumentos del intérprete | Resultado real |
| --- | --- |
| `-m pytest 'c:\idp\LogAnalyzerAI_Copilot_Starter\tests\unit\test_upload_validation.py' 'c:\idp\LogAnalyzerAI_Copilot_Starter\tests\integration\test_preview.py' -q` | 135 passed, 1 warning; regresión final también cubre el último ajuste del test de inmutabilidad |
| `-m pytest 'c:\idp\LogAnalyzerAI_Copilot_Starter\tests' -q --junitxml "$env:TEMP\loganalyzer-t14-junit.xml"` | JUnit: 827 tests, failures=0, errors=0, skipped=0; 18.586 s |
| `-m ruff check 'c:\idp\LogAnalyzerAI_Copilot_Starter'` | All checks passed |
| `-m ruff format --check 'c:\idp\LogAnalyzerAI_Copilot_Starter'` | 57 files already formatted |
| `-m mypy --config-file 'c:\idp\LogAnalyzerAI_Copilot_Starter\pyproject.toml' 'c:\idp\LogAnalyzerAI_Copilot_Starter\app' 'c:\idp\LogAnalyzerAI_Copilot_Starter\tests' 'c:\idp\LogAnalyzerAI_Copilot_Starter\examples\parse_logs.py'` | Success: no issues found in 57 source files |

- **Evidencia:** informe fuera del repositorio leído con `Select-Xml`, XPath `/testsuites/testsuite`, para recuperar recuentos sin depender de la salida recortada del terminal. 89 casos nuevos de validación y seis HTTP nuevos; 135 casos focales incluyen la regresión anterior de preview.
- **Navegador:** Playwright en pestaña aislada, cerrada al terminar: frontal5173 → API8000; ejemplo Spring devuelve 6 líneas, 4 eventos y 2 incidencias. Archivo binario sintético con control C0 devuelve INVALID_TEXT_ENCODING con referencia legible. La pestaña original del usuario no se altera; ningún cambio de diseño.
- **Limitaciones:** Python 3.12, warning conocido de Starlette/TestClient y avisos Markdown previos. Validar no anonimiza: el contexto puede seguir conteniendo secretos y su hash original no sustituye al hash depurado de T15. No certifica una transacción SQL ni implementación de API-01, pendientes de T18/T20. C1–C4, parsers y modelos del motor sin cambios; ADR-012 puntos 2/5 y C6 siguen pendientes.
- **Siguiente bloque:** T15, saneado de secretos antes de C4/BD/IA. T16–T18 siguen TODO para la ingestión persistida. Revisión humana a cargo del propietario.

## Cierre T06-R1 — 2026-11-09

- **Autorización:** petición expresa de admitir la cabecera del log Java, ADR-019; RB-012..021. Ampliación acotada del perfil SPRING_BOOT, no un quinto formato. C1–C4, detector, API, frontend y cambios del usuario en T14 intactos. T15 y restantes TODO no se implementan. Sin subagentes, dependencias, commits ni push.
- **Archivos:** `app/parsers/spring_boot.py`, `tests/unit/parsers/test_spring_boot.py`, `tests/integration/test_preview.py`; README, CONTRACT_FREEZE, DECISION_LOG y este tablero. Solo datos sintéticos, sin copiar el adjunto privado a fixtures o ejemplos.
- **Escenarios:** cabecera `DD MMM YYYY HH:MM:SS,mmm [thread] LEVEL logger:linea - mensaje`, doce meses ingleses independientes del locale, niveles y FATAL, fecha local, bisiesto/fechas inválidas, campos obligatorios, mensaje vacío, JSON/MDC conservado, excepciones completas y alternancia con cabeceras estándar. Preview AUTO/SPRING_BOOT con BOM y rechazo de fecha imposible. 35 casos unitarios y tres HTTP nuevos.
- **Comandos:** intérprete `c:\idp\LogAnalyzerAI_Copilot_Starter\.venv\Scripts\python.exe`, invocado con `&` en PowerShell; argumentos ejecutados:

| Argumentos del intérprete | Resultado real |
| --- | --- |
| `-m pytest 'c:\idp\LogAnalyzerAI_Copilot_Starter\tests\unit\parsers\test_spring_boot.py' -q -k custom_java_header` | Fallo inicial esperado: cero eventos, reproduce el problema |
| `-m pytest 'c:\idp\LogAnalyzerAI_Copilot_Starter\tests\unit\parsers\test_spring_boot.py' 'c:\idp\LogAnalyzerAI_Copilot_Starter\tests\integration\test_preview.py' -q` | 127 passed, 1 warning, también tras el ajuste final de estilo |
| `-m pytest 'c:\idp\LogAnalyzerAI_Copilot_Starter\tests' -q --junitxml "$env:TEMP\loganalyzer-java-header-junit.xml"` | JUnit: 865 tests, failures=0, errors=0, skipped=0; 15.090 s |
| `-m ruff check 'c:\idp\LogAnalyzerAI_Copilot_Starter'` | All checks passed |
| `-m ruff format --check 'c:\idp\LogAnalyzerAI_Copilot_Starter'` | 57 files already formatted |
| `-m mypy --config-file 'c:\idp\LogAnalyzerAI_Copilot_Starter\pyproject.toml' 'c:\idp\LogAnalyzerAI_Copilot_Starter\app' 'c:\idp\LogAnalyzerAI_Copilot_Starter\tests' 'c:\idp\LogAnalyzerAI_Copilot_Starter\examples\parse_logs.py'` | Success: no issues found in 57 source files |

- **Navegador:** pestaña aislada cerrada al terminar, archivo sintético del nuevo patrón: frontal5173→API8000, 200, 4 líneas/2 eventos, DEBUG=1/ERROR=1 y excepción completa; dos filas renderizadas. La pestaña y el archivo seleccionado por el usuario no se alteran. No se prueba ni se reproduce el contenido del log privado.
- **Límites:** solo esta gramática adicional, no Java arbitrario. Fechas sin zona permanecen locales; JSON/MDC no produce campos de servicio o HTTP inferidos. Sigue sin saneado, persistencia ni IA; usar datos sintéticos/localhost. Python 3.12 y warning conocido de Starlette/TestClient. Próximo bloque de M2: T15.

## Cierre T15 — 2026-11-09

- **Autorización:** petición expresa de comenzar T15, ADR-020; RB-044/055/056, anexo 3.3/3.5 y SECURITY_AI. Trabajo local secuencial, sin subagentes, dependencias, commits ni push. T16–T18 y frontend no se adelantan; validadores/tests T14 modificados por el usuario intactos.
- **Archivos:** nuevos `app/security/sanitization.py` y `tests/unit/test_sanitization.py`; docstring de `app/security/__init__.py`; README, CONTRACT_FREEZE, DECISION_LOG, SECURITY_AI y este tablero. No cambios de C1–C4, parsers, agrupación, estadísticas, API o SQL.
- **Resultado:** saneado puro versionado 1.0, etiquetas no reversibles, campos/cabeceras/tokens/emails/IP/URLs/claves privadas; lectura de URLs estructurada sin red. Extractos saneados antes del límite de 1200, contexto C4 con nombre depurado, tamaño original y hash del texto saneado. Resultado inmutable sin copia cruda; errores de contexto genéricos.
- **Cobertura:** 157 tests sintéticos. Incluyen asignaciones JSON/CLI y claves AWS, rutas relativas/URLs con nombres codificados y fragmentos, IPv4/IPv6 válidas y falsas, puntuación, idempotencia, límites 1199/1200/1201, Markdown completo de 20 KiB con expansión, controles/surrogates, fallo seguro y ausencia de operaciones externas en Markdown hostil. Muestra/contexto C4 sin los secretos comprobados y hechos del motor intactos.
- **Comandos:** intérprete `c:\idp\LogAnalyzerAI_Copilot_Starter\.venv\Scripts\python.exe`, invocado con `&` en PowerShell; gates finales ejecutados:

| Argumentos del intérprete | Resultado real |
| --- | --- |
| `-m pytest 'c:\idp\LogAnalyzerAI_Copilot_Starter\tests\unit\test_sanitization.py' -q` | 157 passed, 1 warning |
| `-m pytest 'c:\idp\LogAnalyzerAI_Copilot_Starter\tests' -q --junitxml "$env:TEMP\loganalyzer-t15-final-junit.xml"` | 1022 passed, 1 warning, 10.86 s; JUnit fuera del repositorio |
| `-m ruff check 'c:\idp\LogAnalyzerAI_Copilot_Starter'` | All checks passed |
| `-m ruff format --check 'c:\idp\LogAnalyzerAI_Copilot_Starter'` | 59 files already formatted |
| `-m mypy --config-file 'c:\idp\LogAnalyzerAI_Copilot_Starter\pyproject.toml' 'c:\idp\LogAnalyzerAI_Copilot_Starter\app' 'c:\idp\LogAnalyzerAI_Copilot_Starter\tests' 'c:\idp\LogAnalyzerAI_Copilot_Starter\examples\parse_logs.py'` | Success: no issues found in 59 source files |

- **Límites:** Python 3.12; warning conocido de Starlette/TestClient. La redacción es heurística, con falsos positivos/negativos: no anonimiza todas las personas/identificadores ni secretos arbitrariamente ofuscados. No neutraliza por sí sola prompt injection. No existe todavía BD/proveedor para comprobar sus flujos reales; los payloads se validan en memoria mediante C4.
- **Traspaso:** T18 aplicará T15 a todo texto persistible completo antes del recorte, sin alterar agrupación/huellas, seleccionará hasta tres muestras y generará advertencias según resultados reales. Preview/CLI siguen mostrando texto sin sanear; no se promete protección nueva en pantalla. Próximo bloque: T16, ORM de siete tablas y migración inicial. Revisión humana a cargo del propietario.

## Cierre UI03 — 2026-11-09

- **Autorización:** petición expresa de llevar todas las funcionalidades existentes del backend al frontal; ADR-021. No se implementan persistencia, API v1 ni IA; no hay nuevas dependencias, ramas, commits o push. Se preservan los cambios del usuario en el saneador y sus tests.
- **Archivos:** adaptador/router/DTO/tests de preview y clave canónica pública de agrupación; HTML/CSS/JavaScript y prueba de recursos del proyecto frontal. README de ambos proyectos, arquitectura, contratos, ADR, roadmap, seguridad y este tablero actualizados.
- **Resultado:** aplicación/contexto opcionales; pestañas de eventos, grupos con filtros/orden/huella/muestras, estadísticas temporales/HTTP y contexto; avisos de calidad y saneado. Datos saneados antes del recorte y exportación. Grupos/estadísticas sobre todos los eventos; tabla de eventos limitada a 200, páginas de 25 y hasta tres muestras por grupo. Sin hashes originales/contexto ni analysis_id públicos.
- **Verificación Python:** intérprete `.venv/Scripts/python.exe`; `-m pytest tests/integration/test_preview.py -q`: 63 passed, 1 warning. `-m pytest tests -q --junitxml "$env:TEMP\loganalyzer-ui03-final-junit.xml"`: **1036 passed, 1 warning, 13.33 s**. `-m ruff check` limpio, `-m ruff format --check` 59 archivos formateados y mypy estricto sobre app/tests/examples limpio en 59 archivos. Directorio/configuración absolutos del proyecto en los comandos ejecutados.
- **Verificación frontal:** `npm --prefix 'c:\idp\LogAnalyzerAI_Frontend' test` y `run check` pasan. Navegador real con archivos sintéticos: filtros, tres muestras máximas, paginación de 205 eventos/30 grupos, timeline, teclado, contexto ausente, resumen Nginx, Markdown vacío/excesivo/extensión/UTF-8 inválido y reintento. JSON/Markdown exportados sin los secretos sintéticos comprobados; HTML adjunto no ejecutado. Anchos efectivos 320/390/1280 sin overflow de documento, severidades y clases HTTP largas sin colisiones. Capturas temporales fuera del repositorio.
- **Límites:** Python 3.12 y warning Starlette/TestClient conocido; Node 12 local fuera de soporte, recomendar LTS. Saneado heurístico, no anonimato total ni defensa suficiente frente a prompt injection. Capturas del navegador integrado pueden cambiar el viewport; guardado nativo de descargas no confirmado. Solo localhost y datos sintéticos; la CLI sigue mostrando datos sin sanear.
- **Traspaso:** T16 sigue TODO, seguido de repositorios e ingestión persistida T17/T18. La preview no equivale al DTO contractual ni a un análisis guardado; no persistir sus eventos. Mantener el frontal contra la ruta temporal hasta la futura migración documentada. Revisión humana a cargo del propietario.

## Cierre T16 — 2026-11-09

### Identidad

- **TASK-ID / hito:** T16 / M2, completado el 2026-11-09.
- **Alcance autorizado:** petición expresa de comenzar T16; modelos, conexiones, migración y pruebas de infraestructura. T17/T18, C6, API v1, frontend y proveedor IA no se adelantan.
- **Branch/worktree/base commit:** trabajo local; sin nueva rama, commit o push.
- **Archivos modificados:** `app/db/__init__.py`, `engine.py`, `models.py`; `alembic.ini`, `migrations/env.py`, `script.py.mako`, `versions/0001_initial.py`; `tests/integration/test_persistence.py`; dependencias SQLAlchemy/Alembic en pyproject. README, arquitectura, contratos, ADR, roadmap, seguridad, operación y tablero alineados.
- **Archivos fuera de alcance tocados:** ninguno; parsers, agrupación, estadísticas, validadores y saneador del usuario intactos.

### Contrato y decisiones

- **RB/CU/API/ADR afectados:** anexo Parte I, esquema SQL y ADR-022; persistencia mínima e integridad referencial, sin cambios de rutas HTTP.
- **Contratos congelados respetados:** sí, C1–C4 sin cambios; esquema contrastado con SQL de referencia en otra base temporal, seis FK e índices incluidos. Alembic añade únicamente su tabla técnica de control.
- **Supuestos nuevos:** ninguno funcional; representación TEXT y PK no nulas conforme al anexo. Transacciones DDL explícitas compatibles con Python 3.11+.
- **Cambios de contrato propuestos:** ninguno; C6 se definirá en T17.

### Pruebas verificables

101 pruebas nuevas, solo sobre bases temporales: límites/nulos, huellas por análisis, órdenes de muestra, estados diagnóstico, defaults por comparación de esquema, cascadas aisladas y rollback del agregado completo. ORM con fechas UTC/local y nulos; CLI Alembic real y modo offline.

| Comando con `.venv/Scripts/python.exe` | Resultado real |
| --- | --- |
| `-m pytest tests/integration/test_persistence.py -q --junitxml "$env:TEMP\loganalyzer-t16-focused-repaired-junit.xml"` | 101 tests; 0 fallos/errores/omitidos, 15.124 s |
| `-m pytest tests -q --junitxml "$env:TEMP\loganalyzer-t16-final-junit.xml"` | 1137 tests; 0 fallos/errores/omitidos, 25.942 s |
| `-m ruff check .` | All checks passed |
| `-m ruff format --check .` | 65 files already formatted |
| `-m mypy --config-file pyproject.toml app tests migrations examples/parse_logs.py` | Success: no issues found in 65 source files |

- **Evidencia:** comandos ejecutados con rutas absolutas desde el workspace; filas anteriores expresadas desde la raíz para reproducirlas. JUnit fuera del repositorio y leído con Select-Xml, sin inferir totales de progreso parcial. Dependencias instaladas SQLAlchemy 2.1.8/Alembic 1.20.1; entorno Python 3.12, Python 3.11 no ejecutado y warning Starlette/TestClient conocido.

**No probado / por qué:** Python 3.11 y otros sistemas operativos no disponibles en esta ejecución; bases personales excluidas deliberadamente. Persistencia desde API/frontal fuera de T16. Permanecen avisos Markdown previos, sin limpieza ajena.

### Revisión de seguridad

- **Logs o Markdown sin depurar almacenados:** no; solo fixtures sintéticas, ninguna base personal modificada. El esquema no incorpora eventos originales ni campos raw.
- **Llamadas externas desde tests:** no; las descargas fueron exclusivamente instalación de dependencias, no pytest.
- **Credenciales o PII en fixtures/logging:** no; datos sintéticos y parámetros SQL ocultos en excepciones SQLAlchemy.
- **Dependencias añadidas:** SQLAlchemy 2.x y Alembic, exigidas por el contrato ORM/migraciones; sin gestor nuevo.

### Resultado

- **Qué funciona ahora:** siete tablas de negocio y seis índices equivalentes al SQL acordado; claves foráneas CASCADE por conexión, PK no nulas, CHECK/UNIQUE y versiones por defecto. Fechas/JSON/UUID TEXT sin conversión implícita de zonas. Motor sin estado global, BEGIN explícito y migración independiente de los modelos, sin auto-inicialización de la aplicación.
- **Qué falta / riesgos:** repositorios C6/T17 y caso de uso T18, sin guardado en pantalla. Las tablas no sanean ni validan todo C4; SQL directo permite un análisis sin estadísticas, algo que T18 debe impedir en una transacción completa. No mezclar SQL manual/Alembic; downgrade destruye datos y solo se probó con fixtures.
- **Pasos para reproducir:** desde raíz, instalar `.[dev]` y ejecutar los comandos anteriores. Para una base local nueva, crear `data/` y ejecutar `python -m alembic upgrade head`, `current` y `check`; instrucciones detalladas en README/operación.
- **Qué aprendimos de Python:** las clases `Mapped` describen tablas, no saneadores; Alembic versiona DDL. Controlar BEGIN evita el commit implícito de DDL del driver SQLite y permite rollback verificable.
- **Recomendación:** listo para integración y revisión humana; T17 desbloqueado para congelar C6 y desarrollar repositorios/transacciones. No comenzar el siguiente bloque automáticamente.

## Cierre T17 — 2026-11-09

### Identidad T17

- **TASK-ID / hito:** T17 / M2, completado el 2026-11-09.
- **Alcance autorizado:** continuar T17: contrato C6, repositorio SQLite, consultas, transacciones/cascadas y pruebas. Sin T18, endpoints v1, cambios frontend ni IA.
- **Branch/worktree/base commit:** trabajo local; sin nueva rama, commit o push.
- **Archivos modificados:** nuevos `app/domain/persistence.py`, `app/db/repository.py`, `tests/contract/test_persistence_gateway_contract.py` y `tests/integration/test_repository.py`. README, arquitectura, contratos, ADR-023, roadmap, seguridad, operación y tablero alineados.
- **Archivos fuera de alcance tocados:** ninguno; modelos/motor/migración y pruebas T16 modificados por el usuario se conservaron. Sin cambios en parsers, motor determinista, saneador ni frontal.

### Contrato y decisiones T17

- **RB/CU/API/ADR afectados:** persistencia mínima e integridad del anexo Parte I, filtros/orden/páginas de API-02/API-04 y borrado en cascada API-07; ADR-023. Sin implementar sus rutas HTTP.
- **Contratos congelados respetados:** C1–C4 y SQL intactos. C6 congelado con `save/get/list_analyses/list_groups/delete`, valores inmutables y errores propios sin SQL/valores sensibles. No añade métodos de transición IA de T27.
- **Supuestos nuevos:** fechas TEXT escritas por este adaptador con precisión fija de microsegundos para ordenar y filtrar, conservando UTC/local; filtros exactos Unicode mediante función determinista por conexión. Sin datos previos que migrar.
- **Cambios de contrato propuestos (NO aplicados):** ninguno público; C6 es la frontera interna prevista para T17.

### Pruebas verificables T17

43 casos nuevos: 14 contractuales y 29 de integración sobre Alembic real en bases temporales. Se prueban HTTP/alias, timeline UTC/local, contexto/hash/avisos, cuatro calidades temporales, conflictos y rollback tardío, borrado fallido, siete tablas en cascada sin afectar otro análisis, corrupción, filtros Unicode/inyección, páginas/empates/nulos, cero incidencias y muestras máximas ordenadas. Lecturas por lotes: historial 2 SELECT, página de grupos 4 y agregado 6 con cinco grupos.

| Comando con `.venv/Scripts/python.exe` | Resultado real |
| --- | --- |
| `-m pytest tests/contract/test_persistence_gateway_contract.py -q` | 14 passed; 1 warning conocido |
| `-m pytest tests/integration/test_repository.py -q --junitxml "$env:TEMP\loganalyzer-t17-repository.xml"` | 29 passed; 1 warning, 4.40 s |
| `-m pytest tests -q --junitxml "$env:TEMP\loganalyzer-t17-final-junit.xml"` | 1180 tests; 0 fallos/errores/omitidos, 34.174 s |
| `-m ruff check .` | All checks passed |
| `-m ruff format --check .` | 69 files already formatted |
| `-m mypy --config-file pyproject.toml app tests migrations examples/parse_logs.py` | Success: no issues found in 69 source files |

- **Evidencia:** comandos reales con rutas absolutas desde el workspace, expresados aquí relativos a la raíz. JUnit final leído con Select-Xml tras salida parcial de terminal, no se infieren totales. Editor sin errores en los cuatro archivos Python nuevos.
- **No probado / por qué:** Python 3.11 y otros sistemas operativos no disponibles; ejecución Windows/Python 3.12. Bases personales, ingestión HTTP, frontend y proveedor real excluidos por alcance. Warning Starlette/TestClient y avisos Markdown previos permanecen, sin limpieza ajena.

### Revisión de seguridad T17

- **Logs o Markdown sin depurar almacenados:** no en los escenarios implementados; solo datos sintéticos, contexto/muestras depurados y sin eventos originales. C4/repository no detectan secretos: saneado previo T15 obligatorio en T18.
- **Llamadas externas desde tests:** no; sin proveedor IA ni red.
- **Credenciales o PII en fixtures/logging:** no; datos sintéticos. Filtros parametrizados y excepciones genéricas, sin SQL/driver/payload visible.
- **Dependencias añadidas:** ninguna; se reutilizan SQLAlchemy/Alembic de T16.

### Resultado T17

- **Qué funciona ahora:** escritura atómica completa sin sobrescritura, reconstrucción C4, historial/resumen y grupos filtrados/paginados, diagnóstico existente como indicador y borrado físico aislado en cascada. Una conexión/transacción por operación, sin sesiones globales ni N+1. Ausente se distingue de página vacía; fallo tardío no deja filas parciales.
- **Qué falta / riesgos:** T18 integrará validación/parsers/agrupación/estadísticas/T15/C4/C6. No hay guardado en pantalla ni API v1. El repositorio no sanea ni recalcula huellas; SQL directo evita sus invariantes. Transiciones de diagnóstico quedan para T27.
- **Pasos para reproducir:** desde raíz y entorno instalado, ejecutar pytest de ambos archivos T17 o toda la suite y los gates anteriores; las pruebas migran sus propias bases temporales. README explica inicialización de una base nueva si se necesita, sin ejecutar migraciones por rutina sobre datos personales.
- **Qué aprendimos de Python:** un `Protocol` expresa el contrato por métodos sin obligar a herencia; `with engine.begin()` confirma al salir con éxito o revierte ante excepción. `model_copy` no valida cambios: el adaptador revalida C4 mediante JSON con alias HTTP antes de guardar.
- **Recomendación:** listo para integración y revisión humana; T18 desbloqueado, no iniciado automáticamente. M2 todavía no completo.

## Cierre T18 — 2026-11-09

### Identidad T18

- **TASK-ID / hito:** T18 / M2, completado el 2026-11-09. M2 completo como servicio interno, no como API v1.
- **Alcance autorizado:** petición expresa de comenzar T18: integrar validación/parsers/motor/saneado/C4/C6 y probar persistencia atómica. Sin T19/T20, frontend ni IA.
- **Branch/worktree/base commit:** trabajo local; sin nueva rama, commit o push.
- **Archivos modificados:** nuevos `app/services/ingestion.py` y `tests/integration/test_ingestion.py`; README, arquitectura, contratos, ADR-024, roadmap, seguridad, operación y tablero alineados.
- **Archivos fuera de alcance tocados:** ninguno; cambios actuales del usuario en C6, repositorio y pruebas T17 preservados, igual que modelos/migraciones, parsers, motor, saneador y frontend.

### Contrato y decisiones T18

- **RB/CU/API/ADR afectados:** RB-001..007, RB-023..044, CU de análisis y anexo de persistencia/API-01, ADR-024. No implementa ni cambia el contrato HTTP.
- **Contratos congelados respetados:** C1–C4/C6 intactos; solo consume sus funciones públicas. SQL de siete tablas sin cambios; sin fila inicial de diagnóstico ni eventos persistidos.
- **Supuestos nuevos:** primeras tres ocurrencias por grupo, sin prometer otros criterios de representatividad; `parser_version=1.0.0` identifica este conjunto inicial de parsers. Aviso de recorte para textos de presentación realmente limitados, sin inventar líneas afectadas. Límites y máximos siguen los contratos existentes.
- **Cambios de contrato propuestos (NO aplicados):** ninguno público; se documenta la firma del nuevo caso de uso interno. Adaptador HTTP, DI y DTOs permanecen para M3.

### Pruebas verificables T18

51 casos nuevos, SQLite temporal y migraciones Alembic reales, reutilizando fixtures C6. Cinco ejemplos AUTO/selección explícita; invariantes de recuentos, primeras tres muestras de siete ocurrencias, Java multilínea, hashes/BOM, cuatro calidades temporales, cero incidencias y repetición independiente. Secretos sintéticos ausentes de todas las filas, incluidos metadatos/excepción/logger/contexto y rutas HTTP; colisiones tras redacción no fusionan grupos. Contexto hostil sin cambios de estadísticas ni ejecución/red. Límites exactos y +1 byte (2MiB/20KiB y reducidos), rechazo antes de save y errores seguros. Trigger en última advertencia revierte todo lo nuevo sin afectar análisis previo.

| Comando con `.venv/Scripts/python.exe` | Resultado real |
| --- | --- |
| `-m pytest tests/integration/test_ingestion.py -q --junitxml "$env:TEMP\loganalyzer-t18-focused.xml"` | 51 passed; 1 warning conocido, 6.85 s |
| `-m pytest tests -q --junitxml "$env:TEMP\loganalyzer-t18-final-junit.xml"` | 1231 tests; 0 fallos/errores/omitidos, 50.550 s |
| `-m pytest tests/integration/test_ingestion.py -q -k 'java_continuations or http_paths_queries'` | 2 passed; 49 deselected, 1 warning, 1.12 s; tras ajustes solo de estilo |
| `-m ruff check --output-format concise .` | All checks passed |
| `-m ruff format --check .` | 71 files already formatted |
| `-m mypy --config-file pyproject.toml app tests migrations examples/parse_logs.py` | Success: no issues found in 71 source files |

- **Evidencia:** comandos ejecutados con rutas absolutas desde el workspace, expresados relativos a la raíz para reproducir. JUnit final leído con Select-Xml tras salida parcial; no se deducen totales del progreso. Editor de los dos archivos Python sin errores.
- **No probado / por qué:** Python 3.11 y otros sistemas operativos no disponibles; Windows/Python 3.12. Bases personales, HTTP 201/Location, frontal y proveedor real excluidos por alcance. Warning Starlette/TestClient y avisos Markdown previos permanecen. Sin validación visual necesaria al no tocar UI.

### Revisión de seguridad T18

- **Logs o Markdown sin depurar almacenados:** no en los flujos comprobados; solo agregados C4 y hasta tres muestras depuradas. No se guardan originales, eventos ni campos JSON desconocidos. Saneado heurístico, no garantía universal de anonimato.
- **Llamadas externas desde tests:** no; prueba con conexiones de red bloqueadas y Markdown tratado como datos.
- **Credenciales o PII en fixtures/logging:** no; todos los valores son sintéticos y se comprueba que no aparecen en filas ni logs. Errores SQL y preparación sin payloads sensibles.
- **Dependencias añadidas:** ninguna; reutiliza la infraestructura instalada.

### Resultado T18

- **Qué funciona ahora:** `ingest_log(..., gateway=...)` convierte archivos válidos en un snapshot saneado guardado atómicamente. No abre escritura antes de completar validación/parsing/saneado/C4; llama save una vez y devuelve solo tras éxito. Muestras con rangos/orden/UUID, contexto opcional, avisos/estado coherentes, cifras y huellas originales preservadas. Cada envío es independiente; sin IA.
- **Qué falta / riesgos:** T19 DTOs/errores HTTP, T20 POST multipart/201/Location, después consultas/reporte/borrado HTTP. El propietario HTTP debe acotar lecturas con read_limited, pasar límites de Settings y cerrar temporales. Preview y frontend siguen transitorios. Sanitización imperfecta; sin auth ni exposición pública.
- **Pasos para reproducir:** entorno instalado desde la raíz y comando de pruebas T18; las fixtures migran tmp_path, sin configurar IA ni modificar una base personal. Para consumo Python, inyectar C6 sobre motor/base migrada según README; no ejecutar migraciones por rutina sobre datos ajenos.
- **Qué aprendimos de Python:** con Pydantic estricto, `model_dump()` convierte una dataclass anidada como GroupFingerprint a dict; al validar un grupo en modo Python hay que conservar su instancia. El JSON C4 usa alias HTTP. Inyectar un Protocol permite separar el caso de uso del ORM y mantener una única transacción en el adaptador.
- **Recomendación:** listo para integración y revisión humana; M2 completo, T19 desbloqueado y no iniciado automáticamente.

## Cierre M3 (T19–T23), 2026-11-09

### Identidad M3

- **TASK-ID / hito:** T19–T23 / M3, completados con ADR-025.
- **Alcance autorizado:** petición «comienza con M3»: seis operaciones HTTP no-IA sobre M2, DTOs/errores, contrato y pruebas. Sin M4 ni conexión/rediseño del frontend.
- **Branch/worktree/base commit:** trabajo local secuencial; sin ramas, commits, push o subagentes.
- **Archivos modificados:** nuevos `app/api/analyses.py`, `app/api/dependencies.py`, `app/api/uploads.py`, `app/schemas/analyses.py`, `app/services/queries.py`, `tests/contract/test_analysis_dtos.py`, `tests/integration/test_analyses_api.py`. Ajustes en main, exception_handlers, router preview, C6/repositorio, fixture general, pruebas repository/preview. README, arquitectura, contratos, ADR, roadmap, seguridad, operación y tablero alineados.
- **Archivos fuera de alcance tocados:** ninguno. C6 se amplía solo para leer diagnóstico guardado y proteger DELETE según API-03/06/07; el transporte de preview se comparte para conservar límites/cierre. Su prueba histórica de v1 ausente se actualiza al hito actual. SQL, migraciones, T18, parsers, motor, saneador y frontend intactos.

### Contrato y decisiones M3

- **RB/CU/API/ADR afectados:** CU-01..05/07/08, RB-045/051/055..060/062..067, API-01/02/03/04/06/07, ADR-025. API-05 no se publica; no existe proveedor real/fake operativo todavía.
- **Contratos congelados respetados:** público HTTP del anexo y C1–C4/SQL intactos. C6 añade `get_diagnosis -> StoredDiagnosis|None` y error de borrado `DiagnosisInProgressError`; sin métodos de transición IA ni tablas nuevas. El DTO público de diagnóstico refleja el anexo, no congela aún AIProvider/C5 interno.
- **Supuestos nuevos:** DTOs separados de C4, reporte compacto máximo50 por frecuencia/ID, consulta de resultado guardado con cached=true. Motor/repositorio por lifespan sin conexiones al crearlo; esquema preparado fuera del arranque. La lista interna de temporales de Starlette completa la limpieza cuando parse no devuelve FormData; revisar al actualizar dependencia.
- **Cambios de contrato propuestos (NO aplicados):** ninguno público. No se introduce tope de page: una página posterior al total se devuelve vacía antes de ejecutar OFFSET, incluso si su entero excede SQLite.

### Pruebas verificables M3

74 casos HTTP nuevos y3DTO. Cinco ejemplos reales; contexto opcional/invalidación conjunta; UUIDv4 canónico, páginas/fechas/filtros válidos e inválidos y errores sin eco; límites reducidos exactos/+1; reporte55->50 y consultas sin reproceso/red. Estados IA mediante filas sintéticas, detalle solo estado/reporte completo guardado, FAILED seguro, DELETE409/204/404. Rollback HTTP, cascadas, cierre de temporal tras fallo del parser, OpenAPI único ErrorResponse, CORS/Location y cabeceras. Preview conserva su contrato.

| Comando con `.venv/Scripts/python.exe` | Resultado real |
| --- | --- |
| `-m pytest tests/integration/test_analyses_api.py tests/integration/test_preview.py tests/integration/test_repository.py tests/contract/test_analysis_dtos.py -q --junitxml "$env:TEMP\loganalyzer-m3-integration.xml"` | 169 passed; 1 aviso conocido, 18.59 s |
| `-m pytest -q --junitxml "$env:TEMP\loganalyzer-m3-final-junit.xml"` | 1308 tests; 0 fallos/errores/omitidos, 55.228 s |
| `-m ruff check .` | All checks passed |
| `-m ruff format --check .` | 78 files already formatted |
| `-m mypy app tests migrations examples/parse_logs.py` | Success: no issues found in 78 source files |

- **Evidencia:** JUnit final leído con Select-Xml tras salida de terminal parcial; no se estiman recuentos del progreso. Todos los comandos desde la raíz del backend. Los fallos iniciales detectaron OFFSET desbordado, temporal abierto y MIME OpenAPI; corregidos y repetida la misma suite. Después se corrigió la regresión de charset fuera de v1 sin relajar el test previo.
- **No probado / por qué:** Python3.11/otrosOS no disponibles. No proveedor IA, generación/cache/force/concurrencia real, ni frontend/navegador al no cambiar la UI. Ninguna base personal migrada; arranque/HTTP real no sustituye las pruebas transaccionales temporales. Aviso Starlette/TestClient y avisos Markdown previos permanecen.

### Revisión de seguridad M3

- **Logs/Markdown sin depurar almacenados:** no por los flujos probados; POST usa T18 y solo guarda C4 saneado. HTTP no devuelve eventos ni Markdown completo. Redacción heurística, no garantía universal de anonimato.
- **Llamadas externas desde tests:** no; red bloqueada en creación/consultas, sin proveedor configurado, reporte sin reproceso. Filas IA sintéticas no implican generación.
- **Credenciales/PII en fixtures/diffs/logging:** solo datos sintéticos; errores no exponen SQL, driver, cuerpo o valores recibidos. Last_error_code desconocido se convierte en INTERNAL_ERROR. Localhost/controlado, sin autenticación; CORS no reemplaza permisos.
- **Dependencias añadidas:** ninguna. Bases de pruebas en tmp_path y URL temporal en fixture general aun con DATABASE_URL de entorno; no se alteraron datos personales.

### Resultado M3

- **Qué funciona ahora:** POST201/Location de análisis real; historial/detalle/issues con filtros y páginas; reporte de datos guardados máximo50; DELETE físico204 con cascadas,404 si ausente y409 si IN_PROGRESS. Errores y OpenAPI uniformes; preview independiente sin cambios de salida. M3 completo.
- **Qué falta / riesgos:** M4 (T24–T29), AIProvider, prompt/fake/real, transición/lock/cache/force, POST diagnose y pruebas de inyección. Conectar frontend al guardado requiere petición propia. No exposición pública ni garantía de anonimización perfecta. Verificar compatibilidad de limpieza al actualizar Starlette.
- **Pasos para reproducir:** pruebas anteriores sin servidor/bases personales, o inicializar expresamente una base nueva con Alembic y usar Swagger/curl según README/operación. Arrancar no crea tablas; no ejecutar migraciones automáticamente sobre una base ajena.
- **Qué aprendimos de Python:** lifespan es un gestor de contexto asíncrono que acota recursos de la aplicación; Depends inyecta C6 sin SQL en el router. El trabajo síncrono de ingestión se ejecuta en threadpool. Pydantic proyecta DTOs explícitos en lugar de serializar el agregado interno. El finally cierra también los temporales en caminos de error.
- **Recomendación:** listo para integración técnica y revisión humana; siguiente T24, no iniciado automáticamente.

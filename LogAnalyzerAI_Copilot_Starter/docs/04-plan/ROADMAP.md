# Roadmap de ejecución incremental para Copilot

**MVP, no estimación contractual de horas.** Cada hito se cierra por pruebas y criterios de aceptación; no por cantidad de código generado. El propietario del proyecto revisa diffs, pruebas y explicaciones. Consultar [TASK_BOARD](TASK_BOARD.md) para IDs y [PARALLEL_WORK](PARALLEL_WORK.md) para concurrencia.

## Dependencias en forma de grafo

**Ampliacion autorizada ADR-027, posterior a UI04:** ACC01 (cuentas, sesiones/propiedad, bibliotecas y migracion 0002) y UI05 (acceso y recursos privados reutilizables). Implementacion y pruebas sobre bases temporales; activacion/adopcion de la base personal pendiente de autorizacion. No inicia M4/T24 ni incorpora diagnostico IA. Estado y evidencia en el tablero y ADR-027.

```mermaid
flowchart TD
 M0[M0 Bootstrap/herramientas] --> C1[C1 contrato evento/parser]
 M0 --> DB0[Esquema/ORM base]
 C1 --> PJ[Parser Spring]
 C1 --> PP[Parser Python]
 C1 --> PN[Parser Nginx]
 C1 --> PX[Parser JSON Lines]
 C1 --> SA[Sanitización]
 PJ --> PARS[Integración de parsers]
 PP --> PARS
 PN --> PARS
 PX --> PARS
 PARS --> AN[Estadísticas/agrupación]
 SA --> AN
 DB0 --> PE[Persistencia integrada]
 AN --> PE
 PE --> API[API REST lectura/subida]
 PE --> AI[Diagnóstico: fake/real]
 API --> E2E[Contratos HTTP y E2E]
 AI --> E2E
 E2E --> FIN[Cierre MVP]
```

## M0 — Bootstrap y reglas verificables

**Entrada:** solo documentación. **Resultado:** aplicación mínima ejecutable, proyecto Python, convenciones y tests smoke.

- Crear `pyproject.toml` con dependencias mínimas; establecer Python >=3.11, formato `ruff`, pruebas `pytest`, herramientas de tipado elegidas justificadamente.
- Crear `.venv` local (ignorada por Git), paquete `app/`, main con FastAPI y documentación `/docs`, configuración segura, excepción homogénea sin añadir endpoint público de negocio fuera de especificación.
- Preparar `tests/`, configuración de pytest y primer test de arranque/OpenAPI.
- Crear `.gitignore`, `.env.example` **sin credenciales** y `README` para ejecutar; mantener este README de contexto o integrar instrucciones en él, no borrarlo.
- Probar arranque local, comandos de lint y tests; registrar comandos y resultados.

**No hacer en M0:** IA, parsers, tablas de negocio, tests contra internet, almacenamiento crudo.

**Gate M0:** `python -m pytest` y `python -m ruff check .` ejecutados con resultado informado; ruta `/docs` accesible al levantar la app.

## M1 — Contratos + cuatro parsers deterministas

**Entrada:** M0 y contratos internos C1/C2 congelados con fixtures. **Propiedad:** domain/base central, parser Java, parser Python, parser Nginx y parser JSON en carpetas/archivos disjuntos.

- Definir `NormalizedLogEvent`, `ParserProtocol`, `ParseResult` y detector AUTO.
- Crear fixtures sintéticos: 4 formatos, casos válidos, multilinea, bytes incorrectos, formato forzado erróneo, JSON inválido, Nginx 4xx/5xx, timestamps mixed/naive.
- Implementar cada parser con pruebas unitarias. `logger` ausente y atributos opcionales no invalidan un evento cuando el perfil lo admite.
- Integración y tests cruzados; prohibido que el parser haga SQL/IA.

**Paralelo permitido:** cuatro parsers independientes tras C1/C2; un revisor read-only verifica cumplimiento sin tocar código. **Gate M1:** fixtures de cada parser pasan, detección ambigua produce error, fechas no inventadas, no se crean eventos de continuación fantasma.

## UI01 — Frontal local adelantado (ADR-014)

**Aprobado por el propietario el 2026-11-06.** Se adelanta una vista previa funcional para probar los parsers desde el navegador; no se da por completado M2 ni M3.

- Pantalla local para adjuntar o arrastrar un log, elegir AUTO/formato y ver recuentos y eventos.
- `POST /preview/logs` temporal, fuera de `/api/v1`, con límites reales, UTF-8/BOM, multipart acotado y errores homogéneos.
- Hasta 200 eventos en la respuesta; filtros, detalle y paginación en el frontal. Sin SQLite, persistencia de originales, agrupación, contexto Markdown o IA.
- Probar ejemplos reales del repositorio, archivos rechazados, XSS como texto, escritorio y móvil; sin solicitudes externas del frontal.
- Migrar la pantalla al POST contractual solo cuando estén listas sus dependencias. Los trabajos T12–T18 permanecen pendientes.

**Entrega:** implementada y probada; evidencia en TASK_BOARD, UI01. El JSON de descarga se genera correctamente; no se confirmó el guardado nativo en el navegador integrado.

**Evolución UI02 (ADR-015):** a petición del propietario, frontal en proyecto hermano independiente y FastAPI como microservicio exclusivamente API. Arranques y dependencias separados, URL de API y CORS configurables; sin framework nuevo ni cambios en el contrato de preview. Implementado y probado: 613 tests backend, pruebas propias de frontal y navegador entre ambos puertos. No adelanta el trabajo determinista o de persistencia pendiente de M2/M3.

**Evolución UI03 (ADR-021, 2026-11-09):** el propietario solicita conectar todas las capacidades ya implementadas al frontal. Preview ampliada con aplicación/contexto opcionales, agrupación y muestras saneadas, estadísticas/timeline/HTTP, calidad y exportaciones saneadas; reutiliza T12–T15, sin duplicar algoritmos en JavaScript. Implementada y probada: 63 casos HTTP de preview, suite de 1036, gates Python, pruebas propias del frontal y navegador escritorio/móvil. Sustituye las restricciones históricas de preview sin agrupación/contexto/saneado, no completa persistencia ni API v1/IA. T16–T18 siguen pendientes.

**Evolucion UI04 (ADR-026, 2026-11-09):** tras M3 y peticion expresa, el frontal consume las seis operaciones v1: guardar, historial, detalle, incidencias paginadas, informe y borrado confirmado. Preview permanece como accion sin guardado y su DTO no sustituye al v1. Pruebas del frontal/sintaxis y navegador real/simulado, escritorio/movil; sin cambios de backend, contratos o SQL. Diagnostico sigue pendiente de M4.

## M2 — Motor determinista + seguridad + persistencia

**M2 completo tras T18 (ADR-024):** T11–T18 implementados. `ingest_log` integra validación, cuatro parsers, agrupación/estadísticas/calidad, saneado completo, C4 y guardado transaccional C6. T18 añade 51 pruebas sobre SQLite temporal migrado; regresión final de 1231 sin fallos y gates Python limpios en 71 archivos. Rollback ante fallos previos o en la última rama, hasta tres muestras y contexto sin cambiar los hechos. M3 comienza por T19; las rutas v1, el diagnóstico y la conexión del frontal al guardado siguen pendientes. UI03 conserva su preview transitoria.

**Entrada:** parsers integrados, C3/C4 congelados y SQL de referencia disponible.

- Implementar normalizador conservador y fingerprints versionados, diferenciando `404`/`500`, excepción y ruta.
- Calcular distribución de severidades, conteos, timeline comparable, resumen HTTP, warning de calidad, muestras hasta 3.
- Validación de entrada con límites de bytes, saneamiento de secretos y contenido Markdown opcional.
- Modelos SQLAlchemy, Alembic, índices/FK/cascadas y repositorios.
- Integrar transacción atómica: sin filas parciales al fallar un parser o saneado.

**Paralelo permitido:** algoritmo de agrupación, sanitización y ORM en carpetas disjuntas después de definir C4; no compartir archivo `models.py` entre agentes. **Gate M2:** invariantes de recuento, límites y rollback/cascadas probados con SQLite de tests.

## M3 — Exposición HTTP completa sin IA real

**M3 completo (T19–T23, ADR-025):** seis operaciones no-IA sobre T18/C6, DTOs públicos, validación/errores homogéneos, filtros/paginación, reporte máximo50 y DELETE204/404/409 con cascada. Transporte compartido con preview y temporales cerrados incluso tras fallo del parser; sin cambios de SQL, dependencias, bases personales o frontend durante M3. 77 pruebas nuevas; integración169 y regresión1308 sin fallos, Ruff/formato/mypy78archivos limpios. Detalle/reporte leen diagnóstico guardado sin generarlo; API-05, proveedor y transiciones/caché/force siguen en M4. UI04 conecta posteriormente el frontal al guardado y consultas, conservando preview transitoria. Actualiza las menciones históricas de rutas v1 pendientes; siguiente T24, no iniciado automáticamente.

**Entrada:** servicios deterministas y repositorios funcionando.

- Implementar rutas `POST /analyses`, `GET /analyses`, `GET /analyses/{id}`, `GET /analyses/{id}/issues`, `GET /analyses/{id}/report`, `DELETE /analyses/{id}`.
- Usar DTOs del anexo, respuestas homogéneas y UUID v4, paginación/filtros/sort permitidos.
- Informe sin diagnóstico debe mostrar `NOT_REQUESTED` y `diagnosis: null` según contrato; sin invocación IA.
- Pruebas HTTP con FastAPI TestClient/HTTPX y BD efímera.

**Gate M3:** seis rutas no-IA probadas; OpenAPI corresponde al anexo; `POST` crea un análisis real, archivos corruptos no se persisten; DELETE cascada.

## M4 — Diagnóstico IA contextual

**Inicio T24 (ADR-028):** C5 implementado y fijado en CONTRACT_FREEZE: AIProvider async estructural, peticion inmutable, salida limitada con referencias validadas y metadatos exclusivos del servidor.54 pruebas contractuales offline; DTO publico, SQL y frontend intactos. T25 es el siguiente bloque. M4 no esta completo y no hay diagnostico generable ni API-05 disponible; T25–T29 siguen pendientes. ACC02 conserva su bloqueo por autorizacion.

**Entrada:** grupos estadísticos persistidos, contrato C5 congelado.

**T25 completo (ADR-029):** preparacion pura de copias C4 saneadas, seleccion por severidad/frecuencia/UUID, prompt1.0 con sistema/datos JSON separados y fake C5 determinista con fallos seguros.29 pruebas focales sin red, con/sin contexto, cero incidencias y limites. No cambia C5, DTO publico, SQL, configuracion o frontend. Actualiza la mencion anterior de T25 pendiente: sigue T26; T27-T29 aun no implementados y ACC02 bloqueado por autorizacion. Generacion desde API/UI no disponible.

**T26 implementado (ADR-030):** OpenAI elegido por el propietario; adaptador C5 HTTPX asincrono y factoria disabled/fake/openai, modelo/clave externos y default desactivado. Structured Outputs, sin herramientas/reintentos/redirecciones, entrada/salida acotadas y timeout total;82 pruebas HTTP interceptadas y194 focales C5/T25/T26. Resuelve ADR-006, sin envio real ni cambios SQL/frontend/base personal. Actualiza T26 pendiente: siguientes T27 (estado/cache/force), T28 (endpoint) y T29 (ataques integrados); no generacion desde API/UI. Evidencia final en TASK_BOARD.

**T27 completo (ADR-031):** servicio interno de estados/cache/force/fallos y extension compatible DiagnosisGateway. Reserva atomica de escritor, identidad de intento con requested_at UTC creciente y finalizacion condicionada sin migracion; proveedor fuera de conexion/transaccion, salida validada/saneada antes del commit.41 pruebas focales incluyen concurrencia entre hilos, cancelacion, propietarios y esquemas0001/head temporales; regresion1558 sin fallos y Ruff/formato/mypy102 limpios. Sin recuperacion automatica de intentos huerfanos; hechos C4 intactos. Actualiza T27 pendiente: sigue T28 (endpoint) y T29 (ataques integrados); M4 no cerrado, sin IA desde API/UI ni activacion personal. Evidencia/gates en TASK_BOARD.

**T28 completo (ADR-032):** API-05 conecta el servicio T27 por POST sin cuerpo y force query,200 con analysis_id/diagnosis, errores seguros422/404/409/503/502/504/500 y acceso privado con sesion/origen/CSRF. Siete operaciones de analisis en OpenAPI.123 pruebas conjuntas API/cuentas incluyen fake, OpenAI con HTTP simulado, cache/force/fallos y concurrencia; regresion1596 sin fallos y Ruff/formato/mypy102 limpios. Sin llamada real ni cambios SQL/base personal/frontal; siguiente T29. La interfaz todavia no solicita diagnosticos y M4 no esta cerrado.

**Ampliacion AI01 (ADR-033):** por peticion del propietario se integra Google Gemini API como proveedor C5 adicional antes de T29. REST nativo con HTTPX, modelo/clave externos y default disabled; conserva OpenAI/fake, contratos, cache/force y errores. Verificacion offline y gates en TASK_BOARD. No incluye llamada real, cambios de frontal/base personal o activacion ACC02; T29 y cierre M4 siguen pendientes.

- Añadir provider abstracto, fake offline y proveedor externo configurado **solo si hay clave**.
- **AI02 / ADR-034:** retirada expresa de OpenAI como proveedor primario y configuracion local Gemini. La decision se mantiene en AI04: `AI_PROVIDER=openai` sigue invalido; Swagger/OpenAPI, C5 y controles Gemini se conservan. Evidencia historica en TASK_BOARD.
- **AI04 / ADR-039 completada y ampliada (2026-11-11):** OpenAI disponible como respaldo opt-in de Gemini (`AI_FALLBACK_PROVIDER=disabled` por defecto), clave/modelo separados. Timeout propio Gemini tambien activa un unico respaldo:45% de presupuesto a cada fase,10% margen; timeout total T27 permanece corte duro. Otros4xx/configuracion/salida invalida no conmutan. Regresion1730 sin fallos; Ruff/formato107/mypy103 correctos. Sin llamada real ni cambio de `.env`; el propietario debe habilitar y valorar coste/datos. Evidencia en cierre AI04 de TASK_BOARD.
- **AI05 / ADR-040 (2026-11-11):** prompt1.1 enumera explícitamente los UUID permitidos de grupos y pide copiarlos exactamente; validación C5 intacta. Mitigación frente a referencias inventadas, no causa confirmada del502 ni garantía de obediencia. Suite1730 sin fallos, gates globales limpios; sin llamadas reales. Evidencia/limitaciones en cierre AI05 de TASK_BOARD; reiniciar backend para cargar prompt1.1.
- **AI06 (2026-11-16):** telemetría segura en terminal backend por llamada Gemini/OpenAI: call_id correlacionado, proveedor/modelo, duración, estado HTTP y etapa/código; nunca prompts, cuerpos, IDs de análisis o claves. Suite global1731 y gates Python limpios. No se repiten llamadas reales; reiniciar el proceso backend en uso para cargarlo. Evidencia en cierre AI06 de TASK_BOARD.
- Construir prompt con grupos/muestras limitadas y contexto Markdown previamente depurado; instrucciones del sistema separadas de datos no confiables.
- Validar `DiagnosisDTO` y referencias a IDs existentes; fallos modelados (`AI_NOT_CONFIGURED`, `AI_TIMEOUT`, etc.).
- `POST /diagnose` con semántica cache/force/status/concurrencia tal como indica el anexo.
- Tests sin salida a red, incluido caso sin incidencias (`INSUFFICIENT_EVIDENCE`).

**Cierre T29 y gate M4 offline:**21 pruebas adversas integradas de logs/Markdown y referencias de grupos, mas8 variantes netas de plazos del adaptador;340 pruebas M4 correctas y gates Ruff/formato/mypy en los2 archivos de tests. Sin cambios de produccion, red real, secretos o base personal. Actualiza las menciones historicas anteriores de T29 pendiente; UI06/UI06-R1 ya conectan el frontal al diagnostico explicito. No certifica un modelo real: AI03 (HTTP503 de Gemini) queda aplazada por el propietario y ACC02 sigue bloqueada. T30 es la siguiente tarea disponible; evidencia en TASK_BOARD.

**Paralelo permitido:** proveedor IA/validator y la ruta/estado/repo IA sobre contratos congelados, **sin editar los mismos DTOs**. **Gate M4:** siete rutas, IA fake con/sin `.md`, fallo controlado, recuentos idénticos antes/después.

## M5 — End-to-end, hardening y entrega

**T30 completada (2026-11-11):**20 casos E2E nuevos sobre fixtures sinteticas de cuatro perfiles y GENERIC; AUTO/explicito, comparacion sin/con Markdown, siete operaciones, diagnostico fake/cache y borrado en cascada. Rechazos422 de incompatibilidad/ambiguedad sin filas ni IA. Suite HTTP153 y tanda final20 pasan; Ruff/formato/mypy del archivo modificado limpios. No se repite la regresion global ni se cambia produccion/base personal o invoca Gemini. Actualiza las menciones historicas de T30 pendiente; siguientes tareas disponibles T31, T32 y T33, sin iniciarlas ni cerrar M5/T34. AI03 y activacion ACC02 siguen bloqueadas. Evidencia y limites en TASK_BOARD, cierre T30.

**T31 auditada y SEC01 completada (2026-11-11):** cuatro hallazgos originales (dos altos/dos medios) corregidos con autorizacion posterior ADR-038: saneador1.1 Google, Host explicito, Origin de escrituras sin cuentas y access log sin queries. Regresion completa1704 sin fallos y Ruff/formato105/mypy101 correctos, con fixtures temporales y sin Gemini o base privada. [Informe historico y remediacion](../06-seguridad/AUDITORIA_T31_SEGURIDAD_PRIVACIDAD.md#remediacion-sec01-posterior-a-la-auditoria). Reinicio backend necesario; sin reescritura de historicos/backups o activacion de cuentas. No significa seguridad general aprobada; T32/T33 no iniciadas, M5/T34 no cerrados y AI03/ACC02 sin cambios.

**T32 y T33 completadas (2026-11-18):** OpenAPI y esquema SQL auditados contra
las ampliaciones ADR-027/FMT01/FUP01; ocho operaciones de análisis, cuentas y
bibliotecas alineadas; Alembic `0003_generic_format` y `alembic check` limpios.
Se corrigió el oráculo de `DIAGNOSIS_REQUIRED=409`. README, guía operativa,
instrucciones Windows y consola documentan arranque, variables, respaldo,
ejemplos PowerShell/curl, cobertura y benchmark sin secretos. Regresión1748,
cobertura96 %, Ruff/formato y mypy107 limpios; pruebas Node y navegador
escritorio/móvil correctos. T34 sigue pendiente y AI03/ACC02 continúan bloqueadas.

**T34 y M5 completados (2026-11-18):** gate final local aprobado. Regresión
final1748 pruebas sin fallos, cobertura96 %, Ruff y formato limpios, mypy107
sin errores, frontend/consola Node correctos, OpenAPI16 rutas, Alembic
`0003_generic_format`, FK sin inconsistencias y escaneo de secretos sin
hallazgos fuera de fixtures. El cierre cubre el MVP local offline y conserva
como bloqueos externos separados AI03 (proveedor/modelo real) y ACC02
(activación y adopción de cuentas), sin convertirlos en una garantía de
producción, seguridad certificada, anonimato, SLA o cuota.

**AI03 revalidado (2026-11-18):** una única prueba real, aislada y sintética
confirmó que `gemini-3.8-flash` sigue devolviendo HTTP503. La telemetría segura
clasificó `AI_PROVIDER_UNAVAILABLE` en3,668s; no se activó OpenAI, no hubo retry,
los4 eventos/2 grupos permanecieron íntegros y el diagnóstico quedó FAILED antes
de borrar el análisis temporal. AI03 continúa BLOCKED por disponibilidad externa;
no bloquea el MVP local offline ni M5.

**ACC02 completada (2026-11-18):** el modo autenticado ya estaba configurado
con una cuenta `admin` y el esquema0003. Tras copia SQLite externa verificada,
el propietario autorizó asignar explícitamente15 análisis históricos. Quedaron
17 análisis, todos propiedad de `admin`,0 sin propietario y0 errores FK. No se
leyó ni transmitió contraseña, ni se cambiaron hechos o diagnósticos.

- Suite de aceptación de la documentación original, fixtures de cuatro formatos, smoke de Swagger.
- Pruebas de inyección de prompt, anonimización, timeout, entrada sobredimensionada y datos incorrectos.
- Revisión de schema SQL real contra referencia; verificar Alembic limpio en BD vacía.
- Documentar instalación local, variables de entorno y ejemplo de curl para cada endpoint, sin secretos.
- Actualizar el tablero y cerrar tareas con evidencia, revisar dependencias, limitar logs de la API.

**Gate M5:** informe de revisión sin bloqueantes conocidos, tests ejecutados, lint, documentación API actualizada, explicación de límites reales del sanitizer; sin afirmar “producción segura”.

## Ampliaciones posteriores al MVP

**CMP01 completada (2026-12-01, ADR-043):** comparación entre dos análisis
guardados mediante `GET /api/v1/analyses/{id}/compare?baseline_id=...` y pestaña
**Comparar** del frontal. Empareja grupos por huella C3 y los clasifica como
nuevos, al alza, a la baja, resueltos o estables; sin SQL, migraciones ni IA.
Regresión1770 sin fallos y gates limpios; evidencia en TASK_BOARD.

**DEMO01 y UI07 completadas (2026-12-01):** datos sintéticos de demostración
(`tools/seed_demo.py`) y frontal más visual: panel de inicio con cifras y
tendencias, gráficos SVG sin dependencias en estadísticas, comparación con
indicador de tendencia y diagnóstico IA en tarjetas. Sin cambios de API ni SQL.

## Entregables al final de cada hito

1. Código y tests del hito; 2. salida real de comandos; 3. lista de archivos modificados; 4. compliance con IDs RB/API; 5. riesgos/concesiones; 6. guía de qué ha aprendido el desarrollador; 7. siguientes tareas desbloqueadas con asignación de ownership.

**Regla de recuperación:** si un hito falla, reparar dentro del hito. No abrir otro bloque que dependa de resultados no verificados.

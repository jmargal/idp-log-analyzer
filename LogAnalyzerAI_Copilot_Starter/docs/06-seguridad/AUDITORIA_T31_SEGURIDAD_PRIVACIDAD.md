# Auditoria T31 De Seguridad Y Privacidad

**Fecha:** 2026-11-11. **Dictamen original:** auditoria terminada con cuatro hallazgos abiertos, dos altos y dos medios. **Actualizacion SEC01/ADR-038:** los cuatro quedan corregidos y verificados en codigo; se conserva debajo la evidencia original vulnerable. No es una aprobacion general de seguridad ni cierra M5/T34. Reiniciar los procesos existentes para cargar los cambios; no se han reescrito historicos/backups ni modificado servidores activos.

## Hallazgos

### T31-S01 - Alta: Patron De Clave Google Sin Redactar

- **Ubicacion:** [patrones de tokens](../../app/security/sanitization.py#L57), [parametros sensibles](../../app/security/sanitization.py#L63), [preparacion persistida](../../app/services/ingestion.py#L54) y [evidencias IA](../../app/ai/evidence.py#L24).
- **Causa:** el saneador contempla otras familias de tokens, pero no el prefijo Google `AIza`; `key` tampoco figura entre los parametros sensibles. Sanear otra vez la evidencia no elimina un patron que la regla no reconoce.
- **Reproduccion confirmada:** generar el marcador inventado `"AIza" + "0" * 35`, incluirlo en un mensaje ERROR JSONL dentro de `https://api.example.invalid/demo?key=...`, guardar mediante la API de pruebas y leer el agregado desde SQLite temporal. El marcador permanece en el agregado y en `build_prompt(prepare_diagnosis_request(snapshot)).user`.
- **Impacto:** una clave de esa familia presente en un log puede quedar en muestras/grupos y en las evidencias preparadas para un diagnostico autorizado. No se encontro ni uso una clave real; no se envio el marcador a Google y no se siguio la URL del mensaje.
- **Recomendacion:** ampliar de forma acotada las reglas para claves Google y sus etiquetas habituales, sin considerar saneado como anonimato. Anadir regresiones de texto/URL/cabecera, persistencia, preview y prompt, manteniendo separadas las agrupaciones.
- **Estado:** abierto al entregar la auditoria T31; corregido posteriormente en SEC01, con regresiones unitarias y HTTP de preview/SQL/prompt. Ver cierre al final.

### T31-S02 - Alta Condicionada: Host No Validado En Modo Local

- **Ubicacion:** [middleware del backend](../../app/main.py#L56), [origen de uploads](../../app/api/uploads.py#L51) y [acceso sin cuentas](../../app/api/accounts.py#L86).
- **Causa:** no se valida `Host` contra una lista confiable; la comparacion con `request.base_url` en uploads acepta como propio el nombre recibido. Con `AUTH_ENABLED=false`, el gateway no restringe por propietario, por diseno del modo local.
- **Reproduccion confirmada:** TestClient con base `http://auditoria.invalid`, Origin identico, base temporal y cuentas desactivadas acepta POST de analisis201 y GET de historial200. El nombre no pertenece al conjunto de origenes del frontal. No hay DNS real ni conexion de red en esta prueba.
- **Impacto condicionado:** un cliente que permita DNS rebinding hacia loopback podria tratar ese nombre como mismo origen y acceder al historial local o ejecutar operaciones. Escuchar en127.0.0.1 y CORS no constituyen una validacion de Host. No se ha demostrado una cadena de explotacion de navegador/DNS; las restricciones de red local de cada navegador pueden limitarla.
- **Recomendacion:** validar Host con nombres/IP locales explicitamente permitidos, sin derivar la confianza del mismo encabezado; probar nombre desconocido, localhost, IPv4/IPv6 admitidas y origenes autorizados. No activar cuentas ni reasignar historial como parte de esta correccion sin la autorizacion ACC02.
- **Estado:** abierto al entregar T31; corregido en SEC01 mediante Host explicito validado antes de rutas. No afirmacion de acceso a sesiones autenticadas de otros dominios ni de explotacion de navegador probada.

### T31-S03 - Media: Origin Ajeno Ejecuta Diagnostico Sin Cuentas

- **Ubicacion:** [retorno temprano de require_access](../../app/api/accounts.py#L86) y [POST de diagnostico](../../app/api/analyses.py#L132).
- **Causa:** con cuentas desactivadas no se comprueba origen antes de ejecutar el POST de diagnostico. A diferencia de uploads, esta ruta no pasa por read_uploads. CORS actua sobre la lectura de la respuesta, no impide por si solo la ejecucion de un POST simple.
- **Reproduccion confirmada:** analisis sintetico guardado en base temporal; POST a diagnose con Host local, Origin ajeno, Content-Type text/plain y sin token CSRF devuelve200 y llama al fake exactamente una vez. No incluye Access-Control-Allow-Origin para el origen ajeno.
- **Impacto condicionado:** un sitio ajeno que conozca un UUID valido puede provocar procesamiento o consumo del proveedor configurado aunque no pueda leer la respuesta. Necesita un analisis existente y posibilidad de generar; esta prueba usa solo fake. No se probo ataque desde un navegador real ni generacion externa.
- **Recomendacion:** comprobar origenes de escrituras de forma comun tambien en el modo sin cuentas, sin confiar solo en CORS o UUID; conservar deliberadamente el uso de clientes locales sin Origin segun el contrato acordado y proteger force igualmente.
- **Estado:** abierto al entregar T31; corregido en SEC01 junto a Host, sin ampliar CORS. Pruebas de rechazo antes de generacion/cache/force y DELETE, y403 con cuentas.

### T31-S04 - Media: Queries En Registros De Acceso

- **Ubicacion:** [configuracion de logging](../../app/core/logging.py#L6), [filtros por URL](../../app/api/dependencies.py#L73) y el arranque Uvicorn documentado sin politica propia de access log.
- **Causa:** configurar `logging.basicConfig` no redacta el request line del formateador de acceso de Uvicorn. Los filtros viajan en la query; proteger el cuerpo de errores no protege ese canal operativo.
- **Reproduccion confirmada:** pasar una query application con marcador sintetico a get_path_with_query_string y AccessFormatter de la version instalada conserva el marcador en request_line. No se hizo ninguna peticion ni se leyeron registros personales.
- **Impacto:** nombres de aplicacion, tipos de excepcion u otros valores introducidos como filtros pueden persistir en logs de acceso sin pasar por el saneador; no implica que cuerpos de subida o la clave del adaptador se registren.
- **Recomendacion:** definir politica de access log que omita queries y conserve ruta, estado y referencia de peticion; revisar tambien loggers HTTP al personalizar el nivel de logging. No desactivar indiscriminadamente los errores tecnicos.
- **Estado:** abierto al entregar T31; corregido en SEC01 con filtro de access log y niveles HTTP restringidos. No se modifica la configuracion de servidores ya activos; requiere reinicio.

## Controles Contrastados

| Frontera | Evidencia revisada | Resultado y alcance |
| --- | --- | --- |
| Entrada no confiable | read_uploads, read_limited, validadores y pruebas | Bytes reales limitados, UTF-8/BOM, extensiones, nombres base, partes duplicadas y limpieza de temporales |
| Saneado y persistencia | ingestion, sanitization y pruebas de tablas temporales | Reglas existentes saneadas antes de guardar; S01 muestra una familia no cubierta, no garantia general de anonimato |
| Propiedad y sesiones | require_access, get_gateway, repository y pruebas de cuentas | Propietario de sesion, UUID ajeno404, CSRF/origen cuando auth esta activa; sin privacidad entre usuarios en modo desactivado |
| Credenciales de cuentas | utilidades Argon2id y pruebas | Tokens opacos, digest de sesion/CSRF, cookies HttpOnly/SameSite Strict, revocacion y hash de contraseña |
| Transporte IA | GeminiProvider y read_json_response | Destino fijo/modelo acotado, clave en cabecera, limites y timeout, sin redirecciones/herramientas/proxies heredados; transporte real interceptado en tests |
| Prompt y diagnostico | evidence, diagnosis y casos adversos | Datos separados de instrucciones, seleccion limitada, referencias comprobadas, salida validada/saneada, cache y hechos inmutables |
| Errores HTTP | exception_handlers y pruebas | Valores recibidos y cuerpos remotos no devueltos; no sustituye la proteccion de los access logs, S04 |
| Cliente web | app.js, api.js, server.js y pruebas Node | Texto mediante textContent en los flujos revisados, sesion en memoria, CSP/no-store/nosniff, sin retries del diagnostico; no se probo navegador en T31 |

## Pruebas Verificables

Comandos equivalentes desde la raiz del backend con el Python del entorno. pytest se invoco mediante pytest.main tras fijar esa raiz; JUnit se confirmo con Select-Xml.

```powershell
python -m pytest tests/unit/test_upload_validation.py tests/unit/test_sanitization.py tests/unit/test_accounts.py tests/unit/test_ai_diagnosis.py tests/integration/test_ingestion.py tests/integration/test_accounts_api.py tests/integration/test_diagnosis.py tests/integration/test_gemini_provider.py tests/integration/test_analyses_api.py -q --tb=short --color=no --junitxml="$env:TEMP\loganalyzer-t31-security.xml"
```

| Comprobacion ejecutada | Resultado |
| --- | --- |
| Nueve archivos de pytest indicados | 635 pruebas,0 fallos/errores/omitidos; JUnit60.239s |
| node del script test/server.test.js del proyecto frontal | Recursos, configuracion, CSP y aislamiento correctos; servidor efimero propio y fetch simulado |
| Script temporal fuera del repositorio con TestClient/SQLite/fake | Host ajeno201/200; Origin ajeno diagnose200/fake1; marcador Google sintetico conservado en agregado y prompt preparado; borrado204 y limpieza temporal |
| Prueba aislada del formateador Uvicorn | Query y marcador sinteticos conservados en el request line; sin servidor ni base |

Las pruebas existentes pasan, pero no cubrian como regresiones las cuatro condiciones detectadas. Los casos de auditoria confirman el comportamiento actual vulnerable, no una correccion. El script temporal y su base se eliminan; las reproducciones anteriores describen como reconstruirlo sin datos ni claves reales. Se conserva el aviso previo Starlette/httpx, sin actualizar dependencias.

## Limites Y Riesgos Residuales

- Auditoria del codigo y pruebas existentes mas reproducciones dirigidas, no pentest exhaustivo, escaneo CVE ni certificacion. No se inspeccionan .env, bases personales, backups, logs operativos privados, ACL NTFS o politicas de cifrado/retencion.
- No se ha comprobado explotacion real en navegador, DNS rebinding, despliegue expuesto, proxies/TLS, permisos de red local o sistemas/versiones distintos de este entorno. No se interactua con paginas no compartidas.
- No hay llamada a Gemini, uso de credenciales reales, lectura de historial personal, migracion, activacion de cuentas o asignacion de propietario. Las cuentas de pruebas existen solo en SQLite temporal.
- Sin nueva regresion global ni nuevos gates Ruff/mypy: no se modifica Python/JavaScript del proyecto. Las pruebas incluyen el archivo API actual del propietario, que no se edita. El Node12.22 conocido esta fuera de soporte; se documenta como riesgo operativo sin atribuir CVE concreta ni actualizarlo.
- Saneado heuristico, hashes y muestras potencialmente identificables; sin cuota global de IA, TTL/recuperacion de IN_PROGRESS huerfano ni garantia de retencion cero del proveedor. Borrado de filas no demuestra borrado forense ni elimina copias de seguridad.

## Traspaso T31

- **TASK-ID / hito y alcance autorizado:** T31 / M5, auditoria read-only del codigo, reproducciones desechables y documentacion. Reglas de entrada/privacidad RB-001..007, RB-037..044, aislamiento de propietario ADR-027, limites C5 y contrato API-05; no cambia C1-C6 ni contratos publicos.
- **Branch/worktree/base commit:** sin ramas, commits, push o subagentes; sin baseline de commit util para esta entrega y sin revertir cambios del propietario.
- **Archivos modificados:** este informe, SECURITY_AI, TASK_BOARD, ROADMAP y README; solo documentacion. Script de reproduccion fuera del repositorio creado/ejecutado/eliminado; ninguna correccion de produccion aplicada.
- **Fuera de alcance:** ninguna remediacion, actualizacion de dependencias, nueva prueba permanente, cambio de configuracion/servidor o accion sobre la base personal. T32/T33 no iniciadas; AI03/ACC02 permanecen bloqueadas.
- **Aprendizaje Python:** TestClient puede simular Host/Origin sin abrir un socket; AsyncMock cuenta el fake y tmp_path/TemporaryDirectory aislan SQLite. Una asercion que confirma el fallo es evidencia de auditoria, no una prueba de seguridad superada.
- **Resultado:** T31 DONE como auditoria, con S01-S04 abiertos. **Recomendacion: cambios solicitados y no aprobar el gate final**, priorizando S01/S02 y sus regresiones antes de T34; concretar una tarea de correccion autorizada. T32 y T33 pueden planificarse sin interpretar este cierre como seguridad aprobada.

## Remediacion SEC01 Posterior A La Auditoria

El propietario autoriza corregir los cuatro hallazgos. ADR-038 registra la politica vigente; las reproducciones y el traspaso T31 anteriores son historicos, no el estado actual del codigo.

| Hallazgo | Correccion y evidencia permanente |
| --- | --- |
| S01 | Saneador1.1 reconoce patron Google, etiquetas y key en URLs, antes de recortar. Unitarios170; tres casos HTTP con clave inventada comprueban ausencia en preview, respuestas, todas las tablas temporales y prompt inspeccionado del fake. Contexto historico1.0 se vuelve a sanear a1.1 al preparar IA, sin reescribirlo. |
| S02 | ALLOWED_HOSTS explicito; rechazo de Host desconocido/malformado/duplicado antes de rutas con envoltura422 y sin eco. Loopback IPv4/IPv6 y puertos validos conservados. Reproduccion Host ajeno pasa de201/200 a422/422 sin guardar historial. |
| S03 | Control comun de Origin en escrituras sin cuentas; ajeno/null/duplicado422 antes de efectos. Tres origenes adversos no llaman al fake ni modifican estado/cache/force; DELETE rechazado conserva fila. Origen propio/frontal/sin Origin funcionan; duplicados con cuentas403. |
| S04 | Filtro idempotente omite query/fragmento de uvicorn.access antes de AccessFormatter; conserva ruta/metodo/estado y descarta formato inesperado. httpx/httpcore en WARNING. Cuatro regresiones y comprobacion aislada tras Config de Uvicorn; sin servidor ni base. |

- **Validacion final:** `python -m pytest tests -q --tb=short --color=no --junitxml=.../loganalyzer-sec01-full.xml`:1704 pruebas,0 fallos/errores/omitidos, JUnit117.019s confirmado. `python -m ruff check .`, `python -m ruff format --check .` (105 archivos) y `python -m mypy` (101 archivos) correctos. Aviso Starlette/httpx previo conservado.
- **Limites:** pruebas offline con SQLite temporal/fake, sin Gemini ni datos privados. No se repite navegador/Node al no cambiar frontal; no se demuestra una explotacion DNS real, retencion cero o resistencia semantica de un modelo. Los cuatro patrones corregidos no equivalen a anonimato o certificacion; siguen los riesgos residuales anteriores.
- **Operacion:** sin migraciones, cuentas, propietarios, cambios de clave/modelo/plazos o procesos. Reiniciar backend antes de usar las correcciones. Historial y backups previos no se limpian retroactivamente; su revision requiere alcance y autorizacion propios. T32/T33 pendientes; M5/T34 no aprobados, AI03/ACC02 bloqueadas.
- **Traspaso completo y archivos:** [Cierre SEC01](../04-plan/TASK_BOARD.md#cierre-sec01---correccion-de-los-cuatro-hallazgos).

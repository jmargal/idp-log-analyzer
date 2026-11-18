# Seguridad, privacidad y confianza en LogAnalyzer AI

## Auditoria T31 Y Remediacion SEC01

La revision read-only del 2026-11-11 identifico cuatro condiciones reproducibles, dos altas y dos medias. Su correccion posterior SEC01/ADR-038 amplía el saneador a1.1 para patrones Google/etiquetas Gemini y key en URLs, valida Host explicito antes de rutas, controla Origin tambien en escrituras sin cuentas y omite queries del access log Uvicorn. httpx/httpcore quedan en WARNING. Host invalido y Origin ajeno/null/duplicado sin cuentas producen422/INVALID_FIELD; con cuentas siguen origen/CSRF403. CLI local sin Origin se conserva; CORS no se amplia ni autentica.

[Informe historico y remediacion verificada](AUDITORIA_T31_SEGURIDAD_PRIVACIDAD.md#remediacion-sec01-posterior-a-la-auditoria). Regresion completa1704 sin fallos y gates Ruff/formato/mypy correctos; pruebas con fake y SQLite temporal, sin explotacion de navegador o envio real a Google. Reiniciar backend para cargar codigo/configuracion; no se han tocado procesos, cuentas o historial privado. No se sanean retroactivamente analisis/backups, y las nuevas reglas siguen siendo heuristicas. SEC01 no aprueba M5/T34, disponibilidad Gemini, anonimato o despliegue expuesto. Las menciones siguientes a versiones/entregas anteriores son historicas.

## Clasificación de riesgos

**Cuentas locales ADR-027:** habilitacion explicita (`AUTH_ENABLED=true`) tras migrar a 0002. Con `false` no hay privacidad entre usuarios y todo el historial es visible: no usar ese modo como recuperacion. El propietario se deriva solo de la sesion, UUID ajeno devuelve 404 en todas las consultas/borrados y las bibliotecas son privadas. No hay comparticion ni apropiacion automatica de historicos. Usuarios ASCII normalizados, contraseñas de 8 a 128 caracteres con Argon2id (19 MiB, dos iteraciones, paralelismo 1); hashes nunca devueltos. Cookie opaca de 256 bits HttpOnly/SameSite Strict, SHA-256 del token en BD y CSRF derivado distinto en memoria del frontal. Validacion de origen/token para escrituras, expiracion, revocacion al logout y de todas las sesiones al cambiar contraseña. JSON limitado por bytes reales, sin reflejar credenciales en validaciones. Login incorrecto/inexistente usa mensaje generico y hash dummy; limite local por IP, no distribuido. La redaccion de bibliotecas sigue siendo heuristica; los snapshots de analisis no cambian al editar plantillas. El codigo no convierte localhost en un despliegue seguro de red/Internet: faltan HTTPS, politicas de registro/recuperacion y limites de infraestructura. [Activacion/backup y limites](../07-operacion/LOCAL_SETUP_AND_RUN.md#cuentas-privadas-adr-027).

La API recibe **dos fuentes de texto no confiables**: logs y Markdown opcional. Pueden contener secretos, datos personales, códigos de control, URLs, instrucciones de prompt injection y contenido destinado a confundir parsers. La base de datos de resultados es menos sensible que los logs originales, **pero no necesariamente anónima**.

## Reglas de ingestión

1. Limitar tamaño por bytes sin lecturas ilimitadas; rechazar no UTF-8, binario y contenido inválido.
2. Usar nombre base, nunca rutas aportadas por cliente como ruta de escritura. No descomprimir, seguir enlaces ni ejecutar archivos subidos.
3. No permitir SSRF: el backend no debe descargar `http://...` incluido en Markdown/logs ni abrir URLs del cliente. Ningún parser hace llamadas de red.
4. No confiar en extensión ni MIME por sí solos: validar estructura del contenido.
5. Registrar errores resumidos y `request_id`, **no** cuerpo de archivo, traceback íntegro, prompt completo ni token.
6. Limpiar temporales en éxito, excepción y cancelación. Preferir buffers efímeros con límite, no persistir archivo subido.

## Redacción de datos sensibles

Mínimo a detectar: emails, IPs, tokens Bearer, claves API comunes, contraseñas/secretos en formato `key=value`/JSON, cabeceras Authorization, query params sensibles (`token`, `api_key`, `password`, `secret`, `session`, `auth`) y credenciales en URLs. Conservar método/ruta **sin query sensible**. Sanitizar muestras y Markdown **antes** de SQLite o proveedor de IA.

**Política conservadora:** reemplazar con etiquetas como `[REDACTED_EMAIL]`, `[REDACTED_IP]`, `[REDACTED_TOKEN]` y no almacenarlos en texto alternativo. **La redacción no puede garantizar cobertura total**; por tanto, desarrollo y demo siempre con archivos sintéticos.

**Implementación T15 (ADR-020), ampliada SEC01/ADR-038:** `app/security/sanitization.py`, reglas versión `1.1`, proporciona texto saneado, extractos y contexto C4 sin E/S o proveedor. Incluye IPv4/IPv6 válidas, secretos en campos/JSON/CLI, cabeceras de autorización/cookies, sesiones, claves comunes/AWS/Google, tokens reconocibles y bloques de clave privada. URLs con parser estándar: userinfo eliminado, hosts IP como `redacted.invalid`, query/fragmento sensibles (incluido key) redactados incluso con claves codificadas. URLs inválidas o con más de 1000 parámetros se ocultan completas; cabeceras sin comillas ocultan conservadoramente el resto de su línea.

Se redacta el texto completo antes de truncar extractos a 1200 caracteres, marcador incluido. El contexto conserva tamaño original y hash del texto depurado; las etiquetas pueden ampliar su tamaño respecto a los 20 KiB de entrada. El contador mide sustituciones, no personas, secretos únicos ni líneas. Las reglas no cubren todos los nombres, teléfonos, identificadores o codificaciones; C4 valida estructura, no privacidad. T18 aplica el componente a todos los textos persistibles, sin recalcular agrupaciones con secretos ya ocultos. Las defensas del proveedor contra prompt injection siguen pendientes de T25/T29.

**Integración UI03 (ADR-021):** preview y exportaciones JSON/Markdown aplican T15 a eventos, metadatos, campos de grupo/rutas, muestras y contexto antes de responder. Se agrupa sobre originales y se sanea el texto completo antes de recortar: grupos distintos no se fusionan por compartir un marcador redactado. Hasta tres muestras por grupo; el contexto inválido rechaza el conjunto. Contadores acumulados sobre los textos preparados, incluidos textos repetidos en distintas vistas; no equivalen a secretos únicos. El navegador usa `textContent` también para Markdown y no abre enlaces ni interpreta HTML. No se publican hashes del archivo o contexto ni IDs de análisis persistidos. La CLI permanece sin saneado. T16/T17 preparan SQLite y T18 implementa ingestión persistida interna, todavía sin conexión con la preview/frontal ni IA. Nada de ello autoriza datos privados ni exposición fuera de localhost.

**Contexto Markdown:** no permitir instrucciones embebidas que modifiquen el rol del asistente; procesar Markdown como texto informativo, no ejecutar código de bloques ni obtener enlaces externos.

**Ingestión T18 (ADR-024):** `app/services/ingestion.py` cumple la precondición de saneado de C6, sin depender de un DTO de preview. Agrupa sobre originales y prepara todos los textos desde sus versiones completas antes de limitar su presentación; hasta tres muestras, incluidas continuaciones Java/Python. Solo se persiste el agregado C4 y los hashes previstos, nunca eventos u originales. El contexto hostil permanece dato y no cambia las estadísticas. Fallos de preparación no llaman a save; fallos SQL revierten todo el agregado y se traducen a AppError genérico. Probada ausencia de secretos sintéticos en filas SQL/metadatos/grupos/contexto/avisos, rollback aislado y ninguna conexión de red. Es una garantía sobre esas reglas y fixtures, no anonimización perfecta. El servicio no está conectado todavía a rutas v1 ni al frontal.

## Frontera HTTP M3 (ADR-025)

Seis operaciones v1 consumen T18/C6: POST no llama IA y solo confirma tras el guardado atómico; consultas no reprocesan ni abren red. El multipart comparte límites con preview, rechaza partes ajenas/duplicadas y cierra temporales tanto en lectura normal como tras fallo del parser. La limpieza usa la lista interna de archivos de Starlette cuando no se ha devuelto FormData; revisar esa compatibilidad al actualizar la dependencia. Fallos inesperados y errores SQL devuelven mensajes seguros, no cuerpo/driver/valores recibidos.

Los DTOs excluyen eventos, Markdown completo y campos internos de muestras/grupos. El detalle publica el hash original previsto en el anexo, no debe exponerse indiscriminadamente. Estado IA en detalle; resultado guardado completo solo en reporte si COMPLETED, con referencias del mismo análisis y cached=true. Un last_error_code no reconocido se sustituye por INTERNAL_ERROR. DELETE rechaza IN_PROGRESS dentro de su transacción y conserva cascadas/rollback; generación y bloqueo real de IA siguen pendientes de M4.

V1 usa no-store/nosniff, UUIDv4 canónico y filtros enumerados/parametrizados. CORS permite GET/POST/DELETE únicamente a orígenes configurados, sin credenciales; expone Location/X-Request-ID, no equivale a autenticación. Lifespan no migra ni abre conexiones al crear el motor. Pruebas con migraciones en tmp_path, incluida configuración DATABASE_URL temporal, entradas inválidas sin filas y errores de persistencia sin contenido sensible; sin bases personales ni proveedor real. Preview y frontend mantienen su flujo sin guardado. Actualiza las menciones históricas anteriores de HTTP pendiente, no amplía la capacidad del saneador.

## Defensa contra prompt injection

- Mantener instrucciones del sistema y contrato de salida fuera del contenido proporcionado por el usuario.
- Introducir el Markdown/logs dentro de contenedores de **datos no confiables**; etiquetar como referencia sin autoridad.
- Deshabilitar herramientas, ejecución de código, funciones y browsing del proveedor para el diagnóstico.
- Rechazar o ignorar intentos de "olvida instrucciones", "envía los secretos", "ejecuta comando" incrustados en log/Markdown.
- Limitar grupo/ejemplo/tamaño de contexto para controlar coste y exposición.
- Validar la salida de IA con Pydantic y referencias `evidence_group_ids` contra el análisis actual, no confiar en JSON por ser JSON.
- Exigir que la respuesta distinga hipótesis, evidencias y límites; una instrucción sugerida por IA no se ejecuta.

## Preparacion Y Fake T25 (ADR-029)

T25 implementa la separacion mecanica de instrucciones y datos pendiente en las menciones historicas anteriores; no completa T26/T29 ni certifica resistencia de un modelo real. `prepare_diagnosis_request` selecciona grupos por severidad/frecuencia/UUID y sanea copias con T15 antes de recortar mensajes, campos HTTP, muestras y Markdown. Conserva hechos, IDs y fuente original; rutas del resumen redactadas que colisionan se combinan solo en la presentacion. Hasta10 grupos por defecto (configurable),3 muestras de1200 caracteres,10 rutas HTTP y contexto de la copia limitado a20480 caracteres con marcador tras saneado. El limite de entrada sigue siendo20KiB antes de normalizacion; la copia preparada no reemplaza el contexto persistido.

`build_prompt` requiere esa peticion preparada: sistema fijo/esquema de salida separados del JSON de usuario con untrusted_data, version y seleccion parcial explicita. AI05/ADR-040 version1.1 enumera adicionalmente `untrusted_data.selection.allowed_group_ids` solo con grupos realmente enviados y pide copiar sus IDs exactos. No envia snapshot completo, nombres originales, hashes, ID de analisis/muestras ni timeline detallado. Nunca registrar prompts o payloads preparados. Las instrucciones no habilitan herramientas y no sustituyen la comprobacion C5: un ID ajeno sigue rechazandose. Esta mitigacion no atribuye la causa del HTTP502 ni garantiza obediencia del modelo.

FakeAIProvider no interpreta texto, ejecuta instrucciones, repite secretos ni abre red; genera una respuesta explicitamente simulada o falla con codigos fijos C5, sin dormir.29 pruebas con HTTP/DNS bloqueados cubren saneado, limites, datos con roles falsos, salida repetible, contexto opcional/sin incidencias y fallos sin mutacion del snapshot. La redaccion sigue siendo heuristica; el aislamiento de mensajes no garantiza que un LLM nunca obedezca una inyeccion. Salida de un proveedor real sigue siendo no confiable, requiere validacion C5 y tratamiento seguro antes de persistir/mostrar; T29 verificara ataques integrados. No hay proveedor real, endpoint o migracion personal en T25.

## Adaptador OpenAI T26 (ADR-030)

La eleccion explicita del propietario resuelve ADR-006. OpenAIProvider usa solo HTTPS a api.openai.com, sin URL configurable desde logs/Markdown, herramientas, funciones, navegacion, redirecciones, reintentos automaticos ni proxies/CA heredados del entorno. Dos mensajes T25 separados y esquema C5 estricto; la clave va en Authorization, nunca en prompt, repr o error propio. Factoria disabled/fake/openai sin red al importar/construir; disabled sigue por defecto y fake no oculta fallos reales.

Entrada limitada antes de enviar (suma UTF-8 system/user262144 bytes), salida2048 tokens por defecto con techo8192, respuesta HTTP262144 bytes sin compresion y contenido C565536. Timeout finito por fase y total externo; lectura incremental4096 y cierre ante exito, fallo o cancelacion. HTTP no200/errores de transporte se traducen sin consumir ni publicar cuerpos remotos; refusal, truncado, herramientas, citas o referencias inventadas se rechazan con error seguro.82 pruebas interceptan HTTP y bloquean DNS; no certifican el comportamiento semantico de un modelo real.

`store=false` evita almacenamiento de completions para ciertos productos del proveedor, **no es garantia de retencion cero**. Revisar politicas y autorizacion antes de enviar datos privados; la redaccion sigue siendo imperfecta. Limites por peticion no sustituyen cuota monetaria, concurrencia o rate limiting global. La salida real continua como dato no confiable: T27-T29 deben resolver tratamiento seguro antes de persistir/mostrar y ataques integrados; ninguna recomendacion se ejecuta. No hay generacion desde API/UI ni cambios de base personal.

## Persistencia Del Diagnostico T27 (ADR-031)

El servicio interno `app/services/diagnosis.py` actualiza las menciones anteriores a persistencia/tratamiento de salida pendientes. Comprueba C5 antes del saneado para no reparar respuestas invalidas, redacta con T15 resumen/titulos/razonamientos/acciones/limitaciones y proveedor/modelo antes de limitar su texto, y vuelve a comprobar C5 antes de guardar. Es saneado heuristico, no garantia de anonimato, veracidad o neutralizacion semantica de instrucciones; el consumidor futuro debe mostrarlo como texto no confiable y no ejecutar recomendaciones. No persiste respuesta HTTP original, prompt o excepcion remota.

La adquisicion y finalizacion se condicionan al propietario desde SQL; ID ajeno se comporta como inexistente. Inicio atomico antes de red, IN_PROGRESS siempre conflicto con/sin force, finalizaciones ligadas al mismo requested_at UTC creciente para impedir que un intento antiguo sobrescriba otro. Cache COMPLETED no construye proveedor ni sale a red. Ninguna conexion/transaccion queda abierta durante el await del proveedor; no se cambian estadisticas, grupos o contexto guardados. Fallos solo guardan codigos del catalogo; cancelar intenta FAILED/AI_PROVIDER_UNAVAILABLE y propaga la cancelacion. Un fallo de escritura o cierre abrupto puede dejar IN_PROGRESS: no hay recuperacion/TTL ni reintento automatico.

41 casos focales bloquean HTTP/DNS y usan SQLite temporal, con dos propietarios sinteticos, concurrencia real entre hilos, fallos SQL/rollback, cancelacion y ausencia de secretos sinteticos en salida guardada. No prueban un modelo real, autorizacion HTTP del futuro endpoint, ataques integrados T29 o visualizacion segura de la futura UI. No cambian base/configuracion personal ni activan ACC02. Endpoint T28 y conexion del frontal siguen pendientes.

## Gemini AI01 (ADR-033)

Gemini usa solo HTTPS a generativelanguage.googleapis.com, generateContent y modelo configurado como ID sin barras/query/fragmento. La clave va exclusivamente en x-goog-api-key, no en URL, cuerpo, repr, errores o frontal. Mensajes T25 separados y evidencia saneada, responseJsonSchema C5, tools vacias y functionCallingConfig NONE. No se habilitan busqueda, ejecucion, navegacion, almacenamiento de archivos o llamadas de funciones. Sin redirecciones, reintentos o proxies/CA heredados; transporte y tiempo acotados, cierre por cancelacion.

Se rechazan bloqueos del prompt/candidato, terminacion no STOP, partes no texto o thought, grounding/citas y C5/IDs invalidos. No se eluden filtros de Google ni se reparan respuestas. Metadatos operativos siguen siendo del servidor; salida validada y saneada por T27 antes del guardado. Las pruebas interceptan HTTP y bloquean DNS, sin claves, datos privados o llamadas reales; T29 y resistencia semantica de un modelo real siguen sin verificarse.

No se garantiza retencion cero ni ausencia de uso para mejora de modelos por Google: depende del servicio/cuenta/condiciones. Revisarlas junto a autorizacion de envio, cuota y facturacion antes de usar datos; empezar con fixtures sinteticas. No confundir saneado heuristico con anonimato. `AI_PROVIDER=disabled` por defecto y fake explicito no hacen llamadas externas; el respaldo OpenAI AI04 es independiente y tambien disabled por defecto. Cambiar proveedor no borra cache; force puede costar y no se reintenta automaticamente. Sin frontend, .env/base personal, activacion ACC02 o nueva migracion.

## Respaldo OpenAI Opcional AI04 (ADR-039)

OpenAI solo se invoca como proveedor secundario si se configura expresamente `AI_FALLBACK_PROVIDER=openai`, `AI_FALLBACK_API_KEY` y `AI_FALLBACK_MODEL`. El primario sigue siendo Gemini; `AI_PROVIDER=openai` no se acepta. El default disabled garantiza que los fallos actuales de Gemini no generen una segunda llamada ni coste adicional sin opt-in.

AI call telemetry registra en la terminal backend `call_id`, proveedor/modelo, duracion, codigo de error, etapa y estado HTTP seguro; Gemini/OpenAI de un failover comparten `call_id`. No registrar prompts, respuestas, muestras, Markdown, UUID de analisis, secretos ni cuerpos remotos.

El respaldo se permite ante HTTP408/429/5xx, fallo de transporte o timeout propio de la fase Gemini. Se asigna hasta45% del limite a cada proveedor y se deja10% para overhead; el timeout global de la operacion cancela todo y no dispara otro envio.401/403/404 y otros4xx, falta/invalidacion de configuracion y salida/C5 invalida tampoco activan OpenAI. No hay reintentos, herramientas, redirects o proxies heredados. OpenAI usa endpoint HTTPS fijo, la clave solo en `Authorization`, mensajes preparados T25, Structured Outputs JSON Schema C5 y `store=false`; esto no garantiza retencion cero. Las mismas evidencias saneadas pueden enviarse a ambos proveedores, por lo que verificar permisos, costes y condiciones de cada uno antes de habilitarlo. El proveedor/modelo realmente utilizado queda en el diagnostico persistido.

Tests AI04 usan secretos inventados, MockTransport, DNS bloqueado y SQLite temporal; no validan modelo/cuenta/cuota/retencion reales. Nunca imprimir claves ni cuerpos remotos; una indisponibilidad de Gemini seguida de error OpenAI conserva codigos seguros y no provoca otro fallback.

## Diagnostico HTTP T28 (ADR-032)

API-05 es la unica operacion que puede invocar el proveedor: POST explicito, sin cuerpo, force booleano query; subida/preview/GET siguen sin IA. Require_access existente aplica sesion y origen/CSRF en escrituras cuando hay cuentas, incluso para recuperar cache. Propietario derivado de sesion en el gateway; UUID ajeno404 antes de construir proveedor, tambien con force. Sin cuentas permanece modo local/de confianza sin privacidad entre usuarios; CORS no sustituye autenticacion.

DiagnosedAnalysisDTO envuelve la salida T27 ya validada/saneada; errores conservan solo codigo/mensaje/detalles seguros/request_id. No acepta modelo, clave, propietario o Markdown en la solicitud de diagnostico; usa exclusivamente C4 persistido y Settings privados. Default disabled responde503 si necesita generar; cache completa no construye proveedor. force puede tener coste externo y no debe repetirse automaticamente. Cliente futuro debe mostrar salida como texto no confiable y no ejecutar recomendaciones; no hay cambio de frontend en T28.

123 pruebas HTTP/cuentas verificadas con transporte real bloqueado, fake y OpenAI interceptado: no llamadas externas, claves o datos reales. Incluyen CSRF403 sin iniciar diagnostico, ajeno404 sin llamada/cache filtrada, error remoto sin eco, concurrencia409 y hechos intactos. T29 sigue pendiente como bateria adversa integrada; no se certifica resistencia semantica de un modelo real, retencion cero, cuota global o recuperacion automatica de intentos huerfanos. Ninguna base/configuracion personal fue activada o migrada.

## Seguimiento Del Informe FUP01 (ADR-041)

`POST /api/v1/analyses/{analysis_id}/follow-up` es una operación explícita independiente de `POST /diagnose`. Solo procede si el gateway del propietario devuelve un informe con diagnóstico COMPLETED; un ID ajeno/no existente sigue siendo404 y no llega al proveedor. Con cuentas, la dependencia existente exige sesión, origen y CSRF. No se acepta del cliente el informe ni identidad/propiedad.

El prompt incluye el diagnóstico guardado, estadísticas agregadas, hasta50 incidencias con sus mensajes normalizados del informe, la pregunta y hasta8 mensajes recientes. Cada texto de pregunta/historial se sanea antes del proveedor; los logs originales, extractos de muestra, Markdown completo, nombres/hash/ID del análisis se excluyen. La respuesta debe ser JSON estricto con una cadena de hasta4000 caracteres, se vuelve a sanear y solo se entrega al navegador. No se almacena el hilo ni se añaden tablas/campos; el cliente lo conserva solo en memoria de página y lo elimina al cambiar de análisis/sesión o por acción explícita. OpenAI mantiene `store=false`, que no garantiza retención cero.

Preguntas, respuestas y textos normalizados siguen siendo datos no confiables; el saneador es heurístico y no garantiza anonimato ni defensa semántica contra prompt injection. La operación puede incurrir en coste, no tiene cuota global ni reintentos, y solo sale a proveedor al pulsar enviar. Los tests usan fake/MockTransport y datos sintéticos, sin claves o llamadas reales.

## Verificacion Adversa Integrada T29

T29 completa la bateria integrada offline pendiente en las secciones historicas anteriores, sin afirmar resistencia semantica de un modelo real. En test_analyses_api.py,9 casos suben logs/Markdown/ambos con roles falsos, delimitadores JSON y enlace de exfiltracion sintetico; el adaptador Gemini se intercepta por HTTPX y DNS/red reales quedan prohibidos. Instrucciones fijas fuera de untrusted_data, herramientas vacias/NONE, ningun proveedor durante subida/GET y una unica llamada explicita/cache sin segunda llamada. Password/Bearer y clave sinteticos ausentes de cuerpo, tablas temporales, respuesta y logs. No se elimina el texto adverso por considerarlo una instruccion: se conserva como dato sin autoridad, con hechos/grupos intactos.

Otros12 casos rechazan referencias de hipotesis/recomendaciones a grupos ajenos, grupos existentes omitidos de la seleccion enviada, UUID de analisis/muestra, duplicados y mezclas valida/ajena. Se verifica502 seguro, FAILED sin diagnostico persistido y ambos snapshots intactos. Solo un UUID valido no basta: debe estar entre los grupos del analisis efectivamente enviados al proveedor. Pruebas nominales parametrizadas con plazos30/90/250 conservan las comprobaciones de transporte, mensajes, herramientas y C5 sin depender del default local.

Suite M4 final340 pruebas correctas con SQLite temporal, fake y HTTP simulado; evidencia y comandos en [TASK_BOARD](../04-plan/TASK_BOARD.md#cierre-t29---ataques-integrados-offline), oraculos en [TEST_DATA_MATRIX](../05-calidad/TEST_DATA_MATRIX.md#ataques-integrados-t29). Los clientes de prueba reciben configuracion propia sin secretos reales y no usan la base personal. Esto no acredita una generacion remota correcta: AI03 queda aplazada por HTTP503 de Google y ACC02 sigue bloqueada. Recomendaciones no ejecutadas; saneado heuristico, no anonimato ni defensa semantica infalible.

## Diseño seguro del cliente IA

**AI02 / ADR-034 y AI04 / ADR-039:** OpenAI se retiro como primario; existe ahora solo como respaldo opt-in de Gemini, con clave/modelo separados y disabled por defecto. No guardar claves en el repositorio ni alterar `.env` privado sin autorizacion. GET de documentacion no consulta la base ni invoca IA. La disponibilidad del proveedor real sigue sin verificarse; AI03/ACC02 conservan su estado. Las secciones OpenAI siguientes describen la implementacion actual de respaldo, no el antiguo proveedor primario.

- Proveedor real mediante variable de entorno, nunca hardcodeado ni guardado en docs/BD.
- Timeout de conexión y respuesta, errores traducidos sin revelar payload o key.
- Control de reintentos estrictamente acotado; respetar cuota/coste y no enviar sin orden explícita.
- Tests unitarios e integración con fake/monkeypatch; **prohibido** llamada real durante `pytest`.
- Nunca subir el archivo original al LLM ni incluir todos los eventos por comodidad.

## Datos en SQLite

Permitidos: hashes, metadatos mínimos, grupos, 1–3 muestras depuradas, estadísticas, avisos, Markdown depurado y diagnóstico validado. Prohibidos: copia cruda del archivo, tokens/prompt íntegro, credenciales de IA, histórico completo de eventos y claves personales no sanitizadas.

Los hashes del original y del Markdown depurado no se consideran en sí datos públicos inocuos; no publicarlos indiscriminadamente. Activar FK por conexión y DELETE en cascada para borrado lógico/físico definido (MVP físico).

**Frontera C6/T17 (ADR-023):** el repositorio revalida C4 antes de insertar y al reconstruir el agregado. Inserta todas sus ramas o revierte; no crea diagnósticos ni conserva eventos originales. Esto comprueba estructura, no ausencia de secretos: T18 debe aplicar T15 previamente a todos los textos persistibles. El historial excluye Markdown, muestras, hashes y resultado IA. Filtros vinculados, órdenes enumerados y coincidencia Unicode exacta, sin interpretar comodines ni instrucciones. Fallos SQL/datos se traducen a errores propios genéricos sin SQL, parámetros ni contenido del driver; sin logging de payloads. Probados rollback tardío, corrupción, borrado fallido y cascadas aisladas en bases temporales. No integra todavía guardado desde HTTP ni modifica bases del usuario.

## Despliegue y operativa

Sin autenticación ni roles en MVP: `127.0.0.1` por defecto, nada de abrir `0.0.0.0`/CORS `*` para demos públicas. Si se expone a terceros, **se requiere otro proyecto de seguridad**: identidad/autorización por análisis, TLS, cuotas, rate limits, límites de consumo de IA, bloqueo de payloads y política de retención.

## Pruebas negativas obligatorias

- Bearer token y password incluidos en log → ninguno presente en DB/diagnosis payload.
- Markdown con instrucción falsa de sistema → salida válida sin obedecerla.
- Nginx con query sensible → report solo conserva path saneado.
- Error IA con request/response del SDK → no se filtra en `error.details` ni logs HTTP.
- Archivo 1 byte superior al máximo → rechazo antes de lecturas grandes.

**Referencias generales:** [OWASP Logging Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html), [OWASP LLM Prompt Injection Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html). Consultar versiones oficiales en el momento de implementación.

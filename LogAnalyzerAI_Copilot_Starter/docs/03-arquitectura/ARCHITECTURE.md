# Arquitectura propuesta y límites entre módulos

**Estatus:** guía de diseño para el MVP, subordinada a las especificaciones originales. No describe código existente. La estructura concreta puede simplificarse si no rompe contratos.

**Ampliación implementada (ADR-014/015):** el propietario autorizó una preview y posteriormente separar el frontal del microservicio. El proyecto hermano `LogAnalyzerAI_Frontend` sirve `public/` mediante su propio servidor Node (127.0.0.1:5173), sin importar el backend ni recibir/reenviar logs. Este proyecto Python sirve exclusivamente API y documentación técnica (127.0.0.1:8000); ya no monta HTML ni estáticos. Su empaquetado no incluye recursos web.

El navegador llama directamente a `POST /preview/logs` en FastAPI. UI03 (ADR-021) amplía esa ruta con contexto y aplicación opcionales. `app/api/preview.py` limita y valida el multipart; `app/services/preview.py` aplica T14, parsers, agrupación T12, estadísticas/calidad T13 y saneado T15. Produce `PreviewResponse` (`app/schemas/preview.py`) con hasta 200 eventos, todos los grupos, hasta tres muestras por grupo, estadísticas, avisos y contexto saneado. No pasa por repositorios ni IA y no construye un análisis persistido; reutiliza agregados C4 tipados sin exponer el snapshot completo. Textos saneados antes del recorte, huellas/recuentos sobre originales; sin almacenamiento ni logging de contenidos. La redacción es heurística: solo datos sintéticos y localhost.

El frontal conserva HTML/CSS/JavaScript nativo, `textContent`, filtros, paginación e iconos Lucide locales/licencia. Tiene su propio `package.json`, lockfile, pruebas y arranque; `serve-handler` resuelve archivos y MIME. `API_BASE_URL` configura tanto el destino de subida como la CSP; `PORT` configura el servidor frontal. FastAPI permite únicamente los orígenes explícitos de `FRONTEND_ORIGINS`, sin credenciales, y el fetch omite cookies. CORS no es autenticación: ambos procesos siguen ligados a localhost. No hay proxy, imports compartidos, framework adicional, cambio del contrato v1 ni nueva ruta de negocio. ADR-026 conserva la preview como accion explicita sin guardado junto al POST contractual.

**UI04 / ADR-026:** el cliente `public/api.js` del proyecto frontal consume preview y las seis operaciones M3. El guardado usa POST real; historial, detalle, grupos e informe consultan SQLite exclusivamente a traves de la API. Grupos/historial se filtran y paginan en servidor; detalle y preview tienen presentaciones diferenciadas, sin fabricar eventos, Markdown ni versiones ausentes en v1. DELETE individual requiere confirmacion. No hay reintentos automaticos de escrituras; tras 201 un fallo de lectura permite repetir solo GET. Respuestas antiguas se descartan con revisiones por consulta/seleccion; contenido no confiable siempre como texto, sin almacenamiento local de logs.

## HTTP disponible en M3

**Extension ADR-027/UI05:** `app/security/accounts.py` implementa Argon2id y tokens opacos; `app/db/accounts.py` posee transacciones de cuentas, sesiones y bibliotecas. `app/api/accounts.py` resuelve identidad y exige origen/CSRF en escrituras, `app/api/libraries.py` valida/sanea recursos y `account_limits.py` limita JSON antes de parsing. El lifespan conserva motor/store/limitador por aplicacion, no sesiones globales. La dependencia crea `SQLitePersistenceGateway(owner_id=sesion.user.id)`; ningun DTO de analisis acepta propietario. `0002_accounts` crea users/user_sessions/user_applications/user_contexts y agrega owner_id nullable sin reconstruir el grafo. No se asignan filas antiguas al registrar: solo `python -m app.manage_accounts --username ... --confirm`. C1-C4/C6 siguen intactos. UI05 anade acceso y biblioteca CRUD al frontal; reutiliza Markdown saneado mediante el multipart anterior. Cookies HttpOnly, CSRF en memoria y descarte/limpieza de resultados al cerrar o caducar. CORS permite credenciales solo con cuentas activas; las menciones anteriores a fetch omitido describen el modo legacy. No hay migracion al iniciar ni IA implementada.

**T19–T23 / ADR-025:** `app/api/analyses.py` publica seis operaciones no-IA bajo `/api/v1/analyses`, sin SQL ni parsing de logs en routers. DTOs públicos en `app/schemas/analyses.py`, separados de C4 y preview; `app/api/dependencies.py` valida UUID v4, páginas y filtros. Errores globales traducen validación/persistencia sin valores sensibles. El POST usa lectura multipart limitada compartida en `app/api/uploads.py`, cierra temporales incluso tras fallo del parser y ejecuta T18 en threadpool; devuelve `201` y `Location` después del commit.

El lifespan crea un motor/repositorio por aplicación y dispone el motor al salir; crearlos no abre conexiones ni instala tablas. Cada operación C6 sigue poseyendo su transacción. `app/services/queries.py` proyecta detalle/reporte desde datos guardados, sin reprocesar ni IA; reporte compacto de hasta 50 grupos por frecuencia/ID. C6 añade lectura `get_diagnosis` y protección transaccional del DELETE ante `IN_PROGRESS`, sin transiciones de estado ni migración SQL. El DTO público de diagnóstico sigue el anexo; el contrato de proveedor y su generación pertenecen a M4. UI04 conecta el frontal a persistencia; preview permanece transitoria.

Esta sección actualiza las menciones históricas de HTTP pendiente en el cierre T18 y la descripción original de C6; los diagramas de IA siguen siendo un objetivo, no una integración disponible.

**T24 / ADR-028, inicio M4:** `app/ai/contracts.py` fija C5 sin HTTP/SQL/SDK: AIProvider asincrono recibe DiagnosisRequest inmutable con evidencias C4 y devuelve DiagnosisContent, sin metadatos operativos. `parse_diagnosis` valida JSON UTF-8 limitado, tipos/campos y referencias solo a grupos enviados; distingue hipotesis contextuales de evidencia observada. `build_diagnosis` revalida y compone el DTO publico existente con metadatos del servidor.54 pruebas offline verifican esta frontera. Seleccion/saneado/prompt y fake operativo son T25; cliente real T26, transiciones/cache T27 y endpoint T28 aun no existen. Las menciones anteriores a contrato pendiente quedan actualizadas por C5; los diagramas de generacion siguen siendo objetivo.

**T25 / ADR-029:** `app/ai/evidence.py` prepara copias saneadas C5, grupos priorizados y limitados (10 por defecto), muestras ordenadas (3 de1200), HTTP depurado y contexto acotado sin alterar el snapshot original. `app/ai/prompts.py` proyecta solo datos necesarios a JSON no confiable separado del sistema fijo/esquema de salida; excluye hashes, nombres e identidades internas y timeline detallado. `app/ai/fake.py` implementa el protocolo async con respuestas explicitamente simuladas y fallos seguros sin red, claves o SDK.29 pruebas con bloqueo HTTP/DNS. Actualiza la mencion anterior de T25 pendiente; no se integra aun en main, configuracion, persistencia o frontend. T26 debe usar la peticion preparada y deshabilitar herramientas en el transporte real.

**T26 / ADR-030:** `app/ai/openai.py` implementa C5 con HTTPX asincrono, URL OpenAI HTTPS fija y Structured Outputs estricto. Usa los dos mensajes T25 exactos, sin herramientas, reintentos, redirecciones o proxies heredados; entrada/salida acotadas, timeout HTTP y total, lectura incremental y cierre por error/cancelacion. Envoltura tipada seguida de validacion C5; proveedor/modelo/fecha siguen siendo del servidor. `app/ai/providers.py` selecciona disabled/fake/openai desde Settings sin red al construir; default disabled, modelo/clave externos y sin fallback. HTTPX pasa de dev a runtime.82 pruebas MockTransport/DNS bloqueado y194 focales conjuntos; no llamada real. Actualiza las menciones historicas de proveedor/configuracion pendientes: no hay integracion en main, SQL, endpoint o frontend. T27-T29 siguen pendientes.

**T27 / ADR-031:** `app/services/diagnosis.py` orquesta el caso de uso interno mediante DiagnosisGateway, extension compatible de C6. Reserva/lee cache atomicamente antes de preparar evidencias; IN_PROGRESS siempre conflicto, cache COMPLETED sin proveedor, force regenera y FAILED reintentable. El repositorio toma bloqueo de escritor antes de leer y condiciona finalizaciones a propietario/estado/requested_at UTC estrictamente creciente, sin migracion. Cada operacion cierra su conexion antes de esperar al proveedor; salida C5 validada, saneada y revalidada antes del commit. Fallos guardan solo codigo; cancelacion intenta FAILED y se propaga. Si no puede guardar el fallo o muere el proceso puede quedar un intento huerfano; sin TTL/recuperacion automatica.41 pruebas focales con esquemas0001/head temporales, concurrencia real y propietarios. Actualiza las menciones anteriores de T27 pendiente; API-05/T28, T29 y conexion del frontal siguen fuera de esta entrega. Generacion no disponible desde HTTP/UI.

**T28 / ADR-032:** `app/api/analyses.py` publica API-05, septima operacion de analisis: POST sin cuerpo, force booleano opcional y envoltura DiagnosedAnalysisDTO con analysis_id/diagnosis. Espera al servicio T27 y devuelve200 solo tras cache valida o resultado guardado; sin SQL, prompt, proveedor o estado adicional en router. DiagnosisStore adapta tipado desde get_gateway al puerto T27 sin cambiar consumidores anteriores; la misma dependencia de acceso aplica propietario/sesion/origen/CSRF. UUID invalido422, ajeno404, IN_PROGRESS409 y errores503/502/504/500 homogeneos documentados en OpenAPI.123 pruebas HTTP/cuentas verificadas con fake y adaptador OpenAI real como clase, pero transporte simulado y red bloqueada. Actualiza las menciones anteriores de endpoint pendiente; no modifica main, servicio, repositorio, migraciones o frontend. T29 y conexion del frontal siguen pendientes; M4 no cerrado.

**AI01 / ADR-033:** Gemini es un adaptador C5 adicional en `app/ai/gemini.py`, seleccionado por Settings/factoria sin modificar servicio T27 o endpoint T28. REST generateContent HTTPS fijo, clave en cabecera, mensajes T25, JSON estructurado y herramientas deshabilitadas; validacion local C5, limites y errores seguros. `app/ai/http.py` comparte con OpenAI la lectura incremental acotada. Modelo externo, default disabled, sin nuevas dependencias, SQL o frontal. Cambiar proveedor conserva cache COMPLETED hasta force explicito. Pruebas HTTP simuladas, ninguna llamada real; T29 sigue pendiente.

## Objetivos arquitectónicos

**AI02 / ADR-034 y AI04 / ADR-039 vigentes:** OpenAI sigue retirado como proveedor primario (`AI_PROVIDER=openai` invalido); se reintroduce solo como respaldo optativo de Gemini mediante `AI_FALLBACK_PROVIDER=openai`, desactivado por defecto y con clave/modelo separados. HTTP408/429/5xx, error de transporte o timeout propio de la fase Gemini permiten conmutar; no hay retry ante otros4xx, error de autenticacion/modelo o salida invalida. Cada fase tiene hasta45% del timeout total (10% de margen); el timeout global de T27 sigue siendo el limite duro y no inicia respaldo tras cancelar toda la operacion. Sin respaldo, Gemini conserva todo el timeout. C5/T25/T27, API-05, cache/force, auth y SQL no cambian. La llamada secundaria puede tener coste y enviar las mismas evidencias saneadas a otro proveedor; no hay generacion real verificada.

**Infraestructura disponible T16/T17 (ADR-022/023):** modelos SQLAlchemy en `app/db/models.py`, motor por instancia en `app/db/engine.py` y migración Alembic `0001_initial`, independiente de los modelos futuros. Las siete tablas de negocio y seis índices conservan el esquema de referencia; `alembic_version` es infraestructura. No hay relaciones ORM con cargas implícitas ni sesiones globales. C6 (`app/domain/persistence.py`) define el puerto `PersistenceGateway`; `app/db/repository.py` implementa su mapeo C4/SQL y una conexión/transacción por operación. Guardado atómico, lecturas con filtros/páginas y muestras por lotes, borrado en cascada y errores seguros. SQLite activa FK por conexión y usa transacciones explícitas para DDL/DML. La aplicación no crea tablas al importar/arrancar y preview no abre la BD.

**Caso de uso disponible T18 (ADR-024):** `app/services/ingestion.py` integra T14, parsers, T12/T13, T15 y C4/C6 mediante `ingest_log(..., gateway=...)`. No importa ORM, FastAPI, DTOs de preview ni proveedor IA. Valida/prepara el agregado completo antes de una única llamada a `save`; solo devuelve C4 tras el commit del adaptador. Las huellas y cifras se calculan sobre originales transitorios; los textos persistibles completos se sanean antes del recorte, incluidas hasta tres muestras por grupo. Contexto no altera hechos, JSON HTTP conserva alias y las colisiones de rutas depuradas se combinan solo en presentación. M2 completo como servicio interno; recibir/cerrar streams, responder 201 y conectar el frontal permanecen fuera de T18. El diagrama es una arquitectura objetivo: la integración HTTP y el diagnóstico aún no están implementados.

1. Procesamiento **determinista y testeable** antes de consultar IA.
2. Una dependencia unidireccional entre capas: HTTP → servicios de caso de uso → dominio y puertos → implementaciones de infraestructura. Los parsers y la agrupación no dependen de FastAPI, ORM ni proveedor IA.
3. Separar lectura del archivo (temporal) de datos persistentes (agregados + muestras).
4. Interfaces estables, para implementar cuatro parsers y el adaptador IA en paralelo después de congelar contratos.
5. Límite explícito entre metadatos observados y diagnósticos especulativos.

## Diagrama de contexto

```mermaid
flowchart TD
  U[Usuario / Swagger / cliente HTTP] -->|multipart log y md opcional| API[FastAPI]
  API --> UseCases[Casos de uso]
  UseCases --> Intake[Validación y depuración de entradas]
  Intake --> Detect[Detector y parsers]
  Detect --> NE[Eventos normalizados transitorios]
  NE --> Analyzer[Estadísticas y agrupación]
  Analyzer --> Persistence[Repositorio de análisis]
  Persistence --> SQLite[(SQLite)]
  API -->|POST diagnose explícito| Diag[Servicio de diagnóstico]
  SQLite --> Diag
  Diag -->|Evidencias y Markdown depurados| Provider[Proveedor IA externo o fake]
  Diag --> SQLite
```

## Estructura propuesta (a generar por Copilot)

```text
app/
  main.py
  api/
    routes/
      analyses.py
    dependencies.py
    exception_handlers.py
  core/
    config.py
    errors.py
    logging.py
  domain/
    events.py               # NormalizedLogEvent / enums / fronteras
    analysis.py             # DTOs internos puros (si son necesarios)
  parsers/
    base.py                 # contrato/registro de parser
    detector.py             # selección AUTO por evidencia
    spring_boot.py
    python_logging.py
    nginx_access.py
    json_lines.py
  services/
    ingestion.py
    statistics.py
    grouping.py
    analysis_service.py
    diagnosis_service.py
    report_service.py
  security/
    sanitizer.py
    upload_validation.py
  ai/
    base.py                 # contrato de proveedor IA
    client.py               # proveedor real elegido
    fake.py                 # solo tests/desarrollo
    schemas.py              # salida estructurada validable
    prompt_builder.py
  db/
    base.py
    models.py
    session.py
    repositories/
      analyses.py
      diagnoses.py
  schemas/
    analyses.py
    issues.py
    diagnosis.py
    errors.py
alembic/
tests/
  unit/
  integration/
  contract/
  fixtures/
```

**Nota:** nombres de módulos son orientativos; no crear paquetes vacíos solo por estética. Evitar `utils.py`, `helpers.py` o `common.py` gigantes y la abstracción por capas que no aporte pruebas/aislamiento. El número de ficheros puede evolucionar, sin traspasar responsabilidades.

## Responsabilidades y restricciones de importación

| Componente | Responsable de | No debe hacer |
|---|---|---|
| HTTP routes | Parsear parámetros, DI, convertir DTO, códigos HTTP | Regex de parsing, SQL, construir prompts |
| `domain` | Tipos y enums compartidos puros | Importar FastAPI, SQLite, proveedor IA |
| `parsers` | Detección, lectura del formato, reconstrucción multilínea | Persistir, consultar API IA, emitir diagnósticos |
| `services/statistics/grouping` | Agregados, patrones y huellas versionadas | Determinar causa raíz con IA, abrir HTTP |
| `security` | Límite de bytes, validación, depuración y minimización | Asegurar que todo secreto queda detectado |
| `db` | Transacciones, ORM, consultas y cascadas | Decidir reglas de negocio en manejadores ORM |
| `ai` | Seleccionar evidencia saneada, llamada externa, validar JSON | Leer archivos originales, ejecutar comandos, tomar Markdown como órdenes |
| `services/diagnosis` | Caché, estados y concurrencia de diagnósticos | Modificar conteos/grupos persistidos |
| `tests` | Verificar contrato y casos adversos offline | Depender de la red o de credenciales reales |

## Contratos internos a congelar antes del paralelismo

**1. `NormalizedLogEvent` (objeto transitorio):** `timestamp` (con zona o sin zona, nunca asumir), `level` (enum), `source` (enum), `service`, `logger`, `message`, `exception_type`, `http_status`, `http_method`, `http_path`, `line_start`, `line_end`; nullable donde procede. Puede mantener en memoria traza asociada **solo temporalmente** y debe sanearse antes de BD/IA.

**2. `Parser`**: `detect(sample)->confidence/evidence` y `parse(text)->ParseResult(events, unparsed_lines, warnings)` o interfaz equivalente explícita. Detector sin desempate inventado. El tipo `ParseResult` define cómo contar líneas y continuaciones. La definición concreta se fija una sola vez en M1.

**3. `AnalysisSnapshot`**: reúne estadísticas, grupos, muestras depuradas, warnings y metadatos necesarios para persistir de forma atómica. **No contiene lista de eventos para persistencia**.

**4. `AIProvider`**: recibe una estructura depurada/enmarcada como datos no confiables y retorna respuesta estrictamente validada; errores del proveedor se convierten a una taxonomía propia sin divulgar secretos.

**5. `PersistenceGateway` (C6, T17/ADR-023)**: puerto de análisis orientado al caso de uso, sin ORM en dominio. `save/get/list_analyses/list_groups/delete`, consultas y páginas inmutables. Revalida C4 en ambas direcciones; exige saneado previo, no lo realiza. M3 incorpora lectura del diagnostico; T27/ADR-031 extiende mediante DiagnosisGateway sin exigir nuevos metodos a los consumidores anteriores. El servicio de diagnostico controla las transiciones; ingestión y consultas nunca generan IA.

## Flujo de ingestión síncrono

Los pasos internos 2–7 están integrados por T18; M3 añade recepción multipart, lectura/cierre de streams y respuesta HTTP 201. La preview sigue siendo un flujo transitorio independiente.

1. Recibir formulario. Validar cantidades de partes, extensión, nombres base, bytes máximos y UTF-8; cargar dentro de un límite acotado (2 MiB + 20 KiB, sin leer ilimitadamente).
2. Validar Markdown opcional y sanear su contenido de manera conservadora. Si es inválido, se rechaza toda la operación.
3. Detectar o verificar formato. Si el usuario lo fija y es incompatible: error, **sin fallback a otro parser**.
4. Construir eventos transitorios, reconstruir trazas y recolectar errores de parsing (sin inventar eventos).
5. Normalizar/separar severidades, calcular agrupación determinista, conteos, calidad temporal y estadísticas HTTP.
6. Sanear **antes** de persistir nombres, mensajes, muestras y Markdown. Construir snapshot en memoria.
7. Abrir **una transacción**, escribir cabecera, estadísticas, contexto, grupos, muestras y advertencias. Commit solo si todo es correcto.
8. Liberar buffers/temporales; responder `201 Created`. **No llamar IA** en este flujo.

## Flujo de diagnóstico bajo demanda

Implementado como servicio T27 y entrada HTTP API-05/T28. Solo POST explicito puede iniciar una llamada externa; GET y subida nunca lo hacen.

1. Verificar propietario y adquirir el intento o recuperar cache en una transaccion corta; IN_PROGRESS siempre conflicto, incluso con force. Cache valida devuelve cached=true sin proveedor.
2. Cargar exclusivamente C4 persistido, preparar grupos/muestras/contexto **depurados** con limites T25 y cerrar la conexion.
3. Componer los mensajes T25, con instrucciones separadas de logs/Markdown como **datos no confiables**.
4. Esperar al proveedor configurado con timeout total y sin transaccion abierta; fake offline en tests.
5. Validar C5 y referencias solo a grupos enviados; sanear textos/metadatos y volver a validar. No ejecutar recomendaciones ni interpretar HTML/Markdown.
6. Completar en otra transaccion solo si propietario/estado/intento coinciden. No cambiar C4; ante fallo guardar FAILED/codigo seguro cuando sea posible. Devolver exito solo tras commit; una regeneracion fallida no restaura la anterior.

## Limitaciones conscientes

- Sin tablas de eventos crudos: no hay endpoint de búsqueda de cada línea ni reconstrucción del archivo.
- Análisis sin cuentas ni autorización: **no es apto para exposición pública**.
- Síncrono y archivos pequeños: es un MVP, no un stack ELK/OpenSearch.
- Redacción de secretos imperfecta: usar datos de ejemplo y exigir revisión humana para datos reales.

## Interfaz pública congelada

La fuente de verdad es [el anexo técnico](../02-tecnico/LogAnalyzer_AI_Modelo_Datos_y_API_v1_0.md). Toda decisión de clases internas es secundaria. Las adaptaciones requieren pruebas de contrato de API y de modelo.

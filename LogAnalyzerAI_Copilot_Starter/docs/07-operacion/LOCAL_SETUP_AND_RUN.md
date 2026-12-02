# Preparación y operación local

**Disponible:** backend FastAPI, frontal independiente y consola de calidad;
M2/M3/M4 offline están implementados. T28 añade POST diagnose y
FUP01/ADR-041 permite preguntas efímeras. Cuentas/bibliotecas privadas son
opcionales mediante ADR-027. Arrancar FastAPI no crea ni migra el esquema.
La guía rápida de los tres procesos está en
[INSTRUCCIONES_ARRANQUE.txt](../../../INSTRUCCIONES_ARRANQUE.txt).

## Formatos De Texto (FMT01 / ADR-037)

- AUTO busca evidencia en todo el archivo, dentro del limite de 2 MiB; no se limita a las primeras 200 lineas. Para cada perfil especifico exige cobertura del 50 % desde el primer evento. Las lineas anteriores quedan como no interpretadas. Varios perfiles plausibles siguen siendo ambiguos; no se elige uno arbitrariamente.
- Si ninguno es plausible, devuelve GENERIC: un registro por linea no vacia, severidad UNKNOWN y sin fecha u otros atributos inferidos. Advertencia GENERIC_LOG_FORMAT y estado COMPLETED_WITH_WARNINGS. No asegura que el archivo carezca de errores. GENERIC explicito acepta texto sin intentar otros perfiles; un perfil especifico explicito nunca hace fallback.
- Sigue exigiendo `.log`, `.txt` o `.jsonl`, UTF-8/BOM y contenido no vacio sin controles binarios. La preview sanea y muestra hasta 200 registros; las estadisticas cuentan todos. Guardar no conserva el archivo original ni los mensajes UNKNOWN como eventos individuales. La IA no se invoca en este recorrido.
- El guardado generico requiere `0003_generic_format`, que amplia los CHECK de formatos. Reconstruye transaccionalmente las siete tablas del grafo de analisis, conserva filas, indices y relaciones, y mantiene claves foraneas activas. No cambia cuentas, propietarios, proveedor ni configuracion privada. Un downgrade se rechaza mientras queden analisis GENERIC; nunca se borran ni reclasifican automaticamente.

**Base existente:** no ejecutar la migracion sin autorizacion del propietario. Detener la API, identificar privadamente la base configurada y obtener una copia SQLite verificada con la API parada. Desde la raiz del backend y sobre la base autorizada:

```powershell
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic upgrade head
```

Si parte de 0001, Alembic aplica tambien 0002: eso crea las tablas de cuentas pero no activa AUTH_ENABLED, registra usuarios ni asigna el historial. No confundir migrar el esquema con autorizar ACC02. Verificar la integridad y conservacion de datos antes de reiniciar la API. Arrancar o previsualizar no ejecuta estas operaciones.

**Operacion FMT01 completada con autorizacion expresa:** base local0001 ->0003, copia SQLite verificada mediante integrity_check, foreign_key_check y huellas de todas las filas/columnas previas. Antes del commit se verificaron de nuevo los datos y propietarios originales; sin usuarios ni propietarios nuevos. AUTH_ENABLED permanece false. Respaldo fuera del repositorio, carpeta `$env:LOCALAPPDATA\LogAnalyzerAI\backups`, archivo `loganalyzer-antes-fmt01-20261110-161434.db`. API8000 reiniciada; frontal5173 conservado. Regresion1636 sin fallos; prueba del log del propietario solo en preview, sin nuevo guardado ni IA. Las menciones siguientes a base personal sin migrar describen entregas historicas anteriores, no esta autorizacion de esquema; ACC02 sigue pendiente de activacion/asignacion.

Prueba offline sobre bases temporales:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/contract/test_detector_contract.py tests/integration/test_parser_detection.py tests/integration/test_preview.py tests/integration/test_persistence.py tests/integration/test_analyses_api.py -q
```

## Adaptadores IA Vigentes (AI02 / ADR-034, AI04 / ADR-039)

El adaptador interno recibe evidencia preparada por T25 y devuelve contenido C5 validado. Desde T27 el servicio controla esa secuencia y la persistencia; T28 lo conecta al POST descrito abajo. La factoria se construye bajo demanda, no en arranque. Cambiar variables no solicita IA; solo POST diagnose explicito puede generar. UI06 permite solicitarlo desde el frontal, sin configurar el proveedor ni validar un modelo real. T29 sigue pendiente.

`AI_PROVIDER=disabled` permanece como default de Settings; `fake` simula sin clave ni red y `gemini` es el proveedor primario. OpenAI fue retirado como primario en AI02, pero AI04/ADR-039 lo incorpora como respaldo opcional: `AI_FALLBACK_PROVIDER=disabled` sigue siendo el default y `AI_PROVIDER=openai` se rechaza. Solo con opt-in puede llamarse a OpenAI tras un fallo transitorio de disponibilidad Gemini. Configurar ambos proveedores segun lo siguiente; no se modifica la base personal ni ACC02. Swagger/OpenAPI siguen disponibles en `/docs` y `/openapi.json`.

Prueba reproducible sin claves, servidores o llamadas externas desde la raiz del backend:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/integration/test_gemini_provider.py tests/unit/test_config.py tests/unit/test_ai_diagnosis.py tests/contract/test_ai_provider_contract.py -q
```

HTTPX es dependencia de ejecucion; `python -m pip install -e ".[dev]"` mantiene la instalacion habitual. Los adaptadores no usan SDK, retries ni redirecciones, y no heredan proxies/CA del entorno. Revisar condiciones de Google/OpenAI, coste y tratamiento; usar solo datos sinteticos hasta autorizar el envio a cada proveedor. Las pruebas interceptan HTTP y bloquean DNS, sin exigir cuentas externas.

## Google Gemini (AI01 / ADR-033)

Introducido en AI01 y proveedor primario desde AI02/ADR-034, con HTTPX ya instalado, sin SDK ni migracion nueva. AI04/ADR-039 añade respaldo OpenAI opcional, disabled por defecto; no se ha llamado a Google/OpenAI ni comprobado una cuenta/modelo real.

1. Crear una clave en [Google AI Studio](https://aistudio.google.com/apikey), revisar restricciones, cuota, facturacion y condiciones de tratamiento de datos. No publicar la clave en chat, capturas, frontend o Git.
2. En la configuracion privada del proceso backend, establecer `AI_PROVIDER=gemini`, `AI_MODEL` con el ID exacto de un modelo habilitado que admita generateContent con `responseJsonSchema`, y `AI_API_KEY` con la clave. Usar solo el ID, sin `models/` ni URL. No hay un modelo predeterminado; los nombres de pruebas son sinteticos, no modelos utilizables.
3. La aplicacion lee `AI_API_KEY`, no detecta automaticamente `GEMINI_API_KEY` o `GOOGLE_API_KEY`. Si se usa un archivo local privado `.env`, debe estar fuera de Git y en la raiz del backend; las variables de entorno tienen prioridad. El asistente no necesita leerlo. Reiniciar manualmente el backend desde esa raiz para cargar cambios, sin tocar su base ni activar cuentas.
4. Sobre una base de demostracion ya inicializada, crear un analisis con datos sinteticos y solicitar el POST de la seccion siguiente con su UUID. No hay cuerpo ni clave/modelo en esa solicitud. Con cuentas activas, conservar sesion, origen y CSRF; no desactivarlas para evitar errores.

Configuracion local AI02 **sin secreto**, con el modelo elegido por el propietario; su disponibilidad y compatibilidad siguen sin verificar. El archivo privado `.env` se ha creado solo con opciones IA y clave vacia, sin sobreescribir configuracion existente. Revocar en Google AI Studio cualquier clave expuesta en chat o archivos versionables y crear otra: borrar el texto no la revoca. Introducir exclusivamente la nueva clave en el entorno privado, nunca en `.env.example`; reiniciar el backend para cargarla.

```dotenv
AI_PROVIDER=gemini
AI_MODEL=gemini-3.8-flash
AI_API_KEY=
AI_TIMEOUT_SECONDS=30
AI_MAX_GROUPS=10
AI_MAX_OUTPUT_TOKENS=2048
```

## Respaldo OpenAI Opcional (AI04 / ADR-039)

No se activa por defecto. Tras revisar coste y condiciones de OpenAI, se puede configurar en el entorno privado del backend:

```dotenv
AI_FALLBACK_PROVIDER=openai
AI_FALLBACK_MODEL=<id-compatible-con-json-schema>
AI_FALLBACK_API_KEY=<clave-openai>
```

`AI_API_KEY`/`AI_MODEL` siguen siendo solo de Gemini; OpenAI usa la pareja `AI_FALLBACK_*`. No se necesita ni se lee ninguna clave al iniciar la app. Si Gemini responde o el respaldo no esta configurado, no se invoca OpenAI. Si Gemini responde408/429/5xx, falla el transporte o agota su timeout propio, se envia una unica solicitud secundaria. Cada proveedor dispone de hasta45% del `AI_TIMEOUT_SECONDS` total, con10% de margen; el timeout global sigue siendo el corte absoluto y no inicia otro envio. No hay respaldo ante401/403/404 u otros4xx, respuesta invalida o fallo de C5. Si ambos proveedores no pueden completar, el diagnostico queda FAILED con un error seguro.

El fallback puede generar un cargo independiente y enviar evidencia/contexto saneados a OpenAI despues de que Gemini no este disponible. Comprueba autorizacion, tratamiento de datos, cuota y facturacion de ambas cuentas; saneado no equivale a anonimato. No se verifica automaticamente la disponibilidad/compatibilidad del modelo OpenAI y no se hace generacion real en pruebas. Reinicia manualmente el backend para cargar cambios privados; no cambiar `AI_PROVIDER` a `openai`.

Prueba focal offline del contrato y conmutacion, sin claves ni llamadas externas:

```powershell
python -m pytest tests/integration/test_openai_fallback.py tests/unit/test_config.py tests/integration/test_analyses_api.py -q
```

### Consultar logs de cada llamada IA

Los eventos aparecen en la misma terminal donde corre Uvicorn, con `APP_LOG_LEVEL=INFO` (valor predeterminado). Cada intento incluye `call_id`, `provider`, `model`, duracion y resultado. En errores se registran el codigo interno, la etapa y `upstream_status` cuando el proveedor respondio. En un failover Gemini/OpenAI, ambos intentos y la seleccion del respaldo comparten `call_id`; `ai_diagnosis_finished` indica el proveedor final.

Ejemplos de eventos: `ai_provider_call_started`, `ai_provider_call_failed`, `ai_fallback_selected` y `ai_diagnosis_finished`. Un HTTP200 con `stage=c5_validation` significa que el transporte respondio, pero su salida no paso la validacion C5; `upstream_status=503` identifica un HTTP del proveedor; `stage=provider_timeout` es timeout de esa fase y `stage=total_timeout` es el limite total local.

Por seguridad, no se registran prompts, texto de respuesta, logs/Markdown, IDs de analisis, claves ni cuerpos remotos. Los logs permiten saber que proveedor y etapa fallaron, no inspeccionar la respuesta bruta. No actives trazas HTTP de `httpx/httpcore` para ver cuerpos o cabeceras.

Sin clave/modelo, POST devuelve `503 AI_NOT_CONFIGURED` si necesita generar. Un `503 AI_PROVIDER_UNAVAILABLE` puede corresponder a credencial, permisos, modelo no disponible, cuota o fallo de Google; revisar la cuenta y configuracion sin mostrar secretos ni habilitar logs de cuerpos HTTP. `502 AI_INVALID_RESPONSE` incluye bloqueo de seguridad, truncamiento o incumplimiento de C5; `504 AI_TIMEOUT` indica el limite local. No hay fallback a fake ni reintentos. Cambiar proveedor/modelo no invalida un diagnostico COMPLETED: se reutiliza sin red; `force=true` regenera con la configuracion nueva y puede generar coste.

Prueba offline reproducible, sin cambiar el entorno privado:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/integration/test_gemini_provider.py tests/unit/test_config.py tests/integration/test_analyses_api.py -q
```

Solo se envian copias preparadas/saneadas, pero no se garantiza anonimato ni retencion cero. Usar datos sinteticos hasta revisar autorizacion y condiciones del proveedor. Configurar Gemini no solicita IA al arrancar/subir/consultar ni autoriza migrar o adoptar la base personal (ACC02 sigue bloqueada). La accion del frontal exige confirmacion independiente.

## Servicio Interno T27 (ADR-031)

`await diagnose_analysis(analysis_id, gateway=..., settings=..., force=False)` en [diagnosis.py](../../app/services/diagnosis.py) usa DiagnosisGateway para adquirir intento o cache, preparar evidencia, consultar proveedor y guardar resultado saneado. No crea motor, tablas o migraciones; debe recibir el gateway con propietario ya resuelto por el consumidor. Cache COMPLETED funciona aunque IA este desactivada, sin construir proveedor; force regenera, IN_PROGRESS siempre conflicto y FAILED permite nuevo intento. La espera del proveedor no mantiene una transaccion SQLite abierta.

Prueba reproducible offline desde la raiz del backend; solo crea/migra bases temporales de pytest, nunca la personal:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/integration/test_diagnosis.py -q
```

41 casos cubren transiciones, regeneracion fallida sin restaurar resultado, concurrencia real, cancelacion, propietarios y compatibilidad0001/head. El timeout no garantiza recuperar un intento tras morir el proceso o fallar la escritura de FAILED: puede quedar IN_PROGRESS y no se incluye limpieza/TTL automatica. No aplicar SQL de desbloqueo ni migrar datos personales como parte de esta prueba; revisar el caso con el propietario. Resultado y gates completos en [TASK_BOARD](../04-plan/TASK_BOARD.md). No hay endpoint HTTP ni cambio de interfaz en T27.

## Diagnostico HTTP T28 (ADR-032)

`POST /api/v1/analyses/{analysis_id}/diagnose` no tiene cuerpo y acepta `force=false` por defecto. UUIDv4 canonico de un analisis existente;200 con `analysis_id` y `diagnosis`. Cache COMPLETED devuelve cached=true sin nueva llamada; force=true regenera y FAILED permite nuevo intento. IN_PROGRESS siempre409 con/sin force y bloquea DELETE. Nunca se llama IA al subir, abrir detalle, incidencias, historial o reporte. UI06 consume este POST solo tras confirmacion explicita.

Prueba recomendada sin servidores, claves ni base personal; usa solo SQLite temporal y HTTP simulado:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/integration/test_analyses_api.py tests/integration/test_accounts_api.py -q
```

Para probar manualmente sin red, usar una base de demostracion inicializada y un analisis sintetico propio que no se haya eliminado. Configurar AI_PROVIDER=fake en el entorno privado de esa API y reiniciarla; nunca activar un proveedor externo ni cambiar una base personal como parte automatica de este recorrido. Sustituir el UUID de ejemplo por el ID guardado:

```powershell
curl.exe -i -X POST "http://127.0.0.1:8000/api/v1/analyses/b24972db-03ef-4942-8b37-20396ee2f910/diagnose?force=false"
curl.exe -i -X POST "http://127.0.0.1:8000/api/v1/analyses/b24972db-03ef-4942-8b37-20396ee2f910/diagnose?force=true"
```

Con AUTH_ENABLED=true se necesitan cookie de sesion, Origin permitido y X-CSRF-Token de esa sesion, tambien para cache; no desactivar cuentas para evitar403. UUID ajeno404. Default disabled o configuracion incompleta503/AI_NOT_CONFIGURED si hace falta generar; proveedor indisponible503, respuesta invalida502, timeout504, persistencia500 y parametros invalidos422, todos con envoltura error segura/request_id. Un error de regeneracion deja FAILED sin restaurar la anterior. Puede quedar IN_PROGRESS tras cierre abrupto/fallo de escritura, sin recuperacion automatica. No hay migracion nueva ni llamada real en las pruebas; evidencia en [TASK_BOARD](../04-plan/TASK_BOARD.md).

## Diagnostico Desde El Frontal (UI06 / ADR-036)

Con frontal y backend activos, recargar el frontal. Sobre una base de demostracion ya inicializada y autorizada:

1. Guardar un analisis sintetico o abrir uno desde Historial. Preview no habilita el diagnostico.
2. Pulsar **Diagnosticar con IA** y confirmar envio de evidencias/contexto, saneado imperfecto y posible coste. Cancelar no envia nada.
3. Consultar el resultado en **Informe** y, si procede, descargar su JSON. **Ver diagnostico IA** abre el resultado guardado sin nueva generacion.
4. El icono **Regenerar diagnostico IA** requiere otra confirmacion y envia force=true; puede tener coste y un fallo no restaura el resultado anterior.

Durante la solicitud se bloquean el doble envio y el borrado en detalle. Desde UI06-R1 el cliente espera hasta300 segundos (otras operaciones30), con margen sobre los250 configurados en el backend de esta sesion; no hace retries ni polling. Son limites independientes: cambiar AI_TIMEOUT_SECONDS no modifica el navegador y requiere reiniciar la API; para cargar cambios de recursos del frontal basta recargarlo. Si pierde la conexion o agota su espera, **Resultado sin confirmar** no significa que el servidor haya cancelado: actualizar analisis/informe antes de repetir. La respuesta de una seleccion o sesion anterior no se muestra en la nueva.

Con cuentas se reutilizan sesion y CSRF. Clave/modelo solo en la configuracion privada del backend: nunca en el frontal o en el POST. Si esa configuracion cambia, reiniciar el backend desde su raiz; cambiar solo los recursos del frontal no requiere reiniciar sus servidores. No mostrar claves al asistente. UI06 se verifico con API simulada y datos sinteticos, sin consultar/escribir la base personal ni llamar a Google; no certifica modelo, cuota o coste reales. T29 TODO y ACC02 BLOCKED.

## Preguntas Sobre El Informe (FUP01 / ADR-041)

En la vista **Informe**, la sección de preguntas aparece únicamente cuando el diagnóstico está `COMPLETED`. Cada envío ejecuta `POST /api/v1/analyses/{analysis_id}/follow-up`; no regenera ni modifica el diagnóstico. El servidor relee el informe del propietario autenticado y no acepta un informe o propietario enviados por el navegador. Con cuentas se exige la misma sesión, Origin y CSRF que a las demás escrituras.

Solo se envían tras pulsar **Enviar pregunta**: la pregunta y hasta ocho mensajes recientes saneados, junto con el diagnóstico/agregados y los textos normalizados visibles del informe. No se envían el log original, muestras ni Markdown completo. Las preguntas/respuestas no se guardan en SQLite ni `localStorage`; cambiar análisis/cuenta o borrar la conversación elimina el hilo de la página. El saneado no garantiza anonimato, el modelo puede equivocarse y el proveedor puede facturar el POST. Con IA desactivada se recibe `AI_NOT_CONFIGURED`; sin diagnóstico completado, `409 DIAGNOSIS_REQUIRED`. Probar solo con análisis sintéticos y proveedor fake; no se ha realizado ninguna llamada real.

## Cuentas Privadas (ADR-027)

Disponibles en codigo: registro/login/logout, cambio de contraseña, sesiones revocables e historial/bibliotecas privados. UI05 consume estas rutas en el frontal independiente. **No activado ni migrado sobre la base personal.** El modo anterior sigue con `AUTH_ENABLED=false`, exclusivamente local y sin privacidad entre usuarios. Las restricciones historicas de siete tablas/sin cuentas se amplian por autorizacion expresa ADR-027, no por una migracion automatica.

### Activacion De Una Base Existente

Ejecutar solo con autorizacion del propietario. No borrar, recrear ni aplicar el SQL original. Detener la API antes de copiar o migrar. Desde `C:\idp\LogAnalyzerAI_Copilot_Starter`, comprobar primero `.env`/`DATABASE_URL` y `alembic current`: los siguientes ejemplos de copia suponen la ruta SQLite predeterminada.

```powershell
cd C:\idp\LogAnalyzerAI_Copilot_Starter
$copia = '.\data\loganalyzer-antes-cuentas-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.db'
Copy-Item .\data\loganalyzer.db $copia -ErrorAction Stop
Get-FileHash .\data\loganalyzer.db
Get-FileHash $copia
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic check
```

Verificar hashes iguales antes de migrar; no continuar si la copia falla. No copiar una SQLite activa (o con WAL pendiente): detener todos los procesos escritores y usar su mecanismo de backup si no se puede garantizar el cierre. La migracion `0002_accounts` crea cuatro tablas y una columna nullable `analyses.owner_id`; no reconstruye ni elimina el grafo existente. Antes de usar datos personales, guardar la copia fuera de Git y con acceso restringido.

Establecer en el entorno de la API o en su `.env` privado:

```dotenv
AUTH_ENABLED=true
AUTH_COOKIE_SECURE=false
AUTH_SESSION_HOURS=8
FRONTEND_ORIGINS=["http://127.0.0.1:5173", "http://localhost:5173"]
```

Reiniciar la API desde la raiz del backend y refrescar el frontal. Usar `127.0.0.1` en ambos: no mezclar con `localhost` (SameSite). Registrar la cuenta inicial en el navegador; nunca enviar su contraseña al asistente. Los analisis sin propietario quedan ocultos y **no se reclaman al registrarse**.

Despues de verificar el nombre de la cuenta inicial, asignar explicitamente los analisis sin propietario:

```powershell
cd C:\idp\LogAnalyzerAI_Copilot_Starter
.\.venv\Scripts\python.exe -m app.manage_accounts --username NOMBRE_USUARIO --confirm
```

El comando exige usuario activo existente, solo actualiza filas `owner_id IS NULL`, devuelve el recuento y es idempotente. No migra, crea cuentas ni reasigna analisis de otros usuarios. No guardar contraseñas en comandos o documentos. No usar `downgrade` como limpieza: se bloquea si existen cuentas y perderia las bibliotecas al eliminar tablas.

### Limites De Este Modo

Solo uso local: Argon2id, cookie HttpOnly/SameSite Strict, SHA-256 del token opaco en SQLite, expiracion de 1 a 24 horas, hasta 10 sesiones por usuario y CSRF/origen permitido en escrituras. Registro/login/cambio de contraseña limitados conjuntamente a 10 intentos por minuto/IP en una instancia. Cuerpos JSON acotados antes del parsing: autenticacion 4 KiB, aplicaciones 16 KiB, contextos 128 KiB (para escapes JSON); el Markdown sigue limitado a 20 KiB UTF-8. Las listas no exponen hashes de contraseñas, sesiones, propietarios ni Markdown completo.

No hay correo, recuperacion de contraseña, equipos ni comparticion. No exponer este modo a red/Internet sin revisar registro publico, HTTPS (`AUTH_COOKIE_SECURE=true`), proxy/hosts, limites distribuidos, respaldos y politicas de recuperacion. CORS no sustituye al login. No volver a `AUTH_ENABLED=false` una vez se requiera privacidad: el modo legacy muestra todo el historial.

## Requisitos propuestos

- Python **3.11+** soportado por dependencias elegidas (preferir versión estable instalada).
- VS Code + extensión Python + GitHub Copilot.
- Terminal PowerShell, Bash o equivalente; Git si se usarán ramas/worktrees.
- No se requiere clave IA para ingestión, consulta o tests offline.

## Bootstrap objetivo

### Windows PowerShell

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m pytest -q
python -m ruff check .
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
python -m pytest -q
python -m ruff check .
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

**Nota:** el agente debe comprobar que la distribución elegida admite instalación editable con el `pyproject` generado; si no, documentar comandos reales equivalentes. No instalar dos gestores de dependencias sin justificación.

## Accesos locales esperados

- Swagger: `http://127.0.0.1:8000/docs`
- OpenAPI: `http://127.0.0.1:8000/openapi.json`
- Frontal: `http://127.0.0.1:5173/`, servidor del proyecto hermano.
- Preview actual: `POST http://127.0.0.1:8000/preview/logs`.
- API v1 disponible: `http://127.0.0.1:8000/api/v1/analyses` (base migrada necesaria).

No añadir `/health` a las **siete rutas públicas contractuales** sin autorización; si se necesita un smoke de arranque, hacerlo verificando `/openapi.json` o `TestClient(app)`.

## Base de datos

T16 incluye modelos SQLAlchemy y Alembic, sin guardado desde el frontal ni creación automática al arrancar. Para inicializar una base **nueva**, desde la raíz de este proyecto y después de instalar dependencias:

```powershell
New-Item -ItemType Directory -Force .\data | Out-Null
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic check
```

`DATABASE_URL`/`.env` usa Settings, por defecto `sqlite:///./data/loganalyzer.db`; las rutas SQLite relativas se resuelven desde el directorio de trabajo. Crear el directorio padre antes de conectar y mantenerlo fuera de Git. `0001_initial` instala las siete tablas originales; `head` incluye `0002_accounts` con once tablas de negocio mas `alembic_version`, sin eventos/logs originales. El motor activa `PRAGMA foreign_keys=ON` por conexión y controla BEGIN/rollback, también en DDL. No ejecutar el SQL de referencia antes de Alembic en la misma base.

Upgrade/repetición/downgrade y CLI comprobados solo sobre bases temporales de tests, nunca una base personal. `downgrade base` elimina los datos: no usarlo como limpieza ordinaria. Prueba enfocada: `python -m pytest tests/integration/test_persistence.py -q`; el tipado debe incluir también `migrations`.

T17 añade `SQLitePersistenceGateway(engine)` y el puerto C6 para guardar/consultar/borrar agregados; requiere una base migrada y un snapshot C4 ya saneado. No migra, crea directorios ni conecta la preview por sí mismo. Para comprobarlo sin alterar bases personales: `python -m pytest tests/contract/test_persistence_gateway_contract.py tests/integration/test_repository.py -q`. Las fixtures migran archivos propios de `tmp_path`; no se requiere IA ni configuración de una base real.

## Configuración

T18 se comprueba sin servidor y sin tocar bases personales: `python -m pytest tests/integration/test_ingestion.py -q` (51 casos). Para integrarlo desde Python se inyecta `SQLitePersistenceGateway(engine)` sobre una base migrada a `ingest_log`, con tuplas `(nombre, bytes)`, contexto/aplicación/formato opcionales y límites de Settings. Solo devuelve C4 después de guardar. No lee rutas de archivos, migra bases ni llama IA. M3 aplica `read_limited` y cierra temporales mediante el transporte compartido con preview. La preview y el frontal siguen sin guardar.

Ver [CONFIGURATION_SPEC.md](CONFIGURATION_SPEC.md). `.env.example` no lleva secretos; `.env` real no debe versionarse. No se requiere configurar IA para preview o migraciones. T28 implementa POST diagnose; default disabled conserva AI_NOT_CONFIGURED503 al solicitar generacion, sin impedir las seis operaciones no-IA.

## Recorrido HTTP completo

Ejecutar desde la raíz con API activa y **una base nueva migrada según la sección anterior**, nunca para limpiar/modificar una base personal. Se crea un análisis sintético propio y se elimina solo su UUID:

```powershell
$analysis = curl.exe -sS -F "log_file=@examples/spring_boot.log" -F "application=demo" http://127.0.0.1:8000/api/v1/analyses | ConvertFrom-Json
$analysisId = $analysis.id
if (-not $analysisId) { throw "La creación no devolvió un identificador; revisar el error y la migración." }
Invoke-RestMethod "http://127.0.0.1:8000/api/v1/analyses?application=demo&page_size=20"
Invoke-RestMethod "http://127.0.0.1:8000/api/v1/analyses/$analysisId"
Invoke-RestMethod "http://127.0.0.1:8000/api/v1/analyses/$analysisId/issues?severity=ERROR"
Invoke-RestMethod "http://127.0.0.1:8000/api/v1/analyses/$analysisId/report"
curl.exe -i -X POST "http://127.0.0.1:8000/api/v1/analyses/$analysisId/diagnose?force=false"
Invoke-RestMethod `
  -Method Post `
  -ContentType "application/json" `
  -Body '{"question":"Resume el principal riesgo visible.","history":[]}' `
  "http://127.0.0.1:8000/api/v1/analyses/$analysisId/follow-up"
Invoke-WebRequest -Method Delete "http://127.0.0.1:8000/api/v1/analyses/$analysisId" -UseBasicParsing
```

Creación201/Location (usa `curl.exe -i` para ver cabeceras), consultas200 y
DELETE204 sin cuerpo; consulta/eliminación posterior404. Contexto opcional con
`-F "context_file=@templates/APPLICATION_CONTEXT_EXAMPLE.md"` y formato con
`-F "format=AUTO"`. Sin proveedor configurado, diagnose devuelve
`503 AI_NOT_CONFIGURED` cuando no puede reutilizar un diagnóstico; el seguimiento
requiere un diagnóstico `COMPLETED`. Para un recorrido completamente offline,
configura `AI_PROVIDER=fake` solo en el proceso de una base de demostración.

La preview se prueba sin persistencia:

```powershell
curl.exe -sS -F "log_file=@examples/spring_boot.log" `
  http://127.0.0.1:8000/preview/logs
```

### Cuentas y bibliotecas

Con `AUTH_ENABLED=false`, `/api/v1/auth/session` devuelve el modo desactivado.
Para usar las rutas privadas, activa previamente cuentas sobre una base respaldada
y migrada, registra un usuario desde el frontal y conserva cookie, Origin y token
CSRF. El recorrido se resume así, sin publicar contraseñas:

| Grupo | Rutas |
|---|---|
| Sesión | `GET /api/v1/auth/session`, `POST /register`, `/login`, `/logout`, `/password` |
| Aplicaciones | `GET/POST /api/v1/applications`; `PUT/DELETE /api/v1/applications/{resource_id}` |
| Contextos | `GET/POST /api/v1/contexts`; `GET/PUT/DELETE /api/v1/contexts/{resource_id}` |

Las escrituras requieren cookie de sesión, `Origin: http://127.0.0.1:5173` y
`X-CSRF-Token`; el token se obtiene al iniciar sesión. No se acepta el propietario
en los cuerpos y los IDs ajenos responden 404.

### Consola de calidad

```powershell
cd C:\idp\LogAnalyzerAI_Quality
npm test
npm run check
npm start
```

La consola disponible en <http://127.0.0.1:5174/> ejecuta comandos predefinidos
de tests, cobertura, Ruff/mypy y rendimiento. No necesita que backend ni frontal
estén arrancados, pero sí sus entornos de dependencias. Los informes son locales
y están excluidos de Git.

Comprobación reproducible sin servidor ni base personal:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/integration/test_analyses_api.py tests/contract/test_analysis_dtos.py -q
.\.venv\Scripts\python.exe -m mypy app tests migrations examples/parse_logs.py
```

77 pruebas nuevas, regresión1308 sin fallos, gates78archivos limpios en Windows/Python3.12. Los tests HTTP migran tmp_path y no requieren modificar DATABASE_URL personal. Los estados de diagnóstico usados en pruebas son filas sintéticas, no un proveedor IA operativo.

## Demostracion Con IA Por HTTP (T28)

Disponible con fake o proveedor configurado solo tras aprobación. La interfaz y
las pruebas adversas ya están implementadas; no ejecutar proveedores reales sobre
la base personal como parte automática de pruebas.

1. Crear fixture `tests/fixtures/spring_stacktrace.log` sintética y contexto de ejemplo `templates/APPLICATION_CONTEXT_EXAMPLE.md`.
2. `POST /api/v1/analyses` con `log_file` y opcional `context_file`; comprobar `201` sin llamada IA.
3. `GET /api/v1/analyses/{id}` para estadísticas.
4. `GET /api/v1/analyses/{id}/issues` para grupos.
5. `POST /api/v1/analyses/{id}/diagnose` con fake de pruebas o proveedor real **solo tras aprobación**.
6. `GET /api/v1/analyses/{id}/report` para resultado consolidado.
7. `DELETE /api/v1/analyses/{id}` y verificar `404` posterior.

## Recuperación de problemas típicos

- `ModuleNotFoundError`: verificar intérprete `.venv` y `pip install -e '.[dev]'`.
- PERSISTENCE_ERROR al usar v1: comprobar DATABASE_URL, directorio padre y migración de la base destinada a esta aplicación; el arranque no los crea. No inicializar una base ajena como solución automática.
- SQLite FK no aplicadas: configurar PRAGMA en evento de conexión SQLAlchemy.
- Tests dependen de red: reemplazar provider con fake en DI y monkeypatch.
- OpenAPI devuelve validación nativa en vez de envoltura `error`: instalar handler global según anexo.
- 401/429 de proveedor: no reintentar descontroladamente; exponer código seguro `AI_PROVIDER_UNAVAILABLE`.

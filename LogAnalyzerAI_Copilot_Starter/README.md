# LogAnalyzer AI · Starter de contexto para GitHub Copilot

## Formatos De Texto (FMT01 / ADR-037)

AUTO examina todo el archivo admitido, no solo las primeras 200 lineas. Reconoce los cuatro perfiles especificos aunque haya un preambulo largo; el preambulo queda como no interpretado. Se conserva el umbral del 50 % desde el primer evento de cada perfil y el rechazo de formatos ambiguos.

Si no hay un perfil especifico plausible, usa `GENERIC` (Texto generico): un registro por linea no vacia, con nivel `UNKNOWN`, sin inventar fecha, origen, excepciones o datos HTTP. Publica `GENERIC_LOG_FORMAT`; cero incidencias clasificadas **no** significa ausencia de errores. Se puede seleccionar GENERIC explicitamente. El texto se muestra saneado en preview; el guardado conserva solo agregados/advertencias, no el log ni esos registros originales. La IA no recibe automaticamente ese texto ni se invoca por aceptarlo.

Se mantienen archivos `.log`, `.txt` y `.jsonl`, UTF-8/BOM hasta 2 MiB; binarios, archivos vacios y limites excedidos siguen rechazados. El parser generico no equivale a soporte semantico de todos los formatos. Para guardar GENERIC se necesita `0003_generic_format`; arrancar no migra la base. [Procedimiento y limites](docs/07-operacion/LOCAL_SETUP_AND_RUN.md#formatos-de-texto-fmt01--adr-037). La base local se ha actualizado con autorizacion expresa, copia verificada y conservacion de datos comprobada; cuentas siguen desactivadas. FMT01:1636 pruebas sin fallos, Ruff/formato/mypy105 y navegador correctos.

> **Estado actual:** MVP local y gates M0–M5 completados. Hay ocho operaciones
> HTTP de análisis, frontend, cuentas/bibliotecas opcionales y consola gráfica de
> calidad. T31/SEC01 y T32/T33 están cerradas; T34 verificó1748 pruebas,96 %
> de cobertura, Ruff/formato/mypy, OpenAPI, Alembic y FK. Esto no es aprobación
> general de seguridad ni producción. Generación real de Gemini sigue aplazada
> (AI03). ACC02 está completada: la cuenta privada existente está activada y los
> 17 análisis históricos pertenecen a `admin`.

**T31/SEC01:** corregidos los cuatro hallazgos: saneador1.1 para patrones Google/etiquetas/URL key; Host explicito con `ALLOWED_HOSTS`; Origin de escrituras protegido tambien sin cuentas; access log sin query/fragmento y detalle HTTP silenciado. Regresion completa1704 sin fallos y gates Ruff/formato/mypy correctos, sin Gemini ni historial privado. [Informe y remediacion](docs/06-seguridad/AUDITORIA_T31_SEGURIDAD_PRIVACIDAD.md#remediacion-sec01-posterior-a-la-auditoria). **Reiniciar el backend para cargar las correcciones**; no se han cambiado procesos ni saneado datos/backups anteriores. CLI local sin Origin sigue admitida; con cuentas permanecen origen/CSRF. [Configuracion y limites](docs/07-operacion/CONFIGURATION_SPEC.md). La redaccion sigue siendo heuristica; localhost/CORS no son autenticacion ni autorizan despliegue publico.

**T30 completada:**20 casos E2E nuevos con fixtures sinteticas de los cuatro perfiles y GENERIC, AUTO/explicito y comparacion sin/con contexto. Cubren las siete operaciones, hechos/huellas invariantes, diagnostico fake/cache, rechazos atomicos y DELETE con cascada. Suite HTTP153 sin fallos; tanda final20 y Ruff/formato/mypy del archivo tocado correctos. Sin red, proveedor real, nuevos archivos de datos o base personal; no se repite la regresion global de FMT01. Reproducir con `python -m pytest tests/integration/test_analyses_api.py -q -k multiformat_e2e` desde el backend, sin servidores ni claves. Evidencia en el [tablero](docs/04-plan/TASK_BOARD.md#cierre-t30---e2e-multiformato-offline) y oraculos en la [matriz](docs/05-calidad/TEST_DATA_MATRIX.md#recorrido-multiformato-t30). Las menciones siguientes a T30 pendiente son historicas.

**T29 completada:**21 casos adversos integrados comprueban instrucciones/datos separados, saneado, herramientas desactivadas y referencias limitadas a grupos enviados del analisis. Otros8 casos netos verifican plazos configurados sin revertir cambios locales del propietario. Suite M4 final340 pruebas correctas; Ruff/formato/mypy limpios en2 archivos. No hubo llamadas externas ni datos personales, y no se repitio la regresion global. Evidencia y limites en el [tablero](docs/04-plan/TASK_BOARD.md#cierre-t29---ataques-integrados-offline). Las menciones siguientes a T29 pendiente pertenecen al estado de entregas anteriores; no acreditan ni exigen resolver Gemini para avanzar con T30.

**UI06 / ADR-036:** despues de guardar o abrir un analisis, **Diagnosticar con IA** permite solicitar el POST existente. No hay IA en preview/guardado/GET ni al cancelar. Resultado guardado accesible sin generar; regeneracion con force y confirmacion de envio/coste. Estado en curso, errores seguros, timeout/red sin reintento automatico y respuestas tardias descartadas al navegar/salir. Clave/modelo solo en backend, sin llamar a Google durante las pruebas. [Uso del frontal](../LogAnalyzerAI_Frontend/README.md#diagnostico-ia-ui06).

**FUP01 / ADR-041:** el informe completado habilita preguntas sobre el diagnóstico y los agregados del informe. El POST requiere el análisis del propietario, conserva hasta ocho mensajes solo en memoria de la pestaña y los elimina al cambiar de análisis/cuenta. No persiste conversaciones ni envía logs originales, muestras o Markdown completo; cada envío explícito puede tener coste. Solo se ha validado con fake/MockTransport, nunca con un proveedor real.

**M4, T24-T29 (ADR-028..032):** C5, evidencia/prompt/fake, proveedores, persistencia, endpoint de diagnóstico y pruebas adversas integradas. `POST /api/v1/analyses/{analysis_id}/diagnose?force=false` devuelve `analysis_id` y `diagnosis`; caché sin llamada externa o regeneración explícita. Incluye CSRF/propiedad por cuenta, errores IA seguros y pruebas offline con proveedores simulados. **FUP01/ADR-041** añade `POST /api/v1/analyses/{analysis_id}/follow-up`, solo para informe completado; la pregunta/historial se sanea, no se almacena y el chat se mantiene solo en memoria de página. Los POST pueden incurrir en coste si se configura un proveedor real. [Configuración](docs/07-operacion/CONFIGURATION_SPEC.md), [operación local](docs/07-operacion/LOCAL_SETUP_AND_RUN.md#preguntas-sobre-el-informe-fup01--adr-041) y [tablero](docs/04-plan/TASK_BOARD.md).

**Configuracion vigente AI02/AI04 (ADR-034/039):** Gemini es el proveedor primario; OpenAI esta disponible solo como respaldo opcional con `AI_FALLBACK_PROVIDER=disabled` por defecto, clave y modelo separados. `AI_PROVIDER=openai` sigue siendo invalido. El failover requiere opt-in y ocurre ante errores transitorios Gemini o timeout de su fase; el timeout total sigue siendo el corte duro. Puede enviar las mismas evidencias saneadas y generar coste adicional. Settings sigue disabled por defecto y no se realiza ninguna llamada al arrancar. La compatibilidad/disponibilidad real de ambos modelos no se ha probado. [Guia de Gemini y respaldo OpenAI](docs/07-operacion/LOCAL_SETUP_AND_RUN.md#adaptadores-ia-vigentes-ai02--adr-034-ai04--adr-039). No se toca `.env` privado ni se inicia una generacion durante tests.

**Proyecto:** API REST Python que analiza archivos de logs de distintas tecnologías, normaliza eventos, agrupa incidencias y calcula estadísticas **sin IA**. Opcionalmente recibe un archivo Markdown con contexto de aplicación y, **solo a petición del usuario**, consulta un proveedor externo de IA para obtener un diagnóstico estructurado. Se almacena el resultado del análisis en SQLite, no el archivo original ni todos los eventos.

**Ampliacion de cuentas (ADR-027):** registro libre, login, sesiones revocables, cambio de contrasena e historial privado. Bibliotecas personales de aplicaciones y contextos con CRUD y reutilizacion desde el frontal (UI05). El modo de cuentas es opcional: `AUTH_ENABLED=false` conserva el modo local anterior, que **no protege datos entre usuarios**. Para activarlo se necesita el esquema `0002_accounts`; el arranque no migra bases. FMT01 ha actualizado expresamente el esquema local hasta0003, sin activar cuentas, crear usuarios ni reasignar analisis. Procedimiento en [Operacion local](docs/07-operacion/LOCAL_SETUP_AND_RUN.md#cuentas-privadas-adr-027).

## Probar el frontal

Hay dos procesos independientes. Este proyecto contiene **solo el microservicio FastAPI**; la interfaz vive en [LogAnalyzerAI_Frontend](../LogAnalyzerAI_Frontend/README.md).

**Terminal 1, backend**, con el entorno virtual ya creado:

```powershell
cd C:\idp\LogAnalyzerAI_Copilot_Starter
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

**Terminal 2, frontal**, con Node/npm instalados:

```powershell
cd C:\idp\LogAnalyzerAI_Frontend
npm ci
npm start
```

Abre <http://127.0.0.1:5173/>. Pulsa **Seleccionar archivo**, elige un log de `examples`, conserva **Detección automática** y pulsa **Analizar y guardar**. Necesita la base inicializada según la sección de persistencia; arrancar la API no crea el esquema. **Historial** permite filtrar, abrir y eliminar análisis; el resultado incluye incidencias, estadísticas, contexto e informe descargable. **Previsualizar** mantiene el recorrido sin guardado descrito a continuación.

### Datos de demostración

[tools/seed_demo.py](tools/seed_demo.py) genera 16 ejecuciones sintéticas y
deterministas de cuatro aplicaciones ficticias (Spring Boot, JSON Lines, Nginx y
Python) a lo largo de cinco días: sus incidencias aparecen, crecen, bajan y se
resuelven, de modo que el panel, los gráficos y la comparación tienen contenido.
La última ejecución de `tienda-pedidos` incluye un contexto Markdown para el
diagnóstico IA. No solicita diagnósticos ni usa datos reales.

Para no mezclarla con tus análisis, usa una base de demostración propia. Con la
API detenida:

```powershell
cd C:\idp\LogAnalyzerAI_Copilot_Starter
$env:DATABASE_URL = "sqlite:///./data/demo.db"
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

En otra terminal, con la API arrancada:

```powershell
.\.venv\Scripts\python.exe tools\seed_demo.py
```

Si la API tiene `AUTH_ENABLED=true`, añade `--username <cuenta>`: el script pide
la contraseña por consola y no la guarda. En una base de demostración nueva esa
cuenta aún no existe: créala antes desde **Crear cuenta** o arranca la API de la
demo con `$env:AUTH_ENABLED = "false"` en la misma terminal. `--write-dir examples\demo --no-upload`
solo escribe los logs, por ejemplo para subir uno en directo. La variable
`DATABASE_URL` solo afecta a esa terminal; ciérrala o elimínala para volver a la
base habitual. La clave y el proveedor de IA siguen leyéndose del `.env` privado.

La consola separada de pruebas y rendimiento se instala con las dependencias `dev`
del backend y se inicia en una tercera terminal:

```powershell
cd C:\idp\LogAnalyzerAI_Quality
npm start
```

Abre <http://127.0.0.1:5174/>. Muestra pruebas, lint/tipos, cobertura por módulos
y benchmark local con gráficos. Consulta su [README](../LogAnalyzerAI_Quality/README.md).

Empieza con [examples/spring_boot.log](examples/spring_boot.log): devuelve **6 líneas, 4 eventos y 2 incidencias WARN/ERROR/CRITICAL**. El botón de detalle de cada fila muestra sus campos y mensaje; puedes filtrar por nivel y buscar por texto. El [JSONL parcial](examples/json_lines_partial.jsonl) devuelve **2 eventos y una línea no interpretada**.

- Un archivo `.log`, `.txt` o `.jsonl`, UTF-8/BOM y hasta 2 MiB (o límite configurado menor).
- Nombre de aplicación opcional y contexto `.md` de hasta 20 KiB. Un contexto inválido rechaza la solicitud completa; no modifica el parsing, los grupos ni las estadísticas.
- Recuentos sobre todos los eventos; tabla de hasta **200 eventos**, con páginas de 25. Búsqueda y filtros se aplican solo a los eventos devueltos; el encabezado indica el límite cuando se alcanza.
- Pestañas de **Incidencias**, **Estadísticas** y **Contexto**: todos los grupos WARN/ERROR/CRITICAL, filtros/orden/páginas de 25, huella y hasta tres muestras saneadas; timeline de 15 minutos, calidad temporal, clases HTTP y rutas de error. Estadísticas y grupos usan todos los eventos, no solo los 200 de la tabla.
- Advertencias de calidad y contadores de sustituciones/recortes. Eventos, metadatos, grupos, rutas y Markdown se sanean antes de responder, siempre antes de recortar su presentación. El Markdown se muestra como texto, sin interpretar HTML ni abrir enlaces.
- **Previsualizar** usa `POST /preview/logs` (ADR-021), sin SQLite ni IA. **Analizar y guardar** usa `POST /api/v1/analyses`; historial, detalle, incidencias, informe, borrado y preguntas sobre un diagnóstico completado consumen las otras operaciones HTTP. Los grupos guardados se filtran/paginan en el servidor; v1 solo expone metadatos del contexto y no devuelve eventos ni Markdown completo.
- **Solo datos sintéticos y localhost:** la redacción es heurística, no garantiza anonimización total. No subas logs privados, credenciales ni datos personales. Los POST explícitos de diagnóstico y seguimiento pueden enviar evidencia depurada al proveedor configurado; no se llama IA al guardar, abrir o consultar. No se registran sus contenidos; revisa políticas de tratamiento y costes antes de enviar.
- Recursos e iconos servidos por el proyecto frontal. El backend no requiere Node y ya no sirve HTML ni `/static/*`: la raíz devuelve 404, no una pantalla de bienvenida. El navegador consulta la API directamente, sin proxy ni código compartido.
- CORS permite por defecto `http://127.0.0.1:5173`, sin comodines ni credenciales. Para otros puertos configura `FRONTEND_ORIGINS` (array JSON) en Python y `API_BASE_URL`/`PORT` en el frontal; consulta su README. Reinicia los procesos tras cambiar variables. No es autenticación.

El perfil **Spring Boot** también admite esta cabecera Java personalizada (ADR-019), tanto con **Detección automática** como con selección explícita:

```text
24 Nov 2025 08:28:07,155 [http-nio-8080-exec-4] DEBUG DemoClient:72 - Mensaje sintetico
```

Patrón acotado: día de uno o dos dígitos, mes inglés `Jan`–`Dec`, año, hora con milisegundos, hilo entre corchetes, nivel y `logger:línea - mensaje`. Conserva las trazas Java multilínea y el mensaje completo, incluido JSON/MDC; no interpreta ese JSON como JSONL ni infiere servicio o zona horaria. El formato estándar de Spring Boot sigue admitido. Verificados 127 casos de parser/preview y regresión completa de 865 tests sin fallos.

La descarga prepara un JSON con la preview o el informe persistido, no el archivo original; el Markdown saneado solo se descarga desde preview. Se verificó el contenido de los Blob; el guardado nativo debe comprobarse en un navegador externo. UI04: pruebas del frontal/sintaxis y navegador real, con creación, historial, detalle, filtros/páginas, informe y borrado de registros propios; errores simulados y móvil comprobados. No repite escrituras automáticamente ni modifica contratos/backend Python. Evidencia y límites en el [README del frontal](../LogAnalyzerAI_Frontend/README.md).

Para detener cada servidor, usa `Ctrl+C` en su terminal. Si cambias un puerto, actualiza también la dirección de API o el origen autorizado del frontal según corresponda.

## Kit de arranque original

1. Descomprime **todo el contenido de esta carpeta**, incluidos archivos ocultos y la carpeta `.github`, en la **raíz de una carpeta vacía** y ábrela como workspace en VS Code.
2. Lee [START_HERE.md](START_HERE.md), [00_PROMPT_INICIAL.md](00_PROMPT_INICIAL.md) y [AGENTS.md](AGENTS.md).
3. Puedes consultar antes [el manual de reglas y skills](COPILOT_RULES_AND_SKILLS.md) o [el resumen rápido para agentes](PROJECT_BRIEF_FOR_AGENTS.md). Abre GitHub Copilot Chat en modo agente con acceso al workspace. Pega el texto de `00_PROMPT_INICIAL.md`, sin adjuntar todo el contenido de la documentación: el agente debe leer los archivos indicados.
4. Pide primero el plan de la etapa de arranque; revisa el plan y permite que implemente solo ese bloque. Posteriormente asigna tareas independientes en **worktrees** o sesiones aisladas según [PARALLEL_WORK.md](docs/04-plan/PARALLEL_WORK.md).
5. No cargues credenciales, logs reales sensibles ni contextos Markdown privados al repositorio. El proveedor de IA real no es necesario para empezar.

## Ejecución local

Disponibles: microservicio FastAPI, preview HTTP, configuracion, cuatro parsers, SQLite, ingestion T18 y ocho operaciones HTTP v1 de analisis, incluido POST de diagnostico T28 y seguimiento FUP01. El frontal consume ambas operaciones de forma explícita. Configurar IA no la invoca al arrancar, subir o consultar: solo los POST de diagnóstico o seguimiento tras acción del usuario pueden hacerlo. Inicializa una base nueva segun la seccion de persistencia antes de usar v1; arrancar la API no crea el esquema.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m pytest
python -m ruff check .
python -m ruff format --check .
python -m mypy
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

[Swagger](http://127.0.0.1:8000/docs) y [OpenAPI](http://127.0.0.1:8000/openapi.json) se conservan. AI02 ya prepara `.env` privado con Gemini, modelo elegido y clave vacia: no sobrescribirlo con el ejemplo ni versionarlo. Introducir exclusivamente una clave nueva en privado y reiniciar el backend para cargarla; no publicar secretos en `.env.example`.

Para probar logs sin arrancar el servidor, con el entorno ya instalado:

```powershell
.\.venv\Scripts\python.exe .\examples\parse_logs.py
.\.venv\Scripts\python.exe .\examples\parse_logs.py .\examples\nginx_access.log
```

Consulta [examples/README.md](examples/README.md) para los cinco logs sintéticos, resultados esperados y formatos explícitos. La demo muestra eventos sin sanear: no uses datos privados.

## Motor de agrupación (T12)

[app/services/grouping.py](app/services/grouping.py) agrupa exclusivamente WARN/ERROR/CRITICAL. Sustituye UUID y campos declarados variables (por defecto `pedidoId`), pero conserva códigos de error, números significativos y los discriminantes de C3. Las rutas numéricas dudosas permanecen separadas. La huella usa el texto completo antes de recortar su presentación; NUL y surrogates inválidos tienen representación visible sin confundirse con texto literal (ADR-016).

`group_issues` recibe eventos, UUID de análisis y fecha UTC explícitos; devuelve una tupla inmutable de modelos `IssueGroup`, sin guardar archivos ni llamar a servicios. El agrupador puro mantiene las muestras vacías y no anonimiza secretos; UI03 selecciona y sanea las muestras en el adaptador de preview. Las fechas de grupo solo se calculan si son completas y comparables, sin inferir zonas.

Para probarlo desde esta carpeta:

```powershell
.\.venv\Scripts\python.exe -m pytest .\tests\unit\test_grouping.py -q
```

Son 65 pruebas, incluidos los cinco logs de ejemplo y sus duplicados: mismas huellas y el doble de ocurrencias. La preview y el frontal muestran los grupos desde UI03; la demo CLI sigue limitada al parsing.

## Estadísticas y calidad (T13)

[app/services/statistics.py](app/services/statistics.py) calcula los siete niveles, eventos, incidencias y número de grupos a partir de `ParseResult` y los grupos T12. Rechaza grupos duplicados, de distintos análisis o con recuentos incompatibles por severidad.

- Línea temporal de intervalos de 15 minutos, ordenados y solo ocupados: no rellena años de huecos entre dos fechas. UTC para fechas con zona, hora local intacta para fechas sin zona; mezcla o ausencia de fechas implica timeline nula. Con cobertura parcial solo cuentan los eventos fechados y se advierte expresamente.
- Resumen HTTP sobre los eventos con estado: cinco clases y hasta diez rutas de error por método/ruta/estado. Los empates tienen orden estable. Una ruta incompleta o no representable se omite del ranking, sin alterar los totales HTTP; no se fusiona con otra por recorte.
- Advertencias C4 para líneas no interpretadas, cobertura temporal incompleta, fechas locales/mixtas, niveles UNKNOWN o rutas limitadas. Los mensajes no copian datos del log y los rangos afectados cuentan líneas físicas.

Las funciones `build_statistics` y `build_quality_warnings` devuelven modelos inmutables ya validados. Los cinco ejemplos se prueban pasando por parsers, T12 y T13 hasta construir un snapshot C4 completo en memoria; no se guarda. UI03 expone estadísticas y avisos en su DTO de preview, no el snapshot completo ni un análisis persistido.

```powershell
.\.venv\Scripts\python.exe -m pytest .\tests\unit\test_statistics.py -q
```

Las 54 pruebas de T13 pasan, incluidos límites de calendario y HTTP. El frontal consulta estas capacidades desde UI03; la demo CLI no cambia.

## Validación de entradas (T14)

[app/security/upload_validation.py](app/security/upload_validation.py) comparte los validadores de log y Markdown, la lectura asíncrona acotada y la validación conjunta de campos. UI03 reutiliza esas funciones para ambos archivos, aplicación y formato en la preview.

- Logs hasta 2 MiB y contexto hasta 20 KiB, con límites configurables solo a la baja. Se cuentan bytes reales, incluidos BOM y caracteres multibyte; la lectura obtiene como máximo límite+1 bytes, en bloques de hasta 64 KiB, y propaga cancelaciones.
- Extensiones permitidas, UTF-8/BOM, contenido no vacío y rechazo de controles binarios. Nombres reducidos a su base Windows/POSIX, hasta 255 caracteres, sin controles ni caracteres peligrosos. Extensión y MIME no sustituyen al detector de contenido del log.
- Contexto realmente opcional: si se adjunta debe ser válido o se rechaza la validación conjunta. Markdown libre conservado como texto, sin ejecutar bloques, renderizar HTML ni seguir enlaces. `application` se recorta a 1–120 caracteres; `format` ausente usa AUTO y los valores inválidos se rechazan.

`ValidatedTextFile` conserva texto y metadatos transitorios: nombre, tamaño original y SHA-256 de los bytes originales, incluido BOM. **No está saneado**; T15 calcula por separado el hash del contexto depurado, sin confundirlo con el original. El propietario HTTP sigue cerrando los temporales en su `finally`.

```powershell
.\.venv\Scripts\python.exe -m pytest .\tests\unit\test_upload_validation.py .\tests\integration\test_preview.py -q
```

En el cierre de T14 pasaron 135 casos enfocados y 827 tests de regresión sin fallos. Añadir Markdown no cambia parser, huellas ni estadísticas. Desde UI03 se puede adjuntar contexto en el frontal y en `/preview/logs`, sin simular el POST contractual. T18 integra la validación con la ingestión persistida; M3 añade su adaptador HTTP separado.

## Saneado de secretos (T15)

[app/security/sanitization.py](app/security/sanitization.py) implementa reglas deterministas versionadas (`1.0`), sin red, archivos, BD, proveedor IA ni reloj implícito:

- `sanitize_text(text, max_chars=None)` devuelve una dataclass inmutable con `text`, `redaction_count` y `truncated`, sin guardar una copia del original. Redacta el texto completo antes de limitar su presentación. Los recuentos indican sustituciones de reglas, no secretos distintos ni líneas afectadas.
- Emails, IPv4/IPv6, Bearer, Authorization/Cookie, contraseñas, claves comunes y AWS, sesiones y tokens reconocibles; claves privadas completas o sin cierre. Usa etiquetas `[REDACTED_*]`, sin valores alternativos reversibles.
- URLs procesadas con la biblioteca estándar: elimina usuario/contraseña, sustituye hosts IP por `redacted.invalid` y redacta parámetros sensibles, también codificados, en query/fragmentos. Conserva método, ruta y datos no sensibles cuando son separables; URLs inválidas o con más de 1000 parámetros se ocultan completas. Las cabeceras sin comillas ocultan conservadoramente el resto de su línea.
- `sanitize_excerpt(text)` prepara hasta 1200 caracteres, incluido `...[truncado]` si hace falta; no selecciona las muestras ni altera los eventos originales. NUL, controles no textuales y surrogates se representan como escapes seguros.
- `sanitize_context(validated_file_or_none, analysis_id=..., created_at=...)` devuelve `SanitizedContext` C4 o `None`, con nombre base depurado, tamaño original y SHA-256 del Markdown saneado. El límite de 20 KiB corresponde a la entrada: no se trunca el contexto completo al límite de una muestra ni se confunde su hash con el original.

```python
from app.security.sanitization import sanitize_text

result = sanitize_text("password=valor-demo")
print(result.text)
```

```powershell
.\.venv\Scripts\python.exe -m pytest .\tests\unit\test_sanitization.py -q
```

Verificados **157 casos de T15** y **1022 tests de regresión**, con Ruff/formato/mypy limpios (59 archivos). Los tests incluyen Markdown hostil como datos, idempotencia, límites exactos, payloads C4 sin los secretos sintéticos comprobados y conservación de parser, huellas y estadísticas.

**Límites:** no garantiza anonimización de nombres, teléfonos, identificadores arbitrarios o secretos ofuscados/codificados de cualquier forma; tampoco neutraliza por sí solo prompt injection. La defensa del proveedor corresponde a T25/T29. **UI03 sanea la preview y sus exportaciones; la CLI sigue mostrando mensajes sin sanear.** Las huellas se calculan sobre los hechos originales: grupos distintos pueden mostrar patrones redactados iguales sin fusionarse. Solo el ranking HTTP de presentación combina rutas que quedan idénticas tras sanear las diez seleccionadas por el motor; sus clases y totales no cambian. T18 aplica el mismo orden antes de guardar el agregado mediante C6, sin almacenar eventos originales.

## Persistencia T16

[app/db/models.py](app/db/models.py) describe las siete tablas contractuales mediante SQLAlchemy 2.x; [migrations/versions/0001_initial.py](migrations/versions/0001_initial.py) congela su creación mediante Alembic. No importa los modelos para generar DDL histórico ni se ejecuta `create_all` en el arranque. No hay tablas de logs originales o eventos.

- `TEXT` para UUID, fechas ISO y JSON; `INTEGER` para cifras, versiones y el indicador `used_context`, con los CHECK/UNIQUE del SQL de referencia y los seis índices acordados. El consumidor hará las conversiones explícitas, sin perder fechas locales ni UTC.
- [app/db/engine.py](app/db/engine.py) crea motores sin conexiones globales: `PRAGMA foreign_keys=ON` en cada conexión, `BEGIN` explícito para transacciones y DDL reversible, parámetros ocultos en excepciones SQLAlchemy. No crea directorios ni migra automáticamente.
- Alembic añade su tabla técnica `alembic_version`: son **siete tablas de negocio más esa tabla de control**, no una octava entidad del MVP.
- Las restricciones SQL no sustituyen C4 o T15: UUID canónicos, JSON coherente, fechas y textos depurados, estadísticas obligatorias y escritura del agregado completo corresponden a los consumidores T17/T18. El ORM no sanea al asignar un atributo.

Para inicializar una base local **nueva**, desde esta carpeta y con el entorno instalado:

```powershell
New-Item -ItemType Directory -Force .\data | Out-Null
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic check
```

Se usa `Settings.database_url`, por defecto `sqlite:///./data/loganalyzer.db`, configurable mediante `DATABASE_URL`/`.env`. Las rutas relativas dependen del directorio de trabajo; crea el directorio padre si cambias la URL. No ejecutar primero el SQL de referencia ni aplicar esta inicialización a una base ajena. `downgrade base` elimina las tablas: solo se ha probado sobre bases temporales, no debe usarse para limpiar datos personales.

```powershell
.\.venv\Scripts\python.exe -m pytest .\tests\integration\test_persistence.py -q
.\.venv\Scripts\python.exe -m mypy app tests migrations examples/parse_logs.py
```

T16 verificado con **101 pruebas nuevas**: comparación con el SQL de referencia en otra base, límites, unicidades, seis FK, cascadas aisladas, rollback, ORM y migraciones upgrade/repetición/downgrade. CLI probado con rutas que incluyen espacios, `%` y Unicode; SQL offline sin crear archivo. Regresión de su cierre: **1137 tests sin fallos**, Ruff/formato y mypy limpios en 65 archivos, Python 3.12. Dependencias instaladas: SQLAlchemy 2.1.8 y Alembic 1.20.1. No se ha migrado ninguna base del usuario ni conectado la preview a la persistencia.

## Repositorio T17

[app/domain/persistence.py](app/domain/persistence.py) congela C6, independiente de HTTP y SQLAlchemy. [app/db/repository.py](app/db/repository.py) implementa `SQLitePersistenceGateway(engine)`:

- `save(snapshot)` inserta el agregado C4 completo en una transacción; no sobrescribe análisis ni crea diagnósticos. Un conflicto o fallo tardío revierte todas las ramas.
- `get(id)` reconstruye y revalida C4, incluidos contexto, avisos, HTTP y timeline; devuelve `None` si no existe. Grupos/avisos por ID y muestras por `sample_order`.
- `list_analyses(AnalysisQuery(...))` y `list_groups(id, GroupQuery(...))` ofrecen filtros parametrizados, órdenes permitidos y páginas de 1–100 elementos. La aplicación admite coincidencias parciales Unicode sin distinguir mayúsculas; la excepción completa conserva coincidencia exacta. Se mantiene el desempate por ID y las fechas nulas al final. El historial incluye el estado de diagnóstico existente, no su resultado ni el Markdown.
- `delete(id)` realiza borrado físico en cascada, aislado de otros análisis; devuelve `False` si no existe. Lecturas por lotes sin N+1 y conexiones/transacciones propias por operación.
- Errores propios de almacenamiento, conflicto o datos inválidos, sin SQL ni valores sensibles. UUID/JSON/fechas se convierten explícitamente: se conserva UTC o ausencia de zona; los TEXT de fecha usan precisión fija de microsegundos.

**Precondición:** el productor debe aplicar T15 antes de `save`; validar C4 no detecta secretos. El repositorio no sanea, reagrupa ni recalcula huellas. T18 integra este puerto con validación, parsers y motor determinista; UI04 guarda desde el frontal mediante M3. La preview sigue siendo transitoria.

```powershell
.\.venv\Scripts\python.exe -m pytest .\tests\contract\test_persistence_gateway_contract.py .\tests\integration\test_repository.py -q
```

T17 añade **43 pruebas** (14 contractuales y 29 de integración), con migraciones reales sobre bases temporales. Regresión final: **1180 tests**, sin fallos/errores/omitidos; Ruff/formato y mypy limpios en **69 archivos**. Verificado en Windows/Python 3.12; permanece el aviso conocido de Starlette/TestClient. Sin dependencias nuevas, bases personales modificadas ni cambios de API/frontal.

## Ingestión persistida T18

[app/services/ingestion.py](app/services/ingestion.py) proporciona `ingest_log(log_file, *, gateway, context_file=None, application=None, requested_format=None, log_max_bytes=2097152, context_max_bytes=20480) -> AnalysisSnapshot`. Cada archivo es una tupla `(nombre, bytes)`; el log es obligatorio. El consumidor inyecta C6, por ejemplo `SQLitePersistenceGateway(engine)`, sobre una base previamente migrada.

1. Valida conjuntamente archivos/campos con T14, incluidos límites reales, UTF-8/BOM y contexto opcional. Detecta AUTO o verifica el formato explícito sin cambiar de parser por sorpresa.
2. Ejecuta T12/T13 sobre los originales transitorios: huellas completas, grupos, estadísticas, HTTP y calidad temporal. Conserva fechas locales sin inferir UTC.
3. Selecciona las primeras tres ocurrencias de cada grupo y sanea el texto completo antes de recortar muestras a 1200 caracteres, patrones a 1000 y demás campos a sus límites C4. Incluye continuaciones Java/Python; JSONL conserva solo el mensaje reconocido, no campos desconocidos. Sanea también nombres, aplicación, excepción, logger, rutas y Markdown, sin fusionar grupos por redacción.
4. Construye C4 válido, con UUID nuevos y fechas operativas UTC. Hash/tamaño del log original incluyen el BOM; el hash del contexto corresponde al Markdown saneado. `REDACTION_APPLIED` por sí sola mantiene `COMPLETED`; avisos de calidad o recorte implican `COMPLETED_WITH_WARNINGS`. No inventa recuentos de líneas para la redacción.
5. Llama una sola vez a `gateway.save(snapshot)` y devuelve el snapshot únicamente tras el guardado. Un fallo de preparación no abre la escritura; un fallo SQL revierte el agregado y se comunica como `PERSISTENCE_ERROR` sin SQL ni valores sensibles. No crea diagnóstico ni consulta IA.

El propietario de streams usa `read_limited` antes de llamar y cierra sus temporales; M3 lo implementa en `app/api/uploads.py`, compartido con preview. Este servicio no recibe rutas de escritura, crea directorios ni migra bases. Repetir el mismo archivo crea análisis independientes, no una deduplicación global.

```powershell
.\.venv\Scripts\python.exe -m pytest .\tests\integration\test_ingestion.py -q
```

**51 pruebas T18 pasan**, con los cinco ejemplos en AUTO/selección explícita, límites exactos/+1 byte, secretos ausentes de las filas SQL, contexto sin alterar estadísticas y rollback en la última rama sin afectar un análisis previo. Regresión: **1231 tests**, 0 fallos/errores/omitidos; Ruff/formato/mypy limpios en **71 archivos**. Windows/Python 3.12; aviso Starlette conocido. Sin dependencias nuevas ni bases personales modificadas.

El cierre T18 completó M2 sin HTTP. M3 añade la exposición siguiente y UI04 la conecta al frontal; la preview sigue sin guardar.

## API HTTP y diagnóstico

Sobre una base previamente migrada, Swagger permite probar las nueve operaciones
de análisis:

| Método | Ruta | Resultado |
| --- | --- | --- |
| POST | `/api/v1/analyses` | Multipart, `201` y `Location`; usa T18, nunca IA |
| GET | `/api/v1/analyses` | Historial filtrado/paginado |
| GET | `/api/v1/analyses/{analysis_id}` | Detalle, estadísticas y estado de diagnóstico |
| GET | `/api/v1/analyses/{analysis_id}/issues` | Grupos, hasta tres muestras saneadas, filtros/páginas |
| GET | `/api/v1/analyses/{analysis_id}/report` | Datos guardados y hasta 50 grupos por frecuencia |
| GET | `/api/v1/analyses/{analysis_id}/compare?baseline_id=...` | Incidencias nuevas, al alza, a la baja, resueltas y estables frente a otro análisis |
| POST | `/api/v1/analyses/{analysis_id}/diagnose?force=false` | Diagnóstico explícito; puede usar caché |
| POST | `/api/v1/analyses/{analysis_id}/follow-up` | Pregunta efímera sobre un diagnóstico completado |
| DELETE | `/api/v1/analyses/{analysis_id}` | Borrado físico/cascada, `204` sin cuerpo |

La comparación (ADR-043) empareja los grupos de ambos análisis por su huella
determinista C3. El análisis de la ruta es el actual y `baseline_id` el de
referencia; devuelve los dos resúmenes, las diferencias de eventos, incidencias,
errores y avisos, y hasta 200 grupos clasificados como `NEW`, `INCREASED`,
`DECREASED`, `RESOLVED` o `UNCHANGED` (el resumen siempre cuenta todos). La huella
incluye formato y severidad, así que dos formatos distintos no comparten grupos;
`same_format` y `same_application` lo indican. Solo lee datos guardados: no
reprocesa logs ni llama a IA y, con cuentas activas, un ID ajeno responde `404`.

La lectura del informe puede exportarse sin reprocesar ni llamar a IA mediante
`GET /api/v1/analyses/{analysis_id}/report/export?format=html`, `csv` o `pdf`.
El frontal ofrece un selector entre esos formatos. HTML escapa el contenido,
CSV contiene datos tabulares protegidos frente a fórmulas y PDF se genera con
ReportLab; los tres conservan el diagnóstico guardado cuando existe.

Desde la raíz, con la API activa y una base **nueva inicializada expresamente** mediante Alembic:

```powershell
curl.exe -i -F "log_file=@examples/spring_boot.log" -F "application=demo" http://127.0.0.1:8000/api/v1/analyses
```

Usa el `id` devuelto para las demás operaciones; el recorrido completo con
PowerShell/curl está en [operación local](docs/07-operacion/LOCAL_SETUP_AND_RUN.md#recorrido-http-completo).
El POST admite también `context_file` Markdown y `format`. Los DTOs de
[app/schemas/analyses.py](app/schemas/analyses.py) excluyen eventos, Markdown
completo, versiones internas e IDs de muestras. El hash original solo aparece
donde exige el detalle contractual.

UUID v4 canónico; `page>=1`, `page_size` de 1–100, desempate por ID y página fuera de rango vacía `200`, incluso para números muy grandes. Aplicación/excepción exactas sin distinguir mayúsculas; filtros de fecha inclusivos con zona. Errores específicos y homogéneos sin eco de valores. Respuestas v1 no-store, CORS explícito sin credenciales y `Location` expuesta al frontal autorizado.

Sin diagnóstico: detalle con estado `NOT_REQUESTED`; reporte con
`diagnosis_status=NOT_REQUESTED` y `diagnosis=null`. Si hay una fila guardada,
se consulta sin IA; el resultado completo aparece solo en el reporte.
DELETE rechaza `IN_PROGRESS` con `409`; una segunda eliminación devuelve `404`.
Las cuentas añaden cinco rutas `/auth` y nueve de bibliotecas privadas;
con `AUTH_ENABLED=false` no hay aislamiento entre usuarios.

```powershell
.\.venv\Scripts\python.exe -m pytest tests/integration/test_analyses_api.py tests/contract/test_analysis_dtos.py -q
```

La última regresión completa realizada durante el arranque de T33 supera
**1748 pruebas**, con **96 % de cobertura**, Ruff/formato limpios y mypy sin
errores en 107 archivos. La guía canónica de instalación, variables, respaldo,
verificación y ejemplos HTTP está en
[operación local](docs/07-operacion/LOCAL_SETUP_AND_RUN.md).

## Qué se incluye y por qué

| Carpeta/archivo | Uso | Prioridad de lectura |
|---|---|---|
| `COPILOT_RULES_AND_SKILLS.md` | Manual de carga de reglas, skills, roles y paralelismo | Primero / consulta |
| `FILE_MANIFEST.md` | Lista exacta de archivos del paquete | Verificación |
| `00_PROMPT_INICIAL.md` | Prompt listo para pegar en Copilot | Primera interacción |
| `START_HERE.md` | Guía para desarrollador principiante en Python | Primero |
| `AGENTS.md` | Mapa transversal de instrucciones para agentes | Automática/primero |
| `.github/copilot-instructions.md` | Reglas permanentes del proyecto | Automática |
| `.github/instructions/` | Reglas por archivos/rutas | Según archivo modificado |
| `.github/skills/` | Procedimientos reutilizables y activables por tarea | Bajo demanda |
| `.github/agents/` | Roles especializados para planificar, ejecutar y revisar | Según rol |
| `.github/prompts/` | Atajos **solo Local harness** de VS Code | Opcional |
| `docs/01-funcional/` | Qué debe hacer el sistema, RB-001… | Normativa funcional |
| `docs/02-tecnico/` | Modelo SQLite, DTOs y contrato HTTP base; ampliado por ADR-027/041 | Normativa técnica |
| `docs/03-arquitectura/` | Límites de módulos y decisiones congeladas | Antes de modificar interfaces |
| `docs/04-plan/` | Hitos, dependencias, paralelismo y traspasos | Cada tarea |
| `docs/05-calidad/` | Pruebas, fixtures y criterios de aceptación | Cada cambio |
| `docs/06-seguridad/` | Datos no confiables, secretos e IA | Toda entrada externa |
| `docs/07-operacion/` | Instalación/ejecución prevista y configuración | Bootstrap |
| `templates/` | Contexto Markdown de prueba, órdenes de trabajo y cambios | Desarrollo |

## Fuente de verdad y orden de precedencia

1. **Contrato acordado:** [modelo de datos y API v1.0](docs/02-tecnico/LogAnalyzer_AI_Modelo_Datos_y_API_v1_0.md) para estructura, endpoints, UUID, códigos de error y restricciones de BD.
2. **Objetivo y comportamiento:** [documento funcional v1.0](docs/01-funcional/LogAnalyzer_AI_Especificacion_Funcional_v1_0.md), especialmente RB-001…RB-067 y casos de uso.
3. **Decisiones de implementación transversales:** [contratos congelados](docs/03-arquitectura/CONTRACT_FREEZE.md) y [arquitectura](docs/03-arquitectura/ARCHITECTURE.md).
4. **Reglas del agente:** `.github/copilot-instructions.md`, las instrucciones específicas y skills aplicables.
5. **Plan y tareas:** `docs/04-plan` (establecen el **orden**, no sustituyen los contratos).

Cuando las fuentes discrepen, **no escoger silenciosamente**: registrar la discrepancia en `docs/03-arquitectura/DECISION_LOG.md`, proponer corrección mínima y consultar si afecta al contrato externo. Los archivos de especificación originales se han conservado sin reescribir. La edición Word v1.1 fue una revisión **visual** del documento funcional; su contenido técnico corresponde al Markdown v1.0 incluido aquí.

## Alcance fijo del MVP

- Cuatro parsers: `SPRING_BOOT`, `PYTHON_LOGGING`, `NGINX_ACCESS` (combined) y `JSON_LINES`.
- Un archivo `.log`/`.txt`/`.jsonl` de hasta **2 MiB** por análisis, con contexto `.md` opcional de hasta **20 KiB**.
- Parsing UTF-8/BOM, multilínea Java/Python, severidades normalizadas, estadísticas, agrupación determinista y hasta tres muestras depuradas por incidencia.
- Rutas de análisis bajo `/api/v1`, con la ampliación follow-up explícita de ADR-041; cuentas opcionales ADR-027. ADR-014 autoriza la preview temporal y ADR-015 separa el frontal en su propio proyecto.
- Persistencia con SQLite/SQLAlchemy/Alembic; siete tablas de análisis y cuatro tablas opcionales de cuentas, sin eventos crudos.
- IA externa desacoplada, respuesta estructurada, caché, regeneración y manejo de fallos; sin llamada automática en subida.
- Tests automatizados con fixtures sintéticas y proveedor IA simulado.

## No implementes por iniciativa propia

Frontend React, autenticación/usuarios, colas y workers, Docker/Kubernetes, PostgreSQL, RAG/vector DB, almacenamiento de logs completos, agentes de IA con herramientas, correlación multiarchivo, streaming, scraping externo ni endpoints adicionales. Proponer un ADR antes de alterar alcance.

## Fuentes de referencia sobre Copilot/VS Code

- Instrucciones: https://code.visualstudio.com/docs/agent-customization/custom-instructions
- Skills: https://code.visualstudio.com/docs/agent-customization/agent-skills
- Agentes personalizados: https://code.visualstudio.com/docs/agent-customization/custom-agents
- Subagentes: https://code.visualstudio.com/docs/agents/run/subagents
- Trabajo paralelo/worktrees: https://code.visualstudio.com/docs/agents/run/agents-window
- Prompts `*.prompt.md` (Local harness): https://code.visualstudio.com/docs/agent-customization/prompt-files

Estas interfaces dependen del harness y de la versión de VS Code. Los archivos de contexto **no activan mágicamente** agentes paralelos: el orquestador debe asignar tareas y el usuario escoger aislamiento/permiso cuando corresponda.

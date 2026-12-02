# Contrato de configuración local y entorno

**Estado:** configuracion local en Settings, factoria/adaptador T26, servicio persistido T27 y POST diagnose T28/ADR-032 disponibles. Default IA disabled; no generacion en arranque/subida/GET. T29 y conexion del frontal siguen pendientes; no se activa la base personal al configurar IA. ADR-015 añade el origen del frontal independiente, sin gestion de configuracion corporativa.

| Variable propuesta | Default seguro | Obligatoria | Uso |
|---|---|---|---|
| `APP_ENV` | `local` | No | Entorno local |
| `APP_HOST` | `127.0.0.1` | No | No exponer servicio |
| `APP_PORT` | `8000` | No | Puerto local |
| `ALLOWED_HOSTS` | `["127.0.0.1","localhost","::1"]` | No | Array JSON de nombres/IP explicitos aceptados en Host, sin esquema, puerto o comodines; ADR-038 |
| `FRONTEND_ORIGINS` | `["http://127.0.0.1:5173", "http://localhost:5173"]` | No | Array JSON de orígenes HTTP(S) explícitos autorizados por CORS y por la subida de preview |
| `DATABASE_URL` | `sqlite:///./data/loganalyzer.db` | No | SQLite |
| `AUTH_ENABLED` | `false` | No | Activar cuentas ADR-027; exige esquema `0002_accounts`. `false` conserva acceso legacy a todo el historial, sin privacidad |
| `AUTH_COOKIE_SECURE` | `false` | No | Solo `false` en HTTP loopback; `true` exige HTTPS |
| `AUTH_SESSION_HOURS` | `8` | No | Duracion de la sesion, entero entre 1 y 24 horas |
| `LOG_MAX_BYTES` | `2097152` | No | 2 MiB logs, techo del contrato MVP |
| `CONTEXT_MAX_BYTES` | `20480` | No | 20 KiB MD, techo del contrato MVP |
| `AI_PROVIDER` | `disabled` | No | Proveedor primario: `disabled`, `fake` (simulado) o `gemini`; `openai` no es primario |
| `AI_API_KEY` | sin valor | Diagnóstico Gemini | Clave Gemini, solo en su cabecera; nunca en Git |
| `AI_MODEL` | sin valor | Diagnóstico Gemini | ID compatible con Gemini generateContent/responseJsonSchema; no se fija un modelo por codigo |
| `AI_FALLBACK_PROVIDER` | `disabled` | No | `disabled` o `openai`; respaldo solo ante indisponibilidad transitoria de Gemini (ADR-039) |
| `AI_FALLBACK_API_KEY` | sin valor | Si se activa respaldo | Clave OpenAI separada de `AI_API_KEY`; nunca en Git |
| `AI_FALLBACK_MODEL` | sin valor | Si se activa respaldo | ID OpenAI compatible con Structured Outputs JSON Schema estricto |
| `AI_TIMEOUT_SECONDS` | `30` | No | Segundos positivos y finitos: timeout HTTP por fase y timeout total de la operacion externa |
| `AI_MAX_GROUPS` | `10` | No | Evidencias seleccionadas por diagnóstico |
| `AI_MAX_OUTPUT_TOKENS` | `2048` | No | Entero de 1 a 8192; incluye tokens de razonamiento si el modelo los usa |
| `APP_LOG_LEVEL` | `INFO` | No | Logging interno sin contenido sensible |

## Reglas

- SEC01/ADR-038: Host desconocido, duplicado o invalido devuelve422/INVALID_FIELD antes de rutas, con request_id y sin reflejar su valor. `ALLOWED_HOSTS` no se deriva de `FRONTEND_ORIGINS` ni autoriza exposicion publica; mantener el bind loopback. Admite puertos validos en la peticion e IPv6 entre corchetes. `testserver` solo se autoriza en fixtures de prueba, no en defaults.
- Tambien con `AUTH_ENABLED=false`, todas las escrituras exigen que Origin, si esta presente, sea unico y coincida con un frontal configurado o con el propio servidor cuyo Host ya se ha validado. Origin ajeno, opaco `null` o duplicado devuelve422/INVALID_FIELD antes de efectos, incluidos diagnose/cache/force y DELETE. Los clientes locales sin Origin siguen permitidos; no es autenticacion. Con cuentas siguen obligatorios origen y CSRF, con403; CORS no se amplia.
- La configuracion normal omite toda query/fragmento del access log de Uvicorn y conserva metodo/ruta/estado; los registros de acceso con estructura inesperada se descartan. httpx/httpcore quedan en WARNING incluso si APP_LOG_LEVEL es DEBUG, para evitar detalle habitual de URL/cabeceras. No habilitar trazas de payloads. Una configuracion externa que sustituya filtros/niveles debe mantener esta politica.
- Reiniciar el backend para cargar estas correcciones/configuracion. Saneador1.1 amplía patrones Google, etiquetas x-goog/Google/Gemini y parametros URL `key`, pero no reescribe historicos o backups ni garantiza anonimato. No se toca el archivo de configuracion privado al actualizar el ejemplo.

- UI05-R1/ADR-035: con cuentas desactivadas, el GET `/api/v1/auth/session` permite credenciales solo si `Origin` pertenece a `FRONTEND_ORIGINS`. El frontal consulta esta ruta con `credentials=include` antes de conocer el modo de cuentas; sin esa cabecera, el navegador bloquea incluso el200 y muestra "Conexion no disponible". La respuesta sigue siendo publica, sin usuario/token/cookie ni acceso a SQLite. No amplia credenciales, metodos o preflight de otras rutas; preview conserva su politica sin credenciales. No activar cuentas para solucionar este error.

- ADR-027: con cuentas, CORS permite credenciales y `X-CSRF-Token` solo en origen explicito; escrituras exigen ademas sesion, origen permitido y CSRF. Usar `127.0.0.1` para ambos procesos, sin mezclar con `localhost`. [Activacion y adopcion manual](LOCAL_SETUP_AND_RUN.md#cuentas-privadas-adr-027), nunca migracion automatica al arrancar. No desactivar cuentas para resolver un error de acceso: expondria todo el historial.

- Respetar límites de contrato; para permitir subir más archivos debe cambiarse especificación y tests.
- `AI_PROVIDER=disabled` nunca envia red. La factoria `create_ai_provider(settings)` lanza `AINotConfiguredError` si esta desactivado o falta clave/modelo validos; POST diagnose lo traduce a `503 AI_NOT_CONFIGURED` y guarda FAILED cuando es posible. Cache COMPLETED sin force sigue disponible sin construir proveedor, aunque IA este desactivada. La factoria solo se invoca al solicitar generacion explicita, no en arranque, parsing o GET.
- `fake` es seleccion explicita sin clave/red, nunca fallback silencioso tras un fallo de un proveedor real. Su resultado se identifica como simulado.
- AI02/ADR-034 retiro OpenAI como proveedor primario; ADR-039 lo añade solo como respaldo optativo. `AI_PROVIDER=openai` sigue siendo invalido. El default permanece `AI_PROVIDER=disabled` y `AI_FALLBACK_PROVIDER=disabled`; arrancar no construye proveedores ni llama a la red. Una configuración Gemini incompleta falla bajo demanda, sin eco de valores.
- El respaldo OpenAI solo se intenta con primario Gemini y si Gemini falla por HTTP408/429/5xx, transporte o timeout propio de su fase. Cuando está activo, cada proveedor recibe hasta45% de `AI_TIMEOUT_SECONDS` y se reserva10% para overhead; el timeout global de T27 sigue siendo el límite duro y no inicia respaldo tras cancelar toda la operación. Nunca se conmuta ante401/403/404 u otros4xx, configuración incompleta o respuesta/C5 inválida. Configuración de respaldo incompleta no impide usar Gemini si responde; si falla el primario, devuelve AI_NOT_CONFIGURED. Una llamada por proveedor, sin retries; el segundo proveedor puede añadir coste y trata las mismas evidencias saneadas. Fake/disabled no activan respaldo.
- `OpenAIProvider` usa exclusivamente `https://api.openai.com/v1/chat/completions`, clave `AI_FALLBACK_API_KEY` en `Authorization`, y modelo configurado sin URL aportada por datos. Structured Outputs C5 estricto, herramientas vacías, `store=false`, sin redirects/proxy heredado y mismos límites/timeout compartidos. `store=false` no garantiza retención cero; verificar políticas/coste de ambos proveedores antes de activar failover.
- `gemini` (AI01/ADR-033) usa exclusivamente `https://generativelanguage.googleapis.com/v1beta/models/{AI_MODEL}:generateContent`, con certificado verificado y clave en `x-goog-api-key`, nunca en URL. El modelo es solo el ID, sin prefijo `models/`, barras, query o fragmento; admite letras ASCII, numeros, puntos, guiones y guiones bajos, empieza por letra/numero y tiene hasta200 caracteres. Requiere un modelo disponible en tu cuenta con salida JSON estructurada; no se comprueba disponibilidad al arrancar. No admite URL aportada por datos, redirecciones, proxies/CA del entorno ni reintentos automaticos.
- Los dos mensajes T25 deben venir de una peticion preparada con `prepare_diagnosis_request(snapshot, max_groups=settings.ai_max_groups)`. El adaptador limita la suma UTF-8 de ambos mensajes a 262144 bytes antes de enviar; hasta 262144 bytes de envoltura HTTP sin compresion y 65536 bytes de contenido C5. Superar un limite produce `AI_INVALID_RESPONSE`, sin reparacion ni nueva llamada.
- Gemini envia `systemInstruction`/`contents` separados, `responseMimeType=application/json`, `responseJsonSchema` C5, `candidateCount=1`, `maxOutputTokens`, `tools=[]` y `functionCallingConfig.mode=NONE`; usa generateContent no streaming. No cambia parametros ni modelo si no son compatibles; la validacion local C5 sigue siendo obligatoria.
- No se garantiza retencion cero. Revisar politicas de tratamiento, retencion, uso para mejora de modelos, cuota y facturacion de la cuenta Google antes de enviar datos. El saneado es heuristico: empezar solo con datos sinteticos. Limites por peticion no equivalen a una cuota monetaria mensual/global.
- HTTP distinto de200 (incluidos401/403/429/5xx y3xx) o fallo de transporte producen `AI_PROVIDER_UNAVAILABLE`; timeout local total o de HTTPX produce `AI_TIMEOUT`. Rechazo, truncado, herramientas, envoltura/tipos/JSON/referencias invalidos producen `AI_INVALID_RESPONSE`. Cancelacion del consumidor se propaga y cierra recursos.
- No incluir `.env` real, bases de datos, `.venv` o tests con datos reales en control de versiones.
- `.env.example` mantiene `AI_API_KEY` vacia. Si se expone una clave, revocarla y crear otra en Google AI Studio; eliminar el valor del archivo no basta. La configuracion local AI02 elige `gemini-3.8-flash` sin validar disponibilidad remota ni incluir una clave; el default de Settings sigue disabled.
- No registrar prompts completos ni contexto Markdown en stdout/trazas.
- Comprobar variables inválidas con errores de arranque claros; las pruebas pueden sobreescribir Settings por DI.
- Claves y nombres definitivos pueden ajustarse **antes de implementar** la configuración; una vez usados por scripts/tests, registrar cambios en ADR.
- `FRONTEND_ORIGINS` acepta `[]` para deshabilitar acceso desde otros orígenes. Rechaza comodines, credenciales, rutas, query y fragmentos; normaliza la barra final. No es autenticación y no autoriza exposición pública. Mantener el bind de Uvicorn en 127.0.0.1.
- El proyecto frontal lee sus propias variables `PORT` (5173) y `API_BASE_URL` (`http://127.0.0.1:8000`). No pertenecen a `Settings`; Node no carga `.env` automáticamente. Reiniciar los procesos tras cambiar configuración y usar flags de Uvicorn para su puerto/host.

## Ejemplo De `.env.example`

```dotenv
APP_ENV=local
APP_HOST=127.0.0.1
APP_PORT=8000
ALLOWED_HOSTS=["127.0.0.1","localhost","::1"]
FRONTEND_ORIGINS=["http://127.0.0.1:5173", "http://localhost:5173"]
DATABASE_URL=sqlite:///./data/loganalyzer.db
AUTH_ENABLED=false
AUTH_COOKIE_SECURE=false
AUTH_SESSION_HOURS=8
LOG_MAX_BYTES=2097152
CONTEXT_MAX_BYTES=20480
# disabled no invoca IA; fake solo simula; gemini requiere AI_API_KEY y AI_MODEL.
AI_PROVIDER=gemini
AI_MODEL=gemini-3.8-flash
AI_TIMEOUT_SECONDS=30
AI_MAX_GROUPS=10
AI_MAX_OUTPUT_TOKENS=2048
APP_LOG_LEVEL=INFO
# Respaldo opcional solo tras indisponibilidad transitoria de Gemini; puede tener coste.
AI_FALLBACK_PROVIDER=disabled
AI_FALLBACK_MODEL=
AI_FALLBACK_API_KEY=
# Dejar vacia en este ejemplo; configurar una clave nueva solo en el entorno privado.
AI_API_KEY=
```

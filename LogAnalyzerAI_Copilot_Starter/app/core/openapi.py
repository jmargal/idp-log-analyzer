"""Documentación OpenAPI orientada a una persona que prueba o integra la API."""

from collections.abc import Mapping
from typing import Any

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

API_DESCRIPTION = """
## Manual de uso

LogAnalyzer AI transforma archivos de logs en estadísticas, grupos de incidencias y,
opcionalmente, un diagnóstico IA. La API es **local por defecto** y no debe publicarse
directamente en Internet. Los datos de las respuestas están saneados; no se devuelve el
archivo de log original.

### Inicio rápido

1. Pulse **Try it out** en `POST /preview/logs`, seleccione un archivo `.log`, `.txt` o
   `.jsonl` y ejecute la solicitud. Esta operación no guarda nada.
2. Si el resultado es correcto, repita la subida en `POST /api/v1/analyses` para crear un
   análisis persistente. Guarde el `id` devuelto o siga la cabecera `Location`.
3. Consulte `GET /api/v1/analyses/{analysis_id}`, sus incidencias, su informe o sus
   exportaciones.
4. La IA no se ejecuta durante la subida. Solo `POST /api/v1/analyses/{analysis_id}/diagnose`
   la solicita, de forma explícita.

Ejemplo mínimo con `curl`:

```bash
curl -F "log_file=@examples/spring_boot.log" \\
  -F "format=AUTO" \\
  http://127.0.0.1:8000/preview/logs
```

### Límites y formatos

| Dato | Límite o valores |
| --- | --- |
| Log | Hasta 2 MiB; UTF-8 con BOM opcional; extensión `.log`, `.txt` o `.jsonl` |
| Contexto | Opcional; hasta 20 KiB; extensión `.md`; UTF-8 |
| Aplicación | Entre 1 y 120 caracteres |
| Formato solicitado | Enum documentado en el cuerpo: AUTO, genéricos y específicos |
| Paginación | `page >= 1`; `page_size` entre 1 y 100 |
| Preguntas IA | Hasta 1200 caracteres; historial máximo de 8 turnos |

`AUTO` intenta identificar un perfil de manera inequívoca. `GENERIC` produce un
registro por línea no vacía, pero no demuestra que no existan errores. Una advertencia
o un estado `COMPLETED_WITH_WARNINGS` no invalida por sí solo el análisis.

### Modo sin cuentas y modo con cuentas

Con `AUTH_ENABLED=false`, la API es local y los datos no están aislados por usuario.
Con `AUTH_ENABLED=true`, la sesión se guarda en la cookie `HttpOnly`
`loganalyzer_session`. Las lecturas necesitan sesión y las escrituras necesitan además:

1. un origen permitido;
2. la cabecera `X-CSRF-Token`;
3. el token de CSRF devuelto por `GET /api/v1/auth/session`, registro o inicio de sesión.

Swagger UI conserva la cookie del navegador. Después de iniciar sesión, consulte
`/api/v1/auth/session` y copie `csrf_token` en cada escritura protegida.

### Errores y correlación

Todas las respuestas de error utilizan esta envoltura:

```json
{
  "error": {
    "code": "ANALYSIS_NOT_FOUND",
    "message": "No existe análisis con ese identificador.",
    "details": {},
    "request_id": "e4928db2-0fbd-4d4a-b4d8-8a6ffbb5cb2a"
  }
}
```

La cabecera `X-Request-ID` permite correlacionar una petición con los logs del servidor.
No se muestran trazas SQL, secretos, prompts, respuestas brutas de IA ni contenido privado.

### Datos sensibles e IA

El saneado es heurístico y no equivale a anonimización. Use datos sintéticos autorizados.
El diagnóstico envía evidencia y contexto saneados al proveedor configurado, puede tener
coste y no se ejecuta implícitamente. `force=true` regenera un diagnóstico ya completado y
puede sustituirlo. Un fallo de regeneración no recupera el diagnóstico anterior.
"""

OPENAPI_TAGS: tuple[dict[str, str], ...] = (
    {
        "name": "Inicio y previsualización",
        "description": (
            "Ruta de prueba sin persistencia. Permite validar el archivo, el formato, las "
            "estadísticas y el saneado antes de crear un análisis."
        ),
    },
    {
        "name": "Análisis guardados",
        "description": (
            "Ciclo de vida completo de un análisis: creación, historial, detalle, incidencias, "
            "informe, comparación, diagnóstico IA, seguimiento y eliminación."
        ),
    },
    {
        "name": "Cuentas y sesión",
        "description": (
            "Registro, inicio/cierre de sesión y cambio de contraseña. Las rutas responden "
            "`503 AUTH_DISABLED` cuando las cuentas no están activadas."
        ),
    },
    {
        "name": "Bibliotecas privadas",
        "description": (
            "Nombres de aplicaciones y contextos Markdown reutilizables, privados por cuenta. "
            "Editar o borrar una biblioteca no modifica los snapshots de análisis existentes."
        ),
    },
)

OPERATION_DOCS: Mapping[tuple[str, str], dict[str, str]] = {
    ("/preview/logs", "post"): {
        "tag": "Inicio y previsualización",
        "summary": "Probar un log sin guardarlo",
        "description": """
Analiza un archivo en memoria y devuelve eventos normalizados, estadísticas, incidencias,
advertencias, contexto saneado y métricas de redacción.

- **No escribe en SQLite** y no invoca IA.
- `log_file` es obligatorio; `context_file`, `application` y `format` son opcionales.
- Puede devolver un máximo de 200 eventos visibles mediante `events`; `events_truncated`
  indica si hay más. Las estadísticas se calculan sobre todo el archivo.
- Los grupos incluyen hasta tres muestras saneadas por incidencia.
- Si no se reconoce el formato con `AUTO`, el análisis puede continuar como `GENERIC`
  y devolver la advertencia `GENERIC_LOG_FORMAT`.
- Esta ruta no crea un `analysis_id`; para persistir use `POST /api/v1/analyses`.
""",
    },
    ("/api/v1/analyses", "post"): {
        "tag": "Análisis guardados",
        "summary": "Crear y guardar un análisis determinista",
        "description": """
Procesa el log, valida la estructura, sanea las muestras y guarda de forma atómica el
snapshot, las estadísticas, los avisos y los grupos de incidencias.

No ejecuta diagnóstico IA. El archivo original y el Markdown completo no quedan disponibles
en lecturas posteriores. Una respuesta `201` incluye el identificador y la cabecera
`Location` con la URL del detalle. Si pierde la respuesta, consulte el historial antes de
repetir la escritura.
""",
    },
    ("/api/v1/analyses", "get"): {
        "tag": "Análisis guardados",
        "summary": "Consultar el historial paginado",
        "description": """
Lista los análisis visibles para la sesión actual. Todos los filtros se combinan con AND.

- `application` busca coincidencias parciales sin distinguir mayúsculas.
- `created_from` y `created_to` son fechas ISO 8601 con zona horaria, por ejemplo
  `2026-12-01T00:00:00+01:00`.
- `sort=created_at_desc` muestra primero los análisis recientes.
- `diagnosis_status` forma parte de la respuesta y permite saber si se puede usar el
  diagnóstico almacenado sin volver a solicitar al proveedor.
""",
    },
    ("/api/v1/analyses/{analysis_id}", "get"): {
        "tag": "Análisis guardados",
        "summary": "Consultar un análisis guardado",
        "description": """
Devuelve metadatos, huella SHA-256, versión del parser, estadísticas, advertencias, estado
del contexto y estado del diagnóstico. No devuelve eventos originales ni el cuerpo completo
del contexto.

Un `diagnosis.status=COMPLETED` indica que el resultado completo está disponible en
`GET /api/v1/analyses/{analysis_id}/report`. Un `404` también puede indicar que el análisis
pertenece a otra cuenta.
""",
    },
    ("/api/v1/analyses/{analysis_id}/issues", "get"): {
        "tag": "Análisis guardados",
        "summary": "Consultar incidencias agrupadas",
        "description": """
Devuelve únicamente grupos `WARN`, `ERROR` y `CRITICAL`, con frecuencia, primer/último
evento, atributos HTTP, huella estable y hasta tres muestras saneadas.

Filtre por severidad o tipo exacto de excepción. Los órdenes admitidos son frecuencia
descendente, primera aparición ascendente y última aparición descendente. El campo
`fingerprint` sirve para correlacionar un grupo entre páginas y comparaciones.
""",
    },
    ("/api/v1/analyses/{analysis_id}/report", "get"): {
        "tag": "Análisis guardados",
        "summary": "Leer el informe persistido",
        "description": """
Reconstruye un informe desde los datos guardados; no vuelve a procesar el log ni llama al
proveedor IA. Incluye estadísticas, avisos, metadatos del contexto, un máximo de 50 grupos
principales y el diagnóstico si está completado.

`issues_truncated` indica que existían más grupos de los incluidos en `top_issues`. Para
consultar todos los grupos paginados, use la ruta `/issues`.
""",
    },
    ("/api/v1/analyses/{analysis_id}/report/export", "get"): {
        "tag": "Análisis guardados",
        "summary": "Descargar el informe en HTML, CSV o PDF",
        "description": """
Genera un archivo descargable a partir del informe persistido. La exportación no procesa
otra vez el log ni ejecuta IA.

`format` admite `html`, `csv` o `pdf`. La respuesta usa el `Content-Type` correspondiente
y la cabecera `Content-Disposition` incluye un nombre seguro. Importe la descarga como
archivo desde Swagger o desde un cliente HTTP.
""",
    },
    ("/api/v1/analyses/{analysis_id}/compare", "get"): {
        "tag": "Análisis guardados",
        "summary": "Comparar con un análisis anterior",
        "description": """
Compara el análisis de la ruta (`current`) con `baseline_id` mediante las huellas de las
incidencias. Clasifica cada grupo como `NEW`, `INCREASED`, `DECREASED`, `RESOLVED` o
`UNCHANGED` y resume además las diferencias de eventos, errores y avisos.

Se recomienda usar el mismo formato y la misma aplicación. Los campos `same_format` y
`same_application` indican si esa condición se cumple; una diferencia no impide la
comparación. No se invoca IA.
""",
    },
    ("/api/v1/analyses/{analysis_id}/diagnose", "post"): {
        "tag": "Análisis guardados",
        "summary": "Solicitar un diagnóstico IA explícito",
        "description": """
Prepara evidencia acotada y saneada y consulta una única vez el proveedor configurado. Es
la **única** operación que inicia el diagnóstico.

- Sin `force`: reutiliza un resultado `COMPLETED` y devuelve `cached=true`.
- Con `force=true`: regenera el resultado aunque exista uno completado y puede generar coste.
- Si ya existe `IN_PROGRESS`, responde `409 DIAGNOSIS_IN_PROGRESS`; no hay reintento automático.
- `FAILED` permite un nuevo intento explícito, mientras que una regeneración fallida no
  restaura el resultado anterior.
- `503 AI_NOT_CONFIGURED` significa que faltan proveedor/modelo/clave; `502` indica una
  respuesta del proveedor no válida, y `504` el vencimiento del plazo total.

La operación no recibe el informe ni secretos desde el navegador: el servidor los carga
por identificador y propietario.
""",
    },
    ("/api/v1/analyses/{analysis_id}/follow-up", "post"): {
        "tag": "Análisis guardados",
        "summary": "Preguntar sobre un diagnóstico completado",
        "description": """
Hace una pregunta contextual al diagnóstico guardado sin modificarlo ni regenerarlo. Requiere
un diagnóstico `COMPLETED`; en caso contrario responde `409 DIAGNOSIS_REQUIRED`.

El servidor carga nuevamente el informe del propietario. El cuerpo solo acepta la pregunta
y hasta ocho turnos recientes. La conversación es efímera: no se persiste en SQLite ni se
alimenta desde el navegador con un informe arbitrario.
""",
    },
    ("/api/v1/analyses/{analysis_id}", "delete"): {
        "tag": "Análisis guardados",
        "summary": "Eliminar un análisis y sus dependencias",
        "description": """
Elimina de forma transaccional el análisis, sus grupos, estadísticas, muestras, metadatos
e incidencias asociadas. La respuesta exitosa es `204` sin cuerpo.

Un diagnóstico `IN_PROGRESS` bloquea la operación con `409`. Un identificador inexistente
o perteneciente a otra cuenta devuelve `404`.
""",
    },
    ("/api/v1/auth/session", "get"): {
        "tag": "Cuentas y sesión",
        "summary": "Comprobar el modo y la sesión actual",
        "description": """
Devuelve `enabled=false` cuando las cuentas están desactivadas. Si están activadas, informa
el usuario, la fecha de caducidad y el `csrf_token` de la sesión. La ausencia de usuario no
es un error y significa que la sesión no está iniciada o ha caducado.

La respuesta usa `Cache-Control: no-store`.
""",
    },
    ("/api/v1/auth/register", "post"): {
        "tag": "Cuentas y sesión",
        "summary": "Crear una cuenta e iniciar sesión",
        "description": """
Crea una cuenta y establece la cookie `loganalyzer_session`. El nombre de usuario se
normaliza a minúsculas y debe tener entre 3 y 64 caracteres ASCII compatibles. La contraseña
debe tener entre 8 y 128 caracteres.

El origen debe estar autorizado. La ruta limita intentos; `429 RATE_LIMITED` exige esperar
un minuto. Un nombre ocupado responde `409`.
""",
    },
    ("/api/v1/auth/login", "post"): {
        "tag": "Cuentas y sesión",
        "summary": "Iniciar una sesión",
        "description": """
Verifica credenciales, abre una sesión y devuelve su token CSRF junto con la fecha de
caducidad. La contraseña nunca se devuelve ni se registra.

El origen debe estar autorizado y los intentos están limitados. Una credencial incorrecta
responde `401` sin revelar si el usuario existe.
""",
    },
    ("/api/v1/auth/logout", "post"): {
        "tag": "Cuentas y sesión",
        "summary": "Cerrar la sesión actual",
        "description": """
Revoca únicamente la sesión indicada por la cookie y elimina la cookie del navegador.
Requiere sesión, origen autorizado y `X-CSRF-Token`. La respuesta exitosa es `204` sin
cuerpo. Otras sesiones del mismo usuario continúan activas.
""",
    },
    ("/api/v1/auth/password", "post"): {
        "tag": "Cuentas y sesión",
        "summary": "Cambiar la contraseña y revocar sesiones",
        "description": """
Verifica la contraseña actual y establece una nueva contraseña de 8 a 128 caracteres. Al
completarse, invalida **todas** las sesiones del usuario, incluidas la actual, y elimina
la cookie del navegador. Debe iniciar sesión de nuevo.

Requiere sesión, origen autorizado y `X-CSRF-Token`.
""",
    },
    ("/api/v1/applications", "get"): {
        "tag": "Bibliotecas privadas",
        "summary": "Listar aplicaciones reutilizables",
        "description": """
Lista las aplicaciones de la cuenta actual. `search` busca dentro del nombre, sin distinguir
mayúsculas. Los resultados se paginan. En el nombre se normaliza/sanea el texto antes de
guardarlo.
""",
    },
    ("/api/v1/applications", "post"): {
        "tag": "Bibliotecas privadas",
        "summary": "Crear una aplicación",
        "description": """
Crea una aplicación privada reutilizable. El nombre es obligatorio, se sanea y debe ser
único para el usuario sin distinguir mayúsculas; `description` admite hasta 2000
caracteres. La respuesta `201` incluye `Location`.
""",
    },
    ("/api/v1/applications/{resource_id}", "put"): {
        "tag": "Bibliotecas privadas",
        "summary": "Actualizar una aplicación",
        "description": """
Sustituye nombre y descripción de una aplicación propiedad de la sesión. La operación no
modifica el nombre de aplicaciones ya almacenado en snapshots de análisis. Devuelve `404`
si el recurso no existe o pertenece a otra cuenta y `409` si colisiona un nombre.
""",
    },
    ("/api/v1/applications/{resource_id}", "delete"): {
        "tag": "Bibliotecas privadas",
        "summary": "Eliminar una aplicación",
        "description": """
Elimina la aplicación reutilizable de la biblioteca privada. No borra ni modifica análisis
anteriores que tomaron una copia de ese nombre. La respuesta exitosa es `204`.
""",
    },
    ("/api/v1/contexts", "get"): {
        "tag": "Bibliotecas privadas",
        "summary": "Listar contextos reutilizables",
        "description": """
Lista metadatos y versiones de los contextos de la cuenta. Por seguridad, el listado no
incluye `sanitized_markdown`; consulte un contexto concreto para obtenerlo. `search` filtra
por nombre.
""",
    },
    ("/api/v1/contexts", "post"): {
        "tag": "Bibliotecas privadas",
        "summary": "Crear un contexto Markdown",
        "description": """
Valida UTF-8, limita el contenido a 20 KiB, aplica saneado y guarda una copia privada.
El Markdown saneado se puede reutilizar después al crear análisis como `context_file`.
La respuesta `201` incluye `Location`.
""",
    },
    ("/api/v1/contexts/{resource_id}", "get"): {
        "tag": "Bibliotecas privadas",
        "summary": "Consultar un contexto",
        "description": """
Devuelve el Markdown saneado, la versión y los metadatos del contexto perteneciente a la
sesión. El contenido es texto, no debe ejecutarse como HTML ni interpretarse como código.
Un contexto ajeno o inexistente devuelve `404`.
""",
    },
    ("/api/v1/contexts/{resource_id}", "put"): {
        "tag": "Bibliotecas privadas",
        "summary": "Actualizar un contexto",
        "description": """
Reemplaza y sanea el Markdown, incrementando la versión. Los análisis anteriores conservan
su snapshot y no cambian. El nombre debe seguir siendo único dentro de la cuenta.
""",
    },
    ("/api/v1/contexts/{resource_id}", "delete"): {
        "tag": "Bibliotecas privadas",
        "summary": "Eliminar un contexto",
        "description": """
Elimina un contexto de la biblioteca. No altera análisis anteriores que contengan sus
propios metadatos o evidencia. La respuesta exitosa es `204`.
""",
    },
}

REQUEST_EXAMPLES: Mapping[tuple[str, str], dict[str, Any]] = {
    ("/api/v1/auth/register", "post"): {
        "usuario_nuevo": {
            "summary": "Cuenta local",
            "value": {"username": "ana.demo", "password": "ClaveSegura!123"},
        }
    },
    ("/api/v1/auth/login", "post"): {
        "inicio_sesion": {
            "summary": "Credenciales existentes",
            "value": {"username": "ana.demo", "password": "ClaveSegura!123"},
        }
    },
    ("/api/v1/auth/password", "post"): {
        "cambio_clave": {
            "summary": "Rotación de contraseña",
            "value": {
                "current_password": "ClaveSegura!123",
                "new_password": "OtraClaveSegura!456",
            },
        }
    },
    ("/api/v1/applications", "post"): {
        "aplicacion": {
            "summary": "Aplicación",
            "value": {"name": "Pedidos", "description": "API de pedidos de demostración"},
        }
    },
    ("/api/v1/applications/{resource_id}", "put"): {
        "aplicacion": {
            "summary": "Renombrar aplicación",
            "value": {"name": "Pedidos v2", "description": "Servicio sintetizado"},
        }
    },
    ("/api/v1/contexts", "post"): {
        "contexto": {
            "summary": "Contexto técnico",
            "value": {
                "name": "Arquitectura de pedidos",
                "markdown": "# Pedidos\n\nServicio local con base SQLite de pruebas.",
            },
        }
    },
    ("/api/v1/contexts/{resource_id}", "put"): {
        "contexto": {
            "summary": "Actualizar contexto",
            "value": {
                "name": "Arquitectura de pedidos",
                "markdown": "# Pedidos\n\nVersión 2 del contexto sintético.",
            },
        }
    },
    ("/api/v1/analyses/{analysis_id}/follow-up", "post"): {
        "pregunta": {
            "summary": "Pregunta con historial breve",
            "value": {
                "question": "¿Qué comprobarías primero?",
                "history": [
                    {
                        "role": "user",
                        "content": "Resume las incidencias principales.",
                    },
                    {
                        "role": "assistant",
                        "content": "Las incidencias principales aparecen agrupadas por huella.",
                    },
                ],
            },
        }
    },
}

PARAMETER_DESCRIPTIONS = {
    "analysis_id": "UUID v4 canónico del análisis accesible para la sesión.",
    "baseline_id": "UUID v4 del análisis anterior usado como referencia.",
    "resource_id": "UUID del recurso privado al que pertenece la operación.",
    "page": "Página solicitada, empezando en 1.",
    "page_size": "Número máximo de elementos por página; entre 1 y 100.",
    "application": "Texto contenido en el nombre de la aplicación guardada, sin distinguir mayúsculas.",
    "format": "Formato efectivo detectado que debe coincidir exactamente.",
    "status": "Estado final del procesamiento a filtrar.",
    "created_from": "Límite inferior ISO 8601 con zona horaria, inclusivo.",
    "created_to": "Límite superior ISO 8601 con zona horaria, inclusivo.",
    "sort": "Orden de los resultados.",
    "severity": "Severidad concreta; solo WARN, ERROR o CRITICAL forman incidencias.",
    "exception_type": "Nombre exacto de la excepción, por ejemplo ValueError.",
    "search": "Texto a buscar dentro del nombre; vacío devuelve todos los recursos.",
    "force": (
        "false reutiliza un diagnóstico COMPLETED; true lo regenera explícitamente y puede "
        "generar coste."
    ),
}

RESPONSE_DESCRIPTIONS = {
    "200": "Operación completada. La respuesta se ajusta al esquema indicado.",
    "201": "Recurso creado correctamente; consulte Location cuando esté presente.",
    "204": "Operación completada sin cuerpo de respuesta.",
    "400": "La entrada no contiene datos útiles o la solicitud viola una regla de negocio.",
    "401": "Falta una sesión válida o las credenciales no son correctas.",
    "403": "El origen o el token CSRF no supera la validación.",
    "404": "El recurso no existe o no está visible para la cuenta actual.",
    "405": "Método HTTP no admitido para esta ruta.",
    "409": "Conflicto con el estado actual o con otro recurso existente.",
    "413": "El archivo o el cuerpo supera el límite configurado.",
    "415": "Extensión, formato o codificación no admitidos.",
    "422": "Falta un campo o un parámetro no supera sus restricciones.",
    "429": "Se superó el límite temporal de intentos; espere antes de repetir.",
    "500": "Fallo interno o de persistencia; use X-Request-ID para correlacionarlo.",
    "502": "El proveedor IA devolvió una respuesta que no supera la validación.",
    "503": "Una dependencia o el modo solicitado no están disponibles/configurados.",
    "504": "La operación IA superó el plazo total permitido.",
}

SCHEMA_DOCS: Mapping[str, dict[str, Any]] = {
    "ErrorResponse": {
        "description": "Respuesta homogénea para errores conocidos. No incluye contenido privado.",
        "example": {
            "error": {
                "code": "ANALYSIS_NOT_FOUND",
                "message": "No existe análisis con ese identificador.",
                "details": {},
                "request_id": "e4928db2-0fbd-4d4a-b4d8-8a6ffbb5cb2a",
            }
        },
    },
    "ErrorBody": {
        "description": "Detalle estable que permite presentar y correlacionar un error.",
        "properties": {
            "code": {
                "description": (
                    "Código de negocio estable para implementar tratamiento automático."
                )
            },
            "message": {
                "description": ("Mensaje seguro pensado para mostrarse a una persona usuaria.")
            },
            "details": {"description": "Metadatos no sensibles específicos del error."},
            "request_id": {"description": "UUID de correlación presente también en X-Request-ID."},
        },
    },
    "PaginationDTO": {
        "description": (
            "Metadatos de paginación compartidos por historial, incidencias y bibliotecas."
        ),
    },
    "FollowUpQuestionDTO": {
        "description": "Pregunta contextual con un historial efímero y acotado.",
        "properties": {
            "question": {
                "description": "Pregunta explícita sobre el diagnóstico, entre 1 y 1200 caracteres."
            },
            "history": {"description": "Hasta ocho turnos anteriores, en orden cronológico."},
        },
    },
    "RegistrationInput": {
        "description": "Datos mínimos para crear una cuenta local.",
        "properties": {
            "username": {
                "description": "Nombre ASCII de 3 a 64 caracteres; se normaliza a minúsculas."
            },
            "password": {
                "description": "Contraseña de 8 a 128 caracteres; nunca se devuelve en respuestas."
            },
        },
    },
    "CredentialsInput": {
        "properties": {
            "username": {"description": "Nombre de usuario normalizado a minúsculas."},
            "password": {"description": "Contraseña de la cuenta."},
        }
    },
    "PasswordInput": {
        "properties": {
            "current_password": {
                "description": ("Contraseña actual, necesaria para autorizar el cambio.")
            },
            "new_password": {"description": "Nueva contraseña de 8 a 128 caracteres."},
        }
    },
    "SessionDTO": {
        "description": "Estado de cuentas y de la sesión actual; no contiene la cookie de sesión.",
        "properties": {
            "enabled": {"description": "Indica si AUTH_ENABLED está activado."},
            "csrf_token": {
                "description": "Token que debe enviarse como X-CSRF-Token en escrituras."
            },
            "expires_at": {"description": "Caducidad de la sesión, en una fecha con zona horaria."},
        },
    },
    "ApplicationInput": {
        "description": "Nombre y descripción reutilizables dentro de una biblioteca privada.",
    },
    "ContextInput": {
        "description": "Contexto Markdown que se valida, sanea y guarda con límite de 20 KiB.",
        "properties": {
            "markdown": {
                "description": ("Texto Markdown UTF-8; nunca se renderiza como HTML por la API.")
            }
        },
    },
    "IssueGroupDTO": {
        "description": (
            "Grupo de eventos equivalentes identificado por una huella estable "
            "y con muestras saneadas."
        ),
        "properties": {
            "fingerprint": {"description": "Huella determinista para correlación entre consultas."},
            "occurrences": {"description": "Número total de eventos agrupados en la incidencia."},
            "samples": {"description": "Hasta tres muestras saneadas y acotadas del grupo."},
        },
    },
    "DiagnosisDTO": {
        "description": (
            "Diagnóstico IA validado y guardado; `cached` distingue reutilización "
            "de generación nueva."
        ),
        "properties": {
            "assessment": {
                "description": ("Conclusión sobre si la evidencia permitió una valoración.")
            },
            "limitations": {"description": "Límites explícitos del diagnóstico, no errores HTTP."},
            "cached": {
                "description": ("true cuando se reutilizó el resultado sin llamar al proveedor.")
            },
        },
    },
    "PreviewResponse": {
        "description": (
            "Resultado transitorio y saneado de una previsualización; "
            "no se ha persistido en SQLite."
        ),
    },
}


def _enrich_schema(schema: Any) -> None:
    if not isinstance(schema, dict):
        return
    for status, description in RESPONSE_DESCRIPTIONS.items():
        if status in schema.get("responses", {}):
            schema["responses"][status]["description"] = description


def configure_openapi(app: FastAPI, *, auth_enabled: bool) -> None:
    """Instala un generador OpenAPI descriptivo sin modificar el comportamiento HTTP."""

    def detailed_openapi() -> dict[str, Any]:
        if app.openapi_schema is not None:
            return app.openapi_schema

        spec = get_openapi(
            title=app.title,
            version=app.version,
            description=API_DESCRIPTION,
            routes=app.routes,
            tags=list(OPENAPI_TAGS),
            servers=[
                {
                    "url": "http://127.0.0.1:8000",
                    "description": "Servidor local predeterminado",
                }
            ],
        )

        components = spec.setdefault("components", {})
        security_schemes = components.setdefault("securitySchemes", {})
        security_schemes.update(
            {
                "SesionCookie": {
                    "type": "apiKey",
                    "in": "cookie",
                    "name": "loganalyzer_session",
                    "description": (
                        "Cookie HttpOnly creada al registrarse o iniciar sesión. Swagger la "
                        "conserva automáticamente en el navegador."
                    ),
                },
                "ProteccionCsrf": {
                    "type": "apiKey",
                    "in": "header",
                    "name": "X-CSRF-Token",
                    "description": (
                        "Valor `csrf_token` devuelto por la sesión. Solo es necesario en "
                        "escrituras cuando AUTH_ENABLED=true."
                    ),
                },
            }
        )

        for path, methods in spec.get("paths", {}).items():
            for method, operation in methods.items():
                if not isinstance(operation, dict):
                    continue
                documentation = OPERATION_DOCS.get((path, method))
                if documentation:
                    operation.update(documentation)
                    operation["tags"] = [documentation["tag"]]
                    operation.pop("tag", None)

                for parameter in operation.get("parameters", []):
                    description = PARAMETER_DESCRIPTIONS.get(parameter.get("name"))
                    if description:
                        parameter["description"] = description
                    if parameter.get("name") in {"page", "page_size"}:
                        parameter.setdefault("example", 1 if parameter["name"] == "page" else 20)

                request_examples = REQUEST_EXAMPLES.get((path, method))
                request_body = operation.get("requestBody")
                if request_examples and request_body:
                    media = request_body.get("content", {}).get("application/json")
                    if media is not None:
                        media["examples"] = request_examples

                for response in operation.get("responses", {}).values():
                    response.setdefault("headers", {}).setdefault(
                        "X-Request-ID",
                        {
                            "description": "Identificador UUID para correlación con los logs.",
                            "schema": {"type": "string", "format": "uuid"},
                        },
                    )
                _enrich_schema(operation)

                is_auth_public = path in {
                    "/api/v1/auth/session",
                    "/api/v1/auth/register",
                    "/api/v1/auth/login",
                }
                if auth_enabled and not is_auth_public:
                    requirements: list[dict[str, list[Any]]] = [{"SesionCookie": []}]
                    if method in {"post", "put", "delete"}:
                        requirements[0]["ProteccionCsrf"] = []
                    operation["security"] = requirements

        schemas = components.setdefault("schemas", {})
        for schema_name, enhancement in SCHEMA_DOCS.items():
            schema = schemas.get(schema_name)
            if not isinstance(schema, dict):
                continue
            for key, value in enhancement.items():
                if key != "properties":
                    schema[key] = value
            for property_name, property_docs in enhancement.get("properties", {}).items():
                properties = schema.setdefault("properties", {})
                if property_name in properties:
                    properties[property_name].update(property_docs)

        app.openapi_schema = spec
        return app.openapi_schema

    app.openapi = detailed_openapi  # type: ignore[method-assign]

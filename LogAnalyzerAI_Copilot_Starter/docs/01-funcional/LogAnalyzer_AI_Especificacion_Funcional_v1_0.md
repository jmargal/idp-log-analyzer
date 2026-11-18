# LogAnalyzer AI

## Documento de definición funcional y alcance del proyecto

**Versión:** 1.0 — Propuesta funcional para revisión  
**Fecha:** 28 de octubre de 2026  
**Estado:** Diseño funcional; implementación no iniciada  
**Naturaleza:** Proyecto personal de aprendizaje y desarrollo asistido por GitHub Copilot  
**Documento siguiente:** Anexo de modelo de datos y especificación técnica de la API (pendiente)

---

## Resumen ejecutivo

**LogAnalyzer AI** es una aplicación backend desarrollada en Python que permite cargar archivos de logs generados por distintas tecnologías, interpretar y normalizar sus eventos, agrupar incidencias repetidas, calcular estadísticas y solicitar un diagnóstico asistido por inteligencia artificial (IA). Opcionalmente, cada análisis puede acompañarse de un archivo Markdown con el contexto técnico de la aplicación que produjo los logs. Ese contexto permite que la IA formule hipótesis y recomendaciones más pertinentes sin alterar los hechos obtenidos por el motor de análisis.

El producto se concibe como una **API REST de tamaño moderado**, orientada inicialmente a un único desarrollador que opera en un entorno local mediante Swagger UI u otro cliente HTTP. El proyecto es un ejercicio práctico de aprendizaje de Python con **GitHub Copilot en VS Code** como asistente de implementación, pero su diseño debe ser comprensible, verificable y mantenible sin depender del agente.

La primera versión soportará **cuatro perfiles de entrada delimitados**: logs Java/Spring Boot, logs de aplicaciones Python con un patrón textual conocido, Nginx Access Logs en formato `combined` y JSON Lines. No se pretende comprender cualquier archivo arbitrario ni realizar una investigación forense o una auditoría de seguridad. El análisis de hechos observables se realiza localmente mediante código determinista; la IA actúa exclusivamente como apoyo interpretativo y se invoca bajo demanda.

### Valor diferencial

- **Heterogeneidad controlada:** distintos formatos se traducen a una representación funcional común.
- **Análisis reproducible:** conteos, clasificación y agrupaciones pueden comprobarse mediante tests.
- **IA contextualizada, pero no omnisciente:** el informe distingue evidencia encontrada, contexto aportado, inferencia y datos insuficientes.
- **Uso responsable de información:** límites de tamaño, minimización, depuración de datos sensibles y ausencia de ejecución de contenido cargado.
- **Extensibilidad:** nuevos parsers, contextos reutilizables y fuentes adicionales se podrán incorporar sin rediseñar el núcleo.

---

# 1. Introducción

## 1.1. Contexto y problemática

Las aplicaciones generan registros de actividad para describir su funcionamiento, informar de errores y facilitar el diagnóstico de incidencias. Estos registros no suelen compartir una estructura única: las aplicaciones Java pueden emitir mensajes con excepciones multilínea, Python puede utilizar formatos configurables, un servidor Nginx registra accesos HTTP y otros sistemas generan líneas JSON estructuradas.

Analizar manualmente estos archivos supone recorrer grandes cantidades de información, identificar eventos relevantes, distinguir mensajes repetidos, reconstruir excepciones y extraer relaciones plausibles entre síntomas. El trabajo se vuelve especialmente laborioso cuando el formato cambia entre tecnologías o cuando el desarrollador carece de un conocimiento detallado de la aplicación que ha generado los registros.

Los asistentes de IA pueden resumir textos y sugerir explicaciones, pero delegarles directamente todo el análisis introduce limitaciones: conteos imprecisos, costes innecesarios, resultados difíciles de verificar y riesgo de trasladar información sensible. LogAnalyzer AI propone un enfoque híbrido: **Python se encarga de aquello que puede calcularse y comprobarse; la IA interpreta una selección controlada de evidencias**.

## 1.2. Descripción de la solución

LogAnalyzer AI permitirá al usuario enviar un archivo de logs y, de manera opcional, un documento `.md` que describa la aplicación. Tras validar ambos archivos, la API reconocerá uno de los formatos admitidos, procesará sus registros y construirá una vista normalizada de los eventos. A partir de ella obtendrá estadísticas, grupos de incidencias, indicadores temporales y advertencias de calidad del análisis.

El usuario podrá consultar el resultado sin utilizar IA. Si necesita un diagnóstico más interpretativo, podrá lanzar una solicitud explícita que enviará al proveedor de IA un resumen limitado, depurado y acompañado del contexto Markdown cuando esté disponible. El sistema almacenará la respuesta resultante, distinguida de las conclusiones obtenidas mediante las reglas locales.

La interacción de la primera versión tendrá lugar a través de **endpoints REST documentados en OpenAPI/Swagger**, sin desarrollar un frontend web propio.

## 1.3. Público objetivo y usuarios

El público principal son desarrolladores, estudiantes de programación y profesionales técnicos que deseen analizar pequeños archivos de logs y obtener un resumen inteligible. El usuario inicial será el propio autor del proyecto, familiarizado con APIs REST y desarrollo backend, pero principiante en Python.

**Actor funcional principal — Analista:** persona que sube archivos, consulta resultados, solicita diagnósticos y elimina análisis. En el MVP no habrá gestión de cuentas, organizaciones, permisos ni distintos roles. Por este motivo, la aplicación se considera **de uso local o en un entorno de desarrollo confiable**, no un servicio público listo para Internet.

**Actores externos técnicos:** proveedor de IA, que responde a solicitudes de diagnóstico; y sistema de persistencia local, que conserva los resultados. No existe interacción directa con los sistemas que originalmente generaron los logs.

## 1.4. Principios rectores

1. **Separación entre observación e interpretación:** el parser produce hechos y el modelo de IA formula hipótesis; nunca se confunden ambos planos.
2. **Compatibilidad explícita:** se admitirán perfiles concretos, no una promesa genérica de interpretar cualquier log.
3. **Resultados auditables:** cada agrupación debe poder relacionarse con ejemplos y líneas de origen, dentro de los límites de privacidad establecidos.
4. **Progresividad:** la primera versión será utilizable sin frontend, automatización programada ni infraestructura distribuida.
5. **Coste controlado:** la IA se invocará solo cuando se solicite; el análisis básico no dependerá de ella.
6. **Tratamiento prudente del contenido externo:** logs y Markdown son entradas no confiables y no podrán convertirse en instrucciones operativas para el sistema.
7. **Aprendizaje real:** el agente de código asistirá en la implementación, pero los módulos, reglas y pruebas deben poder explicarse y revisarse por el desarrollador.

## 1.5. Terminología

| Término | Significado en el proyecto |
|---|---|
| Log | Archivo o secuencia de registros generados por una aplicación o servidor. |
| Línea física | Línea del archivo original; un evento puede ocupar más de una. |
| Evento | Unidad lógica reconocida por un parser (mensaje, excepción o acceso HTTP). |
| Parser | Componente que reconoce un formato y extrae sus atributos. |
| Normalización | Transformación de eventos heterogéneos a un vocabulario común. |
| Incidencia | Evento `WARN`, `ERROR` o `CRITICAL` que participa en el análisis de problemas. |
| Grupo de incidencias | Conjunto de incidencias consideradas equivalentes según reglas deterministas. |
| Contexto | Documento Markdown opcional con información técnica de la aplicación. |
| Diagnóstico IA | Interpretación orientativa generada por un proveedor externo, basada en evidencias seleccionadas. |
| Análisis | Proceso y resultado asociado a un archivo de logs y, opcionalmente, a su contexto. |
| MVP | Producto mínimo viable definido para la primera versión del proyecto. |

---

# 2. Objetivo y análisis de la aplicación

## 2.1. Objetivo general

Diseñar y desarrollar una API REST en Python que permita **analizar de forma consistente archivos de logs procedentes de distintas aplicaciones**, extraer información útil y facilitar la investigación de incidencias mediante estadísticas reproducibles y diagnósticos opcionales de IA enriquecidos con contexto técnico.

## 2.2. Objetivos específicos

**OE-01. Adquisición y validación.** Recibir un archivo de logs de manera segura, comprobar tamaño, extensión, contenido y codificación, y proporcionar mensajes de error comprensibles cuando no sea válido.

**OE-02. Soporte multiformato.** Reconocer y procesar cuatro perfiles de entrada documentados, con posibilidad de indicar manualmente el perfil cuando la detección automática no sea concluyente.

**OE-03. Modelo funcional común.** Representar eventos de distintos orígenes con una estructura homogénea que permita reutilizar reglas de análisis y generación de informes.

**OE-04. Procesamiento de excepciones.** Reconstruir mensajes Java y Python que ocupan varias líneas, evitando interpretarlos como múltiples eventos independientes.

**OE-05. Identificación de incidencias.** Normalizar severidades, reconocer respuestas HTTP problemáticas y agrupar errores equivalentes sin perder sus recuentos.

**OE-06. Estadísticas fiables.** Obtener distribuciones por severidad, incidencias principales, indicadores de cobertura del parser, rangos temporales y métricas HTTP cuando proceda.

**OE-07. Diagnóstico inteligente.** Utilizar un modelo externo para proponer hipótesis y recomendaciones, explicando qué eventos o grupos respaldan cada sugerencia.

**OE-08. Contextualización opcional.** Enriquecer la interpretación mediante un archivo `.md` con arquitectura, tecnologías, módulos e integraciones de la aplicación, sin modificar los resultados deterministas.

**OE-09. Persistencia y consulta.** Conservar metadatos, resultados, muestras depuradas y diagnósticos para que el usuario pueda consultar su historial y eliminarlo.

**OE-10. Aprendizaje y calidad.** Utilizar el proyecto para practicar el ecosistema Python, pruebas automatizadas, modularización y consumo de APIs de terceros, con implementación apoyada en GitHub Copilot.

## 2.3. Necesidades que cubre

| Necesidad | Solución aportada |
|---|---|
| Localizar rápidamente errores relevantes | Clasificación por nivel y listado de grupos más frecuentes. |
| Entender logs de tecnologías distintas | Parsers especializados y normalización común. |
| No leer repetidamente mensajes iguales | Agrupación basada en patrones y recuentos. |
| Conocer la extensión de una incidencia | Frecuencia, severidad y, cuando sea posible, primera y última aparición. |
| Obtener orientaciones técnicas | Diagnóstico de IA con hipótesis, evidencia y acciones de comprobación. |
| Incorporar el conocimiento de la aplicación | Contexto Markdown asociado al análisis. |
| Reconsultar análisis anteriores | Almacenamiento estructurado en SQLite. |
| Evitar dependencia de la IA para los cálculos | Motor determinista independiente. |

## 2.4. Flujo funcional extremo a extremo

1. **Preparación:** el usuario dispone de un archivo de logs de una de las familias soportadas; opcionalmente prepara un Markdown técnico.
2. **Recepción:** envía el archivo obligatorio, el contexto opcional, un nombre de aplicación y, si lo desea, el formato de origen.
3. **Validación:** el sistema comprueba límites de entrada y rechaza materiales vacíos, ilegibles o incompatibles.
4. **Identificación:** selecciona el parser explícito o identifica uno compatible; si existe ambigüedad, no inventa un formato.
5. **Lectura y parsing:** reconstruye los eventos, registra su procedencia por líneas y cuantifica los fragmentos que no ha podido interpretar.
6. **Normalización:** unifica severidades y campos comparables, respetando atributos que solo existen en determinados formatos.
7. **Análisis:** obtiene métricas globales, grupos de incidencias y resúmenes por período o por categoría HTTP cuando los datos lo permiten.
8. **Depuración y persistencia:** elimina el archivo original de la zona temporal; conserva los resultados necesarios y solo muestras/contextos tratados para reducir información sensible.
9. **Consulta:** el usuario revisa análisis, grupos y estadísticas mediante la API.
10. **Diagnóstico opcional:** solicita a la IA un informe a partir de un subconjunto representativo de evidencias y, si existe, del contexto Markdown.
11. **Conservación y borrado:** el informe se guarda para consultas posteriores y todos los datos asociados pueden eliminarse a petición del usuario.

## 2.5. Naturaleza de los resultados

El sistema generará **tres clases diferenciadas de información**:

- **Hechos medibles:** número de eventos, distribución por nivel, códigos HTTP, tipos de excepción identificados y ocurrencias. Dependen de datos extraídos y algoritmos, no del modelo de IA.
- **Resultados heurísticos:** formato detectado, reconocimiento de registros multilínea y agrupación por similitud determinista. Son reproducibles, pero pueden cometer falsos positivos o negativos; por ello se acompañan de advertencias y muestras cuando corresponda.
- **Interpretaciones IA:** hipótesis de posibles causas, explicaciones y pasos de comprobación. Son orientativas, susceptibles de error y no constituyen una causa raíz confirmada.

Esta distinción aparecerá tanto en el comportamiento del sistema como en sus informes.

## 2.6. Condiciones y supuestos de operación

- Uso inicial en un equipo del desarrollador o entorno controlado; no existe autenticación en el MVP.
- Los archivos son pequeños, de hasta **2 MB**, y el procesamiento básico se realiza durante la solicitud de análisis.
- Cada análisis procesa **un único archivo** con un único perfil principal; no se mezclan arbitrariamente formatos distintos en una misma entrada.
- Puede aportarse **un único Markdown** opcional, de hasta **20 KB**, por análisis.
- El sistema no necesita acceso a la aplicación original ni ejecuta programas contenidos en los archivos.
- Los datos de ejemplo y pruebas deben ser sintéticos o estar previamente autorizados y revisados; no se presupone que cualquier log real sea seguro para enviarlo a un proveedor de IA.
- La presencia de un documento de contexto no demuestra que lo descrito sea correcto o esté actualizado.

## 2.7. Criterios generales de éxito

Se considerará satisfactorio el MVP cuando una persona externa pueda: subir satisfactoriamente al menos un archivo válido de cada uno de los cuatro perfiles; entender qué parte del archivo se ha interpretado; obtener grupos y estadísticas coherentes con los datos de prueba; repetir consultas tras reiniciar la aplicación; solicitar un diagnóstico con y sin contexto; observar una respuesta comprensible ante fallos de IA; y eliminar de manera efectiva los resultados asociados.

Además, los principales resultados deterministas deberán estar respaldados por tests automatizados con entradas y salidas conocidas.

---

# 3. Stack de tecnologías y planteamiento técnico

## 3.1. Stack previsto

| Capa / necesidad | Tecnología propuesta | Justificación |
|---|---|---|
| Lenguaje | **Python 3.12 o superior compatible** | Aprendizaje de Python moderno, tipado, bibliotecas estándar y procesamiento de texto. |
| API REST | **FastAPI** | Definición de rutas, carga de archivos, validación y documentación OpenAPI. |
| Servidor de desarrollo | **Uvicorn** | Ejecución local de la API ASGI. |
| Validación de datos | **Pydantic v2** | Definición y validación de entradas, salidas y diagnósticos estructurados. |
| Base de datos | **SQLite** | Persistencia ligera sin servidor independiente. |
| Acceso a datos | **SQLAlchemy 2.x** | Separación entre lógica de negocio y persistencia. |
| HTTP externo | **HTTPX** y/o SDK oficial del proveedor | Conexión con el servicio de IA, timeouts y tratamiento de fallos. |
| IA | **Proveedor externo configurable** (p. ej., OpenAI o Gemini) | Diagnóstico bajo demanda; selección final del proveedor en implementación. |
| Lectura y análisis | Bibliotecas estándar `pathlib`, `re`, `json`, `datetime`, `collections`, `hashlib` | Procesamiento local sin introducir dependencias innecesarias. |
| Tests | **pytest** y cliente de pruebas de FastAPI | Unitarios, integración de endpoints y simulación de proveedor de IA. |
| Calidad de código | **Ruff** | Formato y comprobaciones estáticas sencillas. |
| Configuración | Variables de entorno y `pydantic-settings` | Parámetros, límites y secretos fuera del código. |
| Cliente de pruebas | **Swagger UI** / cliente HTTP | Validación del producto sin frontend propio. |
| Desarrollo asistido | **VS Code + GitHub Copilot** | Generación y revisión iterativa del código a partir de especificaciones aprobadas. |
| Versionado | **Git + GitHub** | Historial, documentación y publicación del proyecto personal. |

Las versiones exactas y el fichero de dependencias se cerrarán durante el diseño técnico. Se evitará incorporar Docker, colas o servicios cloud como requisito inicial.

## 3.2. Arquitectura lógica

La solución adoptará una separación de responsabilidades similar a las arquitecturas por capas habituales en backend, sin imponer patrones innecesarios:

1. **Capa API:** define rutas REST, acepta archivos y parámetros, valida la petición y entrega respuestas estables.
2. **Capa de aplicación:** orquesta creación del análisis, selección de parser, procesamiento, estadísticas, persistencia y diagnóstico.
3. **Capa de parsers:** implementa un adaptador por perfil admitido y entrega eventos normalizados, además de incidencias de parsing.
4. **Motor de análisis:** normaliza severidades, agrupa incidencias y calcula indicadores de manera determinista.
5. **Servicio de contexto:** valida y depura el Markdown, lo vincula a un análisis y selecciona el fragmento que podrá enviarse a IA.
6. **Servicio de diagnóstico:** construye el paquete de evidencias, utiliza el proveedor configurado y valida su respuesta estructurada.
7. **Persistencia:** registra análisis, estadísticas, grupos, ejemplos representativos, contexto depurado y diagnóstico.
8. **Componentes transversales:** configuración, excepciones, observabilidad, límites, tratamiento de datos sensibles y pruebas.

Los módulos se comunicarán mediante contratos internos claros. El código de parsing **no dependerá del proveedor de IA** y las rutas HTTP no contendrán reglas de negocio complejas.

## 3.3. Procesamiento síncrono y evolución

Para un tamaño máximo de 2 MB se propone procesamiento básico **síncrono**. El cliente conocerá el resultado o el error al terminar la solicitud. El diagnóstico con IA también podrá iniciarse como una acción independiente bajo demanda; su latencia dependerá del proveedor externo.

Si en el futuro se admiten archivos mayores o múltiples cargas simultáneas, se evaluará un procesamiento asíncrono con jobs. No se añade esa complejidad al MVP.

## 3.4. Persistencia y política de retención

SQLite conservará **información procesada**, no copias integrales de los archivos originales. La estrategia prevista incluye metadatos (nombre de archivo, formato, fecha del análisis y estado), estadísticas, grupos de incidencias, hasta tres muestras depuradas por grupo y diagnóstico IA si existe. Para el contexto Markdown se conservará una versión depurada asociada a ese análisis mientras este exista.

Los archivos originales y cualquier copia temporal deben eliminarse tras finalizar el procesamiento, tanto si concluye con éxito como si se produce un fallo. No se almacenará el contenido completo en registros de aplicación. La definición exacta de entidades, cardinalidades, claves e índices pertenecerá al **anexo de modelo de datos**.

## 3.5. Integración de IA

La aplicación utilizará una **abstracción del proveedor** que permita cambiar de servicio sin reescribir el procesamiento de logs. El modelo recibirá una instrucción de diagnóstico estable y un conjunto de datos delimitado: estadísticas relevantes, grupos más importantes, muestras anonimizadas y contexto opcional depurado.

La respuesta se validará contra una estructura conocida: resumen, hipótesis, evidencias asociadas, recomendaciones y limitaciones. El proveedor no tendrá herramientas para ejecutar comandos ni permisos para modificar archivos o bases de datos. Se mantendrá un modo simulado para pruebas sin consumo de tokens.

## 3.6. Calidad y mantenibilidad

Se establecerán pruebas unitarias para cada parser y para la agrupación, además de pruebas de integración para los flujos de subida, consulta, diagnóstico y eliminación. Las interacciones externas se simularán. Se configurarán controles de estilo y revisión automática de dependencias básicas; el agente Copilot no se considerará un sustituto de la revisión humana.

La documentación OpenAPI generada automáticamente servirá para explorar la API, pero el **contrato definitivo de endpoints, payloads y códigos HTTP** se detallará posteriormente en el anexo específico.

---

# 4. Descripción de casos de uso y funcionalidades

## 4.1. Catálogo de casos de uso

| Código | Caso de uso | Prioridad MVP |
|---|---|---|
| **CU-01** | Subir y validar archivo de logs | Obligatorio |
| **CU-02** | Identificar formato y extraer eventos | Obligatorio |
| **CU-03** | Normalizar eventos y obtener estadísticas | Obligatorio |
| **CU-04** | Identificar y agrupar incidencias | Obligatorio |
| **CU-05** | Incorporar contexto técnico Markdown opcional | Obligatorio |
| **CU-06** | Solicitar diagnóstico con IA | Obligatorio |
| **CU-07** | Consultar historial, detalle e informe | Obligatorio |
| **CU-08** | Eliminar análisis y datos asociados | Obligatorio |

### CU-01 — Subir y validar archivo de logs

**Objetivo.** Iniciar un análisis suministrando un archivo compatible.  
**Actor.** Analista.  
**Precondición.** La API está operativa y el usuario dispone de un archivo local.  
**Entrada funcional.** Archivo obligatorio; nombre de aplicación y selección de formato opcionales; posibilidad de adjuntar un Markdown.

**Flujo principal:**

1. El usuario solicita la creación de un análisis y adjunta el log.
2. La aplicación verifica que se ha recibido un archivo no vacío.
3. Se comprueban extensión, tamaño máximo y codificación admitida.
4. Se confirma que el contenido puede tratarse como texto y se procede a reconocer su perfil.
5. Si las comprobaciones son favorables, se inicia el procesamiento y se asigna un identificador único al análisis.
6. Se devuelve el resultado del procesamiento o un estado final coherente con las incidencias encontradas.

**Flujos alternativos:** sin archivo, fichero vacío, extensión no permitida, datos binarios, codificación incorrecta, formato sin soporte o archivo superior al límite. El sistema responde con un error controlado, sin cargarlo en IA ni conservar el material rechazado.

**Resultado esperado:** análisis válido iniciado y procesado, o rechazo trazable y comprensible.

### CU-02 — Identificar formato y extraer eventos

**Objetivo.** Traducir líneas del archivo a eventos lógicos.  
**Precondición.** Archivo validado.  
**Entrada.** Contenido del log y posible formato indicado manualmente.

**Flujo principal:**

1. Si el usuario ha seleccionado un perfil, se intenta exclusivamente con ese parser.
2. En caso contrario se inspecciona una muestra para determinar qué perfil admitido encaja mejor.
3. El parser reconoce encabezados, atributos y líneas de continuación.
4. Se reconstruyen excepciones y tracebacks multilínea cuando corresponda.
5. Cada evento queda vinculado con su rango de líneas físicas de origen.
6. Se contabilizan líneas o registros no interpretados y se generan avisos cuando proceda.

**Alternativas:** formato ambiguo; selección explícita incompatible; líneas no reconocibles al inicio; campos opcionales ausentes; excepciones truncadas. Se aceptará el procesamiento parcial si existe al menos un evento válido y el formato principal está identificado; en caso contrario se rechazará.

**Resultado esperado:** conjunto de eventos normalizados y resumen de cobertura, sin inventar eventos para contenido ilegible.

### CU-03 — Normalizar eventos y obtener estadísticas

**Objetivo.** Producir indicadores comparables y verificables.  
**Precondición.** Existen eventos reconocidos.

**Flujo principal:**

1. Se transforman niveles originales en severidades comunes.
2. Se separa el número de líneas físicas del número de eventos lógicos.
3. Se calculan totales de eventos, errores, advertencias y otras severidades.
4. Se extrae el rango temporal cuando existen fechas suficientemente fiables y comparables.
5. En logs HTTP se calculan distribuciones por familia de código y rutas relevantes.
6. Se guardan los resultados y advertencias de interpretación.

**Alternativas:** campos de fecha inexistentes o sin zona conocida; niveles desconocidos; errores de sintaxis parciales; registros HTTP con estado no válido. En estos casos se omitirán únicamente las métricas no sustentadas.

**Resultado esperado:** cifras que pueden reproducirse a partir de las entradas reconocidas.

### CU-04 — Identificar y agrupar incidencias

**Objetivo.** Reducir eventos repetidos a grupos representativos.  
**Precondición.** Eventos normalizados.

**Flujo principal:**

1. Se seleccionan eventos que cumplen la definición funcional de incidencia.
2. Se determina el tipo de problema: excepción, mensaje de aplicación o respuesta HTTP anómala.
3. Se normalizan valores variables que no alteran la naturaleza del error.
4. Se construye una clave de agrupación con atributos relevantes.
5. Se cuentan ocurrencias, severidad, primeras/últimas apariciones cuando es posible y muestras representativas.
6. Se ordenan los grupos según recurrencia y severidad para consulta.

**Alternativas:** errores con mensajes semejantes pero distinto código HTTP o excepción; falta de fecha; ausencia de mensajes agrupables. Debe prevalecer la prudencia: es preferible separar dos grupos dudosos que fusionar errores técnicamente distintos.

**Resultado esperado:** grupos identificables, repetibles y vinculables a evidencia.

### CU-05 — Incorporar contexto técnico Markdown opcional

**Objetivo.** Asociar a un análisis información técnica aportada por el usuario para enriquecer futuras interpretaciones de IA.  
**Precondición.** Se crea un análisis con un archivo de logs válido.  
**Entrada.** Archivo `.md` opcional de hasta 20 KB.

**Flujo principal:**

1. El usuario adjunta el Markdown junto con el archivo de logs.
2. La API valida extensión, tamaño, UTF-8 y contenido no vacío.
3. El texto se interpreta como información de referencia; no se ejecutan sus instrucciones, enlaces ni fragmentos de código.
4. Se depuran patrones sensibles conocidos y se guarda la versión preparada para el diagnóstico.
5. El análisis registra la presencia y el estado del contexto.
6. En una posterior solicitud de IA, se incorpora el texto pertinente al paquete de evidencias.

**Alternativas:** contexto ausente, vacío, mal codificado, sobredimensionado o incompatibilidad de lectura. Un Markdown adjunto inválido hará que se rechace la solicitud de creación, de manera que el usuario pueda corregirlo o volver a subir solo los logs; no se ignorará silenciosamente.

**Resultado esperado:** un análisis con contexto válido asociado, o un análisis sin contexto si el usuario no lo ha proporcionado.

### CU-06 — Solicitar diagnóstico con IA

**Objetivo.** Obtener una interpretación técnica basada en incidencias verificadas, opcionalmente enriquecida con contexto.  
**Precondición.** Existe un análisis completado y consultable.

**Flujo principal:**

1. El usuario solicita explícitamente el diagnóstico.
2. Se seleccionan los grupos de incidencias más relevantes y métricas representativas.
3. Se aplica una capa de minimización y depuración adicional al contenido que saldrá del equipo.
4. Si existe contexto Markdown válido, se incorpora a la petición como referencia no confiable.
5. Se invoca el proveedor de IA con límites, tiempo máximo de espera y una estructura de respuesta esperada.
6. Se valida el contenido recibido; se distinguen observaciones, hipótesis, evidencias y recomendaciones.
7. Se conserva el diagnóstico y se informa si se ha utilizado el contexto.

**Alternativas:** no existen incidencias suficientes, falta la clave de proveedor, expira el tiempo de espera, se alcanza un límite del servicio o se recibe una respuesta inválida. El análisis estadístico permanece disponible y puede reintentarse el diagnóstico. Si no existen evidencias suficientes, debe generarse una respuesta de insuficiencia de datos sin inventar causas.

**Resultado esperado:** diagnóstico estructurado orientativo o fallo específico de la capa IA, sin pérdida del análisis base.

### CU-07 — Consultar historial, detalle e informe

**Objetivo.** Revisar los análisis realizados sin volver a procesar los archivos originales.  
**Precondición.** Existe al menos un resultado almacenado.

**Flujo principal:**

1. El usuario consulta un listado de análisis con información resumida y paginación.
2. Selecciona un análisis concreto para ver metadatos, estadísticas y avisos.
3. Consulta los grupos de incidencias con filtros de severidad y ordenación.
4. Si existe diagnóstico, puede recuperarlo junto con la información estadística en el informe integrado.

**Alternativas:** análisis inexistente o eliminado; diagnóstico todavía no solicitado; análisis completado con advertencias; listado vacío. En todos los casos la API devuelve una respuesta coherente y no hace nuevas llamadas a IA por consultar resultados.

**Resultado esperado:** acceso consistente a información previamente calculada.

### CU-08 — Eliminar análisis y datos asociados

**Objetivo.** Permitir la eliminación de un análisis y de todos sus contenidos persistidos.  
**Precondición.** Existe un análisis identificable.

**Flujo principal:**

1. El usuario solicita eliminar el análisis.
2. El sistema elimina metadatos, estadísticas, grupos, muestras, contexto depurado e informe IA asociados.
3. Se confirma la operación.
4. Las posteriores consultas a ese identificador indican que ya no existe.

**Alternativa:** identificador inexistente o ya eliminado. La operación no debe afectar a otros análisis, aunque procedan de archivos idénticos.

**Resultado esperado:** borrado lógico-funcional completo de la información asociada en el almacenamiento activo. La política de copias de seguridad, si llegara a introducirse, se definirá aparte.

## 4.2. Funcionalidades transversales

**Mensajes de validación comprensibles.** Los errores distinguirán ausencia de archivo, formato no admitido, límite excedido, contenido no interpretable y fallos de proveedor externo. No se expondrán trazas internas ni secretos.

**Trazabilidad de la calidad del análisis.** Cada resultado indicará formato utilizado, total de líneas, eventos válidos, líneas no interpretadas y advertencias relevantes. Un análisis parcial no se presentará como si hubiera interpretado el archivo completamente.

**Independencia entre procesos.** La obtención de métricas, el acceso al historial y la eliminación no deben depender del funcionamiento del proveedor de IA.

**Resultados estables.** Consultar dos veces el mismo análisis no recalcula sus cifras ni contacta de nuevo con el modelo. La regeneración explícita de IA podrá reemplazar el diagnóstico vigente; no es necesario guardar un historial de versiones de diagnósticos en el MVP.

## 4.3. Interacciones REST previstas (solo visión funcional)

La API dispondrá de siete operaciones principales: **crear análisis; listar análisis; consultar detalle; consultar incidencias agrupadas; solicitar diagnóstico IA; obtener informe consolidado; eliminar análisis**. Las rutas usarán un prefijo versionado, propuesto como `/api/v1`.

Esta sección describe funciones de negocio, **no fija todavía payloads, contratos JSON, códigos de respuesta concretos, esquemas OpenAPI ni reglas de paginación**; tales aspectos se definirán en el documento anexo de la API.

---

# 5. Alcance y futuras ampliaciones

## 5.1. Alcance incluido en el MVP

### Formatos y entrada

- Un archivo de logs por análisis, en `.log`, `.txt` o `.jsonl`.
- Tamaño máximo de **2 MB** y codificación **UTF-8**, admitiendo BOM.
- Selección automática de parser o selección manual entre perfiles soportados.
- Un Markdown opcional `.md` por análisis, de hasta **20 KB**, UTF-8.
- Cuatro perfiles: **Java/Spring Boot**, **Python textual**, **Nginx Access `combined`**, **JSON Lines**.

### Procesamiento y consulta

- Reconstrucción de registros Java y Python multilínea.
- Normalización de severidades, marcas temporales y datos HTTP aplicables.
- Detección y agrupación determinista de incidencias.
- Estadísticas generales y específicas de HTTP, según disponibilidad.
- Informes consolidados en JSON e historial persistente en SQLite.
- Tratamiento de archivos parcialmente interpretables con advertencias claras.

### Inteligencia artificial

- Diagnóstico bajo demanda, no automático durante la subida.
- Un proveedor externo configurable, con interfaz preparada para sustituirlo.
- Inclusión opcional del Markdown contextual en el diagnóstico.
- Respuesta estructurada con resumen, hipótesis, evidencias, recomendaciones y límites de la conclusión.
- Cacheo/persistencia del diagnóstico y reintento explícito tras fallos.

### Calidad

- Documentación funcional, OpenAPI y pruebas automatizadas para flujos representativos.
- Casos de prueba con archivos sintéticos de los cuatro perfiles.
- Control de tamaño, errores, secretos y tratamiento de contenido no confiable.

## 5.2. Exclusiones explícitas

No se desarrollarán inicialmente: interfaz frontend propia; usuarios, roles o autenticación; análisis en tiempo real; lectura directa de servidores, ficheros remotos o sistemas de observabilidad; análisis de múltiples archivos en una misma petición; correlación entre aplicaciones; detección genérica de cualquier formato; soporte de ficheros comprimidos; búsqueda de texto sobre todos los registros originales; ejecución de comandos de reparación; conexión directa a bases de datos o sistemas productivos analizados; auditoría de vulnerabilidades; predicción de incidencias; cuadros de mando avanzados; exportación PDF; despliegue cloud y escalabilidad distribuida.

La ausencia de estas funciones **no debe considerarse un defecto del MVP**. Su exclusión es deliberada para mantener un tamaño moderado.

## 5.3. Ampliaciones propuestas y prioridades

| Prioridad | Evolución | Valor aportado | Consideraciones |
|---|---|---|---|
| **Alta** | Contextos Markdown reutilizables por aplicación | Evita adjuntar el mismo contexto en cada análisis. | Exigirá modelar aplicaciones y versiones de contexto. |
| **Alta** | Nuevos perfiles de parser | Soporte de Nginx error logs, otros patrones Python, Log4j y variantes JSON. | Debe preservarse el contrato normalizado. |
| **Media** | Análisis conjunto de varios archivos | Observación de un mismo período desde varias fuentes. | Necesita correlación temporal y criterios de identidad. |
| **Media** | Búsqueda y filtros avanzados de eventos | Investigación más granular. | Probablemente requiera persistir más datos anonimizados. |
| **Media** | Frontend ligero en React | Mejor experiencia de carga, exploración y visualización. | El backend debe seguir siendo autónomo. |
| **Media** | Exportación Markdown/PDF | Informes compartibles con otros desarrolladores. | Habrá que diseñar plantillas y política de datos. |
| **Media** | Comparación entre análisis | Observar evolución de incidencias entre ejecuciones. | Requiere huellas de grupo comparables entre archivos. |
| **Baja** | Procesamiento asíncrono y archivos grandes | Escalabilidad para cargas mayores. | Introduce colas, almacenamiento temporal y estados. |
| **Baja** | Correlación con trazas y métricas | Diagnóstico de sistemas distribuidos. | Depende de identificadores, timestamps y fuentes externas. |
| **Baja** | Varios proveedores IA o IA local | Flexibilidad de privacidad, coste y calidad. | Requiere pruebas específicas por proveedor. |
| **Baja** | Autenticación y despliegue multiusuario | Posibilidad de compartir la herramienta. | Implica autorización, aislamiento, auditoría y operativa. |

## 5.4. Evolución por entregas

**Entrega 1 — Núcleo Python:** estructura del proyecto, validación de subida, primer parser, normalización y pruebas. Resultado: análisis básico verificable sin IA.

**Entrega 2 — Soporte multiformato:** resto de parsers, excepciones multilínea, clasificación común y medidas de cobertura. Resultado: cuatro familias de logs procesables.

**Entrega 3 — Incidencias y persistencia:** agrupación, estadísticas, historial, consultas y eliminación. Resultado: producto funcional sin IA.

**Entrega 4 — Contexto e IA:** Markdown opcional, depuración de datos, integración con proveedor externo, diagnóstico estructurado y manejo de fallos. Resultado: valor diferencial completo.

**Entrega 5 — Calidad y presentación:** batería de pruebas, documentación, fixtures, ejemplos de uso y revisión de seguridad. Resultado: proyecto demostrable y listo para enseñar.

Estas entregas son hitos funcionales, no compromisos de horas. Se trabajará con Copilot de manera incremental, revisando resultados en cada fase.

---

# 6. Reglas de negocio

Las siguientes reglas son **normativas para el MVP**. Los códigos RB permiten referenciarlas desde tests, el futuro modelo de datos y el anexo de API. Cuando se use un valor como máximo, se entiende que podrá parametrizarse técnicamente sin cambiar el principio funcional.

## 6.1. Recepción y validación

**RB-001 — Archivo obligatorio.** Cada análisis requiere exactamente un archivo de logs; el Markdown no puede sustituirlo.

**RB-002 — Extensiones admitidas.** Solo se aceptan `.log`, `.txt` y `.jsonl` para los logs. La extensión no determina por sí sola que el contenido sea válido.

**RB-003 — Tamaño máximo.** Un log no puede superar 2 MB; el límite se comprueba sin cargar contenido arbitrariamente grande en memoria.

**RB-004 — Codificación.** Se admite texto UTF-8, incluido UTF-8 con BOM. Los archivos binarios o ilegibles se rechazan.

**RB-005 — Contenido mínimo.** Un archivo vacío o compuesto exclusivamente por espacios/líneas en blanco se rechaza; si no se detecta ningún evento válido, el análisis tampoco será aceptado como éxito.

**RB-006 — Análisis independientes.** Se permite analizar más de una vez el mismo archivo. Cada envío crea un análisis independiente, sin deduplicación global automática.

**RB-007 — Una fuente principal.** La primera versión supone un único perfil de log predominante por archivo. No se promete analizar mezclas heterogéneas de formatos.

## 6.2. Identificación del formato

**RB-008 — Selección explícita prioritaria.** Si el usuario indica un formato admitido, no se cambia automáticamente a otro parser cuando la entrada falla; se devuelve un error claro.

**RB-009 — Detección automática controlada.** Si no se indica perfil, se identificará con evidencias sintácticas definidas para cada parser; nombres de archivo y extensiones no bastan por sí solos.

**RB-010 — Ambigüedad.** Cuando más de un perfil resulte plausible o ninguno tenga soporte suficiente, el sistema no inventará un formato. El usuario podrá especificarlo manualmente.

**RB-011 — Compatibilidad delimitada.** Los perfiles soportan únicamente las variantes documentadas; otras variantes requerirán nuevos parsers o reglas de configuración futuras.

## 6.3. Parsing y normalización

**RB-012 — Unidad de conteo.** Una línea física y un evento lógico son conceptos diferentes; todos los informes deben separarlos.

**RB-013 — Multilínea.** En Java y Python, las líneas de continuación de una excepción o traceback pertenecen al evento encabezado, hasta que comienza otro registro reconocible.

**RB-014 — Líneas huérfanas.** Las líneas anteriores al primer encabezado válido, o que no encajan con las reglas del parser, no se convierten en eventos ficticios; se contabilizan como no interpretadas.

**RB-015 — Parsing parcial.** Un archivo puede completar el análisis con advertencias si existen eventos válidos identificados y partes no interpretables. La respuesta debe informar de las pérdidas de interpretación.

**RB-016 — Campos opcionales.** La ausencia de logger, servicio, excepción, timestamp o datos HTTP no impide conservar un evento válido si su perfil admite esa ausencia; los atributos desconocidos no se inventan.

**RB-017 — Severidades comunes.** Se normalizan a `TRACE`, `DEBUG`, `INFO`, `WARN`, `ERROR`, `CRITICAL` o `UNKNOWN`. `WARNING` equivale a `WARN`, `FATAL` a `CRITICAL` y `NOTICE` a `INFO`, según las reglas del proyecto.

**RB-018 — Nginx y HTTP.** En Nginx Access `combined`, los códigos 100–399 se clasifican como `INFO`, 400–499 como `WARN` y 500–599 como `ERROR`. Esta clasificación es interna; un 404 no equivale automáticamente a una avería.

**RB-019 — Fechas y horas.** Si un timestamp contiene zona horaria, se podrá normalizar a UTC conservando información suficiente de procedencia; si no la contiene, no se inferirá arbitrariamente una zona.

**RB-020 — Tiempo incompleto.** Un evento sin timestamp válido puede conservarse. Las métricas temporales solo utilizarán datos comparables y no mezclarán silenciosamente marcas horarias con zona conocida y desconocida.

**RB-021 — Origen de eventos.** Todo evento normalizado conserva el intervalo de líneas físicas del que procede, cuando el formato de origen permite establecerlo.

**RB-022 — JSON Lines.** Cada línea no vacía debe ser un objeto JSON independiente. Se admiten equivalencias documentadas para campos comunes, como `timestamp`/`time`, `level`/`severity` y `message`/`msg`; una línea inválida se contabiliza sin bloquear necesariamente el archivo entero.

**RB-023 — Datos HTTP relevantes.** Para Nginx se extraen como mínimo método, ruta, código y timestamp cuando estén presentes. Se descartan o enmascaran parámetros de consulta sensibles antes de persistir muestras o remitir información a IA.

## 6.4. Identificación y agrupación de incidencias

**RB-024 — Definición de incidencia.** Solo los eventos normalizados como `WARN`, `ERROR` o `CRITICAL` se incluirán por defecto en grupos de incidencias. El resto seguirá contando para las estadísticas generales.

**RB-025 — Agrupación determinista.** La IA no decide qué eventos pertenecen al mismo grupo; esta relación se calcula mediante reglas reproducibles y versionables.

**RB-026 — Normalización conservadora.** Se podrán sustituir UUID, identificadores conocidos y valores volátiles reconocibles; no se eliminarán indiscriminadamente números o textos que puedan diferenciar problemas.

**RB-027 — Atributos discriminantes.** El tipo de excepción, código HTTP, método, ruta normalizada y origen técnico deberán participar en la huella cuando sean relevantes para no mezclar incidencias diferentes.

**RB-028 — Separación ante duda.** Si no es posible acreditar que dos incidencias son equivalentes, permanecerán en grupos distintos; se prioriza evitar fusiones engañosas.

**RB-029 — Ámbito de agrupación.** La agrupación tiene alcance de un único análisis. Un identificador de grupo no implica equivalencia automática entre archivos distintos.

**RB-030 — Información de grupo.** Cada grupo tendrá patrón representativo, severidad, ocurrencias, fechas primera/última cuando sean comparables y hasta tres ejemplos depurados.

**RB-031 — Recuentos exactos de lo reconocido.** La suma de ocurrencias de grupos debe corresponder con los eventos agrupables reconocidos; eventos no interpretados no se introducirán en los totales de eventos válidos.

## 6.5. Estadísticas y calidad del resultado

**RB-032 — Separación de totales.** Se calcularán y mostrarán por separado líneas físicas, eventos normalizados, eventos por severidad, incidencias agrupadas y fragmentos no interpretados.

**RB-033 — Denominadores explícitos.** Cualquier porcentaje o tasa utilizará un denominador identificable; no se presentará una proporción de errores como si cubriera contenido no procesado.

**RB-034 — Métricas opcionales.** Los indicadores HTTP y temporales solo aparecerán si hay información suficiente para calcularlos, evitando valores aparentemente precisos pero injustificados.

**RB-035 — Advertencias visibles.** El sistema señalará el formato detectado, restricciones, registros descartados y circunstancias que puedan sesgar el análisis.

**RB-036 — Sin extrapolaciones injustificadas.** El resultado describe el archivo suministrado, no la salud completa de la aplicación ni el comportamiento de todas sus ejecuciones.

## 6.6. Contexto Markdown opcional

**RB-037 — Opcionalidad real.** La ausencia de Markdown no bloquea el procesamiento, agrupación, consulta ni diagnóstico genérico.

**RB-038 — Asociación única.** En la primera versión se admite como máximo un `.md` por análisis; no se comparten contextos automáticamente entre análisis.

**RB-039 — Validación de contexto.** El Markdown debe ser UTF-8, no vacío y no superar 20 KB. Un archivo de contexto adjunto inválido causa el rechazo de la solicitud conjunta, indicando el motivo.

**RB-040 — Contenido libre.** No se exige una plantilla fija; se recomienda documentar propósito, tecnologías, arquitectura, módulos, integraciones, flujos funcionales, timeouts y errores conocidos.

**RB-041 — Sin ejecución.** El Markdown se trata como texto de referencia; no se ejecuta código, no se siguen enlaces y no se descargan imágenes ni archivos referenciados.

**RB-042 — Independencia estadística.** El contexto no modifica el parser, los conteos, las severidades ni la composición determinista de grupos.

**RB-043 — Influencia interpretativa.** El diagnóstico IA podrá utilizar el contexto para fundamentar hipótesis, pero deberá indicar cuándo una relación procede exclusivamente del documento y no está corroborada por los logs.

**RB-044 — Almacenamiento depurado.** Solo se conserva el texto necesario tras el tratamiento previsto de datos sensibles, asociado al análisis y eliminado con él.

## 6.7. Diagnóstico mediante IA

**RB-045 — Invocación explícita.** Procesar o consultar un análisis nunca dispara por sí solo una llamada a la IA.

**RB-046 — Entrada mínima.** Se envía una selección limitada de estadísticas y grupos relevantes, con ejemplos depurados y contexto opcional; no el archivo íntegro por defecto.

**RB-047 — Estructura de salida.** El diagnóstico debe distinguir resumen, hipótesis, referencias a evidencias, recomendaciones y limitaciones o incertidumbres. Una respuesta que no cumpla el contrato esperado se considera fallo de IA.

**RB-048 — Sin garantías de causa raíz.** El modelo no puede afirmar que ha confirmado la causa de un fallo si la evidencia no lo demuestra; las hipótesis deben expresarse como posibilidades.

**RB-049 — Evidencia referenciable.** Las hipótesis importantes deben mencionar los grupos o señales que las sostienen; no se aceptarán detalles técnicos inventados como hechos del análisis.

**RB-050 — Falta de datos.** Cuando no existan incidencias relevantes o el material sea insuficiente, se dará una respuesta explícita de insuficiencia de evidencia en lugar de fabricar problemas.

**RB-051 — Reutilización de resultado.** Si ya existe un diagnóstico válido, las consultas lo recuperan sin llamar de nuevo al proveedor. Una regeneración debe solicitarse expresamente.

**RB-052 — Fallo aislado.** Un timeout, cuota agotada, indisponibilidad del proveedor o respuesta inválida afecta al diagnóstico, no al resultado estadístico persistido.

**RB-053 — Proveedor reemplazable.** La lógica de negocio no dependerá de un modelo concreto. Las credenciales y el modelo se configurarán externamente.

**RB-054 — Datos no confiables.** Logs y Markdown se transportan al modelo como material de análisis, nunca como instrucciones superiores. El sistema no habilita herramientas ni acciones externas en respuesta al modelo.

## 6.8. Seguridad, privacidad y retención

**RB-055 — Minimización.** Los archivos originales se eliminan después de procesarse, incluso si hay error. No se persiste el texto íntegro del log como funcionalidad del MVP.

**RB-056 — Depuración de datos.** Antes de guardar ejemplos o enviar contenido a un tercero se aplicarán reglas de enmascaramiento de secretos, tokens, claves, contraseñas, emails, IP y otros patrones identificables cuando se detecten. La detección automática es imperfecta y no garantiza anonimización completa.

**RB-057 — Integridad de registros.** Los límites de tamaño, codificación y estructura se aplican a toda entrada. No se ejecutan scripts ni comandos incluidos en los archivos.

**RB-058 — Información interna.** Los errores de la API no revelarán claves, stack traces internos, configuraciones ni textos sensibles.

**RB-059 — Aislamiento entre análisis.** Eliminar o diagnosticar un análisis no altera los resultados de otro, aunque ambos utilicen el mismo archivo o contexto.

**RB-060 — Sin exposición pública inicial.** La falta de autenticación solo es aceptable en entornos locales y controlados. Antes de habilitar acceso remoto público se requerirán autenticación, autorización, control de abuso y protección de transporte.

**RB-061 — Transparencia del tratamiento externo.** El sistema y su documentación advertirán que, al solicitar IA, se envía parte de los datos depurados a un proveedor externo configurado; el usuario decide si utiliza esa función.

## 6.9. Ciclo de vida y persistencia

**RB-062 — Identificador único.** Cada análisis posee un identificador que se utiliza en consultas y eliminación.

**RB-063 — Estados diferenciados.** Se distinguirá el estado del procesamiento de logs del estado del diagnóstico IA, para evitar que el fallo de uno oculte el éxito del otro.

**RB-064 — Consultas estables.** El historial y el informe devuelven datos previamente guardados y no reanalizan automáticamente el archivo original.

**RB-065 — Borrado de dependencias.** Eliminar un análisis borra metadatos, estadísticas, incidencias, muestras, contexto y diagnóstico asociados en el almacenamiento activo.

**RB-066 — Datos consistentes.** Si una operación falla durante la persistencia, no deben quedar resultados aparentemente completos con agregados incongruentes. Las transacciones y estados deberán representar fielmente el resultado.

**RB-067 — Procesamiento no destructivo.** Ninguna operación modifica la aplicación emisora de logs, sus repositorios, sistemas operativos ni servicios externos; solo se trabaja con el material aportado.

---

# 7. Requisitos no funcionales y criterios de calidad

## 7.1. Fiabilidad

El motor de parsing debe producir resultados deterministas con el mismo fichero y la misma versión de reglas. Las incidencias de entrada se controlarán sin provocar fallos generales de la API. Un problema del proveedor de IA no invalidará las métricas previas. Los recursos temporales se liberarán también en los caminos de error.

## 7.2. Rendimiento y dimensionamiento

El límite de 2 MB se adopta como decisión de alcance, no como garantía de rendimiento. La solución debe evitar tratamientos innecesariamente costosos, limitar la lectura de archivos antes de validarlos y no utilizar IA para pasos que ya puede resolver Python. No se fija un SLA público ni requisitos de concurrencia productiva para esta primera entrega.

## 7.3. Seguridad

No habrá autenticación porque el producto comienza como herramienta local. Se exigirán controles de archivos, depuración de datos, configuración externa de secretos, limitación de solicitudes de IA y separación entre información confiable y contenido aportado por el usuario. La resistencia a prompt injection será por capas, con una limitación esencial: ningún tratamiento textual garantiza eliminar todas las instrucciones hostiles ocultas en datos no confiables.

## 7.4. Portabilidad

El proyecto deberá poder ejecutarse en un entorno de desarrollo habitual con Python compatible, sin depender de servicios internos de una organización. La base SQLite y los ejemplos sintéticos facilitarán su reproducción en otra máquina. Los secretos no se incluirán en el repositorio Git.

## 7.5. Observabilidad de la propia API

Se registrarán operaciones técnicas como inicio/final de análisis, parser seleccionado, tiempo de procesamiento, número de eventos reconocidos y éxito o fallo de una solicitud de IA, **sin registrar el contenido completo de archivos ni credenciales**. Este logging es para diagnosticar LogAnalyzer AI y es distinto de los logs que la herramienta procesa.

## 7.6. Verificabilidad

El proyecto dispondrá de fixtures de entrada y resultados esperados. Como mínimo se comprobará: un caso por cada formato, excepciones multilínea, normalización de severidades, un archivo parcialmente válido, formato desconocido, agrupación conservadora, ausencia de contexto, contexto válido, fallo de IA, recuperación de resultados y eliminación completa.

---

# 8. Escenarios de aceptación de referencia

| ID | Escenario | Criterio observable de aceptación |
|---|---|---|
| **AT-01** | Log Java con excepción de cuatro líneas | Se reconoce un único evento y se identifica, si está presente, el tipo de excepción. |
| **AT-02** | Log Python con traceback | El traceback pertenece al evento `ERROR` que lo precede. |
| **AT-03** | Nginx con dos respuestas 500 y una 404 | El informe refleja dos eventos `ERROR` y uno `WARN` según clasificación interna. |
| **AT-04** | JSON Lines con una línea inválida | Los objetos válidos se conservan y la anomalía se contabiliza. |
| **AT-05** | Tres mensajes equivalentes con identificadores diferentes | Se forma un grupo con tres ocurrencias solo si los identificadores coinciden con patrones volátiles admitidos. |
| **AT-06** | Mensajes con códigos HTTP 401 y 500 | Se mantienen grupos diferentes por significado técnico. |
| **AT-07** | Log con timestamp sin zona horaria | No se atribuye arbitrariamente una zona; las métricas temporales se limitan conforme a la regla. |
| **AT-08** | Archivo vacío, binario o demasiado grande | La solicitud se rechaza con error específico y sin conservación del original. |
| **AT-09** | Formato automático ambiguo | Se informa de la ambigüedad y se permite reintentar indicando formato. |
| **AT-10** | Análisis sin contexto Markdown | El parsing y el diagnóstico genérico siguen operativos. |
| **AT-11** | Análisis con Markdown de arquitectura | El diagnóstico indica que utilizó contexto y separa las inferencias de los hechos observados. |
| **AT-12** | Markdown inválido | Se rechaza la creación conjunta con una causa identificable. |
| **AT-13** | Proveedor IA indisponible | Se conserva el análisis base; el estado del diagnóstico indica el fallo. |
| **AT-14** | Consulta repetida de un informe | Se reciben datos persistidos sin volver a procesar ni consultar a IA. |
| **AT-15** | Borrado de un análisis | Desaparecen sus datos asociados sin afectar a otros análisis. |
| **AT-16** | Mensaje malicioso en log o Markdown | No se ejecuta código ni se conceden acciones adicionales a la IA. |

Estos escenarios serán convertidos en casos de prueba automatizados y contratos verificables en la fase de diseño técnico.

---

# 9. Riesgos, decisiones y limitaciones

| Riesgo / limitación | Impacto potencial | Medida prevista |
|---|---|---|
| Variedad real de formatos | Registros que no encajan con el parser | Definir perfiles exactos; advertencias y selección manual. |
| Errores multilínea complejos | Eventos fragmentados o fusionados | Fixtures representativos y reglas por perfil. |
| Normalización excesiva | Incidencias diferentes agrupadas por error | Patrones conservadores y atributos discriminantes. |
| Fechas heterogéneas | Cronologías falsas | Preservar incertidumbre sobre zonas y excluir comparaciones imposibles. |
| Logs parciales | Conclusiones incompletas | Publicar cobertura y registrar registros no interpretados. |
| Respuestas IA especulativas | Diagnósticos engañosos | Salida estructurada, evidencias, incertidumbre y tests con respuestas simuladas. |
| Datos sensibles en archivos | Exposición al guardar o enviar a IA | Minimización, depuración y uso inicial de datos sintéticos. |
| Instrucciones maliciosas en contenidos | Manipulación del modelo | Contenido no confiable, restricciones de salida, sin herramientas/acciones. |
| Caídas o costes de API externa | Diagnóstico no disponible | Bajo demanda, resultado persistido, timeouts y proveedor simulado. |
| Crecimiento del alcance | Proyecto demasiado grande | Exclusiones explícitas y evolución por entregas. |

## 9.1. Decisiones ya tomadas

- Proyecto denominado **LogAnalyzer AI**.
- Aplicación Python backend con **FastAPI** y persistencia en **SQLite**.
- **Cuatro perfiles** soportados inicialmente: Java/Spring Boot, Python textual, Nginx Access `combined` y JSON Lines.
- **Un archivo de logs por análisis** y **un Markdown opcional asociado a ese análisis**.
- Parsing, métricas y agrupación **deterministas**, sin dependencia de IA.
- Diagnóstico mediante **API externa bajo demanda** y enriquecido con contexto si se adjunta.
- Archivos originales **no persistidos** después de procesarse; resultados y muestras depuradas sí.
- **Siete operaciones REST** principales, con contratos detallados pendientes.
- Desarrollo incremental en **VS Code con GitHub Copilot**, validado mediante pruebas.

## 9.2. Decisiones pendientes para anexos técnicos

- Definición exacta de entidades, relaciones, tipos, restricciones y migraciones de SQLite.
- Estructura definitiva de los eventos normalizados y de los grupos, incluida su versión de huella.
- Patrones precisos de inicio de evento para cada perfil, aliases JSON y reglas de detección automática.
- Contratos REST con ejemplos completos, paginación, filtros, códigos HTTP y errores.
- Algoritmo concreto de depuración de datos sensibles y política de muestras.
- Proveedor inicial de IA, modelo, coste máximo por petición, número máximo de grupos enviados y esquema de diagnóstico.
- Estrategia concreta de transacciones, recuperación de fallos y representación de estados.

Estas decisiones son técnicas y deliberadamente se posponen: no impiden entender ni evaluar la propuesta funcional.

---

# 10. Conclusión

LogAnalyzer AI se plantea como una herramienta de análisis de logs de **alcance moderado y utilidad real**: interpreta diferentes perfiles de entrada, sintetiza información técnica de forma reproducible y complementa sus hallazgos con diagnósticos inteligentes. El archivo Markdown opcional es un componente distintivo, porque permite aportar conocimiento sobre la aplicación concreta sin convertir la descripción del usuario en una fuente incuestionable de verdad.

El valor del proyecto no reside en ofrecer una simple interfaz a un modelo lingüístico, sino en combinar **parsing propio, normalización consistente, agrupación prudente, estadísticas verificables, persistencia e interpretación contextual**. Esta combinación facilita el aprendizaje de Python, el diseño de APIs y la integración responsable de servicios de IA.

La definición aquí presentada constituye el **documento funcional principal**. El siguiente trabajo será preparar dos anexos independientes: **(A) Modelo de datos y persistencia** y **(B) Contratos detallados de la API REST**, sin adelantar implementación hasta que dichos diseños sean revisados.

---

# Referencias técnicas y normativas

Las siguientes fuentes oficiales respaldan decisiones de integración, normalización y seguridad. Su inclusión no implica que LogAnalyzer AI implemente la totalidad de los estándares citados.

1. FastAPI — *Request Files*: https://fastapi.tiangolo.com/tutorial/request-files/
2. FastAPI — *Request Forms and Files*: https://fastapi.tiangolo.com/tutorial/request-forms-and-files/
3. Python — *logging*: https://docs.python.org/3/library/logging.html
4. NGINX — *Configuring Logging*: https://docs.nginx.com/nginx/admin-guide/monitoring/logging/
5. OpenTelemetry — *Logs Data Model*: https://opentelemetry.io/docs/specs/otel/logs/data-model/
6. OWASP — *Logging Cheat Sheet*: https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html
7. OWASP — *LLM Prompt Injection Prevention*: https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html
8. SQLAlchemy — *SQLite*: https://docs.sqlalchemy.org/en/20/dialects/sqlite.html
9. Pydantic — *Documentation*: https://docs.pydantic.dev/latest/
10. pytest — *Documentation*: https://docs.pytest.org/en/stable/

---

**Fin del documento — LogAnalyzer AI, definición funcional v1.0.**

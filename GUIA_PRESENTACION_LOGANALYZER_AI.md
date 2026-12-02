# Guion de presentación: LogAnalyzer AI

## Objetivo

Presentar LogAnalyzer AI en **15 minutos** como una solución local que transforma
logs heterogéneos en información útil, reproducible y visual, y que añade un
diagnóstico de IA solo cuando el usuario lo solicita.

**Audiencia:** técnica o mixta.  
**Idea central:** «La IA no sustituye al análisis; interpreta evidencias que el
sistema ya ha calculado, agrupado y depurado».

## Seguimiento rápido: empieza aquí

Esta es la secuencia que debes seguir en pantalla. Deja el texto largo como
apoyo, pero durante la presentación usa solo estos pasos:

### 1. Abre la demo

**Haz esto**

1. Abre `http://127.0.0.1:5175/` si contiene los datos de demostración.
2. Deja seleccionada la pestaña **Panel**.
3. No abras todavía una sesión real de IA.

**Di**

> «Voy a mostrar cómo LogAnalyzer convierte logs de tecnologías distintas en
> información comprensible, reproducible y accionable».

### 2. Explica el Panel

**Muestra, en este orden**

1. Tarjetas superiores: número de análisis, aplicaciones, eventos, errores y avisos.
2. Gráfico **Evolución de errores por aplicación**.
3. Bloque **Aplicaciones a vigilar**.
4. Gráfico de formatos.
5. **Actividad reciente**.

**Di**

> «Esta es una demo con cuatro aplicaciones ficticias durante cinco días. No
> son valores dibujados a mano: salen de análisis guardados. Así vemos qué
> problemas aparecen, empeoran o se resuelven».

Señala un servicio:

> «Aquí puedo detectar que una aplicación tiene más errores en su última
> ejecución o que otra ha dejado de presentar una incidencia concreta».

### 3. Entra en Análisis

**Haz clic**

1. Pulsa **Análisis**.
2. Pulsa **Seleccionar archivo**.
3. Elige `spring_boot.log`.
4. Deja **Detección automática**.
5. Pulsa **Previsualizar**.

**Di antes del resultado**

> «Primero voy a comprobar qué entiende el sistema sin guardar nada y sin
> llamar a IA».

### 4. Enseña el resultado del parser

**Señala**

1. 6 líneas físicas.
2. 4 eventos.
3. 2 incidencias.
4. Formato Spring Boot.
5. 0 líneas no interpretadas.

**Di**

> «Una excepción Java ocupa tres líneas, pero el sistema la reconstruye como un
> único evento. Después normaliza todos los formatos a una estructura común».

**Haz clic**

1. Abre el detalle de un evento con el icono de la última columna.
2. Señala nivel, logger, excepción y líneas de origen.
3. Cierra el detalle.

### 5. Muestra la agrupación

**Haz clic en Incidencias.**

Abre el grupo más relevante.

**Di**

> «Los errores repetidos no se presentan como problemas independientes. Se
> agrupan por una huella determinista y conservan frecuencia, severidad y
> ejemplos saneados».

Opcional: busca o filtra por **ERROR**.

> «Estas agrupaciones pueden repetirse y comprobarse; no dependen de una
> interpretación probabilística».

### 6. Muestra las estadísticas

**Haz clic en Estadísticas.**

**Muestra**

1. Distribución por severidad.
2. Calidad temporal.
3. Línea temporal.
4. Resumen HTTP, si aparece.

**Di**

> «Las métricas se calculan sobre todo el log. La tabla solo limita lo que se
> muestra en pantalla para no sobrecargar la interfaz».

Para impresionar más visualmente:

1. Pulsa **Nuevo análisis**.
2. Sube `nginx_semana.log`.
3. Pulsa **Previsualizar**.
4. Abre **Estadísticas** y muestra el mapa de calor.

**Di**

> «Este archivo simula una semana: permite localizar un despliegue fallido, picos
> de 404 y errores nocturnos por día y hora».

### 7. Guarda y abre el historial

Vuelve al `spring_boot.log` o usa un análisis ya guardado.

**Haz clic**

1. Pulsa **Analizar y guardar**.
2. Espera la confirmación.
3. Pulsa **Historial**.
4. Abre uno de los análisis de demostración.

**Di**

> «Al guardar no conservo el log original. Persisto metadatos, estadísticas,
> incidencias y muestras limitadas y saneadas».

### 8. Compara dos ejecuciones

**Haz clic**

1. Pulsa la pestaña **Comparar**.
2. Comprueba que hay seleccionado un análisis anterior.
3. Pulsa **Comparar**.

**Di**

> «Aquí el sistema empareja las huellas y clasifica las incidencias como nuevas,
> al alza, a la baja, resueltas o sin cambios. Esto sirve para contestar si un
> despliegue ha mejorado o empeorado».

Señala:

1. Indicador de tendencia.
2. Mayores cambios.
3. Tabla de categorías.

### 9. Muestra el informe

**Haz clic en Informe.**

**Di**

> «El informe reúne el análisis guardado y permite exportarlo en HTML, PDF, CSV
> o JSON sin procesar de nuevo el archivo».

Despliega las opciones de exportación, pero evita iniciar una descarga si hay
poco tiempo.

### 10. Presenta la IA como acción opcional

Señala **Diagnosticar con IA**, pero no la pulses todavía.

**Di**

> «Subir, previsualizar, guardar, consultar, exportar y comparar nunca llaman a
> IA. El usuario debe pulsar expresamente este botón».

Si existe un diagnóstico de demostración:

1. Abre sus tarjetas.
2. Señala resumen, hipótesis, confianza, evidencia y recomendaciones.
3. Haz clic en una referencia para volver a la incidencia.

**Di**

> «La IA no sustituye los datos calculados. Formula una hipótesis a partir de
> evidencias acotadas y saneadas. Además, distingue claramente lo observado de
> lo interpretado».

Si no existe diagnóstico disponible, muestra el diálogo y cancela:

> «No voy a realizar una llamada real porque puede tener coste y trasladar
> evidencias a un proveedor. La presentación usa datos sintéticos».

### 11. Cierra con calidad y arquitectura

Abre brevemente `http://127.0.0.1:5174/`.

**Muestra**

1. Número de pruebas.
2. Cobertura del 96 %.
3. Resultado de Ruff y mypy.
4. Matriz requisito → prueba.

**Di**

> «La validación forma parte del producto: hay 1.772 pruebas verificadas, una
> consola de calidad y trazabilidad entre requisitos y pruebas automatizadas».

### 12. Cierra con una sola idea

Vuelve al **Panel**.

**Di**

> «LogAnalyzer primero calcula y agrupa de forma reproducible; después permite
> comparar y exportar; y por último añade IA bajo petición del usuario. Esa
> separación es lo que convierte el proyecto en algo explicable y controlable».

> «Gracias. Puedo repetir cualquier parte de la demo o entrar en arquitectura,
> seguridad o pruebas».

## Preparación antes de comenzar

### Servicios

- Backend: `http://127.0.0.1:8000`
- Interfaz principal: `http://127.0.0.1:5173`
- Consola de calidad: `http://127.0.0.1:5174`
- Dejar cargados los datos sintéticos de demostración.

### Pestañas del navegador

1. LogAnalyzer AI con la pestaña **Panel** abierta.
2. Swagger en `http://127.0.0.1:8000/docs`.
3. Consola de calidad en `http://127.0.0.1:5174`.

### Archivos de respaldo

- `LogAnalyzerAI_Copilot_Starter\examples\spring_boot.log`
- `LogAnalyzerAI_Copilot_Starter\examples\nginx_semana.log`

### Cifras defendibles

- 4 perfiles especializados y 1 perfil genérico.
- 16 análisis sintéticos de demostración.
- 4 aplicaciones ficticias en varios días.
- 1.772 pruebas automatizadas verificadas en el cierre de presentación.
- Cobertura Python registrada en el cierre del MVP: 96 %.
- Importante: la cobertura no demuestra por sí sola la corrección funcional.
- Proveedor real de IA no certificado para la presentación; la demo utiliza
  respuestas simuladas o un diagnóstico previamente guardado.

## Guion minuto a minuto

### 0:00–1:00 — Apertura: el problema

**Abrir:** pestaña **Panel**.

**Texto sugerido**

> «Las aplicaciones generan mucho ruido: trazas Java, logs JSON, accesos Nginx,
> errores Python... y cada formato cuenta la misma historia de una manera
> distinta. El problema no es solo leer líneas, sino saber qué se repite, qué
> ha empeorado y dónde merece la pena investigar».

> «LogAnalyzer AI nace para resolver ese paso: normalizar los registros,
> agrupar incidencias, mostrar estadísticas y permitir, después, una
> interpretación asistida por IA. Todo el análisis básico funciona sin IA».

**Mensaje clave**

- Hechos deterministas primero.
- Interpretación de IA después.
- Coste y envío de información bajo control del usuario.

### 1:00–3:00 — Visión general del producto

**Mostrar:** tarjetas y gráficos del **Panel**.

**Texto sugerido**

> «Esta pantalla no usa datos inventados: resume el historial real guardado por
> la aplicación. Vemos cuántos análisis hay, las aplicaciones, el volumen de
> eventos, errores y avisos».

Recorrer sin entrar en demasiado detalle:

1. Cifras globales.
2. Evolución de errores por aplicación.
3. Aplicaciones a vigilar.
4. Actividad reciente.
5. Formatos analizados.

**Enlace con la demo**

> «Aquí tengo 16 ejecuciones sintéticas de cuatro servicios a lo largo de cinco
> días. Permiten ver incidencias que aparecen, crecen, disminuyen y se
> resuelven».

### 3:00–5:30 — Subida y análisis determinista

**Hacer clic:** **Análisis** → **Seleccionar archivo**.

Seleccionar `spring_boot.log`, mantener **Detección automática** y pulsar
**Previsualizar**.

**Texto sugerido mientras carga**

> «La previsualización no guarda nada en SQLite y no llama a IA. Sirve para que
> el usuario compruebe primero qué ha entendido el sistema».

**Resultados esperados**

- 6 líneas físicas.
- 4 eventos.
- 2 incidencias.
- Formato: Spring Boot.
- 0 líneas no interpretadas.

**Texto sugerido**

> «Aunque sean seis líneas, una excepción Java multilínea no se convierte en
> tres errores distintos. El parser reconstruye el evento y conserva de qué
> líneas procede».

Abrir el detalle de una fila.

> «Cada evento queda normalizado: nivel, fecha, logger, excepción y rango de
> líneas. Esto permite aplicar las mismas reglas a tecnologías diferentes».

### 5:30–7:30 — Incidencias y estadísticas

**Hacer clic:** pestaña **Incidencias**.

Mostrar una agrupación y, si procede, sus muestras depuradas.

**Texto sugerido**

> «La aplicación no muestra miles de errores repetidos como si fueran problemas
> independientes. Calcula una huella determinista, agrupa variantes de la misma
> incidencia y conserva su frecuencia».

**Hacer clic:** pestaña **Estadísticas**.

Explicar:

- distribución por nivel;
- primera y última fecha;
- calidad temporal;
- clases HTTP;
- timeline;
- advertencias de parsing.

> «Estas cifras proceden de todo el archivo, no solamente de las primeras 200
> filas que se muestran en la tabla».

Para una demostración visual más potente, se puede sustituir esta parte por
`nginx_semana.log` y mostrar el mapa de calor.

> «El mapa muestra una semana sintética. La concentración permite detectar de
> un vistazo un pico de 500 durante un despliegue, 404 comerciales y errores
> nocturnos recurrentes».

### 7:30–9:00 — Guardado, historial y comparación

Volver al análisis de Spring y pulsar **Analizar y guardar**.

**Texto sugerido**

> «Al guardar, el sistema mantiene agregados, grupos y un máximo de tres
> muestras saneadas por grupo. No conserva el archivo original ni una tabla
> completa de eventos crudos».

**Hacer clic:** **Historial** y abrir un análisis reciente.

Mostrar filtros, paginación y **Comparar**.

> «La comparación no pregunta a la IA. Empareja las huellas deterministas entre
> dos ejecuciones y clasifica las incidencias en nuevas, al alza, a la baja,
> resueltas o sin cambios».

Elegir la referencia propuesta y pulsar **Comparar**.

> «Esto responde a una pregunta habitual tras un despliegue: ¿estamos mejor o
> peor que antes?».

### 9:00–11:00 — Informe, exportación e IA bajo demanda

**Hacer clic:** pestaña **Informe**.

Mostrar el resumen y las exportaciones.

**Texto sugerido**

> «El informe se construye con datos persistidos. Se puede exportar en JSON,
> HTML, PDF o CSV sin volver a procesar el log».

Mostrar **Diagnosticar con IA**.

> «Este es el límite deliberado del sistema: subir, guardar, consultar y
> comparar no invocan ningún proveedor. Solo esta acción explícita envía una
> selección limitada de evidencias depuradas y, si existe, contexto técnico».

Si hay un diagnóstico de demostración disponible, abrirlo. Si no, usar el
proveedor `fake` de la demo o explicar el diálogo de confirmación y cancelar
sin generar coste.

Explicar el resultado:

- resumen;
- hipótesis con nivel de confianza;
- referencias a grupos;
- recomendaciones;
- limitaciones;
- proveedor, modelo y uso de contexto.

> «Una hipótesis de IA no es una causa raíz confirmada. Las referencias permiten
> volver a la evidencia observada. La salida se valida contra un esquema y sus
> referencias deben corresponder a grupos realmente enviados».

### 11:00–12:00 — Preguntas sobre el diagnóstico y privacidad

Mostrar el bloque **Preguntas sobre el diagnóstico**, si está disponible.

**Texto sugerido**

> «Las preguntas solo se conservan en la memoria de esta pestaña, con un máximo
> de ocho mensajes. No se guardan en SQLite y se borran al cambiar de análisis,
> cuenta o cerrar sesión».

> «No se envían logs originales ni muestras. Incluso así, el saneado es
> heurístico: no equivale a anonimización. La presentación y las pruebas usan
> datos sintéticos».

### 12:00–13:30 — Arquitectura resumida

**Abrir:** Swagger y, si queda tiempo, mostrar el modelo visual o explicar las capas.

**Texto sugerido**

> «La arquitectura está separada en dos procesos. El frontal sirve la interfaz;
> FastAPI expone una API REST independiente. El navegador llama directamente a
> la API, sin duplicar los parsers en JavaScript».

Explicar el flujo con una sola frase:

> «Archivo → validación → parser → normalización → agrupación y estadísticas →
> saneado → SQLite → informe opcional con IA».

Mencionar:

- FastAPI, Pydantic y OpenAPI;
- SQLAlchemy, Alembic y SQLite;
- HTML, CSS y JavaScript nativos en el frontal;
- proveedores IA intercambiables;
- contratos tipados entre capas.

> «El motor, los parsers y el proveedor de IA no están acoplados: se pueden
> probar por separado y la IA es reemplazable».

### 13:30–14:30 — Calidad y control

**Abrir:** consola de calidad.

**Texto sugerido**

> «He construido una consola local para ejecutar las mismas comprobaciones que
> utiliza el proyecto: pruebas, cobertura, Ruff, mypy, rendimiento y
> trazabilidad entre requisitos y tests».

Mostrar la matriz **Requisito → prueba**.

> «Hay 67 reglas funcionales enlazadas a pruebas reales o marcadas expresamente
> como validación manual. Esto permite rastrear por qué una funcionalidad existe
> y cómo se comprueba».

Fijar el mensaje:

- 1.772 pruebas automatizadas en la verificación más reciente.
- Backend, frontend y navegador cubiertos.
- Casos de parsing, errores, cuentas, seguridad, IA simulada y extremos HTTP.
- No se hicieron pruebas reales de modelo durante la suite.

### 14:30–15:00 — Cierre

Volver al **Panel**.

**Texto sugerido**

> «LogAnalyzer AI convierte formatos diferentes en una vista común, separa los
> hechos de las hipótesis y hace que la IA sea una opción controlada, no una
> dependencia. El resultado es un producto local, explicable y testeable, con una
> interfaz preparada para investigar, comparar y exportar hallazgos».

> «La siguiente evolución natural es validar un proveedor IA disponible,
> incorporar nuevos formatos y preparar una ejecución multiusuario más allá de
> localhost».

Cerrar con:

> «Quedo abierto a preguntas o a repetir cualquier parte de la demo».

## Ruta corta de 5 minutos

Si el tiempo se reduce:

1. **Panel:** problema, aplicaciones y evolución.
2. **Previsualización de `spring_boot.log`:** 6 líneas, 4 eventos, 2 incidencias.
3. **Incidencias y estadísticas:** agrupación determinista y visualización.
4. **Comparar:** evolución entre ejecuciones.
5. **Informe:** exportación y IA bajo demanda.
6. **Calidad:** 1.772 pruebas y trazabilidad.
7. **Cierre:** hechos primero, IA después.

## Preguntas probables

### ¿Por qué no enviar directamente el log a ChatGPT o Gemini?

Porque se perdería precisión y control: los conteos serían probabilísticos, el
coste dependería del archivo completo y se enviarían datos innecesarios.
LogAnalyzer calcula y agrupa primero; la IA recibe una selección acotada y
depurada, y formula hipótesis.

### ¿La IA puede equivocarse?

Sí. Sus respuestas son interpretaciones, no conclusiones verificadas. Por eso
el informe distingue hechos, hipótesis, confianza, limitaciones y referencias a
grupos observables.

### ¿Se almacenan los logs originales?

No. Se conservan metadatos, estadísticas, grupos, advertencias y hasta tres
muestras saneadas por grupo. El archivo original y los eventos completos son
transitorios.

### ¿El saneado garantiza anonimato?

No. Es una reducción heurística de riesgo. La demo debe usar datos sintéticos.
Antes de usar logs reales hay que revisar política de tratamiento, proveedor,
retención y requisitos de seguridad.

### ¿Qué pasa si falla el proveedor IA?

El análisis, los grupos y las estadísticas permanecen disponibles. El
diagnóstico puede quedar en estado fallido, sin reintentos automáticos, y el
usuario decide si vuelve a intentarlo.

### ¿Cómo evita resultados duplicados?

Los identificadores públicos son UUID, la API valida la operación y el frontal
no repite automáticamente las escrituras. Si se pierde la respuesta de un
guardado, muestra un estado no confirmado y obliga a consultar el historial
antes de preparar otro envío.

### ¿Por qué SQLite?

Es suficiente para un MVP local, reproducible y sin infraestructura adicional.
El acceso se realiza mediante un puerto de persistencia y SQLAlchemy, de modo
que la lógica de negocio no contiene SQL específico de los endpoints.

### ¿Qué significa que el proyecto esté hecho con Copilot?

Copilot aceleró la implementación, pero el resultado no depende de responder
consultas al agente: hay contratos, documentación, pruebas, tipos, migraciones
y una arquitectura explicable por personas.

## Plan B ante incidencias

### El backend no responde

- Mostrar el producto solo con una captura o resultados ya abiertos.
- Usar la consola de calidad para explicar cobertura y arquitectura.
- No improvisar una regeneración de datos sobre una base personal.

### El diagnóstico real no funciona

- No reintentar automáticamente.
- Explicar que es una incidencia externa observada y no afecta al análisis
  determinista.
- Abrir un informe simulado ya guardado o usar el proveedor `fake`.

### No hay datos en el Panel

- Abrir los datos de demostración aislados.
- Si no se puede, comenzar con `spring_boot.log`; la demo sigue siendo válida.

### Un log no se detecta

- Mantener el mensaje técnico correcto: AUTO reconoce formatos concretos y no
  promete interpretar cualquier texto.
- Volver a seleccionar `spring_boot.log` o elegir el formato explícito correcto.

### Queda poco tiempo

- Omitir preguntas sobre el diagnóstico, cuentas, biblioteca y exportaciones.
- Conservar el hilo: problema → análisis → agrupación → comparación → IA
  opcional → calidad.

## Frase final de respaldo

> «Lo diferencial no es añadir IA a un visor de logs, sino construir antes una
> base determinista, trazable y segura sobre la que la IA pueda aportar una
> interpretación útil».

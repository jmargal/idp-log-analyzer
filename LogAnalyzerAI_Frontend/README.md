# LogAnalyzer AI · Frontal

Proyecto independiente del microservicio Python. Interfaz HTML/CSS/JavaScript nativa conectada a todas las capacidades deterministas implementadas: parsers, agrupación, estadísticas, calidad, validación y saneado. No importa código del backend ni duplica los algoritmos.

## Arranque

Necesita Node y npm. Se ha probado con Node 12.22 del entorno actual, pero esa versión está fuera de soporte: se recomienda una versión LTS vigente. No necesita Python, entorno virtual ni compilación.

```powershell
cd C:\idp\LogAnalyzerAI_Frontend
npm ci
npm start
```

Abre <http://127.0.0.1:5173/>. `npm run dev` inicia el mismo servidor; refresca la página para ver cambios en los recursos. Detén el proceso con `Ctrl+C`.

La interfaz puede arrancar sin el backend; para obtener resultados, inicia también el [microservicio](../LogAnalyzerAI_Copilot_Starter/README.md) en otra terminal. Selecciona [spring_boot.log](../LogAnalyzerAI_Copilot_Starter/examples/spring_boot.log), conserva AUTO y pulsa **Previsualizar**: devuelve 6 líneas, 4 eventos y 2 incidencias WARN/ERROR/CRITICAL.

## Conexión Con La API

El navegador llama directamente a FastAPI. El servidor Node **solo sirve estáticos y configuración pública**: no recibe ni reenvía los archivos, ni accede a SQLite. **Analizar y guardar** crea un análisis real; necesita la base inicializada según la guía del backend. **Previsualizar** conserva el recorrido sin guardado.

| Acción | Operación HTTP |
| --- | --- |
| Analizar y guardar | `POST /api/v1/analyses` |
| Historial, filtros y páginas | `GET /api/v1/analyses` |
| Abrir o actualizar análisis | `GET /api/v1/analyses/{id}` |
| Incidencias, filtros y páginas | `GET /api/v1/analyses/{id}/issues` |
| Informe y exportación JSON | `GET /api/v1/analyses/{id}/report` |
| Informe exportado en HTML, PDF o CSV | `GET /api/v1/analyses/{id}/report/export?format=html\|pdf\|csv` |
| Comparar con otro análisis | `GET /api/v1/analyses/{id}/compare?baseline_id={id_referencia}` |
| Diagnostico IA, previa confirmacion | `POST /api/v1/analyses/{id}/diagnose?force=false` |
| Pregunta sobre un diagnóstico completado | `POST /api/v1/analyses/{id}/follow-up` |
| Regenerar IA, previa confirmacion | `POST /api/v1/analyses/{id}/diagnose?force=true` |
| Eliminar, previa confirmación | `DELETE /api/v1/analyses/{id}` |
| Previsualizar | `POST /preview/logs` |

Los POST de preview y guardado usan multipart con `log_file` obligatorio y `format`, `context_file` y `application` opcionales. El POST de diagnostico no tiene cuerpo. No hay reintentos automáticos de escrituras: tras un `201`, actualizar solo repite consultas. Una pérdida de respuesta muestra **Guardado no confirmado** y bloquea otra escritura con la misma selección; consulta el historial antes de preparar un nuevo envío.

Al abrir un análisis guardado, el selector junto a las pestañas permite descargar
el informe como **HTML**, **PDF** o **CSV**. La API exporta los datos guardados:
estadísticas, advertencias, incidencias visibles del informe y diagnóstico
completado. No vuelve a procesar el log ni llama al proveedor IA. El JSON anterior
permanece disponible como descarga de datos estructurados.

La pestaña **Comparar** de un análisis guardado lista los demás análisis (los
100 más recientes, primero los de la misma aplicación) y preselecciona el
anterior de la misma aplicación como referencia. Muestra cuántas incidencias son
nuevas, han aumentado, han disminuido, se han resuelto o siguen igual, las
diferencias de eventos/errores/avisos y una tabla filtrable por tipo de cambio.
Avisa cuando los formatos o las aplicaciones no coinciden. No usa IA.

## Panel Y Gráficos (UI07)

Tras iniciar sesión (o directamente sin cuentas) se abre la pestaña **Panel**.
Se construye solo con el historial (`GET /api/v1/analyses`, hasta 500 análisis)
y no necesita cambios de backend:

- Cifras globales animadas: análisis, aplicaciones, eventos, errores, avisos y
  diagnósticos IA completados.
- **Evolución de errores por aplicación**: ERROR + CRITICAL de cada ejecución
  (hasta cinco aplicaciones con más errores).
- **Formatos analizados**: gráfico circular por formato detectado.
- **Aplicaciones a vigilar**: errores y avisos de la última ejecución, con la
  tendencia de errores frente a la anterior; al pulsar se abre ese análisis.
- **Actividad reciente**: últimos seis análisis, con acceso directo.

**Estadísticas** añade un gráfico circular por nivel, una línea temporal de
eventos frente a incidencias y barras de respuestas HTTP y rutas con error. La
pestaña **Comparar** muestra un indicador de tendencia (mejora, empeora o
estable, según incidencias nuevas/al alza frente a resueltas/a la baja) y barras
antes/ahora de las incidencias que más varían. En **Informe**, el diagnóstico IA
se presenta en tarjetas: resumen, hipótesis con barra de confianza,
recomendaciones por prioridad y referencias que abren la incidencia citada.

**Mapa de calor por día y hora.** También en **Estadísticas**, una rejilla de días ×
24 horas muestra dónde se concentran las incidencias o, con el selector, los eventos.
Suma los intervalos de 15 minutos que ya devuelve la API (`statistics.timeline`), así que
no cambia el backend ni el contrato. Respeta la hora del log: UTC si las fechas tienen zona
y hora local sin desplazar si no la tienen. Muestra como máximo los últimos 14 días e indica
la hora pico. La intensidad usa una escala de raíz cuadrada para que un pico no aplane el
resto. Sin fechas comparables no se dibuja. Para verlo con contenido, previsualiza
[nginx_semana.log](../LogAnalyzerAI_Copilot_Starter/examples/nginx_semana.log): una semana
sintética con un despliegue fallido el martes a las 10 h, un pico de 404 el jueves a las 15 h y
errores nocturnos a las 02 h.

Los gráficos están en `public/charts.js`: SVG y barras HTML generados sin
librerías externas, porque la CSP solo permite scripts y estilos propios. Los
colores dependen de clases CSS y los anchos se fijan mediante CSSOM; los valores
se muestran como texto o `<title>`, nunca como HTML.

**Modo oscuro y animaciones (UI08).** El botón sol/luna de la cabecera alterna
el tema claro y oscuro y lo recuerda en `localStorage`; la primera vez respeta la
preferencia del sistema. `public/theme.js` se carga sin `defer` para aplicarlo
antes del primer pintado. Los colores salen de variables CSS (`--paper`,
`--surface`, `--track`, tintes…), así que el tema oscuro solo las redefine. Las
pestañas aparecen con un fundido breve, las líneas de los gráficos se dibujan,
las barras crecen, las cifras cuentan hasta su valor y el panel muestra un
esqueleto mientras carga. Guardar, exportar, diagnosticar o eliminar muestran un
aviso breve abajo a la derecha; los errores siguen en el banner persistente. Con
`prefers-reduced-motion` se desactivan animaciones y transiciones.

## Diagnostico IA (UI06)

1. Guardar un analisis con **Analizar y guardar**, o abrir uno desde **Historial**. Preview no habilita IA.
2. Pulsar **Diagnosticar con IA** y confirmar el envio de evidencias depuradas/contexto al proveedor configurado. Puede tener coste; el saneado no garantiza anonimato. Cancelar no envia nada.
3. El resultado aparece en **Informe**: resumen, hipotesis y confianza, referencias a grupos, recomendaciones, limitaciones, proveedor/modelo, fecha, uso de contexto y origen cache/generacion. Tambien se incluye en el JSON del informe. Todo se muestra como texto, sin interpretar HTML ni ejecutar recomendaciones.

**Ver diagnostico IA** abre el resultado guardado sin generar de nuevo. El icono **Regenerar diagnostico IA** solicita `force=true` con otra confirmacion: sustituye el resultado y no restaura el anterior si falla. Un diagnostico fallido permite reintento explicito, nunca automatico; uno en curso bloquea otra solicitud y el borrado desde el detalle.

El cliente espera hasta300 segundos para diagnose, frente a30 para otras operaciones. UI06-R1 amplia los120 anteriores para dejar margen al backend configurado a250 segundos; los limites son independientes y cambiar el backend no actualiza el cliente. Recargar el frontal para cargar el ajuste. Perder la conexion o agotar el tiempo no garantiza que el backend haya cancelado la generacion: se muestra **Resultado sin confirmar** y hay que actualizar el analisis/informe antes de repetir. No se hacen polling ni POST automaticos al abrir, guardar o consultar. Las respuestas tardias se descartan al cambiar de analisis o de sesion.

La clave y el modelo se configuran exclusivamente en el backend; no se publican en config.js ni se piden al navegador. Si faltan, se muestra AI_NOT_CONFIGURED; tambien se manejan proveedor indisponible, respuesta invalida, timeout y409 con referencia segura. Con cuentas se reutilizan cookie de sesion y CSRF. Configurar el frontal no configura Google ni valida un modelo real; usar solo datos sinteticos autorizados.

UI06 verificada con pruebas Node del cliente y recursos, errores503/502/504/409, force, CSRF, timeout y ausencia de llamadas implicitas. Navegador con API interceptada: generacion, consulta sin regenerar, cancelacion, regeneracion, errores, proteccion durante espera, navegacion con respuesta tardia, perdida de red y recuperacion por GET; contenido HTML como texto. Documento y dialogo sin desbordamientos a320/390/1280, capturas escritorio/movil. No se consulto ni modifico la base personal, ni se envio a Google. Decision ADR-036; T29 sigue pendiente.

## Preguntas Sobre El Diagnóstico (FUP01 / ADR-041)

Al abrir **Informe**, el formulario aparece solo si el diagnóstico está `COMPLETED`. Envía una pregunta explícita al endpoint follow-up y muestra respuesta como texto. El endpoint vuelve a cargar el informe del usuario autenticado; no acepta un informe o propietario del navegador. Se aplican sesión, Origin y CSRF si las cuentas están activadas.

La pestaña mantiene hasta ocho mensajes recientes en memoria y ofrece **Borrar conversación**. Al cambiar de análisis, actualizar el informe, cerrar sesión o cambiar de cuenta, se borra el hilo. No se guarda en SQLite ni `localStorage`. El proveedor recibe diagnóstico, estadísticas y mensajes normalizados del informe, más pregunta e historial saneados; no recibe logs originales, muestras ni Markdown completo. El saneado no garantiza anonimato y el envío puede tener coste. La operación no regenera ni modifica el diagnóstico.

## Cuentas Y Biblioteca (UI05)

El backend decide el modo mediante `GET /api/v1/auth/session`. Con `AUTH_ENABLED=true` aparecen acceso y registro antes del espacio de trabajo; requiere la migracion `0002_accounts`. Sin cuentas se mantiene UI04 y no hay aislamiento entre usuarios. Un error de conexion no abre el espacio de trabajo por defecto.

- Registro libre con usuario ASCII de 3 a 64 caracteres (letras, numeros, punto, guion y guion bajo), normalizado a minusculas; contraseña de 8 a 128 caracteres, sin recortarla.
- Sesion mediante cookie HttpOnly/SameSite Strict. CSRF solo en memoria; no se guardan tokens, contraseñas, logs o contextos en localStorage/sessionStorage. Cierre, caducidad y cambio de contraseña limpian los datos del espacio de trabajo. El cambio de contraseña exige iniciar sesion de nuevo e invalida todas las sesiones del usuario.
- Biblioteca privada con busqueda y paginas de 20: crear, editar, usar y borrar aplicaciones/contextos. El nombre de aplicacion ofrece autocompletado; el selector de contextos ofrece los primeros 100 y acceso a la biblioteca completa paginada.
- Los contextos se guardan saneados, con limite real de 20 KiB y version incremental. Se reutilizan como archivo Markdown en el multipart existente. Editarlos o borrarlos no cambia los snapshots de analisis anteriores. La redaccion sigue siendo heuristica y no garantiza anonimato.
- Los analisis antiguos no se asignan al primero que se registre. La asignacion requiere un comando explicito a un usuario existente: ver [operacion del backend](../LogAnalyzerAI_Copilot_Starter/docs/07-operacion/LOCAL_SETUP_AND_RUN.md#cuentas-privadas-adr-027).

Verificados en navegador dos usuarios, registro/login/logout, recarga de sesion, cambio de contraseña, CRUD/reutilizacion de contexto, guardado e historial privado, 404 para analisis ajeno y limpieza de datos tras logout. Medidas y capturas en escritorio/movil (320/390/1280). Las pruebas usan una base temporal, no el historial personal.

## Analisis Guardados (UI04)

- Historial con búsqueda parcial de aplicación, sugerencias de nombres conocidos, formato, estado, fechas inclusivas, orden y tamaño de página de 10/20/50/100. La búsqueda de aplicación no distingue mayúsculas. Las fechas introducidas en hora local se envían como ISO con zona.
- Detalle, estadísticas, advertencias, huella y muestras saneadas. Incidencias con excepción exacta, nivel, orden por frecuencia/primera/última aparición y páginas de 10/25/50/100, consultadas en el servidor.
- Informe persistido de hasta 50 grupos, estado del diagnóstico y exportación JSON. No se genera IA al abrirlo.
- Borrado individual con confirmación; un `409` mantiene el diálogo y muestra su referencia. No se modifican otros análisis.
- La API v1 no devuelve eventos originales ni el Markdown completo. Esas vistas y la descarga de contexto solo existen en preview; el análisis guardado muestra los metadatos de contexto disponibles, sin inventar contenido.

## Vista Previa

FMT01 / ADR-037: **Deteccion automatica** reconoce los perfiles conocidos incluso tras preambulos largos. Si no reconoce la estructura, muestra **Texto generico** y la advertencia GENERIC_LOG_FORMAT: un registro por linea no vacia, nivel UNKNOWN y campos estructurados ausentes. No detectar incidencias clasificadas no demuestra ausencia de errores. El formato tambien esta disponible en seleccion explicita e historial. Aceptacion generica no significa interpretar correctamente cualquier formato; conserva los limites de extension, UTF-8/BOM y tamano.

Para guardar texto generico, el backend necesita la migracion `0003_generic_format`, aplicada con autorizacion y copia de seguridad; preview no requiere SQLite. Los registros de texto no se guardan ni se envian automaticamente a IA. [Operacion y migracion](../LogAnalyzerAI_Copilot_Starter/docs/07-operacion/LOCAL_SETUP_AND_RUN.md#formatos-de-texto-fmt01--adr-037).

- Log hasta 2 MiB, contexto Markdown opcional hasta 20 KiB y nombre de aplicación opcional. Validación local básica y validación real de bytes, UTF-8/BOM y estructura en Python.
- **Eventos:** recuentos globales de los siete niveles, búsqueda, filtro, detalle y páginas de 25 sobre los primeros 200 eventos; límite visible.
- **Incidencias:** todos los grupos WARN/ERROR/CRITICAL, búsqueda por patrón/excepción/ruta/huella, filtro de nivel, orden por frecuencia/severidad/aparición y páginas de 25. Detalle con fechas, huella copiable y hasta tres muestras saneadas.
- **Estadísticas:** calidad temporal, primera/última fecha, grupos y líneas vacías, timeline de 15 minutos con paginación, clases HTTP y hasta diez rutas de error. Los grupos y estadísticas se calculan sobre todo el log.
- **Calidad y saneado:** avisos de líneas no interpretadas, fechas incompletas/locales/mixtas, limitaciones, redacción y recortes; versión del saneador y número de sustituciones/recortes.
- **Contexto:** consulta y descarga del Markdown saneado como texto, sin ejecutar bloques, renderizar HTML ni seguir enlaces. El contexto no cambia los hechos deterministas.
- Exportación JSON de la respuesta saneada, navegación de pestañas con teclado y estados de carga, error y ausencia de datos.

| Variable del frontal | Valor por defecto | Uso |
| --- | --- | --- |
| `PORT` | `5173` | Puerto del servidor estático, enlazado solo a 127.0.0.1 |
| `API_BASE_URL` | `http://127.0.0.1:8000` | Dirección HTTP(S) del microservicio, sin credenciales, query ni fragmento |

Ejemplo para otros puertos, antes de arrancar:

```powershell
$env:PORT = "5174"
$env:API_BASE_URL = "http://127.0.0.1:8001"
npm start
```

En la terminal del **backend**, autoriza el nuevo origen y usa su puerto correspondiente:

```powershell
cd C:\idp\LogAnalyzerAI_Copilot_Starter
$env:FRONTEND_ORIGINS = '["http://127.0.0.1:5174"]'
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

Reinicia cada proceso cuando cambies sus variables. Node las lee del entorno del proceso, no carga `.env` automáticamente. `FRONTEND_ORIGINS` pertenece a Python, no al frontal. `localhost` y `127.0.0.1` son orígenes diferentes: usa la URL exacta autorizada. CORS no sustituye a la autenticación.

`GET /config.js` publica la dirección de API y el navegador la reutiliza para la subida y el enlace a Swagger. La CSP permite conectar solo al propio frontal y al origen configurado de la API. No pongas claves ni secretos en configuración del frontal.

## Estructura Y Pruebas

- `public/`: interfaz y recursos locales; mensajes insertados con `textContent`, sin interpretar HTML del log.
- `server.js`: servidor estático basado en `serve-handler`, configuración pública, CSP y respuestas no-store. No expone archivos del proyecto fuera de `public/` ni lista carpetas.
- `public/api.js`: cliente de analisis, diagnostico, seguimiento y cuentas; credenciales/CSRF solo para sesion activa y rutas de autenticacion, sin cache HTTP ni reintentos automaticos. Timeout de30 segundos y300 para operaciones IA; errores seguros.
- `public/charts.js`: gráficos SVG/HTML sin dependencias (circular, líneas/áreas, barras apiladas y emparejadas, mapa de calor) y funciones puras `niceMax`, `comparisonTrend`, `heatmapMatrix` y `heatLevel`, cubiertas por las pruebas.
- `test/server.test.js`: pruebas HTTP del servidor, recursos, configuración, cabeceras, aislamiento y cliente API con fetch simulado, incluidos `204`, `409`, errores de red y AbortError nativo. No necesita la API en ejecución.
- `package.json` y `package-lock.json`: comandos y dependencia reproducible, separados del proyecto Python.

```powershell
npm test
npm run check
```

Se mantienen los iconos Lucide 0.468.0, distribuidos localmente con su [licencia](public/lucide.LICENSE). No se utilizan CDN en el frontal. La separación está registrada en ADR-015, la preview UI03 en ADR-021 y la integración persistente UI04 en ADR-026 del backend.

UI03 verificada con pruebas HTTP del frontal y sintaxis JavaScript; 63 casos HTTP y 1036 tests de backend pasan. Navegador real entre 5173/8000: grupos/filtros/muestras, paginación con 205 eventos y 30 grupos, timeline, resumen Nginx, Markdown inválido y reintento, contenido hostil como texto y exportaciones saneadas. Medido sin desbordamiento de documento a 320/390/1280 px, incluidos contadores largos; el navegador integrado puede cambiar el viewport durante las capturas.

UI04: `npm.cmd test` y `npm.cmd run check` pasan en Windows/Node 12.22. Playwright verificó creación real, reapertura, contexto limitado a metadatos, muestras, 60 grupos paginados, reporte de 50 y borrado. Con respuestas simuladas: filtros/páginas del historial, errores 500/409, pérdida de respuesta y detalle fallido tras 201 sin duplicar POST. Preview conservada; JSON del informe comprobado como Blob. Medidas a 320/390/1280 px y capturas móvil/escritorio; corregido el texto comprimido de los botones en 320 px. Solo se eliminaron los dos registros sintéticos propios de UI04; los anteriores permanecen. La suite Python de M3 no se repitió porque no cambió código backend.

## Límites Actuales

Solo localhost y logs sintéticos: el saneado es heurístico, no anonimización total ni defensa suficiente frente a prompt injection. Persistencia, historial y diagnostico explicito disponibles; la llamada real exige configuracion privada y un modelo compatible en el backend. T29 y cierre M4 pendientes; UI06 no certifica el comportamiento de un modelo real ni cambia la base personal. Límites de 2 MiB para log y 20 KiB para contexto, o valores menores de API. Las muestras tienen hasta 1200 caracteres y se sanean antes de recortar; el contexto completo no usa ese límite de muestra. El contador de sustituciones de preview cuenta aplicaciones de reglas sobre los textos de salida, no secretos distintos.

La descarga prepara JSON/Markdown saneados, no el log original. El contenido de los Blob fue verificado; el guardado nativo requiere comprobación en un navegador externo. El servidor de este proyecto es local, no una plataforma de producción ni un nuevo servicio de análisis.

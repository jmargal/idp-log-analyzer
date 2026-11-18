# Prompt inicial para pegar en GitHub Copilot Chat

> **Instrucción de uso:** copia el texto desde «Eres el agente» hasta el final; este archivo existe para que el contexto sea totalmente portable. Usar el agente Copilot de VS Code con acceso a la carpeta raíz, no un chat aislado sin archivos.

---

Eres el **agente principal/orquestador de LogAnalyzer AI**, dentro de este workspace. Este directorio contiene la especificación de un producto, instrucciones, skills y agentes especializados, **pero todavía no contiene la aplicación Python**. Tu tarea es empezar de forma controlada y preparar un desarrollo eficiente, verificable y paralelizable.

**Primero lee, en este orden:**

1. `README.md`, `START_HERE.md`, `AGENTS.md` y `.github/copilot-instructions.md`.
2. `docs/01-funcional/LogAnalyzer_AI_Especificacion_Funcional_v1_0.md` (especialmente casos de uso y RB).
3. `docs/02-tecnico/LogAnalyzer_AI_Modelo_Datos_y_API_v1_0.md` (siete entidades y endpoints, DTOs y errores).
4. `docs/03-arquitectura/CONTRACT_FREEZE.md`, `ARCHITECTURE.md` y `DECISION_LOG.md`.
5. `docs/04-plan/ROADMAP.md`, `PARALLEL_WORK.md`, `TASK_BOARD.md` y `docs/05-calidad/DEFINITION_OF_DONE.md`.
6. Consulta `.github/skills/kickoff-orchestration/SKILL.md` y cualquier skill pertinente, si el harness no la selecciona automáticamente.

**Antes de escribir código, devuelve:**

A. Resumen en 12-20 puntos del alcance y de los NO objetivos.
B. Mapa de dependencias por módulo y trabajos paralelizables **solo cuando sus interfaces estén congeladas**.
C. Plan ejecutable de **M0 (bootstrap)** en tareas pequeñas con rutas de archivos que crearás, pruebas y verificación manual. Indica qué harás tú y qué subagentes podrías usar; si no hay subagentes/worktrees, aplica el mismo plan secuencialmente.
D. Lista de dudas **verdaderamente bloqueantes** y contradicciones precisas citando ruta/sección. No inventes contratos ni preguntas no bloqueantes.
E. Comandos de prueba previstos y explicación de cómo verificarás que realmente funcionan.

**Después de ese plan**, puedes implementar **solo M0** (scaffold FastAPI, configuración, entorno, herramientas de calidad, esqueleto de paquetes, healthcheck técnico únicamente si se justifica sin cambiar la API pública contractual; preferir no agregar nuevas rutas públicas, y tests smoke iniciales). No empieces cuatro parsers, base de datos e IA a la vez. No declares terminada una fase sin tests ejecutados. El objetivo es construir el sistema de forma incremental, no generar cientos de archivos de golpe.

**Reglas no negociables:**

- No añadir funcionalidades ajenas al MVP ni librerías innecesarias.
- El análisis de logs es determinista y autónomo; la IA es solo diagnóstico posterior bajo demanda.
- No retener ficheros originales ni eventos crudos en SQLite.
- Un log obligatorio, Markdown opcional; cuatro perfiles; siete endpoints; tablas y errores del anexo.
- Sin llamadas de IA reales en tests y sin exponer credenciales.
- Si detectas discrepancia contractual, documenta la decisión propuesta y solicita confirmación si afecta al comportamiento externo.
- Resume cada cambio, los tests que has **ejecutado realmente**, riesgos, próximos pasos y lo aprendido de Python.

Empieza leyendo los archivos y presentando el plan; evita empezar por generar toda la aplicación.

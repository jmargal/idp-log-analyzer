# Manual de reglas, agentes y skills de GitHub Copilot

**Finalidad:** instruir a quien abra el workspace en cómo funciona el conjunto de instrucciones, cuándo carga cada archivo y cómo coordinar implementaciones paralelas sin desperdiciar recursos ni perder la fidelidad al diseño.

## 1. Qué hace cada mecanismo

| Mecanismo | Ruta | Activación esperada | Uso correcto |
|---|---|---|---|
| Reglas globales Copilot | `.github/copilot-instructions.md` | Copilot/harness compatible al cargar proyecto | Límites, fuentes de verdad y criterios permanentes |
| AGENTS compartido | `AGENTS.md` | Harnesses compatibles | Punto de entrada, sin duplicar reglas extensas |
| Instrucciones específicas | `.github/instructions/*.instructions.md` | Por `applyTo`/relevancia al modificar archivos | Python, parsers, FastAPI, ORM, IA, tests |
| Skills de proyecto | `.github/skills/<name>/SKILL.md` | Descubrimiento y selección por relevancia | Procedimiento paso a paso para una tarea |
| Agentes personalizados | `.github/agents/*.agent.md` | Al elegir un rol o invocarlo como subagente compatible | Roles y responsabilidades acotadas |
| Prompt universal | `00_PROMPT_INICIAL.md` | Usuario lo pega en Copilot Chat | Primer arranque, independiente de harness |
| Prompts opcionales Local | `.github/prompts/*.prompt.md` | Comando manual `/<nombre>` en **Local harness** | Bootstrap, siguiente tarea y quality gate |

**Importante:** las rutas de prompt `*.prompt.md` pueden no ejecutarse en el harness denominado **Copilot**. El prompt raíz y skills permanecen como alternativa portable. VS Code puede cambiar sus modos; revisar `Chat: Open Customizations` y sus diagnósticos para confirmar cuáles se cargan. Tener un archivo `SKILL.md` hace que esté disponible para selección, **no garantiza** invocación automática en cada solicitud.

## 2. Reglas más importantes (no negociables)

1. No redefinir alcance: cuatro formatos delimitados, siete endpoints, siete tablas, Markdown opcional, IA bajo demanda, sin frontend ni auth.
2. Separar hechos deterministas de interpretación IA. El modelo no parsea, cuenta ni agrupa.
3. Validar tamaño/UTF-8 y sanear datos sensibles antes de persistir o enviar.
4. No mantener originales ni eventos crudos en BD; cero secretos en logs/fixtures.
5. Congelar tipos/dominios antes de paralelizar implementaciones que los consumen.
6. Una sola persona/agente integra contratos, ORM, router compartido, migraciones y configuración.
7. Editores en paralelo → **worktrees**, no mismo directorio; subagente read-only ≠ worktree.
8. QA offline obligatoria y evidencia de comandos, nunca fiarse de la afirmación del agente.
9. Documentar cambios de contrato en ADR, no introducirlos discretamente para facilitar un test.
10. Comunicar al propietario en español con explicación breve de conceptos Python usados.

## 3. Catálogo de skills, cuándo usarlas y resultado

| Skill | Cuándo invocarla | Entregable mínimo |
|---|---|---|
| `kickoff-orchestration` | Primera sesión/cambio de hito | Plan y matriz de ownership |
| `contract-first-change` | Cambiar DTO, dominio, ruta o SQL | Contrato + tests + ADR |
| `parser-development` | Crear/detectar parser de un perfil | Parser aislado + fixtures + tests |
| `sqlite-persistence` | ORM/migraciones/SQL/cascade | 7 tablas y tests integridad |
| `fastapi-contract` | Endpoints Pydantic/HTTP | OpenAPI + HTTP tests |
| `contextual-ai` | Proveedor IA/contexto/diagnóstico | Fake + validación salida + tests |
| `secure-ingestion` | Subida y sanitización | límites/secretos/inyección tests |
| `qa-and-integration` | Antes de merge o cerrar hito | informe de evidencia/risks |

Las skills se pueden invocar por petición explícita: «Usa la skill `parser-development` para implementar solo `app/parsers/nginx_access.py` conforme a la tarea T08»; si el harness no descubre una skill, proporciona la ruta completa de su `SKILL.md`.

## 4. Catálogo de agentes y responsabilidades

| Agente | Puede editar | Rol ideal |
|---|---|---|
| `LogAnalyzer Orchestrator` | Sí, pero único integrador | Prioridades, contratos, fusiones, gates |
| `Log Parser Specialist` | Sí, solo ruta asignada | Uno por parser o tarea de parser |
| `Persistence Specialist` | Sí, solo ORM/repositorios | Esquema y SQLite |
| `FastAPI Specialist` | Sí, solo router/DTO asignados | Contratos REST |
| `AI Diagnosis Specialist` | Sí, solo archivos IA asignados | Cliente externo y prompt seguro |
| `QA Contract Reviewer` | **No** | Auditoría independiente de correctitud |
| `Security Privacy Reviewer` | **No** | Auditoría de privacidad e inyección |

Cada agente debe recibir una orden [AGENT_WORK_ORDER_TEMPLATE](templates/AGENT_WORK_ORDER_TEMPLATE.md), no una instrucción abierta tipo «haz el proyecto entero». Si el agent picker no muestra un rol, verificar archivos de `.github/agents` o solicitar al agente principal que lea sus instrucciones como documento de referencia.

## 5. Plan de máxima concurrencia segura

**Momento de mayor paralelismo:** etapa M1 (cuatro parsers, después de contratos C1/C2) y M2 (motor de estadísticas, seguridad de ingreso, ORM, después de C3/C4). En M5 se pueden paralelizar **revisiones solo lectura** del mismo commit.

**No paralelizar:** bootstrap inicial, cambios de DTO/evento compartido, migración y ORM del mismo esquema, edición del mismo router, integración final de cambios, resolución de conflictos.

**Ejemplo de asignación M1:** cuatro sesiones en worktrees basadas en un commit común. Cada una edita su parser y tests; una quinta sesión revisa lectura; un único integrador concatena resultados al terminar. Si no hay worktrees, los cuatro parsers se escriben en secuencia; el diseño de cada tarea sigue siendo reusable.

## 6. Política de coste y contexto

- Prefiere leer secciones relevantes del anexo en lugar de pegar el documento entero repetidamente.
- Mantén el prompt principal acotado a **un TASK-ID**; lista artefactos de entrada/salida y condiciones de aceptación.
- Delegar exploraciones read-only si ahorran contexto del agente editor; no usar agentes paralelos para microtareas de 20 líneas.
- No invocar IA externa para diagnosticar logs mientras se desarrollan tests. Mock/Fake primero.
- No abrir una nueva sesión por cada error de sintaxis de un archivo si puede corregirse directamente.
- Mantén el tablero actualizado para que el siguiente chat pueda retomar sin depender del historial de conversación.

## 7. Plantilla de petición eficiente para el propietario

```text
Trabaja en TASK-ID T08 (parser Nginx combined) siguiendo ROADMAP, CONTRACT_FREEZE y los RB relevantes.
Usa el procedimiento de la skill parser-development. No edites módulos compartidos ni añadas endpoints.
Archivos permitidos: app/parsers/nginx_access.py, tests/unit/parsers/test_nginx_access.py, fixtures Nginx.
Parte del contrato C1/C2 ya aceptado; si detectas incompatibilidad, para y documenta.
Crea tests, ejecuta los tests relevantes y linter, entrega handoff y explica 3 conceptos de Python usados.
```

## 8. Verificación de detección en VS Code

- Abrir Command Palette → **Chat: Open Customizations** y comprobar que VS Code muestra los agentes, skills e instrucciones del workspace.
- Comprobar que la carpeta `.github` no se perdió al copiar/descomprimir.
- Revisar documentación oficial del harness si alguna localización no se carga.
- Para paralelismo de editores, usar opción **New Worktree** si el entorno la presenta; verificar después de cada merge el diff y el estado de Git.
- No confundir permisos del agente con aislamiento: un worktree separa cambios, pero no limita por sí mismo acceso a recursos del equipo.

## 9. Referencias oficiales

- https://code.visualstudio.com/docs/agent-customization/custom-instructions
- https://code.visualstudio.com/docs/agent-customization/agent-skills
- https://code.visualstudio.com/docs/agent-customization/custom-agents
- https://code.visualstudio.com/docs/agent-customization/prompt-files
- https://code.visualstudio.com/docs/agents/run/subagents
- https://code.visualstudio.com/docs/agents/run/agents-window
- https://code.visualstudio.com/docs/agents/best-practices

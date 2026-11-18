# Esquema SQLite del MVP — referencia, no migración ejecutable

**Estado:** base técnica validada como SQL de referencia. Su origen es el anexo técnico v1.0. Copilot debe trasladar este diseño a modelos SQLAlchemy y migraciones Alembic, preservando restricciones y cascadas. **No** ejecutar el SQL y luego crear las mismas tablas con Alembic sobre una misma base: elegir un único mecanismo de inicialización para cada base de datos. `PRAGMA foreign_keys=ON` debe configurarse en **cada conexión**.

```sql
-- LogAnalyzer AI — esquema SQLite de referencia del MVP
-- Ejecutar PRAGMA foreign_keys=ON en cada conexión desde la aplicación.
PRAGMA foreign_keys = ON;

CREATE TABLE analyses (
    id TEXT PRIMARY KEY CHECK(length(id) = 36),
    application_name TEXT NULL CHECK(application_name IS NULL OR length(application_name) BETWEEN 1 AND 120),
    original_filename TEXT NOT NULL CHECK(length(original_filename) BETWEEN 1 AND 255),
    original_sha256 TEXT NOT NULL CHECK(length(original_sha256) = 64),
    file_size_bytes INTEGER NOT NULL CHECK(file_size_bytes BETWEEN 1 AND 2097152),
    requested_format TEXT NOT NULL CHECK(requested_format IN
      ('AUTO','SPRING_BOOT','PYTHON_LOGGING','NGINX_ACCESS','JSON_LINES')),
    detected_format TEXT NOT NULL CHECK(detected_format IN
      ('SPRING_BOOT','PYTHON_LOGGING','NGINX_ACCESS','JSON_LINES')),
    processing_status TEXT NOT NULL CHECK(processing_status IN
      ('COMPLETED','COMPLETED_WITH_WARNINGS')),
    parser_version TEXT NOT NULL,
    created_at TEXT NOT NULL,
    completed_at TEXT NOT NULL
);

CREATE TABLE analysis_statistics (
    analysis_id TEXT PRIMARY KEY REFERENCES analyses(id) ON DELETE CASCADE,
    total_lines INTEGER NOT NULL CHECK(total_lines >= 1),
    total_events INTEGER NOT NULL CHECK(total_events >= 1),
    unparsed_lines INTEGER NOT NULL CHECK(unparsed_lines >= 0),
    issue_events INTEGER NOT NULL CHECK(issue_events >= 0),
    unique_issue_groups INTEGER NOT NULL CHECK(unique_issue_groups >= 0),
    severity_counts_json TEXT NOT NULL,
    http_summary_json TEXT NULL,
    timeline_json TEXT NULL,
    temporal_quality TEXT NOT NULL CHECK(temporal_quality IN
      ('ZONED','UNZONED','MIXED','NONE')),
    first_event_at TEXT NULL,
    last_event_at TEXT NULL,
    stats_schema_version INTEGER NOT NULL DEFAULT 1 CHECK(stats_schema_version >= 1),
    CHECK(issue_events <= total_events),
    CHECK(unparsed_lines <= total_lines)
);

CREATE TABLE analysis_contexts (
    analysis_id TEXT PRIMARY KEY REFERENCES analyses(id) ON DELETE CASCADE,
    original_filename TEXT NOT NULL CHECK(length(original_filename) BETWEEN 1 AND 255),
    sanitized_markdown TEXT NOT NULL CHECK(length(sanitized_markdown) > 0),
    sanitized_sha256 TEXT NOT NULL CHECK(length(sanitized_sha256) = 64),
    original_size_bytes INTEGER NOT NULL CHECK(original_size_bytes BETWEEN 1 AND 20480),
    sanitizer_version TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE issue_groups (
    id TEXT PRIMARY KEY CHECK(length(id) = 36),
    analysis_id TEXT NOT NULL REFERENCES analyses(id) ON DELETE CASCADE,
    fingerprint TEXT NOT NULL CHECK(length(fingerprint) = 64),
    fingerprint_version TEXT NOT NULL,
    severity TEXT NOT NULL CHECK(severity IN ('WARN','ERROR','CRITICAL')),
    normalized_message TEXT NOT NULL CHECK(length(normalized_message) BETWEEN 1 AND 1000),
    exception_type TEXT NULL CHECK(exception_type IS NULL OR length(exception_type) <= 200),
    logger TEXT NULL CHECK(logger IS NULL OR length(logger) <= 255),
    http_method TEXT NULL,
    http_path TEXT NULL CHECK(http_path IS NULL OR length(http_path) <= 500),
    http_status INTEGER NULL CHECK(http_status IS NULL OR http_status BETWEEN 100 AND 599),
    occurrences INTEGER NOT NULL CHECK(occurrences >= 1),
    first_seen TEXT NULL,
    last_seen TEXT NULL,
    created_at TEXT NOT NULL,
    UNIQUE(analysis_id, fingerprint)
);

CREATE TABLE issue_samples (
    id TEXT PRIMARY KEY CHECK(length(id) = 36),
    issue_group_id TEXT NOT NULL REFERENCES issue_groups(id) ON DELETE CASCADE,
    sample_order INTEGER NOT NULL CHECK(sample_order BETWEEN 1 AND 3),
    line_start INTEGER NOT NULL CHECK(line_start >= 1),
    line_end INTEGER NOT NULL CHECK(line_end >= line_start),
    sanitized_excerpt TEXT NOT NULL CHECK(length(sanitized_excerpt) BETWEEN 1 AND 1200),
    occurred_at TEXT NULL,
    UNIQUE(issue_group_id, sample_order)
);

CREATE TABLE analysis_warnings (
    id TEXT PRIMARY KEY CHECK(length(id) = 36),
    analysis_id TEXT NOT NULL REFERENCES analyses(id) ON DELETE CASCADE,
    code TEXT NOT NULL,
    message TEXT NOT NULL,
    affected_lines INTEGER NULL CHECK(affected_lines IS NULL OR affected_lines >= 0),
    created_at TEXT NOT NULL
);

CREATE TABLE ai_diagnoses (
    analysis_id TEXT PRIMARY KEY REFERENCES analyses(id) ON DELETE CASCADE,
    status TEXT NOT NULL CHECK(status IN ('IN_PROGRESS','COMPLETED','FAILED')),
    provider TEXT NULL,
    model_name TEXT NULL,
    result_json TEXT NULL,
    used_context INTEGER NOT NULL DEFAULT 0 CHECK(used_context IN (0,1)),
    last_error_code TEXT NULL,
    requested_at TEXT NOT NULL,
    generated_at TEXT NULL,
    updated_at TEXT NOT NULL,
    diagnosis_schema_version INTEGER NOT NULL DEFAULT 1 CHECK(diagnosis_schema_version >= 1),
    CHECK(status <> 'COMPLETED' OR (result_json IS NOT NULL AND generated_at IS NOT NULL)),
    CHECK(status = 'COMPLETED' OR result_json IS NULL)
);

CREATE INDEX ix_analyses_created_at ON analyses(created_at DESC, id);
CREATE INDEX ix_analyses_app_created ON analyses(application_name, created_at DESC);
CREATE INDEX ix_analyses_format_created ON analyses(detected_format, created_at DESC);
CREATE INDEX ix_groups_analysis_occurrences ON issue_groups(analysis_id, occurrences DESC, id);
CREATE INDEX ix_groups_analysis_severity ON issue_groups(analysis_id, severity);
CREATE INDEX ix_warnings_analysis ON analysis_warnings(analysis_id);
```

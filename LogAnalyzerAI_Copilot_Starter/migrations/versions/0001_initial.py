"""Crear las siete tablas e indices del contrato SQLite inicial."""

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "analyses",
        sa.Column("id", sa.Text(), primary_key=True),
        sa.Column("application_name", sa.Text(), nullable=True),
        sa.Column("original_filename", sa.Text(), nullable=False),
        sa.Column("original_sha256", sa.Text(), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("requested_format", sa.Text(), nullable=False),
        sa.Column("detected_format", sa.Text(), nullable=False),
        sa.Column("processing_status", sa.Text(), nullable=False),
        sa.Column("parser_version", sa.Text(), nullable=False),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.Column("completed_at", sa.Text(), nullable=False),
        sa.CheckConstraint("length(id) = 36"),
        sa.CheckConstraint(
            "application_name IS NULL OR length(application_name) BETWEEN 1 AND 120"
        ),
        sa.CheckConstraint("length(original_filename) BETWEEN 1 AND 255"),
        sa.CheckConstraint("length(original_sha256) = 64"),
        sa.CheckConstraint("file_size_bytes BETWEEN 1 AND 2097152"),
        sa.CheckConstraint(
            "requested_format IN "
            "('AUTO','SPRING_BOOT','PYTHON_LOGGING','NGINX_ACCESS','JSON_LINES')"
        ),
        sa.CheckConstraint(
            "detected_format IN ('SPRING_BOOT','PYTHON_LOGGING','NGINX_ACCESS','JSON_LINES')"
        ),
        sa.CheckConstraint("processing_status IN ('COMPLETED','COMPLETED_WITH_WARNINGS')"),
    )
    op.create_table(
        "analysis_statistics",
        sa.Column(
            "analysis_id",
            sa.Text(),
            sa.ForeignKey("analyses.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("total_lines", sa.Integer(), nullable=False),
        sa.Column("total_events", sa.Integer(), nullable=False),
        sa.Column("unparsed_lines", sa.Integer(), nullable=False),
        sa.Column("issue_events", sa.Integer(), nullable=False),
        sa.Column("unique_issue_groups", sa.Integer(), nullable=False),
        sa.Column("severity_counts_json", sa.Text(), nullable=False),
        sa.Column("http_summary_json", sa.Text(), nullable=True),
        sa.Column("timeline_json", sa.Text(), nullable=True),
        sa.Column("temporal_quality", sa.Text(), nullable=False),
        sa.Column("first_event_at", sa.Text(), nullable=True),
        sa.Column("last_event_at", sa.Text(), nullable=True),
        sa.Column(
            "stats_schema_version", sa.Integer(), nullable=False, server_default=sa.text("1")
        ),
        sa.CheckConstraint("total_lines >= 1"),
        sa.CheckConstraint("total_events >= 1"),
        sa.CheckConstraint("unparsed_lines >= 0"),
        sa.CheckConstraint("issue_events >= 0"),
        sa.CheckConstraint("unique_issue_groups >= 0"),
        sa.CheckConstraint("temporal_quality IN ('ZONED','UNZONED','MIXED','NONE')"),
        sa.CheckConstraint("stats_schema_version >= 1"),
        sa.CheckConstraint("issue_events <= total_events"),
        sa.CheckConstraint("unparsed_lines <= total_lines"),
    )
    op.create_table(
        "analysis_contexts",
        sa.Column(
            "analysis_id",
            sa.Text(),
            sa.ForeignKey("analyses.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("original_filename", sa.Text(), nullable=False),
        sa.Column("sanitized_markdown", sa.Text(), nullable=False),
        sa.Column("sanitized_sha256", sa.Text(), nullable=False),
        sa.Column("original_size_bytes", sa.Integer(), nullable=False),
        sa.Column("sanitizer_version", sa.Text(), nullable=False),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.CheckConstraint("length(original_filename) BETWEEN 1 AND 255"),
        sa.CheckConstraint("length(sanitized_markdown) > 0"),
        sa.CheckConstraint("length(sanitized_sha256) = 64"),
        sa.CheckConstraint("original_size_bytes BETWEEN 1 AND 20480"),
    )
    op.create_table(
        "issue_groups",
        sa.Column("id", sa.Text(), primary_key=True),
        sa.Column(
            "analysis_id",
            sa.Text(),
            sa.ForeignKey("analyses.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("fingerprint", sa.Text(), nullable=False),
        sa.Column("fingerprint_version", sa.Text(), nullable=False),
        sa.Column("severity", sa.Text(), nullable=False),
        sa.Column("normalized_message", sa.Text(), nullable=False),
        sa.Column("exception_type", sa.Text(), nullable=True),
        sa.Column("logger", sa.Text(), nullable=True),
        sa.Column("http_method", sa.Text(), nullable=True),
        sa.Column("http_path", sa.Text(), nullable=True),
        sa.Column("http_status", sa.Integer(), nullable=True),
        sa.Column("occurrences", sa.Integer(), nullable=False),
        sa.Column("first_seen", sa.Text(), nullable=True),
        sa.Column("last_seen", sa.Text(), nullable=True),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.CheckConstraint("length(id) = 36"),
        sa.CheckConstraint("length(fingerprint) = 64"),
        sa.CheckConstraint("severity IN ('WARN','ERROR','CRITICAL')"),
        sa.CheckConstraint("length(normalized_message) BETWEEN 1 AND 1000"),
        sa.CheckConstraint("exception_type IS NULL OR length(exception_type) <= 200"),
        sa.CheckConstraint("logger IS NULL OR length(logger) <= 255"),
        sa.CheckConstraint("http_path IS NULL OR length(http_path) <= 500"),
        sa.CheckConstraint("http_status IS NULL OR http_status BETWEEN 100 AND 599"),
        sa.CheckConstraint("occurrences >= 1"),
        sa.UniqueConstraint("analysis_id", "fingerprint"),
    )
    op.create_table(
        "issue_samples",
        sa.Column("id", sa.Text(), primary_key=True),
        sa.Column(
            "issue_group_id",
            sa.Text(),
            sa.ForeignKey("issue_groups.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("sample_order", sa.Integer(), nullable=False),
        sa.Column("line_start", sa.Integer(), nullable=False),
        sa.Column("line_end", sa.Integer(), nullable=False),
        sa.Column("sanitized_excerpt", sa.Text(), nullable=False),
        sa.Column("occurred_at", sa.Text(), nullable=True),
        sa.CheckConstraint("length(id) = 36"),
        sa.CheckConstraint("sample_order BETWEEN 1 AND 3"),
        sa.CheckConstraint("line_start >= 1"),
        sa.CheckConstraint("line_end >= line_start"),
        sa.CheckConstraint("length(sanitized_excerpt) BETWEEN 1 AND 1200"),
        sa.UniqueConstraint("issue_group_id", "sample_order"),
    )
    op.create_table(
        "analysis_warnings",
        sa.Column("id", sa.Text(), primary_key=True),
        sa.Column(
            "analysis_id",
            sa.Text(),
            sa.ForeignKey("analyses.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("code", sa.Text(), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("affected_lines", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.CheckConstraint("length(id) = 36"),
        sa.CheckConstraint("affected_lines IS NULL OR affected_lines >= 0"),
    )
    op.create_table(
        "ai_diagnoses",
        sa.Column(
            "analysis_id",
            sa.Text(),
            sa.ForeignKey("analyses.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("provider", sa.Text(), nullable=True),
        sa.Column("model_name", sa.Text(), nullable=True),
        sa.Column("result_json", sa.Text(), nullable=True),
        sa.Column("used_context", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("last_error_code", sa.Text(), nullable=True),
        sa.Column("requested_at", sa.Text(), nullable=False),
        sa.Column("generated_at", sa.Text(), nullable=True),
        sa.Column("updated_at", sa.Text(), nullable=False),
        sa.Column(
            "diagnosis_schema_version", sa.Integer(), nullable=False, server_default=sa.text("1")
        ),
        sa.CheckConstraint("status IN ('IN_PROGRESS','COMPLETED','FAILED')"),
        sa.CheckConstraint("used_context IN (0,1)"),
        sa.CheckConstraint("diagnosis_schema_version >= 1"),
        sa.CheckConstraint(
            "status <> 'COMPLETED' OR (result_json IS NOT NULL AND generated_at IS NOT NULL)"
        ),
        sa.CheckConstraint("status = 'COMPLETED' OR result_json IS NULL"),
    )
    op.create_index("ix_analyses_created_at", "analyses", [sa.text("created_at DESC"), "id"])
    op.create_index(
        "ix_analyses_app_created", "analyses", ["application_name", sa.text("created_at DESC")]
    )
    op.create_index(
        "ix_analyses_format_created", "analyses", ["detected_format", sa.text("created_at DESC")]
    )
    op.create_index(
        "ix_groups_analysis_occurrences",
        "issue_groups",
        ["analysis_id", sa.text("occurrences DESC"), "id"],
    )
    op.create_index("ix_groups_analysis_severity", "issue_groups", ["analysis_id", "severity"])
    op.create_index("ix_warnings_analysis", "analysis_warnings", ["analysis_id"])


def downgrade() -> None:
    op.drop_table("ai_diagnoses")
    op.drop_table("analysis_warnings")
    op.drop_table("issue_samples")
    op.drop_table("issue_groups")
    op.drop_table("analysis_contexts")
    op.drop_table("analysis_statistics")
    op.drop_table("analyses")

"""Tablas de analisis y cuentas privadas autorizadas por ADR-027."""

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, Text, UniqueConstraint, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("length(id) = 36"),
        CheckConstraint("length(username) BETWEEN 3 AND 64"),
        CheckConstraint("length(password_hash) BETWEEN 1 AND 512"),
        CheckConstraint("is_active IN (0,1)"),
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    username: Mapped[str] = mapped_column(Text, unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text)
    is_active: Mapped[int] = mapped_column(Integer, server_default=text("1"))


class UserSession(Base):
    __tablename__ = "user_sessions"
    __table_args__ = (CheckConstraint("length(token_hash) = 64"),)

    token_hash: Mapped[str] = mapped_column(Text, primary_key=True)
    user_id: Mapped[str] = mapped_column(Text, ForeignKey("users.id", ondelete="CASCADE"))
    created_at: Mapped[str] = mapped_column(Text)
    expires_at: Mapped[str] = mapped_column(Text)


class UserApplication(Base):
    __tablename__ = "user_applications"
    __table_args__ = (
        CheckConstraint("length(id) = 36"),
        CheckConstraint("length(name) BETWEEN 1 AND 120"),
        CheckConstraint("length(description) <= 2000"),
        UniqueConstraint("user_id", "name_key"),
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    user_id: Mapped[str] = mapped_column(Text, ForeignKey("users.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(Text)
    name_key: Mapped[str] = mapped_column(Text)
    description: Mapped[str] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text)
    updated_at: Mapped[str] = mapped_column(Text)


class UserContext(Base):
    __tablename__ = "user_contexts"
    __table_args__ = (
        CheckConstraint("length(id) = 36"),
        CheckConstraint("length(name) BETWEEN 1 AND 120"),
        CheckConstraint("length(sanitized_markdown) BETWEEN 1 AND 20480"),
        CheckConstraint("version >= 1"),
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    user_id: Mapped[str] = mapped_column(Text, ForeignKey("users.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(Text)
    sanitized_markdown: Mapped[str] = mapped_column(Text)
    version: Mapped[int] = mapped_column(Integer, server_default=text("1"))
    created_at: Mapped[str] = mapped_column(Text)
    updated_at: Mapped[str] = mapped_column(Text)


class Analysis(Base):
    __tablename__ = "analyses"
    __table_args__ = (
        CheckConstraint("length(id) = 36"),
        CheckConstraint("application_name IS NULL OR length(application_name) BETWEEN 1 AND 120"),
        CheckConstraint("length(original_filename) BETWEEN 1 AND 255"),
        CheckConstraint("length(original_sha256) = 64"),
        CheckConstraint("file_size_bytes BETWEEN 1 AND 2097152"),
        CheckConstraint(
            "requested_format IN "
            "('AUTO','SPRING_BOOT','PYTHON_LOGGING','NGINX_ACCESS','JSON_LINES','GENERIC')"
        ),
        CheckConstraint(
            "detected_format IN "
            "('SPRING_BOOT','PYTHON_LOGGING','NGINX_ACCESS','JSON_LINES','GENERIC')"
        ),
        CheckConstraint("processing_status IN ('COMPLETED','COMPLETED_WITH_WARNINGS')"),
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    owner_id: Mapped[str | None] = mapped_column(Text, ForeignKey("users.id"))
    application_name: Mapped[str | None] = mapped_column(Text)
    original_filename: Mapped[str] = mapped_column(Text)
    original_sha256: Mapped[str] = mapped_column(Text)
    file_size_bytes: Mapped[int] = mapped_column(Integer)
    requested_format: Mapped[str] = mapped_column(Text)
    detected_format: Mapped[str] = mapped_column(Text)
    processing_status: Mapped[str] = mapped_column(Text)
    parser_version: Mapped[str] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text)
    completed_at: Mapped[str] = mapped_column(Text)


class AnalysisStatistics(Base):
    __tablename__ = "analysis_statistics"
    __table_args__ = (
        CheckConstraint("total_lines >= 1"),
        CheckConstraint("total_events >= 1"),
        CheckConstraint("unparsed_lines >= 0"),
        CheckConstraint("issue_events >= 0"),
        CheckConstraint("unique_issue_groups >= 0"),
        CheckConstraint("temporal_quality IN ('ZONED','UNZONED','MIXED','NONE')"),
        CheckConstraint("stats_schema_version >= 1"),
        CheckConstraint("issue_events <= total_events"),
        CheckConstraint("unparsed_lines <= total_lines"),
    )

    analysis_id: Mapped[str] = mapped_column(
        Text, ForeignKey("analyses.id", ondelete="CASCADE"), primary_key=True
    )
    total_lines: Mapped[int] = mapped_column(Integer)
    total_events: Mapped[int] = mapped_column(Integer)
    unparsed_lines: Mapped[int] = mapped_column(Integer)
    issue_events: Mapped[int] = mapped_column(Integer)
    unique_issue_groups: Mapped[int] = mapped_column(Integer)
    severity_counts_json: Mapped[str] = mapped_column(Text)
    http_summary_json: Mapped[str | None] = mapped_column(Text)
    timeline_json: Mapped[str | None] = mapped_column(Text)
    temporal_quality: Mapped[str] = mapped_column(Text)
    first_event_at: Mapped[str | None] = mapped_column(Text)
    last_event_at: Mapped[str | None] = mapped_column(Text)
    stats_schema_version: Mapped[int] = mapped_column(Integer, server_default=text("1"))


class AnalysisContext(Base):
    __tablename__ = "analysis_contexts"
    __table_args__ = (
        CheckConstraint("length(original_filename) BETWEEN 1 AND 255"),
        CheckConstraint("length(sanitized_markdown) > 0"),
        CheckConstraint("length(sanitized_sha256) = 64"),
        CheckConstraint("original_size_bytes BETWEEN 1 AND 20480"),
    )

    analysis_id: Mapped[str] = mapped_column(
        Text, ForeignKey("analyses.id", ondelete="CASCADE"), primary_key=True
    )
    original_filename: Mapped[str] = mapped_column(Text)
    sanitized_markdown: Mapped[str] = mapped_column(Text)
    sanitized_sha256: Mapped[str] = mapped_column(Text)
    original_size_bytes: Mapped[int] = mapped_column(Integer)
    sanitizer_version: Mapped[str] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text)


class IssueGroup(Base):
    __tablename__ = "issue_groups"
    __table_args__ = (
        CheckConstraint("length(id) = 36"),
        CheckConstraint("length(fingerprint) = 64"),
        CheckConstraint("severity IN ('WARN','ERROR','CRITICAL')"),
        CheckConstraint("length(normalized_message) BETWEEN 1 AND 1000"),
        CheckConstraint("exception_type IS NULL OR length(exception_type) <= 200"),
        CheckConstraint("logger IS NULL OR length(logger) <= 255"),
        CheckConstraint("http_path IS NULL OR length(http_path) <= 500"),
        CheckConstraint("http_status IS NULL OR http_status BETWEEN 100 AND 599"),
        CheckConstraint("occurrences >= 1"),
        UniqueConstraint("analysis_id", "fingerprint"),
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    analysis_id: Mapped[str] = mapped_column(Text, ForeignKey("analyses.id", ondelete="CASCADE"))
    fingerprint: Mapped[str] = mapped_column(Text)
    fingerprint_version: Mapped[str] = mapped_column(Text)
    severity: Mapped[str] = mapped_column(Text)
    normalized_message: Mapped[str] = mapped_column(Text)
    exception_type: Mapped[str | None] = mapped_column(Text)
    logger: Mapped[str | None] = mapped_column(Text)
    http_method: Mapped[str | None] = mapped_column(Text)
    http_path: Mapped[str | None] = mapped_column(Text)
    http_status: Mapped[int | None] = mapped_column(Integer)
    occurrences: Mapped[int] = mapped_column(Integer)
    first_seen: Mapped[str | None] = mapped_column(Text)
    last_seen: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text)


class IssueSample(Base):
    __tablename__ = "issue_samples"
    __table_args__ = (
        CheckConstraint("length(id) = 36"),
        CheckConstraint("sample_order BETWEEN 1 AND 3"),
        CheckConstraint("line_start >= 1"),
        CheckConstraint("line_end >= line_start"),
        CheckConstraint("length(sanitized_excerpt) BETWEEN 1 AND 1200"),
        UniqueConstraint("issue_group_id", "sample_order"),
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    issue_group_id: Mapped[str] = mapped_column(
        Text, ForeignKey("issue_groups.id", ondelete="CASCADE")
    )
    sample_order: Mapped[int] = mapped_column(Integer)
    line_start: Mapped[int] = mapped_column(Integer)
    line_end: Mapped[int] = mapped_column(Integer)
    sanitized_excerpt: Mapped[str] = mapped_column(Text)
    occurred_at: Mapped[str | None] = mapped_column(Text)


class AnalysisWarning(Base):
    __tablename__ = "analysis_warnings"
    __table_args__ = (
        CheckConstraint("length(id) = 36"),
        CheckConstraint("affected_lines IS NULL OR affected_lines >= 0"),
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    analysis_id: Mapped[str] = mapped_column(Text, ForeignKey("analyses.id", ondelete="CASCADE"))
    code: Mapped[str] = mapped_column(Text)
    message: Mapped[str] = mapped_column(Text)
    affected_lines: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[str] = mapped_column(Text)


class AIDiagnosis(Base):
    __tablename__ = "ai_diagnoses"
    __table_args__ = (
        CheckConstraint("status IN ('IN_PROGRESS','COMPLETED','FAILED')"),
        CheckConstraint("used_context IN (0,1)"),
        CheckConstraint("diagnosis_schema_version >= 1"),
        CheckConstraint(
            "status <> 'COMPLETED' OR (result_json IS NOT NULL AND generated_at IS NOT NULL)"
        ),
        CheckConstraint("status = 'COMPLETED' OR result_json IS NULL"),
    )

    analysis_id: Mapped[str] = mapped_column(
        Text, ForeignKey("analyses.id", ondelete="CASCADE"), primary_key=True
    )
    status: Mapped[str] = mapped_column(Text)
    provider: Mapped[str | None] = mapped_column(Text)
    model_name: Mapped[str | None] = mapped_column(Text)
    result_json: Mapped[str | None] = mapped_column(Text)
    used_context: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    last_error_code: Mapped[str | None] = mapped_column(Text)
    requested_at: Mapped[str] = mapped_column(Text)
    generated_at: Mapped[str | None] = mapped_column(Text)
    updated_at: Mapped[str] = mapped_column(Text)
    diagnosis_schema_version: Mapped[int] = mapped_column(Integer, server_default=text("1"))


Index("ix_analyses_owner_created", Analysis.owner_id, Analysis.created_at.desc(), Analysis.id)
Index("ix_user_sessions_user", UserSession.user_id)
Index("ix_user_contexts_user", UserContext.user_id, UserContext.name, UserContext.id)
Index("ix_analyses_created_at", Analysis.created_at.desc(), Analysis.id)
Index("ix_analyses_app_created", Analysis.application_name, Analysis.created_at.desc())
Index("ix_analyses_format_created", Analysis.detected_format, Analysis.created_at.desc())
Index(
    "ix_groups_analysis_occurrences",
    IssueGroup.analysis_id,
    IssueGroup.occurrences.desc(),
    IssueGroup.id,
)
Index("ix_groups_analysis_severity", IssueGroup.analysis_id, IssueGroup.severity)
Index("ix_warnings_analysis", AnalysisWarning.analysis_id)

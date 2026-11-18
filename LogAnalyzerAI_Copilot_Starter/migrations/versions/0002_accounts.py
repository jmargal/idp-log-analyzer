"""ADR-027: cuentas y propiedad, preservando el grafo historico de analisis."""

import sqlalchemy as sa
from alembic import op

revision: str = "0002_accounts"
down_revision: str | None = "0001_initial"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Text(), primary_key=True),
        sa.Column("username", sa.Text(), nullable=False, unique=True),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.Column("is_active", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.CheckConstraint("length(id) = 36"),
        sa.CheckConstraint("length(username) BETWEEN 3 AND 64"),
        sa.CheckConstraint("length(password_hash) BETWEEN 1 AND 512"),
        sa.CheckConstraint("is_active IN (0,1)"),
    )
    op.create_table(
        "user_sessions",
        sa.Column("token_hash", sa.Text(), primary_key=True),
        sa.Column(
            "user_id", sa.Text(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.Column("expires_at", sa.Text(), nullable=False),
        sa.CheckConstraint("length(token_hash) = 64"),
    )
    op.create_table(
        "user_applications",
        sa.Column("id", sa.Text(), primary_key=True),
        sa.Column(
            "user_id", sa.Text(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("name_key", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.Text(), nullable=False),
        sa.CheckConstraint("length(id) = 36"),
        sa.CheckConstraint("length(name) BETWEEN 1 AND 120"),
        sa.CheckConstraint("length(description) <= 2000"),
        sa.UniqueConstraint("user_id", "name_key"),
    )
    op.create_table(
        "user_contexts",
        sa.Column("id", sa.Text(), primary_key=True),
        sa.Column(
            "user_id", sa.Text(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("sanitized_markdown", sa.Text(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.Text(), nullable=False),
        sa.CheckConstraint("length(id) = 36"),
        sa.CheckConstraint("length(name) BETWEEN 1 AND 120"),
        sa.CheckConstraint("length(sanitized_markdown) BETWEEN 1 AND 20480"),
        sa.CheckConstraint("version >= 1"),
    )
    op.execute(sa.text("ALTER TABLE analyses ADD COLUMN owner_id TEXT REFERENCES users(id)"))
    op.create_index(
        "ix_analyses_owner_created", "analyses", ["owner_id", sa.text("created_at DESC"), "id"]
    )
    op.create_index("ix_user_sessions_user", "user_sessions", ["user_id"])
    op.create_index("ix_user_contexts_user", "user_contexts", ["user_id", "name", "id"])


def downgrade() -> None:
    connection = op.get_bind()
    if connection.scalar(sa.text("SELECT count(*) FROM users")):
        raise RuntimeError("No se puede retirar el esquema de cuentas mientras existan usuarios.")
    op.drop_index("ix_analyses_owner_created", table_name="analyses")
    op.execute(sa.text("ALTER TABLE analyses DROP COLUMN owner_id"))
    op.drop_table("user_contexts")
    op.drop_table("user_applications")
    op.drop_table("user_sessions")
    op.drop_table("users")

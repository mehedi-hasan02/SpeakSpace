"""create session reports table

Revision ID: fdd11d63992e
Revises: 3656ca939547
Create Date: 2026-12-13 05:21:26.086930
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "fdd11d63992e"
down_revision: str | Sequence[str] | None = "3656ca939547"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "session_reports",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "pending",
                "completed",
                "failed",
                name="report_status",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            server_default="pending",
            nullable=False,
        ),
        sa.Column("overall_score", sa.SmallInteger(), nullable=True),
        sa.Column("grammar_score", sa.SmallInteger(), nullable=True),
        sa.Column("vocabulary_score", sa.SmallInteger(), nullable=True),
        sa.Column("coherence_score", sa.SmallInteger(), nullable=True),
        sa.Column("fluency_score", sa.SmallInteger(), nullable=True),
        sa.Column(
            "metrics",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "feedback",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("model", sa.String(length=100), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "coherence_score BETWEEN 0 AND 100",
            name=op.f("ck_session_reports_coherence_score_range"),
        ),
        sa.CheckConstraint(
            "fluency_score BETWEEN 0 AND 100",
            name=op.f("ck_session_reports_fluency_score_range"),
        ),
        sa.CheckConstraint(
            "grammar_score BETWEEN 0 AND 100",
            name=op.f("ck_session_reports_grammar_score_range"),
        ),
        sa.CheckConstraint(
            "overall_score BETWEEN 0 AND 100",
            name=op.f("ck_session_reports_overall_score_range"),
        ),
        sa.CheckConstraint(
            "vocabulary_score BETWEEN 0 AND 100",
            name=op.f("ck_session_reports_vocabulary_score_range"),
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["sessions.id"],
            name=op.f("fk_session_reports_session_id_sessions"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_session_reports_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_session_reports")),
        sa.UniqueConstraint("session_id", name=op.f("uq_session_reports_session_id")),
    )
    op.create_index(
        op.f("ix_session_reports_user_id"), "session_reports", ["user_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_session_reports_user_id"), table_name="session_reports")
    op.drop_table("session_reports")

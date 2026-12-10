"""create communities table

Revision ID: 6dbe535bef32
Revises: 225a28c52d54
Create Date: 2026-12-10 15:23:18.293202
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "6dbe535bef32"
down_revision: str | Sequence[str] | None = "225a28c52d54"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "communities",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "community_type",
            sa.Enum(
                "company",
                "club",
                "university",
                "startup",
                "other",
                name="community_type",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column(
            "topics",
            postgresql.ARRAY(sa.String(length=100)),
            server_default="{}",
            nullable=False,
        ),
        sa.Column(
            "english_level",
            sa.Enum(
                "beginner",
                "intermediate",
                "advanced",
                name="english_level",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column(
            "conversation_style",
            sa.Enum(
                "formal",
                "casual",
                "professional",
                name="conversation_style",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("session_minutes", sa.Integer(), server_default="10", nullable=False),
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
            "session_minutes BETWEEN 5 AND 30",
            name=op.f("ck_communities_session_minutes_range"),
        ),
        sa.ForeignKeyConstraint(
            ["owner_id"],
            ["users.id"],
            name=op.f("fk_communities_owner_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_communities")),
    )
    op.create_index(
        op.f("ix_communities_owner_id"), "communities", ["owner_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_communities_owner_id"), table_name="communities")
    op.drop_table("communities")

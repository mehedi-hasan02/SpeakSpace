"""create community members table

Revision ID: b9e2dabc5920
Revises: 6dbe535bef32
Create Date: 2026-12-10 15:25:36.006073
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b9e2dabc5920"
down_revision: str | Sequence[str] | None = "6dbe535bef32"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "community_members",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("community_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.Column("role", sa.String(length=100), nullable=False),
        sa.Column("personality", sa.Text(), nullable=False),
        sa.Column("speaking_style", sa.String(length=300), nullable=False),
        sa.Column(
            "voice",
            sa.Enum(
                "alloy",
                "ash",
                "ballad",
                "coral",
                "echo",
                "fable",
                "nova",
                "onyx",
                "sage",
                "shimmer",
                "verse",
                name="voice",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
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
        sa.Column("instructions", sa.Text(), nullable=True),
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
        sa.ForeignKeyConstraint(
            ["community_id"],
            ["communities.id"],
            name=op.f("fk_community_members_community_id_communities"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_community_members")),
        sa.UniqueConstraint(
            "community_id", "name", name=op.f("uq_community_members_community_id_name")
        ),
        sa.UniqueConstraint(
            "community_id",
            "voice",
            name=op.f("uq_community_members_community_id_voice"),
        ),
    )
    op.create_index(
        op.f("ix_community_members_community_id"),
        "community_members",
        ["community_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_community_members_community_id"), table_name="community_members"
    )
    op.drop_table("community_members")

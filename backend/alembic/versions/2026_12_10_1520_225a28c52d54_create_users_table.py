"""create users table

Revision ID: 225a28c52d54
Revises:
Create Date: 2026-12-10 15:20:01.286013
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "225a28c52d54"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=100), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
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
            server_default="intermediate",
            nullable=False,
        ),
        sa.Column(
            "learning_goal",
            sa.Enum(
                "general",
                "ielts",
                "professional",
                name="learning_goal",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            server_default="general",
            nullable=False,
        ),
        sa.Column("native_language", sa.String(length=50), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("token_version", sa.Integer(), server_default="0", nullable=False),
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
            "email = lower(email)", name=op.f("ck_users_email_lowercase")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
    )
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)


def downgrade() -> None:
    op.drop_index(op.f("ix_users_email"), table_name="users")
    op.drop_table("users")

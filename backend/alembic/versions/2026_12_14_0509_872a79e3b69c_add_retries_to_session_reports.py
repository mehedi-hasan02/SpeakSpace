"""add retries to session reports

Revision ID: 872a79e3b69c
Revises: fdd11d63992e
Create Date: 2026-12-14 05:09:36.910553
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "872a79e3b69c"
down_revision: str | Sequence[str] | None = "fdd11d63992e"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "session_reports",
        sa.Column("retries", sa.SmallInteger(), server_default="0", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("session_reports", "retries")

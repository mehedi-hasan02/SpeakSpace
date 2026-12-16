"""add pronunciation score to session reports

Revision ID: 9a845ada7546
Revises: 872a79e3b69c
Create Date: 2026-12-16 17:29:45.438271
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "9a845ada7546"
down_revision: str | Sequence[str] | None = "872a79e3b69c"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "session_reports",
        sa.Column("pronunciation_score", sa.SmallInteger(), nullable=True),
    )
    op.create_check_constraint(
        op.f("ck_session_reports_pronunciation_score_range"),
        "session_reports",
        "pronunciation_score BETWEEN 0 AND 100",
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("ck_session_reports_pronunciation_score_range"),
        "session_reports",
        type_="check",
    )
    op.drop_column("session_reports", "pronunciation_score")

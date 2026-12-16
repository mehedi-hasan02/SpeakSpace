import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, SmallInteger, String, Text
from sqlalchemy import text as sql_text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimeStampMixin, UUIDPrimaryKeyMixin
from app.db.types import string_enum

MIN_SCORE = 0
MAX_SCORE = 100
MAX_REPORT_RETRIES = 3
SCORE_COLUMNS = (
    "overall_score",
    "grammar_score",
    "vocabulary_score",
    "coherence_score",
    "fluency_score",
    "pronunciation_score",
)


class ReportStatus(StrEnum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"


def score_range(column: str) -> CheckConstraint:
    return CheckConstraint(
        f"{column} BETWEEN {MIN_SCORE} AND {MAX_SCORE}", name=f"{column}_range"
    )


class SessionReport(UUIDPrimaryKeyMixin, TimeStampMixin, Base):
    __tablename__ = "session_reports"
    __table_args__ = tuple(score_range(column) for column in SCORE_COLUMNS)

    session_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("sessions.id", ondelete="CASCADE"), unique=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    status: Mapped[ReportStatus] = mapped_column(
        string_enum(ReportStatus, "report_status"),
        default=ReportStatus.PENDING,
        server_default=ReportStatus.PENDING.value,
    )
    overall_score: Mapped[int | None] = mapped_column(SmallInteger)
    grammar_score: Mapped[int | None] = mapped_column(SmallInteger)
    vocabulary_score: Mapped[int | None] = mapped_column(SmallInteger)
    coherence_score: Mapped[int | None] = mapped_column(SmallInteger)
    fluency_score: Mapped[int | None] = mapped_column(SmallInteger)
    pronunciation_score: Mapped[int | None] = mapped_column(SmallInteger)
    metrics: Mapped[dict[str, Any]] = mapped_column(
        JSONB, default=dict, server_default=sql_text("'{}'::jsonb")
    )
    feedback: Mapped[dict[str, Any]] = mapped_column(
        JSONB, default=dict, server_default=sql_text("'{}'::jsonb")
    )
    model: Mapped[str | None] = mapped_column(String(100))
    error: Mapped[str | None] = mapped_column(Text)
    retries: Mapped[int] = mapped_column(SmallInteger, default=0, server_default="0")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

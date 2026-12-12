import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy import text as sql_text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, CreatedAtMixin, TimeStampMixin, UUIDPrimaryKeyMixin
from app.db.types import string_enum
from app.modules.communities.models import MAX_SESSION_MINUTES, MIN_SESSION_MINUTES


class SessionStatus(StrEnum):
    CREATED = "created"
    ACTIVE = "active"
    ENDED = "ended"
    FAILED = "failed"


MIN_MEMBERS_PER_SESSION = 2
OPEN_STATUSES = (SessionStatus.CREATED, SessionStatus.ACTIVE)
OPEN_STATUS_SQL = ", ".join(f"'{status.value}'" for status in OPEN_STATUSES)


class Speaker(StrEnum):
    USER = "user"
    MEMBER = "member"


class PracticeSession(UUIDPrimaryKeyMixin, TimeStampMixin, Base):
    __tablename__ = "sessions"
    __table_args__ = (
        CheckConstraint(
            f"planned_minutes BETWEEN {MIN_SESSION_MINUTES} AND {MAX_SESSION_MINUTES}",
            name="planned_minutes_range",
        ),
        Index(
            "uq_sessions_user_id_open",
            "user_id",
            unique=True,
            postgresql_where=sql_text(f"status IN ({OPEN_STATUS_SQL})"),
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    community_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("communities.id", ondelete="CASCADE"), index=True
    )
    status: Mapped[SessionStatus] = mapped_column(
        string_enum(SessionStatus, "session_status"),
        default=SessionStatus.CREATED,
        server_default=SessionStatus.CREATED.value,
    )
    room_name: Mapped[str] = mapped_column(String(100), unique=True)
    planned_minutes: Mapped[int] = mapped_column(Integer)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    usage: Mapped[dict[str, Any]] = mapped_column(
        JSONB, default=dict, server_default=sql_text("'{}'::jsonb")
    )
    messages: Mapped[list["Message"]] = relationship(
        lazy="raise",
        order_by="Message.start_ms",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    @property
    def is_open(self) -> bool:
        return self.status in OPEN_STATUSES


class Message(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "messages"
    __table_args__ = (
        CheckConstraint("start_ms >= 0 AND end_ms >= start_ms", name="time_order"),
        CheckConstraint(
            "speaker = 'member' OR member_id IS NULL", name="member_only_for_members"
        ),
    )

    session_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("sessions.id", ondelete="CASCADE"), index=True
    )
    speaker: Mapped[Speaker] = mapped_column(string_enum(Speaker, "speaker"))
    member_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("community_members.id", ondelete="SET NULL")
    )
    speaker_name: Mapped[str] = mapped_column(String(100))
    text: Mapped[str] = mapped_column(Text)
    start_ms: Mapped[int] = mapped_column(Integer)
    end_ms: Mapped[int] = mapped_column(Integer)
    interrupted: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false"
    )


class SpeechTranscript(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "speech_transcripts"
    __table_args__ = (
        CheckConstraint("start_ms >= 0 AND end_ms >= start_ms", name="time_order"),
        CheckConstraint("word_count >= 0", name="word_count_not_negative"),
    )

    session_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("sessions.id", ondelete="CASCADE"), index=True
    )
    text: Mapped[str] = mapped_column(Text)
    start_ms: Mapped[int] = mapped_column(Integer)
    end_ms: Mapped[int] = mapped_column(Integer)
    word_count: Mapped[int] = mapped_column(Integer)

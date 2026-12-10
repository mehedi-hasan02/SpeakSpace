import uuid
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import EnglishLevel
from app.db.base import Base, TimeStampMixin, UUIDPrimaryKeyMixin
from app.db.types import string_enum

if TYPE_CHECKING:
    from app.modules.members.models import CommunityMember

MIN_SESSION_MINUTES = 5
MAX_SESSION_MINUTES = 30


class CommunityType(StrEnum):
    COMPANY = "company"
    CLUB = "club"
    UNIVERSITY = "university"
    STARTUP = "startup"
    OTHER = "other"


class ConversationStyle(StrEnum):
    FORMAL = "formal"
    CASUAL = "casual"
    PROFESSIONAL = "professional"


class Community(UUIDPrimaryKeyMixin, TimeStampMixin, Base):
    __tablename__ = "communities"
    __table_args__ = (
        CheckConstraint(
            f"session_minutes BETWEEN {MIN_SESSION_MINUTES} AND {MAX_SESSION_MINUTES}",
            name="session_minutes_range",
        ),
    )

    owner_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(Text)
    community_type: Mapped[CommunityType] = mapped_column(
        string_enum(CommunityType, "community_type")
    )
    topics: Mapped[list[str]] = mapped_column(
        ARRAY(String(100)), default=list, server_default="{}"
    )
    english_level: Mapped[EnglishLevel] = mapped_column(
        string_enum(EnglishLevel, "english_level")
    )
    conversation_style: Mapped[ConversationStyle] = mapped_column(
        string_enum(ConversationStyle, "conversation_style")
    )
    session_minutes: Mapped[int] = mapped_column(
        Integer, default=10, server_default="10"
    )
    members: Mapped[list["CommunityMember"]] = relationship(
        lazy="selectin",
        order_by="CommunityMember.created_at",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

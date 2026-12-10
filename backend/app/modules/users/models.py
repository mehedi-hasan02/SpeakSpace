from enum import StrEnum

from sqlalchemy import Boolean, CheckConstraint, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, validates

from app.core.enums import EnglishLevel
from app.db.base import Base, TimeStampMixin, UUIDPrimaryKeyMixin
from app.db.types import string_enum


class LearningGoal(StrEnum):
    GENERAL = "general"
    IELTS = "ielts"
    PROFESSIONAL = "professional"


class User(UUIDPrimaryKeyMixin, TimeStampMixin, Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint("email = lower(email)", name="email_lowercase"),)

    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(100))
    hashed_password: Mapped[str] = mapped_column(String(255))
    english_level: Mapped[EnglishLevel] = mapped_column(
        string_enum(EnglishLevel, "english_level"),
        default=EnglishLevel.INTERMEDIATE,
        server_default=EnglishLevel.INTERMEDIATE.value,
    )
    learning_goal: Mapped[LearningGoal] = mapped_column(
        string_enum(LearningGoal, "learning_goal"),
        default=LearningGoal.GENERAL,
        server_default=LearningGoal.GENERAL.value,
    )
    native_language: Mapped[str | None] = mapped_column(String(50))
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true"
    )
    token_version: Mapped[int] = mapped_column(Integer, default=0, server_default="0")

    @validates("email")
    def normalize_email(self, _key: str, value: str) -> str:
        return value.strip().lower()

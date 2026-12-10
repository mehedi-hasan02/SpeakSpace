import uuid
from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)

from app.core.enums import EnglishLevel
from app.modules.users.models import LearningGoal


def strip_required_text(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("must not be empty")
    return value


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def lowercase_email(cls, value: str) -> str:
        return value.lower()

    _strip_full_name = field_validator("full_name")(strip_required_text)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    full_name: str
    english_level: EnglishLevel
    learning_goal: LearningGoal
    native_language: str | None
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class ProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=100)
    english_level: EnglishLevel | None = None
    learning_goal: LearningGoal | None = None
    native_language: str | None = Field(default=None, max_length=50)

    @field_validator("full_name")
    @classmethod
    def strip_full_name(cls, value: str | None) -> str | None:
        return None if value is None else strip_required_text(value)

    @field_validator("native_language")
    @classmethod
    def blank_language_means_none(cls, value: str | None) -> str | None:
        return (value or "").strip() or None

    @model_validator(mode="after")
    def required_fields_not_null(self) -> "ProfileUpdate":
        for name in ("full_name", "english_level", "learning_goal"):
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"{name} cannot be null")
        return self


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)

    @model_validator(mode="after")
    def new_password_differs(self) -> "PasswordChange":
        if self.new_password == self.current_password:
            raise ValueError("new password must be different from the current one")
        return self

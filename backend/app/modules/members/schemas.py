import uuid
from datetime import datetime
from typing import ClassVar

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.enums import EnglishLevel
from app.core.schemas import PartialUpdate
from app.core.validators import optional_required_text, optional_text, required_text
from app.modules.members.models import Voice

REQUIRED_TEXT_FIELDS = ("name", "role", "personality", "speaking_style")


class MemberCreate(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    role: str = Field(min_length=1, max_length=100)
    personality: str = Field(min_length=1, max_length=1000)
    speaking_style: str = Field(min_length=1, max_length=300)
    voice: Voice
    english_level: EnglishLevel | None = None
    instructions: str | None = Field(default=None, max_length=2000)

    _clean_required = field_validator(*REQUIRED_TEXT_FIELDS)(required_text)
    _clean_instructions = field_validator("instructions")(optional_text)


class MemberUpdate(PartialUpdate):
    nullable_fields: ClassVar[frozenset[str]] = frozenset({"instructions"})

    name: str | None = Field(default=None, min_length=1, max_length=50)
    role: str | None = Field(default=None, min_length=1, max_length=100)
    personality: str | None = Field(default=None, min_length=1, max_length=1000)
    speaking_style: str | None = Field(default=None, min_length=1, max_length=300)
    voice: Voice | None = None
    english_level: EnglishLevel | None = None
    instructions: str | None = Field(default=None, max_length=2000)

    _clean_required = field_validator(*REQUIRED_TEXT_FIELDS)(optional_required_text)
    _clean_instructions = field_validator("instructions")(optional_text)


class MemberResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    community_id: uuid.UUID
    name: str
    role: str
    personality: str
    speaking_style: str
    voice: Voice
    english_level: EnglishLevel
    instructions: str | None
    created_at: datetime

import uuid
from datetime import datetime
from typing import ClassVar

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.enums import EnglishLevel
from app.core.schemas import PartialUpdate
from app.core.validators import optional_required_text, optional_text, required_text
from app.modules.communities.models import (
    MAX_SESSION_MINUTES,
    MIN_SESSION_MINUTES,
    CommunityType,
    ConversationStyle,
)
from app.modules.members.models import Voice
from app.modules.members.schemas import MemberResponse

MAX_TOPICS = 10


def clean_topics(topics: list[str] | None) -> list[str] | None:
    if topics is None:
        return None
    cleaned: list[str] = []
    seen: set[str] = set()
    for topic in topics:
        topic = topic.strip()
        if topic and topic.lower() not in seen:
            seen.add(topic.lower())
            cleaned.append(topic)
    return cleaned


class CommunityCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=2000)
    community_type: CommunityType
    topics: list[str] = Field(default_factory=list, max_length=MAX_TOPICS)
    english_level: EnglishLevel
    conversation_style: ConversationStyle
    session_minutes: int = Field(
        default=10, ge=MIN_SESSION_MINUTES, le=MAX_SESSION_MINUTES
    )

    _clean_name = field_validator("name")(required_text)
    _clean_description = field_validator("description")(optional_text)
    _clean_topics = field_validator("topics")(clean_topics)


class CommunityUpdate(PartialUpdate):
    nullable_fields: ClassVar[frozenset[str]] = frozenset({"description"})

    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=2000)
    community_type: CommunityType | None = None
    topics: list[str] | None = Field(default=None, max_length=MAX_TOPICS)
    english_level: EnglishLevel | None = None
    conversation_style: ConversationStyle | None = None
    session_minutes: int | None = Field(
        default=None, ge=MIN_SESSION_MINUTES, le=MAX_SESSION_MINUTES
    )

    _clean_name = field_validator("name")(optional_required_text)
    _clean_description = field_validator("description")(optional_text)
    _clean_topics = field_validator("topics")(clean_topics)


class CommunityResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str | None
    community_type: CommunityType
    topics: list[str]
    english_level: EnglishLevel
    conversation_style: ConversationStyle
    session_minutes: int
    members: list[MemberResponse]
    created_at: datetime
    updated_at: datetime


class CommunityFromTemplate(BaseModel):
    template_key: str = Field(min_length=1, max_length=50)
    name: str | None = Field(default=None, max_length=100)

    _clean_name = field_validator("name")(optional_text)


class MemberTemplateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    role: str
    personality: str
    speaking_style: str
    voice: Voice


class CommunityTemplateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    key: str
    name: str
    description: str
    community_type: CommunityType
    topics: list[str]
    english_level: EnglishLevel
    conversation_style: ConversationStyle
    session_minutes: int
    members: list[MemberTemplateResponse]

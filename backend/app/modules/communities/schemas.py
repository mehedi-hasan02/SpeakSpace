import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.enums import EnglishLevel
from app.modules.communities.models import (
    MAX_SESSION_MINUTES,
    MIN_SESSION_MINUTES,
    CommunityType,
    ConversationStyle,
)

MAX_TOPICS = 10


def clean_topics(topics: list[str]) -> list[str]:
    cleaned: list[str] = []
    seen: set[str] = set()
    for topic in topics:
        topic = topic.strip()
        if topic and topic.lower() not in seen:
            seen.add(topic.lower())
            cleaned.append(topic)
    return cleaned


def clean_name(name: str) -> str:
    name = name.strip()
    if not name:
        raise ValueError("must not be empty")
    return name


def clean_description(description: str | None) -> str | None:
    return (description or "").strip() or None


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

    _clean_name = field_validator("name")(clean_name)
    _clean_description = field_validator("description")(clean_description)
    _clean_topics = field_validator("topics")(clean_topics)


class CommunityUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=2000)
    community_type: CommunityType | None = None
    topics: list[str] | None = Field(default=None, max_length=MAX_TOPICS)
    english_level: EnglishLevel | None = None
    conversation_style: ConversationStyle | None = None
    session_minutes: int | None = Field(
        default=None, ge=MIN_SESSION_MINUTES, le=MAX_SESSION_MINUTES
    )

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        return None if value is None else clean_name(value)

    @field_validator("topics")
    @classmethod
    def strip_topics(cls, value: list[str] | None) -> list[str] | None:
        return None if value is None else clean_topics(value)

    _clean_description = field_validator("description")(clean_description)

    @model_validator(mode="after")
    def required_fields_not_null(self) -> "CommunityUpdate":
        nullable = {"description"}
        for name in self.model_fields_set - nullable:
            if getattr(self, name) is None:
                raise ValueError(f"{name} cannot be null")
        return self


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
    created_at: datetime
    updated_at: datetime

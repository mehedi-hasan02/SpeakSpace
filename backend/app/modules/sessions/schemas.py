import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.modules.sessions.models import SessionStatus, Speaker


class SessionCreate(BaseModel):
    community_id: uuid.UUID


class SessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    community_id: uuid.UUID
    status: SessionStatus
    room_name: str
    planned_minutes: int
    started_at: datetime | None
    ended_at: datetime | None
    created_at: datetime


class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    speaker: Speaker
    member_id: uuid.UUID | None
    speaker_name: str
    text: str
    start_ms: int
    end_ms: int
    interrupted: bool


class SessionDetailResponse(SessionResponse):
    messages: list[MessageResponse]


class SessionAllowanceResponse(BaseModel):
    limit: int | None
    used: int
    remaining: int | None
    available_at: datetime | None


class JoinResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    token: str
    url: str
    room_name: str
    identity: str
    expires_in: int

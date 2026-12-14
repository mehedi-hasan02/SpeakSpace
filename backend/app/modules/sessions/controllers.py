import uuid

from fastapi import APIRouter, status

from app.integrations.livekit.tokens import JoinToken
from app.modules.sessions.dependencies import SessionServiceDep
from app.modules.sessions.models import PracticeSession
from app.modules.sessions.schemas import (
    JoinResponse,
    SessionAllowanceResponse,
    SessionCreate,
    SessionDetailResponse,
    SessionResponse,
)
from app.modules.users.dependencies import CurrentUserDep

sessions_router = APIRouter(prefix="/sessions", tags=["sessions"])


@sessions_router.get("", response_model=list[SessionResponse])
async def list_sessions(
    user: CurrentUserDep, service: SessionServiceDep
) -> list[PracticeSession]:
    return await service.list_owned(user)


@sessions_router.post(
    "", response_model=SessionResponse, status_code=status.HTTP_201_CREATED
)
async def start_session(
    data: SessionCreate, user: CurrentUserDep, service: SessionServiceDep
) -> PracticeSession:
    return await service.start(data, user)


@sessions_router.get("/allowance", response_model=SessionAllowanceResponse)
async def get_session_allowance(
    user: CurrentUserDep, service: SessionServiceDep
) -> SessionAllowanceResponse:
    return await service.allowance(user)


@sessions_router.get("/{session_id}", response_model=SessionDetailResponse)
async def get_practice_session(
    session_id: uuid.UUID, user: CurrentUserDep, service: SessionServiceDep
) -> PracticeSession:
    return await service.get(session_id, user, with_messages=True)


@sessions_router.post("/{session_id}/join", response_model=JoinResponse)
async def join_session(
    session_id: uuid.UUID, user: CurrentUserDep, service: SessionServiceDep
) -> JoinToken:
    return await service.join(session_id, user)


@sessions_router.post("/{session_id}/end", response_model=SessionResponse)
async def end_session(
    session_id: uuid.UUID, user: CurrentUserDep, service: SessionServiceDep
) -> PracticeSession:
    return await service.end(session_id, user)

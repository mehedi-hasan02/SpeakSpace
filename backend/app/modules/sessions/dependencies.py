from typing import Annotated

from fastapi import Depends

from app.core.config import get_settings
from app.db.session import SessionDep
from app.integrations.livekit.dependencies import RoomGatewayDep
from app.modules.communities.dependencies import CommunityServiceDep
from app.modules.reports.repositories import ReportRepository
from app.modules.sessions.repositories import SessionRepository
from app.modules.sessions.services import SessionService
from app.workers.dependencies import EvaluationQueueDep


def get_session_repository(session: SessionDep) -> SessionRepository:
    return SessionRepository(session)


SessionRepositoryDep = Annotated[SessionRepository, Depends(get_session_repository)]


def get_session_service(
    repo: SessionRepositoryDep,
    communities: CommunityServiceDep,
    rooms: RoomGatewayDep,
    evaluations: EvaluationQueueDep,
    session: SessionDep,
) -> SessionService:
    return SessionService(
        repo,
        communities,
        rooms,
        get_settings(),
        ReportRepository(session),
        evaluations,
    )


SessionServiceDep = Annotated[SessionService, Depends(get_session_service)]

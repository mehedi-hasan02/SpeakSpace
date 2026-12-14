import json
import logging
import math
import uuid
from datetime import UTC, datetime, timedelta

from app.core.config import Settings
from app.core.exceptions.errors import (
    BusinessRuleError,
    ConflictError,
    NotFoundError,
    TooManyRequestsError,
    UpstreamError,
)
from app.integrations.livekit.base import RoomGateway
from app.integrations.livekit.tokens import JoinToken, create_join_token
from app.modules.communities.services import CommunityService
from app.modules.reports.repositories import ReportRepository
from app.modules.sessions.models import (
    MIN_MEMBERS_PER_SESSION,
    PracticeSession,
    SessionStatus,
)
from app.modules.sessions.repositories import SessionRepository
from app.modules.sessions.schemas import SessionAllowanceResponse, SessionCreate
from app.modules.users.models import User
from app.workers.queue import EvaluationQueue

logger = logging.getLogger(__name__)

SESSION_LIMIT_WINDOW = timedelta(hours=24)


def room_name_for(session_id: uuid.UUID) -> str:
    return f"session-{session_id}"


def learner_identity(user_id: uuid.UUID) -> str:
    return f"user-{user_id}"


def wait_text(seconds: float) -> str:
    hours, minutes = divmod(max(1, math.ceil(seconds / 60)), 60)
    if hours and minutes:
        return f"{hours} h {minutes} min"
    if hours:
        return f"{hours} h"
    return f"{minutes} min"


class SessionService:
    def __init__(
        self,
        repo: SessionRepository,
        communities: CommunityService,
        rooms: RoomGateway,
        settings: Settings,
        reports: ReportRepository,
        evaluations: EvaluationQueue,
    ) -> None:
        self.repo = repo
        self.communities = communities
        self.rooms = rooms
        self.settings = settings
        self.reports = reports
        self.evaluations = evaluations

    async def list_owned(self, owner: User) -> list[PracticeSession]:
        return await self.repo.list_for_owner(owner.id)

    async def get(
        self, session_id: uuid.UUID, owner: User, with_messages: bool = False
    ) -> PracticeSession:
        practice_session = await self.repo.get_owned(
            session_id, owner.id, with_messages=with_messages
        )
        if practice_session is None:
            raise NotFoundError("Session", session_id)
        return practice_session

    async def allowance(self, owner: User) -> SessionAllowanceResponse:
        limit = self.settings.DAILY_SESSION_LIMIT
        now = datetime.now(UTC)
        since = now - SESSION_LIMIT_WINDOW
        started = await self.repo.start_times_since(owner.id, since)
        used = len(started)
        if limit == 0:
            return SessionAllowanceResponse(
                limit=None, used=used, remaining=None, available_at=None
            )
        remaining = max(0, limit - used)
        available_at = (
            started[used - limit] + SESSION_LIMIT_WINDOW if remaining == 0 else None
        )
        return SessionAllowanceResponse(
            limit=limit, used=used, remaining=remaining, available_at=available_at
        )

    async def start(self, data: SessionCreate, owner: User) -> PracticeSession:
        community = await self.communities.get(data.community_id, owner)
        if len(community.members) < MIN_MEMBERS_PER_SESSION:
            raise BusinessRuleError(
                f"A session needs at least {MIN_MEMBERS_PER_SESSION} AI members.",
                code="NOT_ENOUGH_MEMBERS",
            )
        if await self.repo.has_open_session(owner.id):
            raise ConflictError(
                "Finish your current session before starting a new one.",
                code="SESSION_ALREADY_OPEN",
            )
        allowance = await self.allowance(owner)
        if allowance.available_at is not None:
            wait = (allowance.available_at - datetime.now(UTC)).total_seconds()
            raise TooManyRequestsError(
                f"You have used your {allowance.limit} practice sessions for the last "
                f"24 hours. Your next session opens in {wait_text(wait)}.",
                code="DAILY_SESSION_LIMIT",
                details={
                    "limit": allowance.limit,
                    "available_at": allowance.available_at.isoformat(),
                },
            )

        session_id = uuid.uuid4()
        practice_session = await self.repo.add(
            PracticeSession(
                id=session_id,
                user_id=owner.id,
                community_id=community.id,
                room_name=room_name_for(session_id),
                planned_minutes=community.session_minutes,
            )
        )
        agent_metadata = json.dumps({"session_id": str(session_id)})
        await self.rooms.create_room(practice_session.room_name, agent_metadata)
        return practice_session

    async def join(self, session_id: uuid.UUID, owner: User) -> JoinToken:
        practice_session = await self.get(session_id, owner)
        if not practice_session.is_open:
            raise ConflictError("This session has already ended.", code="SESSION_ENDED")
        return create_join_token(
            self.settings,
            room_name=practice_session.room_name,
            identity=learner_identity(owner.id),
            display_name=owner.full_name,
        )

    async def end(self, session_id: uuid.UUID, owner: User) -> PracticeSession:
        practice_session = await self.get(session_id, owner)
        if not practice_session.is_open:
            return practice_session

        practice_session.status = SessionStatus.ENDED
        practice_session.ended_at = datetime.now(UTC)
        await self.repo.save(practice_session)
        await self.reports.add_pending(practice_session.id, owner.id)
        await self.evaluations.enqueue_evaluation(practice_session.id)
        try:
            await self.rooms.delete_room(practice_session.room_name)
        except UpstreamError:
            logger.warning(
                "Session %s ended but room %s is left to expire",
                practice_session.id,
                practice_session.room_name,
            )
        return practice_session

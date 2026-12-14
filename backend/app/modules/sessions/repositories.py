import uuid
from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.sessions.models import OPEN_STATUSES, PracticeSession, SessionStatus


class SessionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_for_owner(self, owner_id: uuid.UUID) -> list[PracticeSession]:
        stmt = (
            select(PracticeSession)
            .where(PracticeSession.user_id == owner_id)
            .order_by(PracticeSession.created_at.desc())
        )
        return list((await self.session.scalars(stmt)).all())

    async def get_owned(
        self, session_id: uuid.UUID, owner_id: uuid.UUID, with_messages: bool = False
    ) -> PracticeSession | None:
        stmt = select(PracticeSession).where(
            PracticeSession.id == session_id, PracticeSession.user_id == owner_id
        )
        if with_messages:
            stmt = stmt.options(selectinload(PracticeSession.messages))
        return await self.session.scalar(stmt)

    async def has_open_session(self, owner_id: uuid.UUID) -> bool:
        stmt = select(PracticeSession.id).where(
            PracticeSession.user_id == owner_id,
            PracticeSession.status.in_(OPEN_STATUSES),
        )
        return await self.session.scalar(stmt.limit(1)) is not None

    async def start_times_since(
        self, owner_id: uuid.UUID, since: datetime
    ) -> list[datetime]:
        stmt = (
            select(PracticeSession.created_at)
            .where(
                PracticeSession.user_id == owner_id,
                PracticeSession.created_at > since,
                PracticeSession.status != SessionStatus.FAILED,
            )
            .order_by(PracticeSession.created_at)
        )
        return list((await self.session.scalars(stmt)).all())

    async def fail_unstarted(self, created_before: datetime) -> list[str]:
        stmt = (
            update(PracticeSession)
            .where(
                PracticeSession.status == SessionStatus.CREATED,
                PracticeSession.created_at < created_before,
            )
            .values(status=SessionStatus.FAILED, ended_at=datetime.now(UTC))
            .returning(PracticeSession.room_name)
        )
        return list((await self.session.scalars(stmt)).all())

    async def add(self, practice_session: PracticeSession) -> PracticeSession:
        self.session.add(practice_session)
        return await self.save(practice_session)

    async def save(self, practice_session: PracticeSession) -> PracticeSession:
        await self.session.flush()
        await self.session.refresh(practice_session)
        return practice_session

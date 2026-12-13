import uuid
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.reports.models import ReportStatus, SessionReport


class ReportRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add_pending(self, session_id: uuid.UUID, user_id: uuid.UUID) -> None:
        await self.session.execute(
            insert(SessionReport)
            .values(session_id=session_id, user_id=user_id)
            .on_conflict_do_nothing(index_elements=[SessionReport.session_id])
        )

    async def get_for_session(self, session_id: uuid.UUID) -> SessionReport | None:
        return await self.session.scalar(
            select(SessionReport).where(SessionReport.session_id == session_id)
        )

    async def pending_session_ids(self, created_before: datetime) -> list[uuid.UUID]:
        stmt = select(SessionReport.session_id).where(
            SessionReport.status == ReportStatus.PENDING,
            SessionReport.created_at < created_before,
        )
        return list((await self.session.scalars(stmt)).all())

    async def fail_pending(self, session_id: uuid.UUID, error: str) -> None:
        await self.session.execute(
            update(SessionReport)
            .where(
                SessionReport.session_id == session_id,
                SessionReport.status == ReportStatus.PENDING,
            )
            .values(status=ReportStatus.FAILED, error=error)
        )

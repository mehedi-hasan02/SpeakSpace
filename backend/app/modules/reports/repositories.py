import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import Select, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.communities.models import Community
from app.modules.reports.models import ReportStatus, SessionReport
from app.modules.sessions.models import PracticeSession


@dataclass(frozen=True)
class ReportRow:
    report: SessionReport
    community_id: uuid.UUID
    community_name: str
    session_started_at: datetime


def report_rows() -> Select[SessionReport, uuid.UUID, str, datetime]:
    return (
        select(
            SessionReport,
            PracticeSession.community_id,
            Community.name,
            PracticeSession.created_at,
        )
        .join(PracticeSession, PracticeSession.id == SessionReport.session_id)
        .join(Community, Community.id == PracticeSession.community_id)
    )


async def fetch_rows(
    session: AsyncSession, stmt: Select[SessionReport, uuid.UUID, str, datetime]
) -> list[ReportRow]:
    result = await session.execute(stmt)
    return [
        ReportRow(report, community_id, community_name, started_at)
        for report, community_id, community_name, started_at in result.all()
    ]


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

    async def pending_session_ids(self, changed_before: datetime) -> list[uuid.UUID]:
        stmt = select(SessionReport.session_id).where(
            SessionReport.status == ReportStatus.PENDING,
            SessionReport.updated_at < changed_before,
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

    async def get_owned_for_session(
        self, session_id: uuid.UUID, owner_id: uuid.UUID
    ) -> SessionReport | None:
        return await self.session.scalar(
            select(SessionReport).where(
                SessionReport.session_id == session_id,
                SessionReport.user_id == owner_id,
            )
        )

    async def save(self, report: SessionReport) -> SessionReport:
        await self.session.flush()
        await self.session.refresh(report)
        return report

    async def list_for_owner(self, owner_id: uuid.UUID, limit: int) -> list[ReportRow]:
        stmt = (
            report_rows()
            .where(SessionReport.user_id == owner_id)
            .order_by(PracticeSession.created_at.desc())
            .limit(limit)
        )
        return await fetch_rows(self.session, stmt)

    async def completed_for_owner(
        self, owner_id: uuid.UUID, limit: int
    ) -> list[ReportRow]:
        stmt = (
            report_rows()
            .where(
                SessionReport.user_id == owner_id,
                SessionReport.status == ReportStatus.COMPLETED,
            )
            .order_by(PracticeSession.created_at.desc())
            .limit(limit)
        )
        rows = await fetch_rows(self.session, stmt)
        return rows[::-1]

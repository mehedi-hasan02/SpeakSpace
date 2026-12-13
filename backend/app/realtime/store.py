import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select, update

from app.db.all_models import Community, Message, PracticeSession, User
from app.db.session import SessionFactory, session_scope
from app.modules.reports.repositories import ReportRepository
from app.modules.sessions.models import OPEN_STATUSES, SessionStatus, Speaker
from app.realtime.personas import CommunityContext, MemberPersona

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ConversationSetup:
    session_id: uuid.UUID
    planned_minutes: int
    learner_name: str
    community: CommunityContext
    members: tuple[MemberPersona, ...]


def first_name(full_name: str) -> str:
    parts = full_name.split()
    return parts[0] if parts else "there"


def build_setup(
    practice_session: PracticeSession, community: Community, user: User
) -> ConversationSetup:
    return ConversationSetup(
        session_id=practice_session.id,
        planned_minutes=practice_session.planned_minutes,
        learner_name=first_name(user.full_name),
        community=CommunityContext(
            name=community.name,
            description=community.description,
            community_type=community.community_type.value,
            conversation_style=community.conversation_style.value,
            english_level=community.english_level,
            topics=tuple(community.topics),
        ),
        members=tuple(
            MemberPersona(
                id=member.id,
                name=member.name,
                role=member.role,
                personality=member.personality,
                speaking_style=member.speaking_style,
                voice=member.voice.value,
                instructions=member.instructions,
            )
            for member in community.members
        ),
    )


class ConversationStore:
    def __init__(
        self, session_id: uuid.UUID, session_factory: SessionFactory = session_scope
    ) -> None:
        self.session_id = session_id
        self.session_factory = session_factory

    async def load_setup(self) -> ConversationSetup | None:
        async with self.session_factory() as db:
            row = (
                await db.execute(
                    select(PracticeSession, Community, User)
                    .join(Community, Community.id == PracticeSession.community_id)
                    .join(User, User.id == PracticeSession.user_id)
                    .where(
                        PracticeSession.id == self.session_id,
                        PracticeSession.status.in_(OPEN_STATUSES),
                    )
                )
            ).one_or_none()
            if row is None:
                return None
            practice_session, community, user = row
            return build_setup(practice_session, community, user)

    async def mark_active(self) -> None:
        async with self.session_factory() as db:
            await db.execute(
                update(PracticeSession)
                .where(
                    PracticeSession.id == self.session_id,
                    PracticeSession.status == SessionStatus.CREATED,
                )
                .values(status=SessionStatus.ACTIVE, started_at=datetime.now(UTC))
            )

    async def save_message(
        self,
        speaker: Speaker,
        speaker_name: str,
        text: str,
        start_ms: int,
        end_ms: int,
        member_id: uuid.UUID | None = None,
        interrupted: bool = False,
    ) -> None:
        try:
            async with self.session_factory() as db:
                db.add(
                    Message(
                        session_id=self.session_id,
                        speaker=speaker,
                        member_id=member_id,
                        speaker_name=speaker_name,
                        text=text,
                        start_ms=start_ms,
                        end_ms=max(start_ms, end_ms),
                        interrupted=interrupted,
                    )
                )
        except Exception:
            logger.exception("Could not save a message for %s", self.session_id)

    async def finish(self, status: SessionStatus, usage: dict[str, Any]) -> bool:
        async with self.session_factory() as db:
            await db.execute(
                update(PracticeSession)
                .where(
                    PracticeSession.id == self.session_id,
                    PracticeSession.status.in_(OPEN_STATUSES),
                )
                .values(status=status, ended_at=datetime.now(UTC))
            )
            final_status, user_id = (
                await db.execute(
                    update(PracticeSession)
                    .where(PracticeSession.id == self.session_id)
                    .values(usage=usage)
                    .returning(PracticeSession.status, PracticeSession.user_id)
                )
            ).one()
            if final_status is not SessionStatus.ENDED:
                return False
            await ReportRepository(db).add_pending(self.session_id, user_id)
            return True

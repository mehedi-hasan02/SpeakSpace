from datetime import UTC, datetime, timedelta

from httpx import AsyncClient
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.sessions.models import PracticeSession, SessionStatus
from app.realtime.worker import LEARNER_JOIN_TIMEOUT_SECONDS
from app.workers.evaluator import UNSTARTED_SESSION_LIMIT, fail_unstarted_sessions
from tests.conftest import FakeRoomGateway
from tests.helpers import add_practice_session, sign_up


async def session_of_age(
    client: AsyncClient,
    db_session: AsyncSession,
    email: str,
    status: SessionStatus,
    age: timedelta,
    now: datetime,
) -> PracticeSession:
    headers = await sign_up(client, email=email)
    practice_session = await add_practice_session(
        client, db_session, headers, status=status
    )
    await db_session.execute(
        update(PracticeSession)
        .where(PracticeSession.id == practice_session.id)
        .values(created_at=now - age)
    )
    return practice_session


async def status_of(
    db_session: AsyncSession, practice_session: PracticeSession
) -> SessionStatus:
    status = await db_session.scalar(
        select(PracticeSession.status).where(PracticeSession.id == practice_session.id)
    )
    assert status is not None
    return status


async def test_the_sweep_waits_longer_than_the_agent_waits_for_the_learner() -> None:
    assert UNSTARTED_SESSION_LIMIT.total_seconds() > LEARNER_JOIN_TIMEOUT_SECONDS


async def test_a_session_that_never_started_is_failed_and_its_room_closed(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    now = datetime.now(UTC)
    stuck = await session_of_age(
        client,
        db_session,
        "stuck@example.com",
        SessionStatus.CREATED,
        timedelta(minutes=7),
        now,
    )
    rooms = FakeRoomGateway()

    closed = await fail_unstarted_sessions(db_session, rooms, now)

    assert closed == [stuck.room_name]
    assert rooms.deleted == [stuck.room_name]
    assert await status_of(db_session, stuck) is SessionStatus.FAILED
    ended_at = await db_session.scalar(
        select(PracticeSession.ended_at).where(PracticeSession.id == stuck.id)
    )
    assert ended_at is not None


async def test_young_and_running_sessions_are_left_alone(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    now = datetime.now(UTC)
    joining = await session_of_age(
        client,
        db_session,
        "joining@example.com",
        SessionStatus.CREATED,
        timedelta(minutes=4),
        now,
    )
    running = await session_of_age(
        client,
        db_session,
        "running@example.com",
        SessionStatus.ACTIVE,
        timedelta(minutes=30),
        now,
    )
    rooms = FakeRoomGateway()

    closed = await fail_unstarted_sessions(db_session, rooms, now)

    assert closed == []
    assert rooms.deleted == []
    assert await status_of(db_session, joining) is SessionStatus.CREATED
    assert await status_of(db_session, running) is SessionStatus.ACTIVE


async def test_a_session_is_failed_even_when_the_voice_server_is_down(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    now = datetime.now(UTC)
    stuck = await session_of_age(
        client,
        db_session,
        "offline@example.com",
        SessionStatus.CREATED,
        timedelta(minutes=10),
        now,
    )
    rooms = FakeRoomGateway()
    rooms.available = False

    closed = await fail_unstarted_sessions(db_session, rooms, now)

    assert closed == [stuck.room_name]
    assert await status_of(db_session, stuck) is SessionStatus.FAILED


async def test_a_failed_stuck_session_lets_the_learner_start_again(
    client: AsyncClient, db_session: AsyncSession, rooms: FakeRoomGateway
) -> None:
    now = datetime.now(UTC)
    headers = await sign_up(client, email="again@example.com")
    stuck = await add_practice_session(
        client, db_session, headers, status=SessionStatus.CREATED
    )
    await db_session.execute(
        update(PracticeSession)
        .where(PracticeSession.id == stuck.id)
        .values(created_at=now - timedelta(minutes=8))
    )
    await fail_unstarted_sessions(db_session, rooms, now)

    response = await client.post(
        "/api/v1/sessions",
        headers=headers,
        json={"community_id": str(stuck.community_id)},
    )

    assert response.status_code == 201, response.text

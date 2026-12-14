import uuid
from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.modules.sessions.models import PracticeSession, SessionStatus
from app.modules.sessions.services import wait_text
from tests.conftest import FakeRoomGateway
from tests.helpers import add_practice_session, create_techtalk, sign_up

LIMIT = 3


@pytest.fixture(autouse=True)
def daily_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "DAILY_SESSION_LIMIT", LIMIT)


async def add_sessions(
    client: AsyncClient,
    db_session: AsyncSession,
    headers: dict[str, str],
    community_id: str,
    count: int,
    status: SessionStatus = SessionStatus.ENDED,
) -> list[PracticeSession]:
    return [
        await add_practice_session(
            client, db_session, headers, status, uuid.UUID(community_id)
        )
        for _ in range(count)
    ]


async def backdate(
    db_session: AsyncSession, practice_session: PracticeSession, hours: float
) -> datetime:
    created_at = datetime.now(UTC) - timedelta(hours=hours)
    await db_session.execute(
        update(PracticeSession)
        .where(PracticeSession.id == practice_session.id)
        .values(created_at=created_at)
    )
    return created_at


async def start(client: AsyncClient, headers: dict[str, str], community_id: str) -> int:
    response = await client.post(
        "/api/v1/sessions", headers=headers, json={"community_id": community_id}
    )
    return response.status_code


async def test_allowance_counts_the_sessions_of_the_last_day(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers = await sign_up(client)
    community_id = await create_techtalk(client, headers)
    await add_sessions(client, db_session, headers, community_id, 2)

    response = await client.get("/api/v1/sessions/allowance", headers=headers)

    assert response.status_code == 200
    assert response.json() == {
        "limit": LIMIT,
        "used": 2,
        "remaining": 1,
        "available_at": None,
    }


async def test_session_over_the_limit_is_refused(
    client: AsyncClient, rooms: FakeRoomGateway, db_session: AsyncSession
) -> None:
    headers = await sign_up(client)
    community_id = await create_techtalk(client, headers)
    oldest, *_ = await add_sessions(client, db_session, headers, community_id, LIMIT)
    oldest_at = await backdate(db_session, oldest, hours=20)

    response = await client.post(
        "/api/v1/sessions", headers=headers, json={"community_id": community_id}
    )

    assert response.status_code == 429
    error = response.json()["error"]
    assert error["code"] == "DAILY_SESSION_LIMIT"
    assert error["message"].startswith("You have used your 3 practice sessions")
    assert error["message"].endswith("Your next session opens in 4 h.")
    assert error["details"]["limit"] == LIMIT
    available_at = datetime.fromisoformat(error["details"]["available_at"])
    assert available_at == oldest_at + timedelta(hours=24)
    assert rooms.rooms == {}


async def test_allowance_says_when_the_next_session_opens(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers = await sign_up(client)
    community_id = await create_techtalk(client, headers)
    sessions = await add_sessions(client, db_session, headers, community_id, LIMIT)
    await backdate(db_session, sessions[0], hours=10)
    oldest_at = await backdate(db_session, sessions[1], hours=23)

    allowance = (await client.get("/api/v1/sessions/allowance", headers=headers)).json()

    assert allowance["remaining"] == 0
    assert datetime.fromisoformat(allowance["available_at"]) == oldest_at + timedelta(
        hours=24
    )


async def test_failed_sessions_do_not_count(
    client: AsyncClient, rooms: FakeRoomGateway, db_session: AsyncSession
) -> None:
    headers = await sign_up(client)
    community_id = await create_techtalk(client, headers)
    await add_sessions(
        client, db_session, headers, community_id, LIMIT, SessionStatus.FAILED
    )

    assert await start(client, headers, community_id) == 201


async def test_sessions_older_than_a_day_do_not_count(
    client: AsyncClient, rooms: FakeRoomGateway, db_session: AsyncSession
) -> None:
    headers = await sign_up(client)
    community_id = await create_techtalk(client, headers)
    for practice_session in await add_sessions(
        client, db_session, headers, community_id, LIMIT
    ):
        await backdate(db_session, practice_session, hours=25)

    assert await start(client, headers, community_id) == 201


async def test_other_learners_sessions_do_not_count(
    client: AsyncClient, rooms: FakeRoomGateway, db_session: AsyncSession
) -> None:
    other = await sign_up(client, email="other@example.com")
    other_community = await create_techtalk(client, other)
    await add_sessions(client, db_session, other, other_community, LIMIT)
    headers = await sign_up(client)
    community_id = await create_techtalk(client, headers)

    allowance = (await client.get("/api/v1/sessions/allowance", headers=headers)).json()

    assert allowance["used"] == 0
    assert await start(client, headers, community_id) == 201


async def test_limit_of_zero_turns_the_limit_off(
    client: AsyncClient,
    rooms: FakeRoomGateway,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(get_settings(), "DAILY_SESSION_LIMIT", 0)
    headers = await sign_up(client)
    community_id = await create_techtalk(client, headers)
    await add_sessions(client, db_session, headers, community_id, LIMIT)

    allowance = (await client.get("/api/v1/sessions/allowance", headers=headers)).json()

    assert allowance == {
        "limit": None,
        "used": LIMIT,
        "remaining": None,
        "available_at": None,
    }
    assert await start(client, headers, community_id) == 201


@pytest.mark.parametrize(
    ("seconds", "text"),
    [
        (5, "1 min"),
        (59 * 60, "59 min"),
        (3 * 3600, "3 h"),
        (5 * 3600 + 19 * 60 + 30, "5 h 20 min"),
    ],
)
def test_wait_text_rounds_up_to_whole_minutes(seconds: float, text: str) -> None:
    assert wait_text(seconds) == text

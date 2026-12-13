import json
import uuid
from datetime import timedelta
from typing import Any

import jwt
import pytest
from httpx import AsyncClient
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions.errors import UpstreamError
from app.integrations.livekit.dependencies import get_room_gateway
from app.main import app
from app.modules.reports.models import ReportStatus, SessionReport
from app.modules.sessions.models import Message, PracticeSession, Speaker
from tests.conftest import FakeEvaluationQueue
from tests.helpers import create_community, sign_up


class FakeRoomGateway:
    def __init__(self) -> None:
        self.rooms: dict[str, dict[str, Any]] = {}
        self.deleted: list[str] = []
        self.available = True

    async def create_room(self, room_name: str, agent_metadata: str) -> None:
        if not self.available:
            raise UpstreamError("The voice server is not available.")
        self.rooms[room_name] = json.loads(agent_metadata)

    async def delete_room(self, room_name: str) -> None:
        if not self.available:
            raise UpstreamError("The voice server is not available.")
        self.deleted.append(room_name)


@pytest.fixture
def rooms(client: AsyncClient) -> FakeRoomGateway:
    gateway = FakeRoomGateway()
    app.dependency_overrides[get_room_gateway] = lambda: gateway
    return gateway


async def create_techtalk(client: AsyncClient, headers: dict[str, str]) -> str:
    response = await client.post(
        "/api/v1/communities/from-template",
        headers=headers,
        json={"template_key": "techtalk"},
    )
    assert response.status_code == 201, response.text
    community_id: str = response.json()["id"]
    return community_id


async def start_session(
    client: AsyncClient, headers: dict[str, str], community_id: str
) -> dict[str, Any]:
    response = await client.post(
        "/api/v1/sessions", headers=headers, json={"community_id": community_id}
    )
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


async def test_start_session_creates_room_and_dispatches_agent(
    client: AsyncClient, rooms: FakeRoomGateway
) -> None:
    headers = await sign_up(client)
    community_id = await create_techtalk(client, headers)

    session = await start_session(client, headers, community_id)

    assert session["status"] == "created"
    assert session["planned_minutes"] == 10
    assert session["room_name"] == f"session-{session['id']}"
    assert rooms.rooms == {session["room_name"]: {"session_id": session["id"]}}


async def test_session_needs_at_least_two_members(
    client: AsyncClient, rooms: FakeRoomGateway
) -> None:
    headers = await sign_up(client)
    community = await create_community(client, headers)

    response = await client.post(
        "/api/v1/sessions", headers=headers, json={"community_id": community["id"]}
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "NOT_ENOUGH_MEMBERS"
    assert rooms.rooms == {}


async def test_only_one_open_session_at_a_time(
    client: AsyncClient, rooms: FakeRoomGateway
) -> None:
    headers = await sign_up(client)
    community_id = await create_techtalk(client, headers)
    await start_session(client, headers, community_id)

    response = await client.post(
        "/api/v1/sessions", headers=headers, json={"community_id": community_id}
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "SESSION_ALREADY_OPEN"


async def test_database_rejects_a_second_open_session(
    client: AsyncClient, rooms: FakeRoomGateway, db_session: AsyncSession
) -> None:
    headers = await sign_up(client)
    community_id = await create_techtalk(client, headers)
    first = await start_session(client, headers, community_id)
    user_id = (await client.get("/api/v1/auth/me", headers=headers)).json()["id"]

    db_session.add(
        PracticeSession(
            user_id=uuid.UUID(user_id),
            community_id=uuid.UUID(community_id),
            room_name=f"{first['room_name']}-copy",
            planned_minutes=10,
        )
    )

    with pytest.raises(IntegrityError):
        await db_session.flush()


async def test_new_session_can_start_after_ending_the_last_one(
    client: AsyncClient, rooms: FakeRoomGateway
) -> None:
    headers = await sign_up(client)
    community_id = await create_techtalk(client, headers)
    first = await start_session(client, headers, community_id)
    await client.post(f"/api/v1/sessions/{first['id']}/end", headers=headers)

    second = await start_session(client, headers, community_id)

    assert second["id"] != first["id"]


async def test_no_session_is_saved_when_voice_server_is_down(
    client: AsyncClient, rooms: FakeRoomGateway
) -> None:
    headers = await sign_up(client)
    community_id = await create_techtalk(client, headers)
    rooms.available = False

    response = await client.post(
        "/api/v1/sessions", headers=headers, json={"community_id": community_id}
    )
    sessions = await client.get("/api/v1/sessions", headers=headers)

    assert response.status_code == 503
    assert sessions.json() == []


async def test_join_returns_token_for_the_session_room(
    client: AsyncClient, rooms: FakeRoomGateway
) -> None:
    headers = await sign_up(client)
    community_id = await create_techtalk(client, headers)
    session = await start_session(client, headers, community_id)
    user_id = (await client.get("/api/v1/auth/me", headers=headers)).json()["id"]

    response = await client.post(
        f"/api/v1/sessions/{session['id']}/join", headers=headers
    )

    body = response.json()
    settings = get_settings()
    claims = jwt.decode(
        body["token"],
        settings.LIVEKIT_API_SECRET.get_secret_value(),
        algorithms=["HS256"],
    )
    assert response.status_code == 200
    assert body["url"] == settings.LIVEKIT_PUBLIC_URL
    assert body["room_name"] == session["room_name"]
    assert claims["sub"] == body["identity"] == f"user-{user_id}"
    assert claims["video"]["room"] == session["room_name"]


async def test_cannot_join_an_ended_session(
    client: AsyncClient, rooms: FakeRoomGateway
) -> None:
    headers = await sign_up(client)
    community_id = await create_techtalk(client, headers)
    session = await start_session(client, headers, community_id)
    await client.post(f"/api/v1/sessions/{session['id']}/end", headers=headers)

    response = await client.post(
        f"/api/v1/sessions/{session['id']}/join", headers=headers
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "SESSION_ENDED"


async def test_end_session_closes_the_room_once(
    client: AsyncClient, rooms: FakeRoomGateway
) -> None:
    headers = await sign_up(client)
    community_id = await create_techtalk(client, headers)
    session = await start_session(client, headers, community_id)
    end_url = f"/api/v1/sessions/{session['id']}/end"

    first = await client.post(end_url, headers=headers)
    second = await client.post(end_url, headers=headers)

    assert first.status_code == second.status_code == 200
    assert first.json()["status"] == "ended"
    assert first.json()["ended_at"] is not None
    assert second.json()["ended_at"] == first.json()["ended_at"]
    assert rooms.deleted == [session["room_name"]]


async def test_ending_a_session_queues_one_evaluation(
    client: AsyncClient,
    rooms: FakeRoomGateway,
    evaluations: FakeEvaluationQueue,
    db_session: AsyncSession,
) -> None:
    headers = await sign_up(client)
    community_id = await create_techtalk(client, headers)
    session = await start_session(client, headers, community_id)
    end_url = f"/api/v1/sessions/{session['id']}/end"

    await client.post(end_url, headers=headers)
    await client.post(end_url, headers=headers)

    session_id = uuid.UUID(session["id"])
    assert evaluations.session_ids == [session_id]
    report = await db_session.scalar(
        select(SessionReport).where(SessionReport.session_id == session_id)
    )
    assert report is not None
    assert report.status is ReportStatus.PENDING


async def test_end_session_still_ends_when_voice_server_is_down(
    client: AsyncClient, rooms: FakeRoomGateway
) -> None:
    headers = await sign_up(client)
    community_id = await create_techtalk(client, headers)
    session = await start_session(client, headers, community_id)
    rooms.available = False

    response = await client.post(
        f"/api/v1/sessions/{session['id']}/end", headers=headers
    )

    assert response.status_code == 200
    assert response.json()["status"] == "ended"


async def test_get_session_lists_messages_in_spoken_order(
    client: AsyncClient, rooms: FakeRoomGateway, db_session: AsyncSession
) -> None:
    headers = await sign_up(client)
    community_id = await create_techtalk(client, headers)
    session = await start_session(client, headers, community_id)
    session_id = uuid.UUID(session["id"])
    db_session.add_all(
        [
            Message(
                session_id=session_id,
                speaker=Speaker.USER,
                speaker_name="Rahim",
                text="I work on the payments team.",
                start_ms=4200,
                end_ms=6800,
            ),
            Message(
                session_id=session_id,
                speaker=Speaker.MEMBER,
                speaker_name="Sarah",
                text="Hi! What do you work on?",
                start_ms=0,
                end_ms=2500,
            ),
        ]
    )
    await db_session.flush()

    response = await client.get(f"/api/v1/sessions/{session['id']}", headers=headers)

    messages = response.json()["messages"]
    assert [m["speaker_name"] for m in messages] == ["Sarah", "Rahim"]
    assert messages[1]["speaker"] == "user"


async def test_list_sessions_shows_newest_first(
    client: AsyncClient, rooms: FakeRoomGateway, db_session: AsyncSession
) -> None:
    headers = await sign_up(client)
    community_id = await create_techtalk(client, headers)
    first = await start_session(client, headers, community_id)
    await client.post(f"/api/v1/sessions/{first['id']}/end", headers=headers)
    second = await start_session(client, headers, community_id)
    await db_session.execute(
        update(PracticeSession)
        .where(PracticeSession.id == uuid.UUID(first["id"]))
        .values(created_at=func.now() - timedelta(hours=1))
    )

    response = await client.get("/api/v1/sessions", headers=headers)

    assert [s["id"] for s in response.json()] == [second["id"], first["id"]]


async def test_other_users_cannot_touch_my_sessions(
    client: AsyncClient, rooms: FakeRoomGateway
) -> None:
    owner = await sign_up(client, email="owner@example.com")
    stranger = await sign_up(client, email="stranger@example.com")
    community_id = await create_techtalk(client, owner)
    session = await start_session(client, owner, community_id)
    session_url = f"/api/v1/sessions/{session['id']}"

    responses = [
        await client.get(session_url, headers=stranger),
        await client.post(f"{session_url}/join", headers=stranger),
        await client.post(f"{session_url}/end", headers=stranger),
        await client.post(
            "/api/v1/sessions", headers=stranger, json={"community_id": community_id}
        ),
    ]

    assert [r.status_code for r in responses] == [404] * 4
    assert (await client.get("/api/v1/sessions", headers=stranger)).json() == []
    still_open = await client.get(session_url, headers=owner)
    assert still_open.json()["status"] == "created"


async def test_sessions_require_login(client: AsyncClient) -> None:
    response = await client.get("/api/v1/sessions")

    assert response.status_code == 401

import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import SessionFactory
from app.modules.sessions.models import PracticeSession, SessionStatus

DEFAULT_PASSWORD = "speak-english-daily"


async def register(
    client: AsyncClient,
    email: str = "learner@example.com",
    password: str = DEFAULT_PASSWORD,
    full_name: str = "Rahim Uddin",
) -> dict[str, object]:
    response = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": full_name, "password": password},
    )
    assert response.status_code == 201, response.text
    body: dict[str, object] = response.json()
    return body


async def login(
    client: AsyncClient,
    email: str = "learner@example.com",
    password: str = DEFAULT_PASSWORD,
) -> dict[str, str]:
    response = await client.post(
        "/api/v1/auth/login", data={"username": email, "password": password}
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


async def sign_up(
    client: AsyncClient, email: str = "learner@example.com"
) -> dict[str, str]:
    await register(client, email=email)
    return await login(client, email=email)


TECH_COMPANY: dict[str, Any] = {
    "name": "Nimbus Labs",
    "description": "A small software company building cloud tools.",
    "community_type": "company",
    "topics": ["Software architecture", "AI", " ai ", ""],
    "english_level": "intermediate",
    "conversation_style": "professional",
    "session_minutes": 10,
}


async def create_techtalk(client: AsyncClient, headers: dict[str, str]) -> str:
    response = await client.post(
        "/api/v1/communities/from-template",
        headers=headers,
        json={"template_key": "techtalk"},
    )
    assert response.status_code == 201, response.text
    community_id: str = response.json()["id"]
    return community_id


async def create_community(
    client: AsyncClient, headers: dict[str, str], **changes: Any
) -> dict[str, Any]:
    response = await client.post(
        "/api/v1/communities", headers=headers, json={**TECH_COMPANY, **changes}
    )
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


def scope_for(db_session: AsyncSession) -> SessionFactory:
    @asynccontextmanager
    async def test_session_scope() -> AsyncIterator[AsyncSession]:
        yield db_session
        await db_session.flush()

    return test_session_scope


async def current_user_id(client: AsyncClient, headers: dict[str, str]) -> uuid.UUID:
    response = await client.get("/api/v1/auth/me", headers=headers)
    return uuid.UUID(response.json()["id"])


async def add_practice_session(
    client: AsyncClient,
    db_session: AsyncSession,
    headers: dict[str, str],
    status: SessionStatus = SessionStatus.ACTIVE,
    community_id: uuid.UUID | None = None,
) -> PracticeSession:
    if community_id is None:
        community = await client.post(
            "/api/v1/communities/from-template",
            headers=headers,
            json={"template_key": "techtalk"},
        )
        community_id = uuid.UUID(community.json()["id"])
    session_id = uuid.uuid4()
    practice_session = PracticeSession(
        id=session_id,
        user_id=await current_user_id(client, headers),
        community_id=community_id,
        room_name=f"session-{session_id}",
        planned_minutes=10,
        status=status,
    )
    db_session.add(practice_session)
    await db_session.flush()
    return practice_session

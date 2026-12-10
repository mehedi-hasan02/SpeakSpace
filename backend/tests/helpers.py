from typing import Any

from httpx import AsyncClient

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


async def create_community(
    client: AsyncClient, headers: dict[str, str], **changes: Any
) -> dict[str, Any]:
    response = await client.post(
        "/api/v1/communities", headers=headers, json={**TECH_COMPANY, **changes}
    )
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body

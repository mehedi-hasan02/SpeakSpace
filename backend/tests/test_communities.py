from typing import Any

from httpx import AsyncClient

from tests.helpers import sign_up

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


async def test_create_community_cleans_topics(client: AsyncClient) -> None:
    headers = await sign_up(client)

    community = await create_community(client, headers)

    assert community["name"] == "Nimbus Labs"
    assert community["topics"] == ["Software architecture", "AI"]
    assert community["session_minutes"] == 10


async def test_create_community_rejects_long_sessions(client: AsyncClient) -> None:
    headers = await sign_up(client)

    response = await client.post(
        "/api/v1/communities",
        headers=headers,
        json={**TECH_COMPANY, "session_minutes": 90},
    )

    assert response.status_code == 422
    assert response.json()["error"]["details"][0]["field"] == "session_minutes"


async def test_list_shows_only_my_communities(client: AsyncClient) -> None:
    mine = await sign_up(client, email="me@example.com")
    theirs = await sign_up(client, email="them@example.com")
    await create_community(client, mine, name="My Book Club")
    await create_community(client, theirs, name="Their Startup")

    response = await client.get("/api/v1/communities", headers=mine)

    assert [c["name"] for c in response.json()] == ["My Book Club"]


async def test_update_community_changes_sent_fields(client: AsyncClient) -> None:
    headers = await sign_up(client)
    community = await create_community(client, headers)

    response = await client.patch(
        f"/api/v1/communities/{community['id']}",
        headers=headers,
        json={"conversation_style": "casual", "description": None},
    )

    assert response.status_code == 200
    assert response.json()["conversation_style"] == "casual"
    assert response.json()["description"] is None
    assert response.json()["name"] == "Nimbus Labs"


async def test_update_community_rejects_null_name(client: AsyncClient) -> None:
    headers = await sign_up(client)
    community = await create_community(client, headers)

    response = await client.patch(
        f"/api/v1/communities/{community['id']}", headers=headers, json={"name": None}
    )

    assert response.status_code == 422


async def test_delete_community_removes_it(client: AsyncClient) -> None:
    headers = await sign_up(client)
    community = await create_community(client, headers)
    url = f"/api/v1/communities/{community['id']}"

    deleted = await client.delete(url, headers=headers)
    fetched = await client.get(url, headers=headers)

    assert deleted.status_code == 204
    assert fetched.status_code == 404


async def test_other_users_cannot_see_or_change_my_community(
    client: AsyncClient,
) -> None:
    owner = await sign_up(client, email="owner@example.com")
    stranger = await sign_up(client, email="stranger@example.com")
    community = await create_community(client, owner)
    url = f"/api/v1/communities/{community['id']}"

    responses = [
        await client.get(url, headers=stranger),
        await client.patch(url, headers=stranger, json={"name": "Hijacked"}),
        await client.delete(url, headers=stranger),
    ]

    for response in responses:
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "COMMUNITY_NOT_FOUND"
    still_there = await client.get(url, headers=owner)
    assert still_there.json()["name"] == "Nimbus Labs"


async def test_communities_require_login(client: AsyncClient) -> None:
    response = await client.get("/api/v1/communities")

    assert response.status_code == 401

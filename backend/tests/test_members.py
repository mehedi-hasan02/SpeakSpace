from typing import Any

from httpx import AsyncClient

from tests.helpers import create_community, sign_up

ALEX: dict[str, Any] = {
    "name": "Alex",
    "role": "Senior Software Engineer",
    "personality": "Technical, analytical and friendly. Sometimes challenges ideas.",
    "speaking_style": "Short, clear sentences with technical terms.",
    "voice": "Charon",
}
SARAH: dict[str, Any] = {
    "name": "Sarah",
    "role": "Product Manager",
    "personality": "Curious and encouraging. Focuses on users and business needs.",
    "speaking_style": "Warm and asks open follow-up questions.",
    "voice": "Kore",
}


async def add_member(
    client: AsyncClient, headers: dict[str, str], community_id: str, **fields: Any
) -> dict[str, Any]:
    response = await client.post(
        f"/api/v1/communities/{community_id}/members", headers=headers, json=fields
    )
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


async def test_member_inherits_community_english_level(client: AsyncClient) -> None:
    headers = await sign_up(client)
    community = await create_community(client, headers, english_level="advanced")

    alex = await add_member(client, headers, community["id"], **ALEX)

    assert alex["english_level"] == "advanced"
    assert alex["voice"] == "Charon"


async def test_community_response_lists_its_members(client: AsyncClient) -> None:
    headers = await sign_up(client)
    community = await create_community(client, headers)
    await add_member(client, headers, community["id"], **ALEX)
    await add_member(client, headers, community["id"], **SARAH)

    response = await client.get(
        f"/api/v1/communities/{community['id']}", headers=headers
    )

    assert {m["name"] for m in response.json()["members"]} == {"Alex", "Sarah"}


async def test_member_names_are_unique_per_community(client: AsyncClient) -> None:
    headers = await sign_up(client)
    community = await create_community(client, headers)
    await add_member(client, headers, community["id"], **ALEX)

    response = await client.post(
        f"/api/v1/communities/{community['id']}/members",
        headers=headers,
        json={**SARAH, "name": "alex"},
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "MEMBER_NAME_TAKEN"


async def test_each_member_needs_a_different_voice(client: AsyncClient) -> None:
    headers = await sign_up(client)
    community = await create_community(client, headers)
    await add_member(client, headers, community["id"], **ALEX)

    response = await client.post(
        f"/api/v1/communities/{community['id']}/members",
        headers=headers,
        json={**SARAH, "voice": "Charon"},
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "VOICE_TAKEN"


async def test_community_allows_at_most_three_members(client: AsyncClient) -> None:
    headers = await sign_up(client)
    community = await create_community(client, headers)
    for name, voice in [("Alex", "Charon"), ("Sarah", "Kore"), ("David", "Iapetus")]:
        fields = {**ALEX, "name": name, "voice": voice}
        await add_member(client, headers, community["id"], **fields)

    response = await client.post(
        f"/api/v1/communities/{community['id']}/members",
        headers=headers,
        json={**ALEX, "name": "Maya", "voice": "Leda"},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "MEMBER_LIMIT_REACHED"


async def test_unknown_voice_is_rejected(client: AsyncClient) -> None:
    headers = await sign_up(client)
    community = await create_community(client, headers)

    response = await client.post(
        f"/api/v1/communities/{community['id']}/members",
        headers=headers,
        json={**ALEX, "voice": "robot"},
    )

    assert response.status_code == 422


async def test_update_member_can_keep_its_own_voice(client: AsyncClient) -> None:
    headers = await sign_up(client)
    community = await create_community(client, headers)
    alex = await add_member(client, headers, community["id"], **ALEX)

    response = await client.patch(
        f"/api/v1/members/{alex['id']}",
        headers=headers,
        json={"voice": "Charon", "role": "Staff Engineer", "instructions": "Be brief."},
    )

    assert response.status_code == 200
    assert response.json()["role"] == "Staff Engineer"
    assert response.json()["instructions"] == "Be brief."


async def test_update_member_cannot_take_another_members_voice(
    client: AsyncClient,
) -> None:
    headers = await sign_up(client)
    community = await create_community(client, headers)
    alex = await add_member(client, headers, community["id"], **ALEX)
    await add_member(client, headers, community["id"], **SARAH)

    response = await client.patch(
        f"/api/v1/members/{alex['id']}", headers=headers, json={"voice": "Kore"}
    )

    assert response.status_code == 409


async def test_delete_member_removes_it_from_community(client: AsyncClient) -> None:
    headers = await sign_up(client)
    community = await create_community(client, headers)
    alex = await add_member(client, headers, community["id"], **ALEX)

    deleted = await client.delete(f"/api/v1/members/{alex['id']}", headers=headers)
    members = await client.get(
        f"/api/v1/communities/{community['id']}/members", headers=headers
    )

    assert deleted.status_code == 204
    assert members.json() == []


async def test_deleting_community_deletes_its_members(client: AsyncClient) -> None:
    headers = await sign_up(client)
    community = await create_community(client, headers)
    alex = await add_member(client, headers, community["id"], **ALEX)

    await client.delete(f"/api/v1/communities/{community['id']}", headers=headers)
    response = await client.get(f"/api/v1/members/{alex['id']}", headers=headers)

    assert response.status_code == 404


async def test_other_users_cannot_touch_my_members(client: AsyncClient) -> None:
    owner = await sign_up(client, email="owner@example.com")
    stranger = await sign_up(client, email="stranger@example.com")
    community = await create_community(client, owner)
    alex = await add_member(client, owner, community["id"], **ALEX)
    member_url = f"/api/v1/members/{alex['id']}"
    list_url = f"/api/v1/communities/{community['id']}/members"

    responses = [
        await client.get(list_url, headers=stranger),
        await client.post(list_url, headers=stranger, json=SARAH),
        await client.get(member_url, headers=stranger),
        await client.patch(member_url, headers=stranger, json={"name": "Hacked"}),
        await client.delete(member_url, headers=stranger),
    ]

    assert [r.status_code for r in responses] == [404] * 5
    still_there = await client.get(member_url, headers=owner)
    assert still_there.json()["name"] == "Alex"


async def test_voices_lists_available_voices(client: AsyncClient) -> None:
    response = await client.get("/api/v1/voices")

    assert response.status_code == 200
    assert "Charon" in response.json()

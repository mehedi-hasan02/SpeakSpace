from httpx import AsyncClient

from tests.helpers import sign_up


async def test_templates_include_techtalk_with_two_members(
    client: AsyncClient,
) -> None:
    response = await client.get("/api/v1/community-templates")

    templates = {t["key"]: t for t in response.json()}
    assert response.status_code == 200
    assert {"techtalk", "book-club", "coffee-chat"} <= templates.keys()
    assert [m["name"] for m in templates["techtalk"]["members"]] == ["Alex", "Sarah"]


async def test_every_template_gives_members_different_voices(
    client: AsyncClient,
) -> None:
    response = await client.get("/api/v1/community-templates")

    for template in response.json():
        voices = [member["voice"] for member in template["members"]]
        assert len(voices) == len(set(voices)), template["key"]
        assert 2 <= len(voices) <= 3, template["key"]


async def test_create_from_template_copies_community_and_members(
    client: AsyncClient,
) -> None:
    headers = await sign_up(client)

    response = await client.post(
        "/api/v1/communities/from-template",
        headers=headers,
        json={"template_key": "techtalk"},
    )

    assert response.status_code == 201
    community = response.json()
    assert community["name"] == "TechTalk"
    assert community["conversation_style"] == "professional"
    assert [m["name"] for m in community["members"]] == ["Alex", "Sarah"]
    assert all(m["english_level"] == "intermediate" for m in community["members"])


async def test_create_from_template_can_use_my_own_name(client: AsyncClient) -> None:
    headers = await sign_up(client)

    response = await client.post(
        "/api/v1/communities/from-template",
        headers=headers,
        json={"template_key": "book-club", "name": "  Friday Readers "},
    )

    assert response.json()["name"] == "Friday Readers"


async def test_template_copies_are_independent_and_editable(
    client: AsyncClient,
) -> None:
    headers = await sign_up(client)
    first = await client.post(
        "/api/v1/communities/from-template",
        headers=headers,
        json={"template_key": "techtalk"},
    )
    second = await client.post(
        "/api/v1/communities/from-template",
        headers=headers,
        json={"template_key": "techtalk"},
    )
    alex_id = first.json()["members"][0]["id"]

    await client.patch(
        f"/api/v1/members/{alex_id}", headers=headers, json={"name": "Alexis"}
    )
    second_copy = await client.get(
        f"/api/v1/communities/{second.json()['id']}", headers=headers
    )

    assert second_copy.json()["members"][0]["name"] == "Alex"


async def test_unknown_template_returns_not_found(client: AsyncClient) -> None:
    headers = await sign_up(client)

    response = await client.post(
        "/api/v1/communities/from-template",
        headers=headers,
        json={"template_key": "does-not-exist"},
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "TEMPLATE_NOT_FOUND"

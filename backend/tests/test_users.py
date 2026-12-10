from httpx import AsyncClient

from tests.helpers import DEFAULT_PASSWORD, login, sign_up


async def test_update_profile_changes_only_sent_fields(client: AsyncClient) -> None:
    headers = await sign_up(client)

    response = await client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"english_level": "advanced", "learning_goal": "ielts"},
    )

    assert response.status_code == 200
    profile = response.json()
    assert profile["english_level"] == "advanced"
    assert profile["learning_goal"] == "ielts"
    assert profile["full_name"] == "Rahim Uddin"


async def test_update_profile_clears_blank_native_language(
    client: AsyncClient,
) -> None:
    headers = await sign_up(client)
    await client.patch(
        "/api/v1/users/me", headers=headers, json={"native_language": "Bengali"}
    )

    response = await client.patch(
        "/api/v1/users/me", headers=headers, json={"native_language": "  "}
    )

    assert response.json()["native_language"] is None


async def test_update_profile_rejects_null_full_name(client: AsyncClient) -> None:
    headers = await sign_up(client)

    response = await client.patch(
        "/api/v1/users/me", headers=headers, json={"full_name": None}
    )

    assert response.status_code == 422


async def test_change_password_keeps_caller_logged_in_and_ends_others(
    client: AsyncClient,
) -> None:
    headers = await sign_up(client)
    other_device = await login(client)

    response = await client.post(
        "/api/v1/users/me/password",
        headers=headers,
        json={"current_password": DEFAULT_PASSWORD, "new_password": "new-secret-123"},
    )

    assert response.status_code == 200
    new_headers = {"Authorization": f"Bearer {response.json()['access_token']}"}
    this_device = await client.get("/api/v1/auth/me", headers=new_headers)
    old_device = await client.get("/api/v1/auth/me", headers=other_device)
    assert this_device.status_code == 200
    assert old_device.status_code == 401
    await login(client, password="new-secret-123")


async def test_change_password_requires_the_current_password(
    client: AsyncClient,
) -> None:
    headers = await sign_up(client)

    response = await client.post(
        "/api/v1/users/me/password",
        headers=headers,
        json={"current_password": "wrong-password", "new_password": "new-secret-123"},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "WRONG_CURRENT_PASSWORD"

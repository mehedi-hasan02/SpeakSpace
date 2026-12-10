from httpx import AsyncClient

from tests.helpers import DEFAULT_PASSWORD, login, register, sign_up


async def test_register_returns_profile_without_password(client: AsyncClient) -> None:
    user = await register(client, email="  Learner@Example.com ")

    assert user["email"] == "learner@example.com"
    assert user["english_level"] == "intermediate"
    assert user["learning_goal"] == "general"
    assert "password" not in user
    assert "hashed_password" not in user


async def test_register_rejects_duplicate_email(client: AsyncClient) -> None:
    await register(client)

    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "LEARNER@example.com",
            "full_name": "Someone Else",
            "password": DEFAULT_PASSWORD,
        },
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "EMAIL_TAKEN"


async def test_register_rejects_short_password(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/register",
        json={"email": "a@example.com", "full_name": "A", "password": "short"},
    )

    assert response.status_code == 422
    assert response.json()["error"]["details"][0]["field"] == "password"


async def test_login_with_wrong_password_fails(client: AsyncClient) -> None:
    await register(client)

    response = await client.post(
        "/api/v1/auth/login",
        data={"username": "learner@example.com", "password": "not-the-password"},
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_CREDENTIALS"


async def test_login_with_unknown_email_fails(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/login",
        data={"username": "nobody@example.com", "password": DEFAULT_PASSWORD},
    )

    assert response.status_code == 401


async def test_me_returns_the_logged_in_user(client: AsyncClient) -> None:
    headers = await sign_up(client)

    response = await client.get("/api/v1/auth/me", headers=headers)

    assert response.status_code == 200
    assert response.json()["email"] == "learner@example.com"


async def test_me_requires_a_token(client: AsyncClient) -> None:
    response = await client.get("/api/v1/auth/me")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "NOT_AUTHENTICATED"


async def test_logout_ends_every_existing_token(client: AsyncClient) -> None:
    headers = await sign_up(client)
    other_device = await login(client)

    logout = await client.post("/api/v1/auth/logout", headers=headers)

    assert logout.status_code == 204
    for token_headers in (headers, other_device):
        response = await client.get("/api/v1/auth/me", headers=token_headers)
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "TOKEN_INVALID"


async def test_login_after_logout_works_again(client: AsyncClient) -> None:
    headers = await sign_up(client)
    await client.post("/api/v1/auth/logout", headers=headers)

    new_headers = await login(client)
    response = await client.get("/api/v1/auth/me", headers=new_headers)

    assert response.status_code == 200

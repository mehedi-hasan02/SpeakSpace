from collections.abc import AsyncIterator

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from pydantic import BaseModel, Field

from app.core.exceptions.errors import AuthenticationError, NotFoundError
from app.core.exceptions.handlers import register_exception_handlers


class Greeting(BaseModel):
    name: str = Field(min_length=2)


def build_app() -> FastAPI:
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/missing")
    async def missing() -> None:
        raise NotFoundError("Community", "abc")

    @app.get("/login-required")
    async def login_required() -> None:
        raise AuthenticationError()

    @app.post("/greetings")
    async def greet(data: Greeting) -> Greeting:
        return data

    @app.get("/crash")
    async def crash() -> None:
        raise RuntimeError("unexpected")

    return app


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=build_app(), raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as http:
        yield http


async def test_not_found_error_names_the_resource(client: AsyncClient) -> None:
    response = await client.get("/missing")

    assert response.status_code == 404
    assert response.json() == {
        "error": {
            "code": "COMMUNITY_NOT_FOUND",
            "message": "Community not found.",
            "details": {"key": "abc"},
        }
    }


async def test_authentication_error_asks_for_bearer_token(
    client: AsyncClient,
) -> None:
    response = await client.get("/login-required")

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.json()["error"]["code"] == "INVALID_CREDENTIALS"


async def test_validation_error_lists_each_field(client: AsyncClient) -> None:
    response = await client.post("/greetings", json={"name": "a"})

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"][0]["field"] == "name"


async def test_unexpected_error_hides_internal_details(client: AsyncClient) -> None:
    response = await client.get("/crash")

    assert response.status_code == 500
    assert response.json()["error"] == {
        "code": "INTERNAL_ERROR",
        "message": "Something went wrong. Please try again.",
        "details": None,
    }

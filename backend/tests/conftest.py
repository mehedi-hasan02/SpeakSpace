import json
import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import get_settings
from app.core.exceptions.errors import UpstreamError
from app.db.all_models import Base
from app.db.session import get_session
from app.integrations.livekit.dependencies import get_room_gateway
from app.main import app
from app.workers.dependencies import get_evaluation_queue

settings = get_settings()
TEST_DATABASE = f"{settings.DB_NAME}_test"


class FakeEvaluationQueue:
    def __init__(self) -> None:
        self.session_ids: list[uuid.UUID] = []

    async def enqueue_evaluation(self, session_id: uuid.UUID) -> None:
        self.session_ids.append(session_id)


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


async def recreate_test_database() -> None:
    server = create_async_engine(
        settings.DATABASE_URL.set(database="postgres"),
        isolation_level="AUTOCOMMIT",
        poolclass=NullPool,
    )
    async with server.connect() as connection:
        await connection.execute(
            text(f'DROP DATABASE IF EXISTS "{TEST_DATABASE}" WITH (FORCE)')
        )
        await connection.execute(text(f'CREATE DATABASE "{TEST_DATABASE}"'))
    await server.dispose()


@pytest.fixture(scope="session")
async def test_engine() -> AsyncIterator[AsyncEngine]:
    await recreate_test_database()
    engine = create_async_engine(
        settings.DATABASE_URL.set(database=TEST_DATABASE), poolclass=NullPool
    )
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest.fixture
async def db_session(test_engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    async with test_engine.connect() as connection:
        transaction = await connection.begin()
        session = AsyncSession(
            bind=connection,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        )
        try:
            yield session
        finally:
            await session.close()
            await transaction.rollback()


@pytest.fixture
def evaluations() -> FakeEvaluationQueue:
    return FakeEvaluationQueue()


@pytest.fixture
async def client(
    db_session: AsyncSession, evaluations: FakeEvaluationQueue
) -> AsyncIterator[AsyncClient]:
    async def use_test_session() -> AsyncIterator[AsyncSession]:
        try:
            yield db_session
            await db_session.commit()
            db_session.expunge_all()
        except Exception:
            await db_session.rollback()
            raise

    app.dependency_overrides[get_session] = use_test_session
    app.dependency_overrides[get_evaluation_queue] = lambda: evaluations
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as http:
        yield http
    app.dependency_overrides.clear()


@pytest.fixture
def rooms(client: AsyncClient) -> FakeRoomGateway:
    gateway = FakeRoomGateway()
    app.dependency_overrides[get_room_gateway] = lambda: gateway
    return gateway

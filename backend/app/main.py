from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.exceptions.handlers import register_exception_handlers
from app.db.session import engine
from app.workers.queue import open_pool


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.arq_pool = await open_pool()
    yield
    await app.state.arq_pool.aclose()
    await engine.dispose()


app = FastAPI(title=get_settings().APP_NAME, lifespan=lifespan)

register_exception_handlers(app)
app.include_router(api_router)

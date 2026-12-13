import logging
import uuid
from typing import Protocol

from arq.connections import ArqRedis, RedisSettings, create_pool

from app.core.config import get_settings

logger = logging.getLogger(__name__)

EVALUATE_SESSION = "evaluate_session"
EVALUATION_DELAY_SECONDS = 10


class EvaluationQueue(Protocol):
    async def enqueue_evaluation(self, session_id: uuid.UUID) -> None: ...


def redis_settings() -> RedisSettings:
    return RedisSettings.from_dsn(get_settings().REDIS_URL)


def evaluation_job_id(session_id: uuid.UUID) -> str:
    return f"evaluate:{session_id}"


async def open_pool() -> ArqRedis:
    return await create_pool(redis_settings())


class ArqEvaluationQueue:
    def __init__(self, pool: ArqRedis) -> None:
        self.pool = pool

    async def enqueue_evaluation(self, session_id: uuid.UUID) -> None:
        try:
            await self.pool.enqueue_job(
                EVALUATE_SESSION,
                str(session_id),
                _job_id=evaluation_job_id(session_id),
                _defer_by=EVALUATION_DELAY_SECONDS,
            )
        except Exception:
            logger.exception(
                "Could not queue the evaluation of %s; the sweep will retry",
                session_id,
            )


async def queue_evaluation(session_id: uuid.UUID) -> None:
    try:
        pool = await open_pool()
    except Exception:
        logger.exception(
            "Could not reach Redis to evaluate %s; the sweep will retry", session_id
        )
        return
    try:
        await ArqEvaluationQueue(pool).enqueue_evaluation(session_id)
    finally:
        await pool.aclose()

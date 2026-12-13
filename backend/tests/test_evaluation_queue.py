import uuid
from typing import Any, cast

from arq.connections import ArqRedis

from app.workers.queue import (
    EVALUATE_SESSION,
    EVALUATION_DELAY_SECONDS,
    ArqEvaluationQueue,
    evaluation_job_id,
)


class FakePool:
    def __init__(self, available: bool = True) -> None:
        self.available = available
        self.jobs: list[tuple[tuple[Any, ...], dict[str, Any]]] = []

    async def enqueue_job(self, *args: Any, **kwargs: Any) -> None:
        if not self.available:
            raise ConnectionError("redis is down")
        self.jobs.append((args, kwargs))


async def test_evaluation_job_is_unique_per_session_and_deferred() -> None:
    pool = FakePool()
    session_id = uuid.uuid4()

    await ArqEvaluationQueue(cast(ArqRedis, pool)).enqueue_evaluation(session_id)

    assert pool.jobs == [
        (
            (EVALUATE_SESSION, str(session_id)),
            {
                "_job_id": f"evaluate:{session_id}",
                "_defer_by": EVALUATION_DELAY_SECONDS,
            },
        )
    ]
    assert evaluation_job_id(session_id) == f"evaluate:{session_id}"


async def test_queue_failure_is_logged_not_raised() -> None:
    pool = FakePool(available=False)

    await ArqEvaluationQueue(cast(ArqRedis, pool)).enqueue_evaluation(uuid.uuid4())

    assert pool.jobs == []

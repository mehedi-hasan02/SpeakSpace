from typing import Annotated

from fastapi import Depends, Request

from app.workers.queue import ArqEvaluationQueue, EvaluationQueue


def get_evaluation_queue(request: Request) -> EvaluationQueue:
    return ArqEvaluationQueue(request.app.state.arq_pool)


EvaluationQueueDep = Annotated[EvaluationQueue, Depends(get_evaluation_queue)]

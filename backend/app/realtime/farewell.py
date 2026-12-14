import asyncio
import logging
from typing import Protocol

logger = logging.getLogger(__name__)

SESSION_FINISHED = "session_finished"
FAREWELL_PAUSE_SECONDS = 1.0
LEAVE_TIMEOUT_SECONDS = 3.0


class AttributeOwner(Protocol):
    async def set_attributes(self, attributes: dict[str, str]) -> None: ...


class FarewellRoom(Protocol):
    @property
    def local_participant(self) -> AttributeOwner: ...

    def isconnected(self) -> bool: ...


async def see_learner_out(room: FarewellRoom, learner_left: asyncio.Event) -> bool:
    if learner_left.is_set() or not room.isconnected():
        return True
    await asyncio.sleep(FAREWELL_PAUSE_SECONDS)
    try:
        async with asyncio.timeout(LEAVE_TIMEOUT_SECONDS):
            await room.local_participant.set_attributes({SESSION_FINISHED: "true"})
            await learner_left.wait()
    except TimeoutError:
        logger.info("The learner did not leave the room in time")
        return False
    return True

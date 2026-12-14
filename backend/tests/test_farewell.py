import asyncio

import pytest

from app.realtime import farewell
from app.realtime.farewell import SESSION_FINISHED, see_learner_out


@pytest.fixture(autouse=True)
def short_pause(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(farewell, "FAREWELL_PAUSE_SECONDS", 0.01)


class FakeParticipant:
    def __init__(self, learner_left: asyncio.Event, learner_leaves: bool) -> None:
        self.learner_left = learner_left
        self.learner_leaves = learner_leaves
        self.attributes: list[dict[str, str]] = []

    async def set_attributes(self, attributes: dict[str, str]) -> None:
        self.attributes.append(attributes)
        if self.learner_leaves:
            asyncio.get_running_loop().call_later(0.05, self.learner_left.set)


class FakeRoom:
    def __init__(
        self, learner_left: asyncio.Event, learner_leaves: bool, connected: bool = True
    ) -> None:
        self.participant = FakeParticipant(learner_left, learner_leaves)
        self.connected = connected

    @property
    def local_participant(self) -> FakeParticipant:
        return self.participant

    def isconnected(self) -> bool:
        return self.connected


async def test_learner_is_told_the_session_finished_and_leaves() -> None:
    learner_left = asyncio.Event()
    room = FakeRoom(learner_left, learner_leaves=True)

    assert await see_learner_out(room, learner_left)

    assert room.participant.attributes == [{SESSION_FINISHED: "true"}]
    assert learner_left.is_set()


async def test_room_closes_anyway_when_the_learner_stays(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(farewell, "LEAVE_TIMEOUT_SECONDS", 0.1)
    learner_left = asyncio.Event()
    room = FakeRoom(learner_left, learner_leaves=False)

    assert not await see_learner_out(room, learner_left)

    assert room.participant.attributes == [{SESSION_FINISHED: "true"}]


async def test_nothing_is_sent_when_the_learner_already_left() -> None:
    learner_left = asyncio.Event()
    learner_left.set()
    room = FakeRoom(learner_left, learner_leaves=False)

    assert await see_learner_out(room, learner_left)

    assert room.participant.attributes == []


async def test_nothing_is_sent_when_the_room_is_gone() -> None:
    learner_left = asyncio.Event()
    room = FakeRoom(learner_left, learner_leaves=False, connected=False)

    assert await see_learner_out(room, learner_left)

    assert room.participant.attributes == []

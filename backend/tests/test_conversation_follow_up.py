import asyncio
import time
import uuid
from collections.abc import AsyncIterator, Callable, Generator
from types import SimpleNamespace
from typing import Any, cast

import pytest

from app.core.enums import EnglishLevel
from app.integrations.gemini.api import GeminiError
from app.integrations.llm.base import TokenUsage
from app.realtime.conversation import Conversation
from app.realtime.orchestrator import Move, Turn
from app.realtime.personas import CommunityContext, MemberPersona
from app.realtime.store import ConversationSetup

ALEX = MemberPersona(
    id=uuid.uuid4(),
    name="Alex",
    role="Senior Software Engineer",
    personality="Technical.",
    speaking_style="Short sentences.",
    voice="Charon",
)
SARAH = MemberPersona(
    id=uuid.uuid4(),
    name="Sarah",
    role="Product Manager",
    personality="Curious.",
    speaking_style="Warm.",
    voice="Kore",
)
SETUP = ConversationSetup(
    session_id=uuid.uuid4(),
    planned_minutes=10,
    learner_name="Rahim",
    community=CommunityContext(
        name="TechTalk",
        description=None,
        community_type="company",
        conversation_style="professional",
        english_level=EnglishLevel.INTERMEDIATE,
        topics=("AI",),
    ),
    members=(ALEX, SARAH),
)
HAND_OVER = Turn(SARAH.id, Move.HAND_OVER, "AI", addressee_id=ALEX.id)

Hook = Callable[[int], None]


def event(**fields: str) -> Any:
    return SimpleNamespace(**fields)


class FakeHandle:
    def __init__(self) -> None:
        self.interrupted = False
        self.chat_items: list[Any] = []
        self.done = asyncio.Event()

    def interrupt(self) -> "FakeHandle":
        self.interrupted = True
        self.done.set()
        return self

    def exception(self) -> None:
        return None

    def __await__(self) -> Generator[Any, None, bool]:
        return self.done.wait().__await__()


class FakeSession:
    def __init__(self, after_line: Hook | None = None) -> None:
        self.after_line = after_line
        self.handlers: dict[str, Callable[[Any], None]] = {}
        self.handles: list[FakeHandle] = []
        self.tasks: list[asyncio.Task[None]] = []

    def on(self, name: str, handler: Callable[[Any], None]) -> None:
        self.handlers[name] = handler

    def emit(self, name: str, payload: Any) -> None:
        self.handlers[name](payload)

    def say(self, text: AsyncIterator[str]) -> FakeHandle:
        handle = FakeHandle()
        index = len(self.handles)
        self.handles.append(handle)
        self.tasks.append(asyncio.create_task(self.play(text, handle, index)))
        return handle

    async def play(
        self, text: AsyncIterator[str], handle: FakeHandle, index: int
    ) -> None:
        chunks = [chunk async for chunk in text]
        if chunks and not handle.interrupted:
            self.emit(
                "agent_state_changed", event(old_state="thinking", new_state="speaking")
            )
            self.emit(
                "agent_state_changed",
                event(old_state="speaking", new_state="listening"),
            )
            if self.after_line is not None:
                self.after_line(index)
        handle.done.set()


class FakeLLM:
    model = "fake"

    def __init__(
        self, on_prompt: Hook | None = None, failing: frozenset[int] = frozenset()
    ) -> None:
        self.on_prompt = on_prompt
        self.failing = failing
        self.usage = TokenUsage()
        self.prompts: list[str] = []

    async def stream(
        self, system: str, prompt: str, max_tokens: int
    ) -> AsyncIterator[str]:
        index = len(self.prompts)
        self.prompts.append(prompt)
        if self.on_prompt is not None:
            self.on_prompt(index)
        await asyncio.sleep(0)
        if index in self.failing:
            raise GeminiError(503, "This model is currently experiencing high demand.")
        yield f"Line {index}."


class FakeParticipant:
    async def set_attributes(self, attributes: dict[str, str]) -> None:
        return None


class FakeRoom:
    local_participant = FakeParticipant()


class FakeStore:
    async def save_message(self, *args: Any, **kwargs: Any) -> None:
        return None


class FakeTeacher:
    async def hear(self, text: str, started_at: float, stopped_at: float) -> None:
        return None


class FakeVoices:
    def use_voice(self, voice: str, style: str | None = None) -> None:
        return None


def learner_starts_speaking(session: FakeSession) -> None:
    session.emit(
        "user_state_changed", event(old_state="listening", new_state="speaking")
    )


def conversation_for(session: FakeSession, llm: FakeLLM) -> Conversation:
    return Conversation(
        setup=SETUP,
        session=cast(Any, session),
        room=cast(Any, FakeRoom()),
        tts=FakeVoices(),
        llm_provider=llm,
        store=cast(Any, FakeStore()),
        teacher=cast(Any, FakeTeacher()),
        origin=time.time(),
    )


async def run_hand_over(session: FakeSession, llm: FakeLLM) -> Conversation:
    conversation = conversation_for(session, llm)
    await hand_over(conversation, session)
    return conversation


async def hand_over(conversation: Conversation, session: FakeSession) -> None:
    conversation.run_turn(HAND_OVER)
    assert conversation.turn_task is not None
    async with asyncio.timeout(2):
        await conversation.turn_task
        await asyncio.gather(*session.tasks)


def member_lines(conversation: Conversation) -> list[str]:
    return [line.speaker_name for line in conversation.history]


async def test_asked_member_answers_after_a_hand_over() -> None:
    session = FakeSession()
    llm = FakeLLM()

    conversation = await run_hand_over(session, llm)

    assert member_lines(conversation) == ["Sarah", "Alex"]
    assert "Sarah just asked for your view" in llm.prompts[1]


async def test_asked_member_stays_quiet_when_the_learner_already_speaks() -> None:
    session = FakeSession()
    session.after_line = lambda index: learner_starts_speaking(session)
    llm = FakeLLM()

    conversation = await run_hand_over(session, llm)

    assert member_lines(conversation) == ["Sarah"]
    assert len(llm.prompts) == 1


async def test_asked_member_gives_way_when_the_learner_starts_before_any_audio() -> (
    None
):
    session = FakeSession()

    def learner_starts_on_second_line(index: int) -> None:
        if index == 1:
            learner_starts_speaking(session)

    llm = FakeLLM(on_prompt=learner_starts_on_second_line)

    conversation = await run_hand_over(session, llm)

    assert member_lines(conversation) == ["Sarah"]
    assert session.handles[1].interrupted


async def test_first_line_does_not_give_way_before_its_audio() -> None:
    session = FakeSession()

    def learner_starts_on_first_line(index: int) -> None:
        if index == 0:
            learner_starts_speaking(session)

    llm = FakeLLM(on_prompt=learner_starts_on_first_line)

    conversation = await run_hand_over(session, llm)

    assert not session.handles[0].interrupted
    assert member_lines(conversation) == ["Sarah"]


async def test_failed_line_ends_the_turn_quietly(
    caplog: pytest.LogCaptureFixture,
) -> None:
    session = FakeSession()
    llm = FakeLLM(failing=frozenset({0}))

    conversation = await run_hand_over(session, llm)

    assert member_lines(conversation) == []
    assert len(llm.prompts) == 1
    assert not conversation.is_busy()
    assert "Sarah could not speak: Gemini returned 503" in caplog.text


async def test_next_turn_speaks_after_a_failed_line() -> None:
    session = FakeSession()
    llm = FakeLLM(failing=frozenset({0}))
    conversation = await run_hand_over(session, llm)

    await hand_over(conversation, session)

    assert member_lines(conversation) == ["Sarah", "Alex"]


async def test_no_new_turn_starts_right_after_a_failed_line() -> None:
    session = FakeSession()
    llm = FakeLLM(failing=frozenset({0}))
    conversation = conversation_for(session, llm)
    conversation.origin = time.time() - SETUP.planned_minutes * 60

    await hand_over(conversation, session)

    assert conversation.waiting_turn() is None


async def test_wrap_up_is_tried_again_after_the_pause() -> None:
    session = FakeSession()
    llm = FakeLLM(failing=frozenset({0}))
    conversation = conversation_for(session, llm)
    conversation.origin = time.time() - SETUP.planned_minutes * 60
    await hand_over(conversation, session)

    conversation.watch_paused_until = time.time()

    turn = conversation.waiting_turn()
    assert turn is not None
    assert turn.move == Move.WRAP_UP


async def test_request_to_repeat_goes_back_to_the_last_member() -> None:
    session = FakeSession()
    llm = FakeLLM()
    conversation = await run_hand_over(session, llm)
    turns_on_topic = conversation.state.learner_turns_on_topic

    now = time.time()
    conversation.learner_finished("Sorry, can you repeat that?", now - 1, now)
    assert conversation.turn_task is not None
    async with asyncio.timeout(2):
        await conversation.turn_task
        await asyncio.gather(*session.tasks)

    assert member_lines(conversation) == ["Sarah", "Alex", "Rahim", "Alex"]
    assert "asked you to say that again" in llm.prompts[-1]
    assert conversation.state.learner_turns_on_topic == turns_on_topic

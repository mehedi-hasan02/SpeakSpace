import asyncio
import logging
import time
import uuid
from collections.abc import AsyncIterable, AsyncIterator, Coroutine
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from livekit import rtc
from livekit.agents import (
    Agent,
    AgentSession,
    ModelSettings,
    StopResponse,
    llm,
    stt,
    vad,
)
from livekit.agents.voice.events import AgentStateChangedEvent, UserStateChangedEvent
from livekit.agents.voice.speech_handle import SpeechHandle

from app.integrations.llm.base import LLMProvider
from app.modules.sessions.models import Speaker
from app.realtime.orchestrator import (
    ConversationState,
    Move,
    Rules,
    Turn,
    opening_turn,
    turn_after_learner,
    turn_after_member,
    turn_while_waiting,
)
from app.realtime.personas import (
    HistoryLine,
    build_member_prompt,
    delivery_style,
)
from app.realtime.recording import LearnerRecording, recorded
from app.realtime.repeat_request import is_repeat_request
from app.realtime.speech_gate import SpeechGate
from app.realtime.store import ConversationSetup, ConversationStore
from app.realtime.teacher import SilentTeacher, offset_ms

logger = logging.getLogger(__name__)

ACTIVE_SPEAKER_ID = "active_speaker_id"
ACTIVE_SPEAKER_NAME = "active_speaker_name"
WATCH_INTERVAL_SECONDS = 1.0
OVERTIME_SECONDS = 30.0
UNHEARD_LINE_PAUSE_SECONDS = 8.0


@dataclass(frozen=True)
class SpokenLine:
    text: str
    started_at: float
    stopped_at: float
    interrupted: bool


def spoken_text(handle: SpeechHandle) -> str | None:
    for item in reversed(handle.chat_items):
        if isinstance(item, llm.ChatMessage) and item.role == "assistant":
            return item.text_content
    return None


def heard_line(
    text: str,
    playout_started_at: float | None,
    playout_stopped_at: float,
    interrupted: bool,
) -> SpokenLine | None:
    text = text.strip()
    if not text or playout_started_at is None:
        return None
    return SpokenLine(
        text=text,
        started_at=playout_started_at,
        stopped_at=max(playout_started_at, playout_stopped_at),
        interrupted=interrupted,
    )


async def collect_text(
    stream: AsyncIterator[str], parts: list[str], speaker_name: str
) -> AsyncIterator[str]:
    try:
        async for chunk in stream:
            parts.append(chunk)
            yield chunk
    except Exception as error:
        logger.warning("%s could not speak: %s", speaker_name, error)


class VoiceSwitcher(Protocol):
    def use_voice(self, voice: str, style: str | None = None) -> None: ...


class Conversation:
    def __init__(
        self,
        setup: ConversationSetup,
        session: AgentSession[None],
        room: rtc.Room,
        tts: VoiceSwitcher,
        llm_provider: LLMProvider,
        store: ConversationStore,
        teacher: SilentTeacher,
        origin: float,
        rules: Rules | None = None,
    ) -> None:
        self.setup = setup
        self.session = session
        self.room = room
        self.tts = tts
        self.llm = llm_provider
        self.store = store
        self.teacher = teacher
        self.origin = origin
        self.rules = rules or Rules()
        self.style = delivery_style(setup.community.english_level)
        self.members = {member.id: member for member in setup.members}
        self.state = ConversationState(
            member_ids=tuple(member.id for member in setup.members),
            topics=setup.community.topics,
            planned_seconds=setup.planned_minutes * 60,
        )
        self.history: list[HistoryLine] = []
        self.finished = asyncio.Event()
        self.epoch = 0
        self.turn_task: asyncio.Task[None] | None = None
        self.watch_task: asyncio.Task[None] | None = None
        self.background: set[asyncio.Task[Any]] = set()
        self.last_activity_at = origin
        self.watch_paused_until = 0.0
        self.learner_speaking = False
        self.speaking_member_id: uuid.UUID | None = None
        self.playout_started_at: float | None = None
        self.playout_stopped_at: float | None = None
        self.yielding_handle: SpeechHandle | None = None
        session.on("user_state_changed", self.on_user_state_changed)
        session.on("agent_state_changed", self.on_agent_state_changed)

    def elapsed(self) -> float:
        return time.time() - self.origin

    def in_background(self, coroutine: Coroutine[Any, Any, Any]) -> None:
        task = asyncio.create_task(coroutine)
        self.background.add(task)
        task.add_done_callback(self.background.discard)

    def start(self) -> None:
        self.run_turn(opening_turn(self.state))
        self.watch_task = asyncio.create_task(self.watch())

    async def stop(self) -> None:
        self.finished.set()
        self.epoch += 1
        for task in (self.watch_task, self.turn_task):
            if task is not None and not task.done():
                task.cancel()
        if self.background:
            await asyncio.gather(*self.background, return_exceptions=True)

    def on_user_state_changed(self, event: UserStateChangedEvent) -> None:
        self.learner_speaking = event.new_state == "speaking"
        self.last_activity_at = time.time()
        if self.learner_speaking:
            self.yield_to_learner()

    def yield_to_learner(self) -> None:
        handle = self.yielding_handle
        if handle is not None and self.playout_started_at is None:
            logger.info("A follow-up line gave way to the learner")
            handle.interrupt()

    def on_agent_state_changed(self, event: AgentStateChangedEvent) -> None:
        if event.new_state == "speaking":
            self.playout_started_at = time.time()
            if self.speaking_member_id is not None:
                member = self.members[self.speaking_member_id]
                self.publish_active_speaker(str(member.id), member.name)
        elif event.old_state == "speaking":
            self.playout_stopped_at = time.time()
            self.publish_active_speaker("", "")

    def publish_active_speaker(self, member_id: str, name: str) -> None:
        attributes = {ACTIVE_SPEAKER_ID: member_id, ACTIVE_SPEAKER_NAME: name}
        self.in_background(self.room.local_participant.set_attributes(attributes))

    def learner_finished(self, text: str, started_at: float, stopped_at: float) -> None:
        self.last_activity_at = time.time()
        text = text.strip()
        if not text or self.finished.is_set():
            return
        wants_repeat = is_repeat_request(text)
        self.state.record_learner_turn(
            max(0.0, stopped_at - started_at), answered=not wants_repeat
        )
        self.history.append(HistoryLine(self.setup.learner_name, text))
        self.in_background(self.teacher.hear(text, started_at, stopped_at))
        self.in_background(
            self.store.save_message(
                Speaker.USER,
                self.setup.learner_name,
                text,
                offset_ms(started_at, self.origin),
                offset_ms(stopped_at, self.origin),
            )
        )
        if not self.state.wrapped_up:
            turn = turn_after_learner(
                self.state, self.rules, self.elapsed(), wants_repeat
            )
            self.run_turn(turn)

    def run_turn(self, turn: Turn) -> None:
        self.epoch += 1
        previous = self.turn_task
        self.turn_task = asyncio.create_task(
            self.take_turns(turn, self.epoch, previous)
        )

    def is_current(self, epoch: int) -> bool:
        return epoch == self.epoch and not self.finished.is_set()

    def is_busy(self) -> bool:
        turn_running = self.turn_task is not None and not self.turn_task.done()
        return turn_running or self.learner_speaking

    async def take_turns(
        self, turn: Turn, epoch: int, previous: asyncio.Task[None] | None
    ) -> None:
        if previous is not None:
            await asyncio.gather(previous, return_exceptions=True)
        next_turn: Turn | None = turn
        follow_up = False
        while next_turn is not None and self.is_current(epoch):
            if follow_up and self.learner_speaking:
                logger.info("A follow-up line was skipped for the learner")
                return
            line = await self.speak(next_turn, yields_to_learner=follow_up)
            if line is None:
                self.watch_paused_until = time.time() + UNHEARD_LINE_PAUSE_SECONDS
                return
            self.record_member_line(next_turn, line)
            if next_turn.move == Move.WRAP_UP:
                self.finished.set()
                return
            follow_up = True
            next_turn = (
                None
                if line.interrupted
                else turn_after_member(self.state, self.rules, self.elapsed())
            )

    async def speak(
        self, turn: Turn, yields_to_learner: bool = False
    ) -> SpokenLine | None:
        member = self.members[turn.member_id]
        member_prompt = build_member_prompt(
            turn,
            self.setup.members,
            self.setup.community,
            self.history,
            self.setup.learner_name,
        )
        self.tts.use_voice(member.voice, self.style)
        self.speaking_member_id = member.id
        self.playout_started_at = None
        self.playout_stopped_at = None
        parts: list[str] = []
        stream = self.llm.stream(
            member_prompt.system, member_prompt.prompt, member_prompt.max_tokens
        )
        handle = self.session.say(collect_text(stream, parts, member.name))
        self.yielding_handle = handle if yields_to_learner else None
        try:
            await handle
        finally:
            self.yielding_handle = None
        if handle.exception() is not None:
            logger.warning("%s could not speak: %s", member.name, handle.exception())
        return heard_line(
            text=spoken_text(handle) or "".join(parts),
            playout_started_at=self.playout_started_at,
            playout_stopped_at=self.playout_stopped_at or time.time(),
            interrupted=handle.interrupted,
        )

    def record_member_line(self, turn: Turn, line: SpokenLine) -> None:
        member = self.members[turn.member_id]
        self.state.record_member_turn(turn, line.stopped_at - line.started_at)
        self.history.append(HistoryLine(member.name, line.text))
        self.last_activity_at = time.time()
        self.in_background(
            self.store.save_message(
                Speaker.MEMBER,
                member.name,
                line.text,
                offset_ms(line.started_at, self.origin),
                offset_ms(line.stopped_at, self.origin),
                member_id=member.id,
                interrupted=line.interrupted,
            )
        )

    async def watch(self) -> None:
        while not self.finished.is_set():
            await asyncio.sleep(WATCH_INTERVAL_SECONDS)
            if self.elapsed() >= self.state.planned_seconds + OVERTIME_SECONDS:
                self.finished.set()
                return
            turn = self.waiting_turn()
            if turn is not None:
                self.run_turn(turn)

    def waiting_turn(self) -> Turn | None:
        now = time.time()
        if self.is_busy() or now < self.watch_paused_until:
            return None
        silence = now - self.last_activity_at
        return turn_while_waiting(self.state, self.rules, self.elapsed(), silence)


class ConversationAgent(Agent):
    def __init__(
        self,
        conversation: Conversation,
        voice_detector: vad.VAD,
        recording_path: Path | None = None,
    ) -> None:
        super().__init__(instructions="")
        self.conversation = conversation
        self.voice_detector = voice_detector
        self.recording_path = recording_path

    def stt_node(
        self, audio: AsyncIterable[rtc.AudioFrame], model_settings: ModelSettings
    ) -> AsyncIterable[stt.SpeechEvent]:
        speech = SpeechGate(self.voice_detector).filter(audio)
        if self.recording_path is not None:
            speech = recorded(speech, LearnerRecording(self.recording_path))
        return Agent.default.stt_node(self, speech, model_settings)

    async def on_user_turn_completed(
        self, turn_ctx: llm.ChatContext, new_message: llm.ChatMessage
    ) -> None:
        stopped_at = new_message.metrics.get("stopped_speaking_at", time.time())
        started_at = new_message.metrics.get("started_speaking_at", stopped_at)
        self.conversation.learner_finished(
            new_message.text_content or "", started_at, stopped_at
        )
        raise StopResponse()

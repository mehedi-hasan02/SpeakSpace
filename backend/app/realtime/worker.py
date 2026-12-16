import asyncio
import json
import logging
import time
import uuid
from typing import Any

from livekit import rtc
from livekit.agents import (
    AgentServer,
    AgentSession,
    CloseEvent,
    EndpointingOptions,
    InterruptionOptions,
    JobContext,
    JobProcess,
    cli,
    inference,
    room_io,
)
from livekit.agents.metrics import AgentSessionUsage
from livekit.agents.voice.events import CloseReason
from livekit.plugins import silero
from livekit.plugins.google.beta import GeminiSTT

from app.core.config import get_settings
from app.integrations.gemini.api import gemini_api_key
from app.integrations.gemini.llm import GeminiLLM
from app.integrations.llm.base import LLMProvider
from app.modules.sessions.models import SessionStatus
from app.realtime.conversation import Conversation, ConversationAgent
from app.realtime.farewell import see_learner_out
from app.realtime.recording import recording_path
from app.realtime.store import ConversationStore
from app.realtime.teacher import SilentTeacher
from app.realtime.voices import ensure_ready, member_tts, voice_setup
from app.workers.queue import queue_evaluation

logger = logging.getLogger(__name__)

LEARNER_JOIN_TIMEOUT_SECONDS = 300.0
HEALTH_PORT = 8081
INTERRUPTION_MIN_WORDS = 1
TURN_END_MIN_SILENCE_SECONDS = 0.6
SPEECH_LANGUAGES = ("en-US", "bn-BD")


def session_id_from(metadata: str) -> uuid.UUID:
    return uuid.UUID(json.loads(metadata)["session_id"])


def usage_report(usage: AgentSessionUsage, llm_provider: LLMProvider) -> dict[str, Any]:
    return {
        "speech": [model.model_dump(mode="json") for model in usage.model_usage],
        "llm": {
            "model": llm_provider.model,
            "input_tokens": llm_provider.usage.input_tokens,
            "output_tokens": llm_provider.usage.output_tokens,
        },
    }


def endpointing_options() -> EndpointingOptions:
    return {"min_delay": TURN_END_MIN_SILENCE_SECONDS}


def interruption_options() -> InterruptionOptions:
    return {"mode": "vad", "min_words": INTERRUPTION_MIN_WORDS}


def prewarm(proc: JobProcess) -> None:
    proc.userdata["vad"] = silero.VAD.load()


server = AgentServer(
    setup_fnc=prewarm,
    num_idle_processes=get_settings().AGENT_IDLE_PROCESSES,
    port=HEALTH_PORT,
)


@server.rtc_session(agent_name=get_settings().LIVEKIT_AGENT_NAME)
async def run_conversation(ctx: JobContext) -> None:
    session_id = session_id_from(ctx.job.metadata)
    store = ConversationStore(session_id)
    try:
        await converse(ctx, store)
    except Exception:
        logger.exception("Conversation for session %s failed", session_id)
        await store.finish(SessionStatus.FAILED, {})
        await ctx.delete_room()
        ctx.shutdown("conversation failed")


async def converse(ctx: JobContext, store: ConversationStore) -> None:
    settings = get_settings()
    api_key = gemini_api_key()
    session_id = store.session_id

    await ctx.connect()
    try:
        learner = await asyncio.wait_for(
            ctx.wait_for_participant(), timeout=LEARNER_JOIN_TIMEOUT_SECONDS
        )
    except TimeoutError:
        logger.info("Learner never joined session %s", session_id)
        await store.finish(SessionStatus.FAILED, {})
        await ctx.delete_room()
        ctx.shutdown("learner did not join")
        return

    learner_left = asyncio.Event()

    def on_participant_disconnected(participant: rtc.RemoteParticipant) -> None:
        if participant.identity == learner.identity:
            learner_left.set()

    ctx.room.on("participant_disconnected", on_participant_disconnected)

    setup = await store.load_setup()
    if setup is None:
        logger.info("Session %s is no longer open", session_id)
        ctx.shutdown("session is not open")
        return

    setup = voice_setup(settings, setup)
    tts = member_tts(settings, setup, api_key)
    await ensure_ready(settings, tts)

    origin = time.time()
    await store.mark_active()

    session: AgentSession[None] = AgentSession(
        stt=GeminiSTT(
            model=settings.GEMINI_STT_MODEL,
            language_codes=list(SPEECH_LANGUAGES),
            mode="verbatim",
            api_key=api_key,
        ),
        vad=ctx.proc.userdata["vad"],
        tts=tts,
        turn_handling={
            "turn_detection": inference.TurnDetector(version="v1-mini"),
            "endpointing": endpointing_options(),
            "interruption": interruption_options(),
            "preemptive_generation": {"enabled": False},
        },
        user_away_timeout=None,
    )
    llm_provider = GeminiLLM(api_key=api_key, model=settings.GEMINI_LLM_MODEL)
    conversation = Conversation(
        setup=setup,
        session=session,
        room=ctx.room,
        tts=tts,
        llm_provider=llm_provider,
        store=store,
        teacher=SilentTeacher(session_id, origin),
        origin=origin,
    )
    close_reasons: list[CloseReason] = []

    def on_close(event: CloseEvent) -> None:
        close_reasons.append(event.reason)
        conversation.finished.set()

    async def finalize() -> None:
        await conversation.stop()
        failed = CloseReason.ERROR in close_reasons
        status = SessionStatus.FAILED if failed else SessionStatus.ENDED
        needs_evaluation = await store.finish(
            status, usage_report(session.usage, llm_provider)
        )
        if needs_evaluation:
            await queue_evaluation(session_id)
        await llm_provider.aclose()
        await tts.aclose()
        logger.info("Session %s finished as %s", session_id, status)

    session.on("close", on_close)
    ctx.add_shutdown_callback(finalize)

    await session.start(
        ConversationAgent(
            conversation,
            ctx.proc.userdata["vad"],
            recording_path(settings.RECORDINGS_DIR, session_id),
        ),
        room=ctx.room,
        room_options=room_io.RoomOptions(
            participant_identity=learner.identity,
            text_input=False,
            delete_room_on_close=True,
        ),
    )
    conversation.start()
    await conversation.finished.wait()
    await see_learner_out(ctx.room, learner_left)
    session.shutdown(drain=True)
    ctx.shutdown("conversation finished")


if __name__ == "__main__":
    cli.run_app(server)

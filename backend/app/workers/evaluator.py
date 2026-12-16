import logging
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
from arq import Retry, cron, func
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions.errors import UpstreamError
from app.db.all_models import (
    Community,
    Message,
    PracticeSession,
    SessionReport,
    SpeechTranscript,
    User,
)
from app.db.session import SessionFactory, engine, session_scope
from app.integrations.gemini.api import GeminiError, gemini_api_key
from app.integrations.gemini.structured import GeminiFormatError, GeminiStructured
from app.integrations.livekit.base import RoomGateway
from app.integrations.livekit.client import LiveKitRoomGateway
from app.integrations.llm.base import AudioJSONModel, JSONModel
from app.modules.reports.evaluator import (
    Evaluation,
    MemberLine,
    SessionEvidence,
    evaluate,
)
from app.modules.reports.metrics import TimedLine
from app.modules.reports.models import ReportStatus
from app.modules.reports.pronunciation import (
    MIN_LISTENING_SECONDS,
    Listening,
    audio_seconds,
    listen,
)
from app.modules.reports.repositories import ReportRepository
from app.modules.reports.scoring import Skill
from app.modules.sessions.models import Speaker
from app.modules.sessions.repositories import SessionRepository
from app.realtime.recording import recording_path
from app.workers.queue import ArqEvaluationQueue, EvaluationQueue, redis_settings

logger = logging.getLogger(__name__)

MAX_TRIES = 3
RETRY_DELAY_SECONDS = 30
JOB_TIMEOUT_SECONDS = 480
LISTEN_TIMEOUT_SECONDS = 300.0
LISTEN_MAX_OUTPUT_TOKENS = 16384
HEALTH_CHECK_SECONDS = 30
REQUEUE_AFTER = timedelta(minutes=1)
GIVE_UP_AFTER = timedelta(hours=1)
GAVE_UP_MESSAGE = "The evaluation did not finish in time."
UNSTARTED_SESSION_LIMIT = timedelta(minutes=6)
RECORDING_KEEP = timedelta(hours=24)

EvaluationError = GeminiError | GeminiFormatError | httpx.HTTPError


def is_retryable(error: EvaluationError) -> bool:
    if isinstance(error, GeminiError):
        return error.retryable
    return True


async def load_evidence(db: AsyncSession, session_id: uuid.UUID) -> SessionEvidence:
    _, community_name, user = (
        await db.execute(
            select(PracticeSession, Community.name, User)
            .join(Community, Community.id == PracticeSession.community_id)
            .join(User, User.id == PracticeSession.user_id)
            .where(PracticeSession.id == session_id)
        )
    ).one()
    turns = await db.scalars(
        select(SpeechTranscript)
        .where(SpeechTranscript.session_id == session_id)
        .order_by(SpeechTranscript.start_ms)
    )
    member_messages = await db.scalars(
        select(Message)
        .where(Message.session_id == session_id, Message.speaker == Speaker.MEMBER)
        .order_by(Message.start_ms)
    )
    return SessionEvidence(
        learner_name=user.full_name,
        english_level=user.english_level.value,
        community_name=community_name,
        learner_turns=[
            TimedLine(turn.text, turn.start_ms, turn.end_ms) for turn in turns
        ],
        member_lines=[
            MemberLine(line.speaker_name, line.text, line.start_ms, line.end_ms)
            for line in member_messages
        ],
    )


async def save_evaluation(
    db: AsyncSession, session_id: uuid.UUID, evaluation: Evaluation
) -> None:
    scores = {skill: evaluation.skills[skill].score for skill in Skill}
    await db.execute(
        update(SessionReport)
        .where(
            SessionReport.session_id == session_id,
            SessionReport.status == ReportStatus.PENDING,
        )
        .values(
            status=ReportStatus.COMPLETED,
            overall_score=evaluation.overall_score,
            grammar_score=scores[Skill.GRAMMAR],
            vocabulary_score=scores[Skill.VOCABULARY],
            coherence_score=scores[Skill.COHERENCE],
            fluency_score=scores[Skill.FLUENCY],
            pronunciation_score=scores[Skill.PRONUNCIATION],
            metrics=evaluation.metrics.as_dict(),
            feedback=evaluation.feedback(),
            model=evaluation.model,
            error=None,
            completed_at=datetime.now(UTC),
        )
    )


def read_recording(path: Path | None) -> bytes:
    if path is None:
        return b""
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return b""


async def hear_learner(
    session_id: uuid.UUID,
    pcm: bytes,
    listener: AudioJSONModel | None,
    attempt: int,
) -> Listening | None:
    if listener is None or audio_seconds(pcm) < MIN_LISTENING_SECONDS:
        return None
    try:
        return await listen(pcm, listener)
    except (GeminiError, GeminiFormatError, httpx.HTTPError) as error:
        if is_retryable(error) and attempt < MAX_TRIES:
            logger.warning("Pronunciation of %s will retry: %s", session_id, error)
            raise Retry(defer=RETRY_DELAY_SECONDS * attempt) from error
        logger.warning("Pronunciation of %s was not checked: %s", session_id, error)
        return None


async def run_evaluation(
    session_id: uuid.UUID,
    judge: JSONModel,
    attempt: int,
    session_factory: SessionFactory = session_scope,
    listener: AudioJSONModel | None = None,
    recordings_dir: str | None = None,
) -> ReportStatus | None:
    async with session_factory() as db:
        report = await ReportRepository(db).get_for_session(session_id)
        if report is None or report.status is not ReportStatus.PENDING:
            return None
        evidence = await load_evidence(db, session_id)

    recording = recording_path(recordings_dir, session_id) if recordings_dir else None
    pcm = read_recording(recording)
    listening = await hear_learner(session_id, pcm, listener, attempt)
    try:
        evaluation = await evaluate(evidence, judge, listening, audio_seconds(pcm))
    except (GeminiError, GeminiFormatError, httpx.HTTPError) as error:
        if is_retryable(error) and attempt < MAX_TRIES:
            logger.warning("Evaluation of %s will retry: %s", session_id, error)
            raise Retry(defer=RETRY_DELAY_SECONDS * attempt) from error
        logger.error("Evaluation of %s failed: %s", session_id, error)
        async with session_factory() as db:
            await ReportRepository(db).fail_pending(session_id, str(error)[:500])
        return ReportStatus.FAILED

    async with session_factory() as db:
        await save_evaluation(db, session_id, evaluation)
    if recording is not None:
        recording.unlink(missing_ok=True)
    logger.info("Evaluated session %s", session_id)
    return ReportStatus.COMPLETED


async def requeue_pending(
    db: AsyncSession, queue: EvaluationQueue, now: datetime
) -> list[uuid.UUID]:
    reports = ReportRepository(db)
    for session_id in await reports.pending_session_ids(now - GIVE_UP_AFTER):
        await reports.fail_pending(session_id, GAVE_UP_MESSAGE)
    waiting = await reports.pending_session_ids(now - REQUEUE_AFTER)
    for session_id in waiting:
        await queue.enqueue_evaluation(session_id)
    return waiting


async def fail_unstarted_sessions(
    db: AsyncSession, rooms: RoomGateway, now: datetime
) -> list[str]:
    room_names = await SessionRepository(db).fail_unstarted(
        now - UNSTARTED_SESSION_LIMIT
    )
    for room_name in room_names:
        logger.warning("Session in room %s never started and was failed", room_name)
        try:
            await rooms.delete_room(room_name)
        except UpstreamError:
            logger.warning("Room %s is left to expire", room_name)
    return room_names


def delete_old_recordings(directory: Path, now: datetime) -> int:
    if not directory.is_dir():
        return 0
    oldest_kept = (now - RECORDING_KEEP).timestamp()
    deleted = 0
    for recording in directory.glob("*.pcm"):
        if recording.stat().st_mtime < oldest_kept:
            recording.unlink(missing_ok=True)
            deleted += 1
    return deleted


async def evaluate_session(ctx: dict[str, Any], session_id: str) -> str | None:
    status = await run_evaluation(
        uuid.UUID(session_id),
        ctx["judge"],
        ctx["job_try"],
        listener=ctx["listener"],
        recordings_dir=get_settings().RECORDINGS_DIR,
    )
    return status.value if status else None


async def sweep_reports(ctx: dict[str, Any]) -> int:
    async with session_scope() as db:
        waiting = await requeue_pending(
            db, ArqEvaluationQueue(ctx["redis"]), datetime.now(UTC)
        )
    return len(waiting)


async def sweep_sessions(ctx: dict[str, Any]) -> int:
    async with session_scope() as db:
        room_names = await fail_unstarted_sessions(db, ctx["rooms"], datetime.now(UTC))
    return len(room_names)


async def sweep_recordings(ctx: dict[str, Any]) -> int:
    directory = Path(get_settings().RECORDINGS_DIR)
    deleted = delete_old_recordings(directory, datetime.now(UTC))
    if deleted:
        logger.info("Deleted %s old recordings", deleted)
    return deleted


async def startup(ctx: dict[str, Any]) -> None:
    settings = get_settings()
    ctx["judge"] = GeminiStructured(
        api_key=gemini_api_key(), model=settings.GEMINI_EVAL_MODEL
    )
    ctx["listener"] = GeminiStructured(
        api_key=gemini_api_key(),
        model=settings.GEMINI_LISTEN_MODEL,
        max_output_tokens=LISTEN_MAX_OUTPUT_TOKENS,
        timeout_seconds=LISTEN_TIMEOUT_SECONDS,
    )
    ctx["rooms"] = LiveKitRoomGateway(settings)


async def shutdown(ctx: dict[str, Any]) -> None:
    await ctx["judge"].aclose()
    await ctx["listener"].aclose()
    await engine.dispose()


class WorkerSettings:
    functions = [
        func(
            evaluate_session,
            max_tries=MAX_TRIES,
            keep_result=0,
            timeout=JOB_TIMEOUT_SECONDS,
        )
    ]
    cron_jobs = [
        cron(sweep_reports, second=0, run_at_startup=True),
        cron(sweep_sessions, second=30, run_at_startup=True),
        cron(sweep_recordings, minute=15, second=15, run_at_startup=True),
    ]
    on_startup = startup
    on_shutdown = shutdown
    redis_settings = redis_settings()
    health_check_interval = HEALTH_CHECK_SECONDS

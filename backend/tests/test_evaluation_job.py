import os
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from arq import Retry
from httpx import AsyncClient
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.gemini.api import GeminiError
from app.integrations.gemini.structured import GeminiFormatError
from app.integrations.llm.base import TokenUsage
from app.modules.reports.models import ReportStatus, SessionReport
from app.modules.reports.pronunciation import NOT_CHECKED
from app.modules.reports.repositories import ReportRepository
from app.modules.reports.scoring import NOT_ENOUGH_SPEECH
from app.modules.sessions.models import (
    Message,
    PracticeSession,
    SessionStatus,
    Speaker,
    SpeechTranscript,
)
from app.realtime.recording import recording_path
from app.realtime.store import ConversationStore
from app.workers.evaluator import (
    GAVE_UP_MESSAGE,
    MAX_TRIES,
    RECORDING_KEEP,
    delete_old_recordings,
    requeue_pending,
    run_evaluation,
)
from tests.conftest import FakeEvaluationQueue
from tests.helpers import add_practice_session, scope_for, sign_up

LEARNER_LINES = [
    "I have been working on the payment service for about two years now.",
    "We was using Postgres and Redis, and the hardest part is the scaling.",
    "I think our team should write more tests before every release.",
    "Next quarter we plan to split the service into smaller pieces.",
    "Honestly I enjoy the code reviews because I learn a lot from them.",
    "My manager wants us to measure latency for every endpoint we own.",
    "Last month we had an outage, and it taught us to add better alerts.",
    "I would like to lead a small project next year if I get the chance.",
]

ANSWER: dict[str, Any] = {
    "grammar": {
        "score": 66,
        "summary": "Mostly accurate, some agreement slips.",
        "examples": [
            {
                "quote": "We was using",
                "issue": "Agreement",
                "suggestion": "We were using",
            }
        ],
    },
    "vocabulary": {"score": 74, "summary": "Good work words.", "examples": []},
    "coherence": {"score": 81, "summary": "Clear answers.", "examples": []},
    "summary": "Clear and on topic.",
    "strengths": ["Stays on topic"],
    "next_steps": ["Check was and were"],
}


class FakeJudge:
    def __init__(self, answer: dict[str, Any], error: Exception | None = None):
        self.model = "gemini-3.5-flash"
        self.usage = TokenUsage()
        self.answer = answer
        self.error = error
        self.calls = 0

    async def generate_json(
        self, system: str, prompt: str, schema: dict[str, Any]
    ) -> dict[str, Any]:
        self.calls += 1
        if self.error:
            raise self.error
        return self.answer


LISTENING: dict[str, Any] = {
    "score": 63,
    "summary": "Some words were hard to catch.",
    "mispronounced": [
        {"heard": "skeling", "intended": "scaling", "tip": "Say scay-ling."}
    ],
    "verbatim": "um I have been working uh on the payment service",
}


class FakeListener:
    def __init__(self, error: Exception | None = None) -> None:
        self.model = "gemini-3.5-flash"
        self.usage = TokenUsage()
        self.error = error
        self.audio: list[bytes] = []

    async def generate_json(
        self,
        system: str,
        prompt: str,
        schema: dict[str, Any],
        audio: bytes | None = None,
    ) -> dict[str, Any]:
        assert audio is not None
        self.audio.append(audio)
        if self.error:
            raise self.error
        return LISTENING


def save_recording(directory: Path, session_id: uuid.UUID, seconds: int) -> Path:
    path = recording_path(str(directory), session_id)
    path.write_bytes(bytes(16000 * 2 * seconds))
    return path


async def ended_session_with_speech(
    client: AsyncClient, db_session: AsyncSession, lines: list[str]
) -> PracticeSession:
    headers = await sign_up(client)
    practice_session = await add_practice_session(
        client, db_session, headers, status=SessionStatus.ENDED
    )
    for index, text in enumerate(lines):
        start = index * 12_000
        db_session.add_all(
            [
                Message(
                    session_id=practice_session.id,
                    speaker=Speaker.MEMBER,
                    speaker_name="Alex",
                    text=f"Question {index}?",
                    start_ms=start,
                    end_ms=start + 3_000,
                ),
                SpeechTranscript(
                    session_id=practice_session.id,
                    text=text,
                    start_ms=start + 4_000,
                    end_ms=start + 10_000,
                    word_count=len(text.split()),
                ),
            ]
        )
    await ReportRepository(db_session).add_pending(
        practice_session.id, practice_session.user_id
    )
    await db_session.flush()
    return practice_session


async def report_for(db_session: AsyncSession, session_id: uuid.UUID) -> SessionReport:
    report = await db_session.scalar(
        select(SessionReport)
        .where(SessionReport.session_id == session_id)
        .execution_options(populate_existing=True)
    )
    assert report is not None
    return report


async def test_store_finish_adds_a_pending_report_for_an_ended_session(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers = await sign_up(client)
    practice_session = await add_practice_session(client, db_session, headers)
    store = ConversationStore(practice_session.id, scope_for(db_session))

    needs_evaluation = await store.finish(SessionStatus.ENDED, {"llm": {}})

    assert needs_evaluation is True
    report = await report_for(db_session, practice_session.id)
    assert report.status is ReportStatus.PENDING
    assert report.user_id == practice_session.user_id


async def test_store_finish_does_not_evaluate_a_failed_session(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers = await sign_up(client)
    practice_session = await add_practice_session(client, db_session, headers)
    store = ConversationStore(practice_session.id, scope_for(db_session))

    assert await store.finish(SessionStatus.FAILED, {}) is False
    assert await db_session.scalar(select(SessionReport)) is None


async def test_store_finish_after_the_api_ended_the_session_keeps_one_report(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    practice_session = await ended_session_with_speech(client, db_session, [])
    store = ConversationStore(practice_session.id, scope_for(db_session))

    assert await store.finish(SessionStatus.ENDED, {}) is True
    reports = (await db_session.scalars(select(SessionReport))).all()
    assert len(reports) == 1


async def test_evaluation_saves_scores_metrics_and_feedback(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    practice_session = await ended_session_with_speech(
        client, db_session, LEARNER_LINES
    )
    judge = FakeJudge(ANSWER)

    status = await run_evaluation(practice_session.id, judge, 1, scope_for(db_session))

    assert status is ReportStatus.COMPLETED
    report = await report_for(db_session, practice_session.id)
    assert report.status is ReportStatus.COMPLETED
    assert (report.grammar_score, report.vocabulary_score) == (66, 74)
    assert report.coherence_score == 81
    assert report.fluency_score is not None
    assert report.overall_score is not None
    assert report.metrics["learner_turns"] == 8
    assert report.metrics["median_reply_delay_seconds"] == 1.0
    grammar = report.feedback["skills"]["grammar"]
    assert grammar["examples"][0]["quote"] == "We was using"
    assert report.model == "gemini-3.5-flash"
    assert report.completed_at is not None


async def test_session_without_speech_is_completed_with_no_scores(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    practice_session = await ended_session_with_speech(client, db_session, [])
    judge = FakeJudge(ANSWER)

    status = await run_evaluation(practice_session.id, judge, 1, scope_for(db_session))

    report = await report_for(db_session, practice_session.id)
    assert status is ReportStatus.COMPLETED
    assert judge.calls == 0
    assert report.overall_score is None
    assert report.grammar_score is None
    assert report.fluency_score is None
    assert report.metrics["learner_words"] == 0


async def test_finished_or_missing_reports_are_not_evaluated_again(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    practice_session = await ended_session_with_speech(
        client, db_session, LEARNER_LINES
    )
    judge = FakeJudge(ANSWER)
    await run_evaluation(practice_session.id, judge, 1, scope_for(db_session))

    again = await run_evaluation(practice_session.id, judge, 1, scope_for(db_session))
    missing = await run_evaluation(uuid.uuid4(), judge, 1, scope_for(db_session))

    assert again is None
    assert missing is None
    assert judge.calls == 1


@pytest.mark.parametrize(
    "error",
    [GeminiError(429, "quota"), GeminiError(503, "busy"), GeminiFormatError("bad")],
)
async def test_passing_errors_are_retried_before_the_last_try(
    client: AsyncClient, db_session: AsyncSession, error: Exception
) -> None:
    practice_session = await ended_session_with_speech(
        client, db_session, LEARNER_LINES
    )

    with pytest.raises(Retry):
        await run_evaluation(
            practice_session.id, FakeJudge({}, error), 1, scope_for(db_session)
        )

    report = await report_for(db_session, practice_session.id)
    assert report.status is ReportStatus.PENDING


async def test_last_try_marks_the_report_failed(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    practice_session = await ended_session_with_speech(
        client, db_session, LEARNER_LINES
    )
    judge = FakeJudge({}, GeminiError(429, "quota"))

    status = await run_evaluation(
        practice_session.id, judge, MAX_TRIES, scope_for(db_session)
    )

    report = await report_for(db_session, practice_session.id)
    assert status is ReportStatus.FAILED
    assert report.status is ReportStatus.FAILED
    assert report.error == "Gemini returned 429: quota"


async def test_errors_that_will_not_pass_fail_at_once(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    practice_session = await ended_session_with_speech(
        client, db_session, LEARNER_LINES
    )
    judge = FakeJudge({}, GeminiError(400, "model not found"))

    status = await run_evaluation(practice_session.id, judge, 1, scope_for(db_session))

    assert status is ReportStatus.FAILED


async def test_sweep_requeues_waiting_reports_and_gives_up_on_old_ones(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers = await sign_up(client)
    now = datetime.now(UTC)
    ages = {"fresh": timedelta(seconds=10), "waiting": timedelta(minutes=5)}
    ages["stuck"] = timedelta(hours=2)
    sessions: dict[str, uuid.UUID] = {}
    community_id: uuid.UUID | None = None
    for name, age in ages.items():
        practice_session = await add_practice_session(
            client,
            db_session,
            headers,
            status=SessionStatus.ENDED,
            community_id=community_id,
        )
        community_id = practice_session.community_id
        sessions[name] = practice_session.id
        await ReportRepository(db_session).add_pending(
            practice_session.id, practice_session.user_id
        )
        await db_session.execute(
            update(SessionReport)
            .where(SessionReport.session_id == practice_session.id)
            .values(updated_at=now - age)
        )
    queue = FakeEvaluationQueue()

    requeued = await requeue_pending(db_session, queue, now)

    assert requeued == [sessions["waiting"]]
    assert queue.session_ids == [sessions["waiting"]]
    stuck = await report_for(db_session, sessions["stuck"])
    assert stuck.status is ReportStatus.FAILED
    assert stuck.error == GAVE_UP_MESSAGE
    fresh = await report_for(db_session, sessions["fresh"])
    assert fresh.status is ReportStatus.PENDING


async def test_sweep_measures_the_wait_from_the_last_change_of_the_report(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers = await sign_up(client)
    now = datetime.now(UTC)
    practice_session = await add_practice_session(
        client, db_session, headers, status=SessionStatus.ENDED
    )
    await ReportRepository(db_session).add_pending(
        practice_session.id, practice_session.user_id
    )
    await db_session.execute(
        update(SessionReport)
        .where(SessionReport.session_id == practice_session.id)
        .values(created_at=now - timedelta(hours=3), updated_at=now)
    )
    queue = FakeEvaluationQueue()

    requeued = await requeue_pending(db_session, queue, now)

    assert requeued == []
    report = await report_for(db_session, practice_session.id)
    assert report.status is ReportStatus.PENDING


async def test_recording_is_scored_for_pronunciation_and_then_deleted(
    client: AsyncClient, db_session: AsyncSession, tmp_path: Path
) -> None:
    practice_session = await ended_session_with_speech(
        client, db_session, LEARNER_LINES
    )
    recording = save_recording(tmp_path, practice_session.id, seconds=30)
    listener = FakeListener()

    status = await run_evaluation(
        practice_session.id,
        FakeJudge(ANSWER),
        1,
        scope_for(db_session),
        listener=listener,
        recordings_dir=str(tmp_path),
    )

    report = await report_for(db_session, practice_session.id)
    assert status is ReportStatus.COMPLETED
    assert report.pronunciation_score == 63
    pronunciation = report.feedback["skills"]["pronunciation"]
    assert pronunciation["examples"][0]["suggestion"] == "scaling"
    assert report.metrics["filler_count"] == 2
    assert listener.audio[0].startswith(b"RIFF")
    assert not recording.exists()


async def test_busy_listener_is_retried_before_the_last_try(
    client: AsyncClient, db_session: AsyncSession, tmp_path: Path
) -> None:
    practice_session = await ended_session_with_speech(
        client, db_session, LEARNER_LINES
    )
    recording = save_recording(tmp_path, practice_session.id, seconds=30)

    with pytest.raises(Retry):
        await run_evaluation(
            practice_session.id,
            FakeJudge(ANSWER),
            1,
            scope_for(db_session),
            listener=FakeListener(GeminiError(503, "busy")),
            recordings_dir=str(tmp_path),
        )

    report = await report_for(db_session, practice_session.id)
    assert report.status is ReportStatus.PENDING
    assert recording.exists()


async def test_report_is_still_made_when_the_last_listening_try_fails(
    client: AsyncClient, db_session: AsyncSession, tmp_path: Path
) -> None:
    practice_session = await ended_session_with_speech(
        client, db_session, LEARNER_LINES
    )
    recording = save_recording(tmp_path, practice_session.id, seconds=30)

    status = await run_evaluation(
        practice_session.id,
        FakeJudge(ANSWER),
        MAX_TRIES,
        scope_for(db_session),
        listener=FakeListener(GeminiError(503, "busy")),
        recordings_dir=str(tmp_path),
    )

    report = await report_for(db_session, practice_session.id)
    assert status is ReportStatus.COMPLETED
    assert report.grammar_score == 66
    assert report.pronunciation_score is None
    assert report.feedback["skills"]["pronunciation"]["summary"] == NOT_CHECKED
    assert not recording.exists()


@pytest.mark.parametrize("seconds", [None, 5])
async def test_missing_or_short_recording_is_not_sent(
    client: AsyncClient, db_session: AsyncSession, tmp_path: Path, seconds: int | None
) -> None:
    practice_session = await ended_session_with_speech(
        client, db_session, LEARNER_LINES
    )
    if seconds is not None:
        save_recording(tmp_path, practice_session.id, seconds=seconds)
    listener = FakeListener()

    status = await run_evaluation(
        practice_session.id,
        FakeJudge(ANSWER),
        1,
        scope_for(db_session),
        listener=listener,
        recordings_dir=str(tmp_path),
    )

    report = await report_for(db_session, practice_session.id)
    assert status is ReportStatus.COMPLETED
    assert listener.audio == []
    assert report.feedback["skills"]["pronunciation"]["summary"] == NOT_ENOUGH_SPEECH


def test_recordings_older_than_a_day_are_deleted(tmp_path: Path) -> None:
    now = datetime.now(UTC)
    old = save_recording(tmp_path, uuid.uuid4(), seconds=1)
    fresh = save_recording(tmp_path, uuid.uuid4(), seconds=1)
    other = tmp_path / "notes.txt"
    other.write_text("keep")
    too_old = (now - RECORDING_KEEP - timedelta(minutes=1)).timestamp()
    os.utime(old, (too_old, too_old))
    os.utime(other, (too_old, too_old))

    deleted = delete_old_recordings(tmp_path, now)

    assert deleted == 1
    assert not old.exists()
    assert fresh.exists()
    assert other.exists()


def test_missing_recordings_folder_is_fine(tmp_path: Path) -> None:
    assert delete_old_recordings(tmp_path / "missing", datetime.now(UTC)) == 0

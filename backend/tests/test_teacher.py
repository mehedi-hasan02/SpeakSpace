import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.words import count_words
from app.modules.sessions.models import PracticeSession, SpeechTranscript
from app.realtime.teacher import SilentTeacher, to_segment
from tests.helpers import sign_up

ORIGIN = 1_000.0


def test_segment_times_are_offsets_from_the_session_start() -> None:
    segment = to_segment("I think so.", 1_012.25, 1_014.5, ORIGIN)

    assert segment is not None
    assert (segment.start_ms, segment.end_ms) == (12_250, 14_500)


def test_segment_never_starts_before_the_session_or_ends_before_it_starts() -> None:
    segment = to_segment("Hello", 999.0, 998.0, ORIGIN)

    assert segment is not None
    assert (segment.start_ms, segment.end_ms) == (0, 0)


def test_empty_speech_is_ignored() -> None:
    assert to_segment("   ", 1_001.0, 1_002.0, ORIGIN) is None


def test_segment_text_has_tidy_spaces() -> None:
    segment = to_segment("  I   work\non  APIs ", 1_001.0, 1_002.0, ORIGIN)

    assert segment is not None
    assert segment.text == "I work on APIs"


def test_word_count_treats_contractions_and_numbers_as_words() -> None:
    assert count_words("I don't know, maybe 2 years… it’s fine!") == 8
    assert count_words("um... uh") == 2
    assert count_words("") == 0


async def test_teacher_saves_each_segment_for_the_session(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers = await sign_up(client)
    community = await client.post(
        "/api/v1/communities/from-template",
        headers=headers,
        json={"template_key": "techtalk"},
    )
    user = await client.get("/api/v1/auth/me", headers=headers)
    practice_session = PracticeSession(
        user_id=uuid.UUID(user.json()["id"]),
        community_id=uuid.UUID(community.json()["id"]),
        room_name="session-teacher-test",
        planned_minutes=10,
    )
    db_session.add(practice_session)
    await db_session.flush()

    @asynccontextmanager
    async def test_session_scope() -> AsyncIterator[AsyncSession]:
        yield db_session
        await db_session.flush()

    teacher = SilentTeacher(practice_session.id, ORIGIN, test_session_scope)
    await teacher.hear("I build payment APIs.", 1_005.0, 1_007.4)
    await teacher.hear("", 1_008.0, 1_009.0)

    saved = (await db_session.scalars(select(SpeechTranscript))).all()
    assert [(s.text, s.start_ms, s.end_ms, s.word_count) for s in saved] == [
        ("I build payment APIs.", 5_000, 7_400, 4)
    ]
    assert len(teacher.segments) == 1

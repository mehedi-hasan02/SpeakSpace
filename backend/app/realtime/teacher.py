import logging
import re
import uuid
from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import session_scope
from app.modules.sessions.models import SpeechTranscript

logger = logging.getLogger(__name__)

WORD_PATTERN = re.compile(r"[A-Za-z0-9]+(?:['’][A-Za-z]+)*")

SessionFactory = Callable[[], AbstractAsyncContextManager[AsyncSession]]


@dataclass(frozen=True)
class SpeechSegment:
    text: str
    start_ms: int
    end_ms: int
    word_count: int


def count_words(text: str) -> int:
    return len(WORD_PATTERN.findall(text))


def offset_ms(moment: float, origin: float) -> int:
    return max(0, round((moment - origin) * 1000))


def to_segment(
    text: str, started_at: float, stopped_at: float, origin: float
) -> SpeechSegment | None:
    text = " ".join(text.split())
    if not text:
        return None
    start_ms = offset_ms(started_at, origin)
    end_ms = max(start_ms, offset_ms(stopped_at, origin))
    return SpeechSegment(text, start_ms, end_ms, count_words(text))


class SilentTeacher:
    def __init__(
        self,
        session_id: uuid.UUID,
        origin: float,
        session_factory: SessionFactory = session_scope,
    ) -> None:
        self.session_id = session_id
        self.origin = origin
        self.session_factory = session_factory
        self.segments: list[SpeechSegment] = []

    async def hear(
        self, text: str, started_at: float, stopped_at: float
    ) -> SpeechSegment | None:
        segment = to_segment(text, started_at, stopped_at, self.origin)
        if segment is None:
            return None
        self.segments.append(segment)
        try:
            async with self.session_factory() as db:
                db.add(
                    SpeechTranscript(
                        session_id=self.session_id,
                        text=segment.text,
                        start_ms=segment.start_ms,
                        end_ms=segment.end_ms,
                        word_count=segment.word_count,
                    )
                )
        except Exception:
            logger.exception("Could not save a speech segment for %s", self.session_id)
        return segment

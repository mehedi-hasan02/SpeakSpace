import io
import wave
from dataclasses import dataclass
from typing import Any

from app.core.words import words_in
from app.integrations.llm.base import AudioJSONModel
from app.modules.reports.metrics import FILLERS
from app.modules.reports.scoring import (
    MAX_EXAMPLES_PER_SKILL,
    NOT_ENOUGH_SPEECH,
    SCORE_BANDS,
    Example,
    SkillResult,
    clean_score,
    clean_text,
)

SAMPLE_RATE = 16000
BYTES_PER_SAMPLE = 2
MIN_LISTENING_SECONDS = 20.0
NOT_CHECKED = "Your pronunciation could not be checked for this session."

SYSTEM_PROMPT = f"""You are a strict English speaking examiner, as in an IELTS \
speaking test, and you judge only pronunciation.
You hear a recording of one English learner. It joins several of their answers, so \
it may jump between sentences.

Rules:
- Judge how easy the learner is to understand, as in IELTS. An accent alone is \
not an error. A word is mispronounced when a listener could mishear it or would \
have to guess it.
- Ignore any speech that is not English when you judge pronunciation.
- Score pronunciation from 0 to 100 on an absolute scale:
{SCORE_BANDS}
- If the recording has too little clear English speech to judge, give a null score.
- List up to {MAX_EXAMPLES_PER_SKILL} mispronounced English words, the clearest \
first. For each, write "heard" the way it actually sounded, "intended" as the \
English word the learner meant, and "tip" as one short sentence on how to say it.
- In "verbatim", write down every English word exactly as the learner said it, \
including every filler sound (write them as um, uh, er or hmm), false start and \
repeated word. Leave out speech that is not English.
- Keep the summary to one or two plain sentences addressed to the learner as "you".
- Be strict: never round a score up.
"""

PROMPT = "Assess the pronunciation in this recording of the learner."


@dataclass(frozen=True)
class Listening:
    score: int | None
    summary: str
    examples: tuple[Example, ...]
    filler_count: int | None


def wav_from_pcm(pcm: bytes) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(BYTES_PER_SAMPLE)
        audio.setframerate(SAMPLE_RATE)
        audio.writeframes(pcm)
    return buffer.getvalue()


def audio_seconds(pcm: bytes) -> float:
    return len(pcm) / (SAMPLE_RATE * BYTES_PER_SAMPLE)


def response_schema() -> dict[str, Any]:
    word = {
        "type": "OBJECT",
        "properties": {
            "heard": {"type": "STRING"},
            "intended": {"type": "STRING"},
            "tip": {"type": "STRING"},
        },
        "required": ["heard", "intended", "tip"],
    }
    return {
        "type": "OBJECT",
        "properties": {
            "score": {"type": "INTEGER", "nullable": True},
            "summary": {"type": "STRING"},
            "mispronounced": {"type": "ARRAY", "items": word},
            "verbatim": {"type": "STRING"},
        },
        "required": ["score", "summary", "mispronounced", "verbatim"],
    }


def filler_count(verbatim: object) -> int | None:
    if not isinstance(verbatim, str) or not verbatim.strip():
        return None
    return sum(1 for word in words_in(verbatim) if word.lower() in FILLERS)


def clean_words(raw: object) -> tuple[Example, ...]:
    if not isinstance(raw, list):
        return ()
    examples: list[Example] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        heard = clean_text(item.get("heard"))
        intended = clean_text(item.get("intended"))
        if heard and intended and heard.lower() != intended.lower():
            examples.append(Example(heard, clean_text(item.get("tip")), intended))
    return tuple(examples[:MAX_EXAMPLES_PER_SKILL])


async def listen(pcm: bytes, listener: AudioJSONModel) -> Listening:
    answer = await listener.generate_json(
        SYSTEM_PROMPT, PROMPT, response_schema(), audio=wav_from_pcm(pcm)
    )
    return Listening(
        score=clean_score(answer.get("score")),
        summary=clean_text(answer.get("summary")),
        examples=clean_words(answer.get("mispronounced")),
        filler_count=filler_count(answer.get("verbatim")),
    )


def pronunciation_result(listening: Listening | None, seconds: float) -> SkillResult:
    if seconds < MIN_LISTENING_SECONDS:
        return SkillResult(score=None, summary=NOT_ENOUGH_SPEECH)
    if listening is None:
        return SkillResult(score=None, summary=NOT_CHECKED)
    return SkillResult(
        score=listening.score, summary=listening.summary, examples=listening.examples
    )

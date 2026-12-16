import io
import wave
from typing import Any

from app.integrations.llm.base import TokenUsage
from app.modules.reports.pronunciation import (
    NOT_CHECKED,
    Listening,
    audio_seconds,
    listen,
    pronunciation_result,
    wav_from_pcm,
)
from app.modules.reports.scoring import NOT_ENOUGH_SPEECH, Example

ONE_SECOND = bytes(16000 * 2)


class FakeListener:
    def __init__(self, answer: dict[str, Any]) -> None:
        self.model = "gemini-3.5-flash"
        self.usage = TokenUsage()
        self.answer = answer
        self.audio: bytes | None = None
        self.system = ""

    async def generate_json(
        self,
        system: str,
        prompt: str,
        schema: dict[str, Any],
        audio: bytes | None = None,
    ) -> dict[str, Any]:
        self.system = system
        self.audio = audio
        return self.answer


ANSWER: dict[str, Any] = {
    "score": 62,
    "summary": "A few words were hard to catch.",
    "mispronounced": [
        {
            "heard": "eschool",
            "intended": "school",
            "tip": "Start with the s sound.",
        },
        {"heard": "jero", "intended": "zero", "tip": "Buzz the z."},
        {"heard": "very", "intended": "very", "tip": "Fine."},
        {"heard": "", "intended": "much", "tip": "Empty."},
        "not a word",
    ],
    "verbatim": "Um I go to eschool uh every day. Er, hmm, I I like umm jero.",
}


def test_pcm_is_wrapped_as_16_khz_mono_wav() -> None:
    wav = wav_from_pcm(ONE_SECOND)

    with wave.open(io.BytesIO(wav)) as audio:
        assert audio.getframerate() == 16000
        assert audio.getnchannels() == 1
        assert audio.getsampwidth() == 2
        assert audio.getnframes() == 16000


def test_audio_seconds_counts_16_bit_samples() -> None:
    assert audio_seconds(ONE_SECOND * 3) == 3.0


async def test_listening_sends_wav_and_keeps_real_mispronunciations() -> None:
    listener = FakeListener(ANSWER)

    listening = await listen(ONE_SECOND, listener)

    assert listener.audio is not None
    assert listener.audio.startswith(b"RIFF")
    assert "An accent alone is not an error" in listener.system
    assert listening == Listening(
        score=62,
        summary="A few words were hard to catch.",
        examples=(
            Example("eschool", "Start with the s sound.", "school"),
            Example("jero", "Buzz the z.", "zero"),
        ),
        filler_count=5,
    )


async def test_empty_verbatim_means_fillers_were_not_counted() -> None:
    listener = FakeListener({**ANSWER, "verbatim": "  "})

    listening = await listen(ONE_SECOND, listener)

    assert listening.filler_count is None


async def test_odd_answer_values_are_dropped() -> None:
    listener = FakeListener({"score": "high", "summary": 5, "verbatim": 3})

    listening = await listen(ONE_SECOND, listener)

    assert listening == Listening(
        score=None, summary="", examples=(), filler_count=None
    )


def test_short_recording_is_not_scored() -> None:
    listening = Listening(80, "Clear.", (), 0)

    result = pronunciation_result(listening, seconds=10.0)

    assert result.score is None
    assert result.summary == NOT_ENOUGH_SPEECH


def test_failed_check_says_pronunciation_was_not_checked() -> None:
    result = pronunciation_result(None, seconds=60.0)

    assert result.score is None
    assert result.summary == NOT_CHECKED


def test_listening_becomes_the_pronunciation_result() -> None:
    example = Example("jero", "Buzz the z.", "zero")

    result = pronunciation_result(Listening(70, "Mostly clear.", (example,), 2), 60.0)

    assert result.score == 70
    assert result.summary == "Mostly clear."
    assert result.examples == (example,)

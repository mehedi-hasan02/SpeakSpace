import base64
from typing import Any

import pytest
from livekit.agents import APIConnectOptions, APIError, APIStatusError

from app.integrations.gemini.tts import SAMPLE_RATE, GeminiTTS
from tests.gemini_fakes import FakeGemini

NO_RETRY = APIConnectOptions(max_retry=0, timeout=5)
TENTH_OF_A_SECOND = b"\x01\x00" * (SAMPLE_RATE // 10)


def audio_chunk(
    pcm: bytes, mime_type: str = "audio/l16; rate=24000; channels=1"
) -> dict[str, Any]:
    inline = {"mimeType": mime_type, "data": base64.b64encode(pcm).decode()}
    return {"candidates": [{"content": {"parts": [{"inlineData": inline}]}}]}


def gemini_tts(fake: FakeGemini, style: str | None = None) -> GeminiTTS:
    return GeminiTTS(
        api_key="key",
        model="gemini-3.8-flash-lite-tts",
        voice="Charon",
        style=style,
        client=fake.client(),
    )


async def speak(voice_tts: GeminiTTS, *tokens: str) -> float:
    stream = voice_tts.stream(conn_options=NO_RETRY)
    for token in tokens:
        stream.push_text(token)
    stream.end_input()
    seconds = 0.0
    async with stream:
        async for event in stream:
            seconds += event.frame.duration
    return seconds


async def test_one_request_per_line_turns_streamed_pcm_into_audio() -> None:
    fake = FakeGemini([audio_chunk(TENTH_OF_A_SECOND)] * 5)
    voice_tts = gemini_tts(fake)

    seconds = await speak(voice_tts, "Hi Rahim, ", "good to ", "meet you.")

    assert 0.5 <= seconds <= 0.52
    assert len(fake.requests) == 1
    part = fake.requests[0]["contents"][0]["parts"][0]
    assert part == {"text": "Hi Rahim, good to meet you."}
    assert fake.paths == [
        "/v1beta/models/gemini-3.8-flash-lite-tts:streamGenerateContent"
    ]


async def test_each_line_uses_the_voice_chosen_before_it_started() -> None:
    fake = FakeGemini([audio_chunk(TENTH_OF_A_SECOND)])
    voice_tts = gemini_tts(fake)

    await speak(voice_tts, "I am Alex.")
    voice_tts.use_voice("Kore", "Warm and encouraging")
    await speak(voice_tts, "I am Sarah.")

    voices = [
        request["generationConfig"]["speechConfig"]["voiceConfig"][
            "prebuiltVoiceConfig"
        ]["voiceName"]
        for request in fake.requests
    ]
    assert voices == ["Charon", "Kore"]
    assert fake.requests[1]["contents"][0]["parts"][0]["speechMetadata"] == {
        "style": "Warm and encouraging"
    }
    assert "speechMetadata" not in fake.requests[0]["contents"][0]["parts"][0]


async def test_nothing_is_requested_for_empty_text() -> None:
    fake = FakeGemini([audio_chunk(TENTH_OF_A_SECOND)])

    seconds = await speak(gemini_tts(fake), "   ")

    assert seconds == 0.0
    assert fake.requests == []


async def test_quota_errors_become_retryable_api_errors() -> None:
    fake = FakeGemini([], status_code=429, error="You exceeded your current quota")

    with pytest.raises(APIStatusError) as raised:
        await speak(gemini_tts(fake), "Hello there.")

    assert raised.value.status_code == 429
    assert raised.value.retryable is True


async def test_audio_in_an_unexpected_format_is_rejected() -> None:
    fake = FakeGemini([audio_chunk(TENTH_OF_A_SECOND, mime_type="audio/wav")])

    with pytest.raises(APIError):
        await speak(gemini_tts(fake), "Hello there.")

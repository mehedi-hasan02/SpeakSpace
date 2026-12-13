import json
from collections.abc import AsyncIterator
from typing import Any

import httpx
import pytest
from livekit.agents import APIConnectionError, APIConnectOptions, APIError

from app.integrations.kokoro.tts import SAMPLE_RATE, KokoroTTS, kokoro_is_ready

NO_RETRY = APIConnectOptions(max_retry=0, timeout=5)
TENTH_OF_A_SECOND = b"\x01\x00" * (SAMPLE_RATE // 10)
KOKORO_URL = "http://kokoro.test"


class FakeKokoro:
    def __init__(self, status_code: int = 200, audio: bytes = TENTH_OF_A_SECOND):
        self.status_code = status_code
        self.audio = audio
        self.requests: list[dict[str, Any]] = []
        self.paths: list[str] = []

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.paths.append(request.url.path)
        if request.url.path == "/health":
            return httpx.Response(self.status_code, json={"status": "ok"})
        self.requests.append(json.loads(request.content))
        if self.status_code != 200:
            return httpx.Response(self.status_code, json={"detail": "Unknown voice"})
        return httpx.Response(200, content=self.audio)

    def tts(self, voice: str = "am_michael", speed: float = 1.0) -> KokoroTTS:
        client = httpx.AsyncClient(
            base_url=KOKORO_URL, transport=httpx.MockTransport(self.handle)
        )
        return KokoroTTS(base_url=KOKORO_URL, voice=voice, speed=speed, client=client)


async def speak(voice_tts: KokoroTTS, *tokens: str) -> float:
    stream = voice_tts.stream(conn_options=NO_RETRY)
    for token in tokens:
        stream.push_text(token)
    stream.end_input()
    seconds = 0.0
    async with stream:
        async for event in stream:
            seconds += event.frame.duration
    return seconds


async def test_one_request_per_line_turns_raw_pcm_into_audio() -> None:
    fake = FakeKokoro(audio=TENTH_OF_A_SECOND * 5)

    seconds = await speak(fake.tts(speed=0.9), "Hi Rahim, ", "good to ", "meet you.")

    assert 0.5 <= seconds <= 0.52
    assert fake.paths == ["/v1/audio/speech"]
    assert fake.requests == [
        {
            "model": "kokoro",
            "input": "Hi Rahim, good to meet you.",
            "voice": "am_michael",
            "response_format": "pcm",
            "speed": 0.9,
            "stream": True,
        }
    ]


async def test_pcm_split_across_odd_chunks_still_plays_in_full() -> None:
    async def three_bytes_at_a_time() -> AsyncIterator[bytes]:
        for start in range(0, len(TENTH_OF_A_SECOND), 3):
            yield TENTH_OF_A_SECOND[start : start + 3]

    def handle(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=three_bytes_at_a_time())

    client = httpx.AsyncClient(
        base_url=KOKORO_URL, transport=httpx.MockTransport(handle)
    )
    voice_tts = KokoroTTS(base_url=KOKORO_URL, voice="am_michael", client=client)

    seconds = await speak(voice_tts, "Sure.")

    assert 0.1 <= seconds <= 0.111


async def test_each_line_uses_the_voice_chosen_before_it_started() -> None:
    fake = FakeKokoro()
    voice_tts = fake.tts()

    await speak(voice_tts, "Hello.")
    voice_tts.use_voice("af_heart", "Friendly")
    await speak(voice_tts, "Hi.")

    assert [request["voice"] for request in fake.requests] == [
        "am_michael",
        "af_heart",
    ]


async def test_empty_line_makes_no_request() -> None:
    fake = FakeKokoro()

    seconds = await speak(fake.tts(), "   ")

    assert seconds == 0.0
    assert fake.requests == []


async def test_server_error_is_raised() -> None:
    fake = FakeKokoro(status_code=400)

    with pytest.raises(APIError):
        await speak(fake.tts(), "Hello.")


async def test_unreachable_server_is_a_connection_error() -> None:
    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    client = httpx.AsyncClient(
        base_url=KOKORO_URL, transport=httpx.MockTransport(refuse)
    )
    voice_tts = KokoroTTS(base_url=KOKORO_URL, voice="am_michael", client=client)

    with pytest.raises(APIConnectionError):
        await speak(voice_tts, "Hello.")
    assert await kokoro_is_ready(client) is False


async def test_ready_when_health_answers() -> None:
    assert await FakeKokoro().tts().is_ready() is True
    assert await FakeKokoro(status_code=503).tts().is_ready() is False

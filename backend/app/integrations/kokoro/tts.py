from typing import Any

import httpx
from livekit.agents import (
    APIConnectionError,
    APIConnectOptions,
    APIStatusError,
    APITimeoutError,
    tts,
    utils,
)
from livekit.agents.types import DEFAULT_API_CONNECT_OPTIONS

from app.integrations.line_stream import WholeLineStream

SAMPLE_RATE = 24000
NUM_CHANNELS = 1
SPEECH_PATH = "/v1/audio/speech"
HEALTH_PATH = "/health"
RETRYABLE_STATUS_CODES = frozenset({429, 500, 502, 503, 504})


def kokoro_client(base_url: str, timeout_seconds: float = 30.0) -> httpx.AsyncClient:
    return httpx.AsyncClient(base_url=base_url, timeout=timeout_seconds)


async def kokoro_is_ready(client: httpx.AsyncClient) -> bool:
    try:
        response = await client.get(HEALTH_PATH, timeout=3.0)
    except httpx.HTTPError:
        return False
    return response.status_code == 200


class KokoroTTS(tts.TTS[None]):
    def __init__(
        self,
        *,
        base_url: str,
        voice: str,
        speed: float = 1.0,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        super().__init__(
            capabilities=tts.TTSCapabilities(streaming=True),
            sample_rate=SAMPLE_RATE,
            num_channels=NUM_CHANNELS,
        )
        self.client = client or kokoro_client(base_url)
        self.voice = voice
        self.speed = speed

    @property
    def model(self) -> str:
        return "kokoro"

    @property
    def provider(self) -> str:
        return "Kokoro"

    def use_voice(self, voice: str, style: str | None = None) -> None:
        self.voice = voice

    def request_body(self, text: str, voice: str) -> dict[str, Any]:
        return {
            "model": "kokoro",
            "input": text,
            "voice": voice,
            "response_format": "pcm",
            "speed": self.speed,
            "stream": True,
        }

    async def is_ready(self) -> bool:
        return await kokoro_is_ready(self.client)

    def stream(
        self, *, conn_options: APIConnectOptions = DEFAULT_API_CONNECT_OPTIONS
    ) -> "KokoroSynthesizeStream":
        return KokoroSynthesizeStream(kokoro_tts=self, conn_options=conn_options)

    def synthesize(
        self,
        text: str,
        *,
        conn_options: APIConnectOptions = DEFAULT_API_CONNECT_OPTIONS,
    ) -> tts.ChunkedStream:
        return self._synthesize_with_stream(text, conn_options=conn_options)

    async def aclose(self) -> None:
        await self.client.aclose()


class KokoroSynthesizeStream(WholeLineStream):
    def __init__(
        self, *, kokoro_tts: KokoroTTS, conn_options: APIConnectOptions
    ) -> None:
        super().__init__(tts=kokoro_tts, conn_options=conn_options)
        self.kokoro_tts = kokoro_tts
        self.voice = kokoro_tts.voice

    async def _run(self, output_emitter: tts.AudioEmitter) -> None:
        text = await self.read_text()
        output_emitter.initialize(
            request_id=utils.shortuuid(),
            sample_rate=SAMPLE_RATE,
            num_channels=NUM_CHANNELS,
            mime_type="audio/pcm",
            stream=True,
        )
        output_emitter.start_segment(segment_id=utils.shortuuid())
        if not text:
            return

        self._mark_started()
        body = self.kokoro_tts.request_body(text, self.voice)
        try:
            async with self.kokoro_tts.client.stream(
                "POST", SPEECH_PATH, json=body
            ) as response:
                if response.status_code != 200:
                    detail = (await response.aread()).decode(errors="replace")[:300]
                    raise APIStatusError(
                        f"Kokoro returned {response.status_code}: {detail}",
                        status_code=response.status_code,
                        retryable=response.status_code in RETRYABLE_STATUS_CODES,
                    )
                async for chunk in response.aiter_bytes():
                    output_emitter.push(chunk)
        except httpx.TimeoutException as exc:
            raise APITimeoutError() from exc
        except httpx.HTTPError as exc:
            raise APIConnectionError() from exc
        output_emitter.flush()

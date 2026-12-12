import base64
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

from app.integrations.gemini.api import (
    GeminiError,
    gemini_client,
    raise_for_error,
    response_parts,
    stream_chunks,
    stream_path,
)

SAMPLE_RATE = 24000
NUM_CHANNELS = 1
GEMINI_PCM_MIME = "audio/l16"


def audio_bytes(part: dict[str, Any]) -> bytes | None:
    inline = part.get("inlineData")
    if inline is None:
        return None
    mime_type = str(inline.get("mimeType", ""))
    if not mime_type.startswith(GEMINI_PCM_MIME):
        raise APIStatusError(f"Gemini sent {mime_type} instead of raw PCM audio.")
    return base64.b64decode(inline["data"])


class GeminiTTS(tts.TTS[None]):
    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        voice: str,
        style: str | None = None,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        super().__init__(
            capabilities=tts.TTSCapabilities(streaming=True),
            sample_rate=SAMPLE_RATE,
            num_channels=NUM_CHANNELS,
        )
        self.client = client or gemini_client(api_key)
        self._model = model
        self.voice = voice
        self.style = style

    @property
    def model(self) -> str:
        return self._model

    @property
    def provider(self) -> str:
        return "Gemini"

    def use_voice(self, voice: str, style: str | None = None) -> None:
        self.voice = voice
        self.style = style

    def request_body(self, text: str, voice: str, style: str | None) -> dict[str, Any]:
        part: dict[str, Any] = {"text": text}
        if style:
            part["speechMetadata"] = {"style": style}
        return {
            "contents": [{"parts": [part]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {
                    "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}
                },
            },
        }

    def stream(
        self, *, conn_options: APIConnectOptions = DEFAULT_API_CONNECT_OPTIONS
    ) -> "GeminiSynthesizeStream":
        return GeminiSynthesizeStream(gemini_tts=self, conn_options=conn_options)

    def synthesize(
        self,
        text: str,
        *,
        conn_options: APIConnectOptions = DEFAULT_API_CONNECT_OPTIONS,
    ) -> tts.ChunkedStream:
        return self._synthesize_with_stream(text, conn_options=conn_options)

    async def aclose(self) -> None:
        await self.client.aclose()


class GeminiSynthesizeStream(tts.SynthesizeStream):
    def __init__(
        self, *, gemini_tts: GeminiTTS, conn_options: APIConnectOptions
    ) -> None:
        super().__init__(tts=gemini_tts, conn_options=conn_options)
        self.gemini_tts = gemini_tts
        self.voice = gemini_tts.voice
        self.style = gemini_tts.style

    async def read_text(self) -> str:
        parts: list[str] = []
        async for data in self._input_ch:
            if isinstance(data, str):
                parts.append(data)
        return " ".join("".join(parts).split())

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
        body = self.gemini_tts.request_body(text, self.voice, self.style)
        try:
            async with self.gemini_tts.client.stream(
                "POST",
                stream_path(self.gemini_tts.model),
                params={"alt": "sse"},
                json=body,
            ) as response:
                await raise_for_error(response)
                async for chunk in stream_chunks(response):
                    for part in response_parts(chunk):
                        audio = audio_bytes(part)
                        if audio:
                            output_emitter.push(audio)
        except GeminiError as exc:
            raise APIStatusError(
                exc.message, status_code=exc.status_code, retryable=exc.retryable
            ) from exc
        except httpx.TimeoutException as exc:
            raise APITimeoutError() from exc
        except httpx.HTTPError as exc:
            raise APIConnectionError() from exc
        output_emitter.flush()

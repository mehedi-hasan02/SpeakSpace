import logging
import os
import re
import threading
from collections.abc import AsyncIterator, Callable, Iterator
from contextlib import asynccontextmanager
from itertools import chain
from typing import Any, Literal, Protocol

import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

logger = logging.getLogger("kokoro")

MODEL_ID = os.environ.get("KOKORO_MODEL", "mlx-community/Kokoro-82M-bf16")
SAMPLE_RATE = 24_000
MAX_INPUT_CHARS = 2_000
SENTENCE_BREAK = re.compile(r"(?<=[.!?])\s+")
WARM_UP_VOICE = "af_heart"
ENGLISH_VOICES = frozenset(
    {
        "af_alloy",
        "af_aoede",
        "af_bella",
        "af_heart",
        "af_jessica",
        "af_kore",
        "af_nicole",
        "af_nova",
        "af_river",
        "af_sarah",
        "af_sky",
        "am_adam",
        "am_echo",
        "am_eric",
        "am_fenrir",
        "am_liam",
        "am_michael",
        "am_onyx",
        "am_puck",
        "am_santa",
        "bf_alice",
        "bf_emma",
        "bf_isabella",
        "bf_lily",
        "bm_daniel",
        "bm_fable",
        "bm_george",
        "bm_lewis",
    }
)


class SpeechModel(Protocol):
    def generate(
        self, text: str, voice: str, speed: float, lang_code: str
    ) -> Iterator[Any]: ...


class SpeechRequest(BaseModel):
    model: str = "kokoro"
    input: str = Field(min_length=1, max_length=MAX_INPUT_CHARS)
    voice: str
    response_format: Literal["pcm"] = "pcm"
    speed: float = Field(default=1.0, ge=0.5, le=2.0)
    stream: bool = True


def sentences(text: str) -> list[str]:
    return [part for part in SENTENCE_BREAK.split(" ".join(text.split())) if part]


def lang_code_for(voice: str) -> str:
    return voice[0]


def to_pcm16(samples: Any) -> bytes:
    audio = np.clip(np.asarray(samples, dtype=np.float32).reshape(-1), -1.0, 1.0)
    return (audio * 32767).astype("<i2").tobytes()


def create_app(load_model: Callable[[], SpeechModel]) -> FastAPI:
    model_lock = threading.Lock()

    def synthesize(model: SpeechModel, text: str, voice: str, speed: float) -> bytes:
        with model_lock:
            results = model.generate(
                text=text, voice=voice, speed=speed, lang_code=lang_code_for(voice)
            )
            return b"".join(to_pcm16(result.audio) for result in results)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        model = load_model()
        synthesize(model, "Ready.", WARM_UP_VOICE, 1.0)
        app.state.model = model
        logger.info("Kokoro is ready with %s", MODEL_ID)
        yield

    app = FastAPI(title="SpeakSpace Kokoro", lifespan=lifespan)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "model": MODEL_ID}

    @app.post("/v1/audio/speech")
    def speech(request: SpeechRequest) -> StreamingResponse:
        if request.voice not in ENGLISH_VOICES:
            raise HTTPException(400, f"Unknown voice: {request.voice}")
        model: SpeechModel = app.state.model
        audio = (
            synthesize(model, sentence, request.voice, request.speed)
            for sentence in sentences(request.input)
        )
        first = next(audio, b"")
        return StreamingResponse(
            chain([first], audio),
            media_type="audio/pcm",
            headers={"X-Sample-Rate": str(SAMPLE_RATE)},
        )

    return app


def load_kokoro() -> SpeechModel:
    from mlx_audio.tts.utils import load

    model: SpeechModel = load(MODEL_ID)
    return model


app = create_app(load_kokoro)

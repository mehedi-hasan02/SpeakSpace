import json
from typing import Any

import httpx
import pytest

from app.integrations.gemini.api import GeminiError
from app.integrations.gemini.structured import GeminiFormatError, GeminiStructured
from tests.gemini_fakes import client_for

SCHEMA = {"type": "OBJECT", "properties": {"score": {"type": "INTEGER"}}}


class FakeGenerate:
    def __init__(self, status_code: int = 200, body: dict[str, Any] | None = None):
        self.status_code = status_code
        self.body = body or {}
        self.requests: list[dict[str, Any]] = []
        self.paths: list[str] = []

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(json.loads(request.content))
        self.paths.append(request.url.path)
        return httpx.Response(self.status_code, json=self.body)

    def model(self) -> GeminiStructured:
        return GeminiStructured(
            "key", "gemini-3.5-flash", client=client_for(self.handle)
        )


def answer(*texts: str, thought: str | None = None) -> dict[str, Any]:
    parts: list[dict[str, Any]] = [{"text": text} for text in texts]
    if thought:
        parts.insert(0, {"text": thought, "thought": True})
    return {
        "candidates": [{"content": {"parts": parts}}],
        "usageMetadata": {"promptTokenCount": 900, "candidatesTokenCount": 150},
    }


async def test_returns_the_json_answer_and_counts_tokens() -> None:
    fake = FakeGenerate(body=answer('{"score": ', "72}", thought="thinking"))
    model = fake.model()

    result = await model.generate_json("Be a teacher.", "Transcript", SCHEMA)

    assert result == {"score": 72}
    assert (model.usage.input_tokens, model.usage.output_tokens) == (900, 150)


async def test_request_asks_for_json_matching_the_schema() -> None:
    fake = FakeGenerate(body=answer("{}"))

    await fake.model().generate_json("Be a teacher.", "Transcript", SCHEMA)

    config = fake.requests[0]["generationConfig"]
    assert fake.paths == ["/v1beta/models/gemini-3.5-flash:generateContent"]
    assert config["responseMimeType"] == "application/json"
    assert config["responseSchema"] == SCHEMA
    assert config["temperature"] == 0.2
    assert fake.requests[0]["systemInstruction"] == {
        "parts": [{"text": "Be a teacher."}]
    }


async def test_text_only_request_has_no_audio() -> None:
    fake = FakeGenerate(body=answer("{}"))

    await fake.model().generate_json("Be a teacher.", "Transcript", SCHEMA)

    assert fake.requests[0]["contents"][0]["parts"] == [{"text": "Transcript"}]


async def test_audio_is_sent_inline_as_wav_after_the_prompt() -> None:
    fake = FakeGenerate(body=answer("{}"))

    await fake.model().generate_json("Listen.", "Recording", SCHEMA, audio=b"RIFF")

    parts = fake.requests[0]["contents"][0]["parts"]
    assert parts == [
        {"text": "Recording"},
        {"inlineData": {"mimeType": "audio/wav", "data": "UklGRg=="}},
    ]


async def test_text_that_is_not_json_is_a_format_error() -> None:
    fake = FakeGenerate(body=answer("Sure! Here is the report."))

    with pytest.raises(GeminiFormatError):
        await fake.model().generate_json("s", "p", SCHEMA)


async def test_json_that_is_not_an_object_is_a_format_error() -> None:
    fake = FakeGenerate(body=answer("[1, 2]"))

    with pytest.raises(GeminiFormatError):
        await fake.model().generate_json("s", "p", SCHEMA)


async def test_quota_error_is_raised_with_its_status() -> None:
    fake = FakeGenerate(
        status_code=429, body={"error": {"code": 429, "message": "quota"}}
    )

    with pytest.raises(GeminiError) as raised:
        await fake.model().generate_json("s", "p", SCHEMA)

    assert raised.value.status_code == 429
    assert raised.value.retryable

import json
from collections.abc import AsyncIterator
from typing import Any

import httpx

from app.core.config import get_settings

GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta"
RETRYABLE_STATUS_CODES = frozenset({429, 500, 502, 503, 504})
SSE_DATA_PREFIX = "data: "


class GeminiError(Exception):
    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(f"Gemini returned {status_code}: {message}")
        self.status_code = status_code
        self.message = message

    @property
    def retryable(self) -> bool:
        return self.status_code in RETRYABLE_STATUS_CODES


def gemini_api_key() -> str:
    key = get_settings().GEMINI_API_KEY
    if key is None or not key.get_secret_value():
        raise RuntimeError("GEMINI_API_KEY is not set.")
    return key.get_secret_value()


def gemini_client(api_key: str, timeout_seconds: float = 30.0) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        base_url=GEMINI_API_URL,
        headers={"x-goog-api-key": api_key},
        timeout=timeout_seconds,
    )


def stream_path(model: str) -> str:
    return f"/models/{model}:streamGenerateContent"


def generate_path(model: str) -> str:
    return f"/models/{model}:generateContent"


async def response_error(response: httpx.Response) -> GeminiError | None:
    if response.status_code == 200:
        return None
    body = (await response.aread()).decode(errors="replace")
    try:
        message = json.loads(body)["error"]["message"]
    except (ValueError, KeyError, TypeError):
        message = body[:300]
    return GeminiError(response.status_code, message)


async def raise_for_error(response: httpx.Response) -> None:
    error = await response_error(response)
    if error is not None:
        raise error


async def stream_chunks(response: httpx.Response) -> AsyncIterator[dict[str, Any]]:
    async for line in response.aiter_lines():
        if line.startswith(SSE_DATA_PREFIX):
            chunk: dict[str, Any] = json.loads(line[len(SSE_DATA_PREFIX) :])
            yield chunk


def response_parts(chunk: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        part
        for candidate in chunk.get("candidates", [])
        for part in candidate.get("content", {}).get("parts", [])
    ]

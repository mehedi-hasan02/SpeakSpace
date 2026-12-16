import json
from collections.abc import Callable
from typing import Any

import httpx

from app.integrations.gemini.api import GEMINI_API_URL


class FakeGemini:
    def __init__(
        self,
        chunks: list[dict[str, Any]],
        status_code: int = 200,
        error: str = "",
        failures: tuple[int, ...] = (),
    ) -> None:
        self.chunks = chunks
        self.status_code = status_code
        self.error = error
        self.failures = failures
        self.requests: list[dict[str, Any]] = []
        self.paths: list[str] = []

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(json.loads(request.content))
        self.paths.append(request.url.path)
        attempt = len(self.requests) - 1
        status_code = (
            self.failures[attempt] if attempt < len(self.failures) else self.status_code
        )
        if status_code != 200:
            body = {"error": {"code": status_code, "message": self.error}}
            return httpx.Response(status_code, json=body)
        events = "".join(f"data: {json.dumps(chunk)}\r\n\r\n" for chunk in self.chunks)
        return httpx.Response(200, content=events.encode())

    def client(self) -> httpx.AsyncClient:
        return client_for(self.handle)


def client_for(
    handler: Callable[[httpx.Request], httpx.Response],
) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        base_url=GEMINI_API_URL, transport=httpx.MockTransport(handler)
    )


def text_chunk(text: str, thought: bool = False) -> dict[str, Any]:
    part: dict[str, Any] = {"text": text}
    if thought:
        part["thought"] = True
    return {"candidates": [{"content": {"parts": [part]}}]}


def usage_chunk(prompt_tokens: int, output_tokens: int) -> dict[str, Any]:
    return {
        "usageMetadata": {
            "promptTokenCount": prompt_tokens,
            "candidatesTokenCount": output_tokens,
        }
    }

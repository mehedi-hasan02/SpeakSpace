import asyncio
import logging
from collections.abc import AsyncIterator
from typing import Any

import httpx

from app.integrations.gemini.api import (
    gemini_client,
    response_error,
    response_parts,
    stream_chunks,
    stream_path,
)
from app.integrations.llm.base import TokenUsage

logger = logging.getLogger(__name__)

STREAM_ATTEMPTS = 2
RETRY_DELAY_SECONDS = 0.5


class GeminiLLM:
    def __init__(
        self,
        api_key: str,
        model: str,
        temperature: float = 0.8,
        thinking_level: str = "minimal",
        retry_delay_seconds: float = RETRY_DELAY_SECONDS,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self.client = client or gemini_client(api_key)
        self.model = model
        self.temperature = temperature
        self.thinking_level = thinking_level
        self.retry_delay_seconds = retry_delay_seconds
        self.usage = TokenUsage()

    def request_body(self, system: str, prompt: str, max_tokens: int) -> dict[str, Any]:
        return {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {
                "maxOutputTokens": max_tokens,
                "temperature": self.temperature,
                "thinkingConfig": {"thinkingLevel": self.thinking_level},
            },
        }

    async def stream(
        self, system: str, prompt: str, max_tokens: int
    ) -> AsyncIterator[str]:
        body = self.request_body(system, prompt, max_tokens)
        for attempt in range(1, STREAM_ATTEMPTS + 1):
            async with self.client.stream(
                "POST", stream_path(self.model), params={"alt": "sse"}, json=body
            ) as response:
                error = await response_error(response)
                if error is None:
                    async for text in self.read_text(response):
                        yield text
                    return
            if not error.retryable or attempt == STREAM_ATTEMPTS:
                raise error
            logger.warning("%s, asking again", error)
            await asyncio.sleep(self.retry_delay_seconds)

    async def read_text(self, response: httpx.Response) -> AsyncIterator[str]:
        usage: dict[str, Any] = {}
        async for chunk in stream_chunks(response):
            usage = chunk.get("usageMetadata", usage)
            for part in response_parts(chunk):
                if part.get("text") and not part.get("thought"):
                    yield part["text"]
        self.usage.add(
            usage.get("promptTokenCount", 0), usage.get("candidatesTokenCount", 0)
        )

    async def aclose(self) -> None:
        await self.client.aclose()

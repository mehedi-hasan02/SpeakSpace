import base64
import json
from typing import Any

import httpx

from app.integrations.gemini.api import (
    gemini_client,
    generate_path,
    raise_for_error,
    response_parts,
)
from app.integrations.llm.base import TokenUsage

EVALUATION_TIMEOUT_SECONDS = 120.0


class GeminiFormatError(Exception):
    pass


def answer_text(body: dict[str, Any]) -> str:
    return "".join(
        part["text"]
        for part in response_parts(body)
        if part.get("text") and not part.get("thought")
    )


class GeminiStructured:
    def __init__(
        self,
        api_key: str,
        model: str,
        temperature: float = 0.2,
        thinking_level: str = "low",
        max_output_tokens: int = 4096,
        timeout_seconds: float = EVALUATION_TIMEOUT_SECONDS,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self.client = client or gemini_client(api_key, timeout_seconds=timeout_seconds)
        self.model = model
        self.temperature = temperature
        self.thinking_level = thinking_level
        self.max_output_tokens = max_output_tokens
        self.usage = TokenUsage()

    def request_body(
        self,
        system: str,
        prompt: str,
        schema: dict[str, Any],
        audio: bytes | None = None,
    ) -> dict[str, Any]:
        parts: list[dict[str, Any]] = [{"text": prompt}]
        if audio is not None:
            encoded = base64.b64encode(audio).decode("ascii")
            parts.append({"inlineData": {"mimeType": "audio/wav", "data": encoded}})
        return {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": {
                "maxOutputTokens": self.max_output_tokens,
                "temperature": self.temperature,
                "thinkingConfig": {"thinkingLevel": self.thinking_level},
                "responseMimeType": "application/json",
                "responseSchema": schema,
            },
        }

    async def generate_json(
        self,
        system: str,
        prompt: str,
        schema: dict[str, Any],
        audio: bytes | None = None,
    ) -> dict[str, Any]:
        response = await self.client.post(
            generate_path(self.model),
            json=self.request_body(system, prompt, schema, audio),
        )
        await raise_for_error(response)
        body: dict[str, Any] = response.json()
        usage = body.get("usageMetadata", {})
        self.usage.add(
            usage.get("promptTokenCount", 0), usage.get("candidatesTokenCount", 0)
        )
        text = answer_text(body)
        try:
            answer = json.loads(text)
        except ValueError as exc:
            raise GeminiFormatError("Gemini did not return valid JSON.") from exc
        if not isinstance(answer, dict):
            raise GeminiFormatError("Gemini did not return a JSON object.")
        return answer

    async def aclose(self) -> None:
        await self.client.aclose()

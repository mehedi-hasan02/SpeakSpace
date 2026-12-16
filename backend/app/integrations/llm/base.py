from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any, Protocol


@dataclass
class TokenUsage:
    input_tokens: int = 0
    output_tokens: int = 0

    def add(self, input_tokens: int, output_tokens: int) -> None:
        self.input_tokens += input_tokens
        self.output_tokens += output_tokens


class LLMProvider(Protocol):
    model: str
    usage: TokenUsage

    def stream(
        self, system: str, prompt: str, max_tokens: int
    ) -> AsyncIterator[str]: ...


class JSONModel(Protocol):
    model: str
    usage: TokenUsage

    async def generate_json(
        self, system: str, prompt: str, schema: dict[str, Any]
    ) -> dict[str, Any]: ...


class AudioJSONModel(Protocol):
    model: str
    usage: TokenUsage

    async def generate_json(
        self,
        system: str,
        prompt: str,
        schema: dict[str, Any],
        audio: bytes | None = None,
    ) -> dict[str, Any]: ...

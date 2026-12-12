from collections.abc import AsyncIterator

from openai import AsyncOpenAI

from app.integrations.llm.base import TokenUsage


class OpenAILLM:
    def __init__(self, api_key: str, model: str, temperature: float = 0.8) -> None:
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = model
        self.temperature = temperature
        self.usage = TokenUsage()

    async def stream(
        self, system: str, prompt: str, max_tokens: int
    ) -> AsyncIterator[str]:
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            max_completion_tokens=max_tokens,
            temperature=self.temperature,
            stream=True,
            stream_options={"include_usage": True},
        )
        async for chunk in response:
            if chunk.usage is not None:
                self.usage.add(chunk.usage.prompt_tokens, chunk.usage.completion_tokens)
            for choice in chunk.choices:
                if choice.delta.content:
                    yield choice.delta.content

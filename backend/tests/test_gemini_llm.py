import pytest

from app.integrations.gemini.api import GeminiError
from app.integrations.gemini.llm import GeminiLLM
from app.integrations.llm.base import LLMProvider
from tests.gemini_fakes import FakeGemini, text_chunk, usage_chunk


async def collect(llm: LLMProvider) -> str:
    return "".join([chunk async for chunk in llm.stream("You are Alex.", "Hi!", 60)])


async def test_streams_text_and_skips_thoughts() -> None:
    fake = FakeGemini(
        [
            text_chunk("planning...", thought=True),
            text_chunk("Hi Rahim, "),
            text_chunk("what do you build?"),
            usage_chunk(120, 9),
        ]
    )
    llm = GeminiLLM("key", "gemini-3.5-flash-lite", client=fake.client())

    assert await collect(llm) == "Hi Rahim, what do you build?"
    assert (llm.usage.input_tokens, llm.usage.output_tokens) == (120, 9)


async def test_usage_adds_up_across_lines() -> None:
    fake = FakeGemini([text_chunk("Sure."), usage_chunk(100, 2)])
    llm = GeminiLLM("key", "gemini-3.5-flash-lite", client=fake.client())

    await collect(llm)
    await collect(llm)

    assert (llm.usage.input_tokens, llm.usage.output_tokens) == (200, 4)


async def test_request_carries_system_prompt_limits_and_minimal_thinking() -> None:
    fake = FakeGemini([text_chunk("Okay.")])
    llm = GeminiLLM("key", "gemini-3.5-flash-lite", client=fake.client())

    await collect(llm)

    request = fake.requests[0]
    assert fake.paths == ["/v1beta/models/gemini-3.5-flash-lite:streamGenerateContent"]
    assert request["systemInstruction"] == {"parts": [{"text": "You are Alex."}]}
    assert request["contents"] == [{"role": "user", "parts": [{"text": "Hi!"}]}]
    assert request["generationConfig"]["maxOutputTokens"] == 60
    assert request["generationConfig"]["thinkingConfig"] == {"thinkingLevel": "minimal"}


async def test_quota_error_is_raised_with_its_status() -> None:
    fake = FakeGemini([], status_code=429, error="You exceeded your current quota")
    llm = GeminiLLM("key", "gemini-3.5-flash-lite", client=fake.client())

    with pytest.raises(GeminiError) as raised:
        await collect(llm)

    assert raised.value.status_code == 429
    assert raised.value.retryable is True
    assert "quota" in raised.value.message

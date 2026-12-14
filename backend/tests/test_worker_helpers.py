import json
import subprocess
import sys
import uuid
from collections.abc import AsyncIterator

import pytest
from livekit.agents.metrics import AgentSessionUsage
from livekit.agents.metrics.usage import STTModelUsage, TTSModelUsage

from app.integrations.llm.base import TokenUsage
from app.realtime.store import first_name
from app.realtime.worker import (
    endpointing_options,
    interruption_options,
    session_id_from,
    usage_report,
)


class StubLLM:
    model = "small-model"

    def __init__(self) -> None:
        self.usage = TokenUsage(input_tokens=1200, output_tokens=150)

    async def stream(
        self, system: str, prompt: str, max_tokens: int
    ) -> AsyncIterator[str]:
        yield ""


def test_session_id_comes_from_dispatch_metadata() -> None:
    session_id = uuid.uuid4()

    assert session_id_from(json.dumps({"session_id": str(session_id)})) == session_id


def test_bad_dispatch_metadata_is_rejected() -> None:
    with pytest.raises((ValueError, KeyError)):
        session_id_from(json.dumps({"room": "x"}))


def test_usage_report_keeps_speech_and_llm_costs() -> None:
    usage = AgentSessionUsage(
        model_usage=[
            STTModelUsage(provider="Gemini", model="stt", audio_duration=95.5),
            TTSModelUsage(provider="Gemini", model="tts", characters_count=1800),
        ]
    )

    report = usage_report(usage, StubLLM())

    assert report["llm"] == {
        "model": "small-model",
        "input_tokens": 1200,
        "output_tokens": 150,
    }
    assert report["speech"][0]["audio_duration"] == 95.5
    assert report["speech"][1]["characters_count"] == 1800
    json.dumps(report)


def test_a_member_stops_only_for_words_not_for_noise() -> None:
    options = interruption_options()

    assert options["mode"] == "vad"
    assert options["min_words"] >= 1


def test_the_learner_gets_time_to_finish_before_a_member_replies() -> None:
    assert endpointing_options()["min_delay"] >= 0.6


def test_learner_is_called_by_first_name() -> None:
    assert first_name("Rahim Uddin") == "Rahim"
    assert first_name("   ") == "there"


@pytest.mark.parametrize("module", ["app.realtime.worker", "app.workers.evaluator"])
def test_worker_process_can_map_every_model_on_its_own(module: str) -> None:
    script = (
        f"import {module}; "
        "from sqlalchemy.orm import configure_mappers; "
        "configure_mappers()"
    )

    result = subprocess.run(
        [sys.executable, "-c", script], capture_output=True, text=True, check=False
    )

    assert result.returncode == 0, result.stderr

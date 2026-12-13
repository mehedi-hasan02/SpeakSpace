from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

import numpy as np
from fastapi.testclient import TestClient

from server import create_app, sentences, to_pcm16


@dataclass
class FakeResult:
    audio: Any


class FakeModel:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def generate(
        self, text: str, voice: str, speed: float, lang_code: str
    ) -> Iterator[FakeResult]:
        self.calls.append(
            {"text": text, "voice": voice, "speed": speed, "lang_code": lang_code}
        )
        yield FakeResult(np.full(4, 0.5, dtype=np.float32))


def client_with(model: FakeModel) -> TestClient:
    return TestClient(create_app(lambda: model))


def test_sentences_split_after_end_marks_and_tidy_spaces() -> None:
    assert sentences("Nice.  How   are you? I agree!") == [
        "Nice.",
        "How are you?",
        "I agree!",
    ]
    assert sentences("I agree with Alex, but not fully") == [
        "I agree with Alex, but not fully"
    ]


def test_pcm_is_clipped_little_endian_16_bit() -> None:
    pcm = to_pcm16(np.array([0.0, 1.0, -1.0, 2.0], dtype=np.float32))

    assert np.frombuffer(pcm, dtype="<i2").tolist() == [0, 32767, -32767, 32767]


def test_speech_streams_each_sentence_in_the_requested_voice() -> None:
    model = FakeModel()
    with client_with(model) as client:
        model.calls.clear()
        response = client.post(
            "/v1/audio/speech",
            json={
                "model": "kokoro",
                "input": "Hi Rahim. What do you build?",
                "voice": "bm_george",
                "response_format": "pcm",
                "speed": 0.9,
            },
        )

    assert response.status_code == 200
    assert response.headers["content-type"] == "audio/pcm"
    assert response.headers["x-sample-rate"] == "24000"
    assert len(response.content) == 2 * 4 * 2
    assert [call["text"] for call in model.calls] == ["Hi Rahim.", "What do you build?"]
    assert {call["lang_code"] for call in model.calls} == {"b"}
    assert {call["speed"] for call in model.calls} == {0.9}


def test_server_warms_up_before_taking_requests() -> None:
    model = FakeModel()
    with client_with(model):
        assert model.calls[0]["text"] == "Ready."


def test_unknown_voice_is_rejected() -> None:
    with client_with(FakeModel()) as client:
        response = client.post(
            "/v1/audio/speech", json={"input": "Hello.", "voice": "Charon"}
        )

    assert response.status_code == 400


def test_only_raw_pcm_is_offered() -> None:
    with client_with(FakeModel()) as client:
        response = client.post(
            "/v1/audio/speech",
            json={"input": "Hello.", "voice": "af_heart", "response_format": "mp3"},
        )

    assert response.status_code == 422


def test_health_names_the_model() -> None:
    with client_with(FakeModel()) as client:
        body = client.get("/health").json()

    assert body["status"] == "ok"
    assert "Kokoro" in body["model"]

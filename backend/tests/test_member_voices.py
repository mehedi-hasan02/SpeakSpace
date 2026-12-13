import uuid

import httpx
import pytest

from app.core.config import get_settings
from app.integrations.gemini.tts import GeminiTTS
from app.integrations.kokoro.tts import KokoroTTS
from app.realtime.store import ConversationSetup
from app.realtime.voices import (
    KokoroNotReadyError,
    ensure_ready,
    member_tts,
    voice_setup,
)
from tests.test_personas import ALEX, SARAH, TECHTALK

SETUP = ConversationSetup(
    session_id=uuid.uuid4(),
    planned_minutes=10,
    learner_name="Rahim",
    community=TECHTALK,
    members=(ALEX, SARAH),
)
KOKORO = get_settings().model_copy(
    update={"TTS_PROVIDER": "kokoro", "KOKORO_URL": "http://kokoro.test"}
)
GEMINI = get_settings().model_copy(update={"TTS_PROVIDER": "gemini"})


def test_kokoro_setup_swaps_member_voices_and_keeps_everything_else() -> None:
    setup = voice_setup(KOKORO, SETUP)

    assert [member.voice for member in setup.members] == ["am_michael", "af_heart"]
    assert [member.name for member in setup.members] == ["Alex", "Sarah"]
    assert setup.community == SETUP.community


def test_gemini_setup_keeps_gemini_voices() -> None:
    assert voice_setup(GEMINI, SETUP) == SETUP


def test_kokoro_tts_starts_with_the_first_member_at_the_level_speed() -> None:
    tts = member_tts(KOKORO, voice_setup(KOKORO, SETUP), "gemini-key")

    assert isinstance(tts, KokoroTTS)
    assert tts.voice == "am_michael"
    assert tts.speed == 0.9


def test_gemini_tts_is_still_available() -> None:
    tts = member_tts(GEMINI, SETUP, "gemini-key")

    assert isinstance(tts, GeminiTTS)
    assert tts.voice == "Charon"


async def test_missing_kokoro_server_stops_the_session_with_a_clear_error() -> None:
    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    client = httpx.AsyncClient(
        base_url="http://kokoro.test", transport=httpx.MockTransport(refuse)
    )
    tts = KokoroTTS(base_url="http://kokoro.test", voice="am_michael", client=client)

    with pytest.raises(KokoroNotReadyError, match=r"kokoro/run\.sh"):
        await ensure_ready(KOKORO, tts)

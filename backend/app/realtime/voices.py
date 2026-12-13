from dataclasses import replace

from app.core.config import Settings
from app.integrations.gemini.tts import GeminiTTS
from app.integrations.kokoro.tts import KokoroTTS
from app.integrations.kokoro.voices import kokoro_voices_for, speed_for
from app.realtime.personas import delivery_style
from app.realtime.store import ConversationSetup

MemberTTS = GeminiTTS | KokoroTTS


class KokoroNotReadyError(RuntimeError):
    def __init__(self, url: str) -> None:
        super().__init__(
            f"The Kokoro voice server is not reachable at {url}. "
            "Start it with ./kokoro/run.sh (see kokoro/README.md)."
        )


def with_kokoro_voices(setup: ConversationSetup) -> ConversationSetup:
    voices = kokoro_voices_for([member.voice for member in setup.members])
    members = tuple(
        replace(member, voice=voice)
        for member, voice in zip(setup.members, voices, strict=True)
    )
    return replace(setup, members=members)


def voice_setup(settings: Settings, setup: ConversationSetup) -> ConversationSetup:
    if settings.TTS_PROVIDER == "kokoro":
        return with_kokoro_voices(setup)
    return setup


def member_tts(
    settings: Settings, setup: ConversationSetup, gemini_api_key: str
) -> MemberTTS:
    first_voice = setup.members[0].voice
    level = setup.community.english_level
    if settings.TTS_PROVIDER == "kokoro":
        return KokoroTTS(
            base_url=settings.KOKORO_URL, voice=first_voice, speed=speed_for(level)
        )
    return GeminiTTS(
        api_key=gemini_api_key,
        model=settings.GEMINI_TTS_MODEL,
        voice=first_voice,
        style=delivery_style(level),
    )


async def ensure_ready(settings: Settings, tts: MemberTTS) -> None:
    if isinstance(tts, KokoroTTS) and not await tts.is_ready():
        await tts.aclose()
        raise KokoroNotReadyError(settings.KOKORO_URL)

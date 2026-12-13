from collections.abc import Sequence

from app.core.enums import EnglishLevel

FEMALE_VOICES = (
    "af_heart",
    "af_bella",
    "af_nicole",
    "af_sarah",
    "af_sky",
    "af_nova",
    "af_jessica",
    "af_river",
    "af_alloy",
    "af_aoede",
    "af_kore",
    "bf_emma",
    "bf_isabella",
    "bf_alice",
    "bf_lily",
)
MALE_VOICES = (
    "am_michael",
    "am_fenrir",
    "am_puck",
    "am_echo",
    "am_eric",
    "am_liam",
    "am_onyx",
    "am_adam",
    "bm_george",
    "bm_fable",
    "bm_daniel",
    "bm_lewis",
)

GEMINI_TO_KOKORO = {
    "Zephyr": "af_sky",
    "Kore": "af_heart",
    "Leda": "af_nicole",
    "Aoede": "af_bella",
    "Callirrhoe": "af_sarah",
    "Autonoe": "af_nova",
    "Despina": "af_jessica",
    "Erinome": "af_river",
    "Laomedeia": "af_alloy",
    "Achernar": "af_aoede",
    "Gacrux": "bf_emma",
    "Pulcherrima": "bf_isabella",
    "Vindemiatrix": "bf_alice",
    "Sulafat": "bf_lily",
    "Charon": "am_michael",
    "Puck": "am_puck",
    "Orus": "am_fenrir",
    "Fenrir": "am_echo",
    "Enceladus": "am_eric",
    "Iapetus": "am_liam",
    "Umbriel": "am_onyx",
    "Algieba": "am_adam",
    "Algenib": "bm_george",
    "Rasalgethi": "bm_fable",
    "Alnilam": "bm_daniel",
    "Schedar": "bm_lewis",
    "Achird": "am_michael",
    "Zubenelgenubi": "am_puck",
    "Sadachbia": "am_fenrir",
    "Sadaltager": "am_eric",
}

SPEED_BY_LEVEL = {
    EnglishLevel.BEGINNER: 0.9,
    EnglishLevel.INTERMEDIATE: 1.0,
    EnglishLevel.ADVANCED: 1.0,
}


def same_gender_voices(voice: str) -> tuple[str, ...]:
    return FEMALE_VOICES if voice[1] == "f" else MALE_VOICES


def kokoro_voices_for(member_voices: Sequence[str]) -> list[str]:
    chosen: list[str] = []
    for member_voice in member_voices:
        wanted = GEMINI_TO_KOKORO[member_voice]
        if wanted in chosen:
            wanted = next(
                voice for voice in same_gender_voices(wanted) if voice not in chosen
            )
        chosen.append(wanted)
    return chosen


def speed_for(level: EnglishLevel) -> float:
    return SPEED_BY_LEVEL[level]

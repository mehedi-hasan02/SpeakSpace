import pytest

from app.core.enums import EnglishLevel
from app.integrations.kokoro.voices import (
    FEMALE_VOICES,
    GEMINI_TO_KOKORO,
    MALE_VOICES,
    kokoro_voices_for,
    speed_for,
)
from app.modules.communities.templates import TEMPLATES
from app.modules.members.models import Voice


def test_every_member_voice_has_a_kokoro_voice() -> None:
    assert set(GEMINI_TO_KOKORO) == {voice.value for voice in Voice}
    assert set(GEMINI_TO_KOKORO.values()) <= set(FEMALE_VOICES + MALE_VOICES)


def test_templates_get_distinct_kokoro_voices() -> None:
    for template in TEMPLATES.values():
        voices = kokoro_voices_for([member.voice.value for member in template.members])
        assert len(set(voices)) == len(voices), template.key


def test_techtalk_keeps_a_male_alex_and_a_female_sarah() -> None:
    assert kokoro_voices_for(["Charon", "Kore"]) == ["am_michael", "af_heart"]


def test_members_who_share_a_kokoro_voice_get_another_of_the_same_gender() -> None:
    voices = kokoro_voices_for(["Charon", "Achird", "Kore"])

    assert voices[0] == "am_michael"
    assert voices[1] in MALE_VOICES and voices[1] != "am_michael"
    assert voices[2] == "af_heart"


@pytest.mark.parametrize(
    ("level", "speed"),
    [
        (EnglishLevel.BEGINNER, 0.9),
        (EnglishLevel.INTERMEDIATE, 1.0),
        (EnglishLevel.ADVANCED, 1.0),
    ],
)
def test_beginners_hear_slightly_slower_speech(
    level: EnglishLevel, speed: float
) -> None:
    assert speed_for(level) == speed

import pytest

from app.realtime.repeat_request import is_repeat_request


@pytest.mark.parametrize(
    "text",
    [
        "Can you repeat again please?",
        "Okay, can you repeat the question what you actually say?",
        "Can you repeat this question again?",
        "Sorry, could you say that again?",
        "Pardon?",
        "Sorry?",
        "Sorry, what?",
        "One more time, please.",
        "I didn't understand the question.",
        "Sorry, I can't hear you.",
        "I didn’t catch that.",
        "I don't understand.",
        "What do you mean?",
        "What was the question?",
        "Sorry, what did you say?",
        "আবার বলো",
        "আমি বুঝিনি",
        "বুঝলাম না, কী বললেন?",
    ],
)
def test_request_to_repeat_is_recognised(text: str) -> None:
    assert is_repeat_request(text)


@pytest.mark.parametrize(
    "text",
    [
        "",
        "I'm I'm really tired.",
        "Yes, definitely. I use a lot of AI agents nowadays.",
        "I didn't get the job last year.",
        "I don't understand why people like football so much.",
        "What a great match that was.",
        "I usually repeat the same tests every morning before I start working "
        "on a new feature with my team.",
        "আমি আপনাকে একটা জিনিস জিজ্ঞেস করতে পারি?",
    ],
)
def test_ordinary_answer_is_not_a_request_to_repeat(text: str) -> None:
    assert not is_repeat_request(text)

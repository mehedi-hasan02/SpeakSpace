import uuid

from app.devtools.voice_test import overlapping_member_lines
from app.modules.sessions.models import Message, Speaker

SESSION_ID = uuid.uuid4()


def line(speaker: Speaker, name: str, start_ms: int, end_ms: int) -> Message:
    return Message(
        session_id=SESSION_ID,
        speaker=speaker,
        speaker_name=name,
        text="...",
        start_ms=start_ms,
        end_ms=end_ms,
    )


def test_back_to_back_member_lines_do_not_overlap() -> None:
    messages = [
        line(Speaker.MEMBER, "Alex", 0, 3000),
        line(Speaker.MEMBER, "Sarah", 3000, 6000),
    ]

    assert overlapping_member_lines(messages) == []


def test_members_talking_at_once_are_reported() -> None:
    alex = line(Speaker.MEMBER, "Alex", 0, 4000)
    sarah = line(Speaker.MEMBER, "Sarah", 3500, 6000)

    assert overlapping_member_lines([sarah, alex]) == [(alex, sarah)]


def test_learner_interrupting_a_member_is_not_an_overlap() -> None:
    messages = [
        line(Speaker.MEMBER, "Alex", 0, 4000),
        line(Speaker.USER, "Rahim", 3000, 5000),
        line(Speaker.MEMBER, "Sarah", 5500, 7000),
    ]

    assert overlapping_member_lines(messages) == []

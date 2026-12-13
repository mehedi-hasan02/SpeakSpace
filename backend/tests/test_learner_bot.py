from app.devtools.learner_bot import (
    FRAME_BYTES,
    LEARNER_LINES,
    SILENCE,
    TurnWatcher,
    learner_line,
    next_frame,
)


def test_bot_waits_for_a_member_to_speak_first() -> None:
    watcher = TurnWatcher()

    assert not watcher.should_reply(now=100.0)


def test_bot_replies_after_a_member_has_been_quiet_long_enough() -> None:
    watcher = TurnWatcher()
    watcher.speaker_changed("alex-id", now=10.0)
    watcher.speaker_changed("", now=14.0)

    assert not watcher.should_reply(now=15.0)
    assert watcher.should_reply(now=15.6)


def test_bot_does_not_reply_while_a_member_speaks() -> None:
    watcher = TurnWatcher()
    watcher.speaker_changed("alex-id", now=10.0)
    watcher.speaker_changed("", now=12.0)
    watcher.speaker_changed("sarah-id", now=12.8)

    assert not watcher.should_reply(now=20.0)


def test_bot_replies_once_per_member_turn() -> None:
    watcher = TurnWatcher()
    watcher.speaker_changed("alex-id", now=10.0)
    watcher.speaker_changed("", now=12.0)
    watcher.replied()

    assert not watcher.should_reply(now=30.0)


def test_learner_lines_repeat_when_the_script_runs_out() -> None:
    assert learner_line(0) == LEARNER_LINES[0]
    assert learner_line(len(LEARNER_LINES)) == LEARNER_LINES[0]


def test_microphone_frames_are_padded_and_silent_when_idle() -> None:
    buffer = bytearray(b"\x01\x00" * (FRAME_BYTES // 2 + 3))

    first = next_frame(buffer)
    second = next_frame(buffer)
    third = next_frame(buffer)

    assert len(first) == len(second) == FRAME_BYTES
    assert second.startswith(b"\x01\x00" * 3) and second.endswith(b"\0\0")
    assert third == SILENCE

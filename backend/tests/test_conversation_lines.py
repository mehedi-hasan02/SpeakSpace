from app.realtime.conversation import SpokenLine, heard_line


def test_line_that_played_is_heard() -> None:
    line = heard_line(" Hi Rahim! ", 100.0, 103.5, interrupted=False)

    assert line == SpokenLine("Hi Rahim!", 100.0, 103.5, interrupted=False)


def test_line_whose_audio_never_played_is_not_heard() -> None:
    assert heard_line("Hi Rahim!", None, 103.5, interrupted=False) is None


def test_line_cut_off_before_any_audio_is_not_heard() -> None:
    assert heard_line("Hi Rahim!", None, 101.0, interrupted=True) is None


def test_interrupted_line_keeps_what_was_heard() -> None:
    line = heard_line("Hi Rahim, what", 100.0, 101.2, interrupted=True)

    assert line is not None
    assert line.interrupted is True
    assert line.stopped_at == 101.2


def test_empty_line_is_not_heard() -> None:
    assert heard_line("   ", 100.0, 101.0, interrupted=False) is None


def test_stop_time_never_comes_before_start() -> None:
    line = heard_line("Okay.", 100.0, 99.0, interrupted=False)

    assert line is not None
    assert line.stopped_at == 100.0

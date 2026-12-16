from app.modules.reports.metrics import (
    TimedLine,
    fluency_metrics,
    moving_type_token_ratio,
    reply_delays_ms,
    words_per_minute,
)


def line(start_ms: int, end_ms: int, text: str = "") -> TimedLine:
    return TimedLine(text=text, start_ms=start_ms, end_ms=end_ms)


def test_words_per_minute_uses_speaking_time_only() -> None:
    assert words_per_minute(60, 30_000) == 120.0
    assert words_per_minute(10, 0) is None


def test_reply_delay_is_measured_from_the_member_line_the_learner_answers() -> None:
    members = [line(0, 4_000), line(10_000, 14_000)]
    learner = [line(5_200, 9_000), line(15_500, 18_000)]

    assert reply_delays_ms(learner, members) == [1_200, 1_500]


def test_learner_turns_that_follow_the_learner_have_no_reply_delay() -> None:
    members = [line(0, 4_000)]
    learner = [line(5_000, 7_000), line(8_000, 9_000)]

    assert reply_delays_ms(learner, members) == [1_000]


def test_interrupting_a_member_is_not_a_reply_delay() -> None:
    members = [line(0, 6_000)]
    learner = [line(4_000, 8_000)]

    assert reply_delays_ms(learner, members) == []


def test_very_long_silences_are_left_out_of_reply_delays() -> None:
    members = [line(0, 1_000)]
    learner = [line(30_000, 32_000)]

    assert reply_delays_ms(learner, members) == []


def test_lexical_diversity_needs_a_full_window() -> None:
    assert moving_type_token_ratio(["word"] * 24) is None
    assert moving_type_token_ratio(["word"] * 25) == 0.04
    assert moving_type_token_ratio([f"w{index}" for index in range(30)]) == 1.0


def test_fluency_metrics_for_a_short_conversation() -> None:
    members = [line(0, 4_000), line(12_000, 20_000)]
    learner = [
        line(5_000, 11_000, "Um, I work on the backend team, mostly APIs."),
        line(21_000, 22_000, "Yes, sure."),
    ]

    metrics = fluency_metrics(learner, members)

    assert metrics.learner_turns == 2
    assert metrics.learner_words == 11
    assert metrics.speaking_seconds == 7.0
    assert metrics.words_per_minute == 94.3
    assert metrics.mean_words_per_turn == 5.5
    assert metrics.short_turn_share == 0.5
    assert metrics.median_reply_delay_seconds == 1.0
    assert metrics.learner_talk_share == 0.37
    assert metrics.filler_count == 1
    assert metrics.fillers_per_100_words == 9.1
    assert metrics.lexical_diversity is None
    assert metrics.non_english_words == 0
    assert metrics.english_share == 1.0


def test_bangla_words_count_against_the_english_share() -> None:
    learner = [
        line(0, 4_000, "I like my job because আমি জানি না I work with computers."),
        line(5_000, 6_000, "আচ্ছা এখন বলবো।"),
    ]

    metrics = fluency_metrics(learner, [])

    assert metrics.learner_words == 9
    assert metrics.non_english_words == 6
    assert metrics.english_share == 0.6


def test_fluency_metrics_without_learner_speech() -> None:
    metrics = fluency_metrics([], [line(0, 4_000)])

    assert metrics.learner_words == 0
    assert metrics.words_per_minute is None
    assert metrics.mean_words_per_turn is None
    assert metrics.short_turn_share is None
    assert metrics.median_reply_delay_seconds is None
    assert metrics.learner_talk_share == 0.0
    assert metrics.fillers_per_100_words is None
    assert metrics.english_share is None

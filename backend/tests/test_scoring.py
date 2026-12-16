from dataclasses import replace

import pytest

from app.modules.reports.metrics import FluencyMetrics
from app.modules.reports.scoring import (
    NOT_ENOUGH_SPEECH,
    Example,
    Skill,
    clean_score,
    fluency_result,
    fluency_score,
    has_evidence,
    interpolate,
    judged_result,
    judged_skills_with_evidence,
    overall_score,
    quote_is_from_learner,
)

STEADY_LEARNER = FluencyMetrics(
    learner_turns=8,
    learner_words=120,
    speaking_seconds=60.0,
    words_per_minute=130.0,
    mean_words_per_turn=15.0,
    short_turn_share=0.1,
    median_reply_delay_seconds=1.0,
    learner_talk_share=0.45,
    filler_count=2,
    fillers_per_100_words=1.7,
    lexical_diversity=0.8,
    non_english_words=0,
    english_share=1.0,
)

LEARNER_TEXT = "I has worked on the payment service. We was using Postgres! আমি জানি না।"


def test_too_few_words_means_no_scores_at_all() -> None:
    quiet = replace(STEADY_LEARNER, learner_words=39)

    assert judged_skills_with_evidence(quiet) == []
    assert fluency_score(quiet) is None
    assert fluency_result(quiet).summary == NOT_ENOUGH_SPEECH


def test_vocabulary_needs_more_words_than_grammar() -> None:
    short = replace(STEADY_LEARNER, learner_words=50)

    assert judged_skills_with_evidence(short) == [Skill.GRAMMAR, Skill.COHERENCE]


def test_scores_need_several_turns() -> None:
    one_long_turn = replace(STEADY_LEARNER, learner_turns=2)

    assert judged_skills_with_evidence(one_long_turn) == []
    assert not has_evidence(Skill.FLUENCY, one_long_turn)


def test_fluency_needs_enough_speaking_time() -> None:
    assert not has_evidence(
        Skill.FLUENCY, replace(STEADY_LEARNER, speaking_seconds=19.0)
    )


def test_interpolation_holds_the_end_values() -> None:
    points = ((10.0, 0.0), (20.0, 100.0))

    assert interpolate(points, 5.0) == 0.0
    assert interpolate(points, 15.0) == 50.0
    assert interpolate(points, 30.0) == 100.0


def test_fluent_learner_gets_full_fluency_score() -> None:
    assert fluency_score(STEADY_LEARNER) == 100


def test_slow_short_hesitant_turns_score_low() -> None:
    hesitant = replace(
        STEADY_LEARNER,
        words_per_minute=70.0,
        mean_words_per_turn=5.0,
        median_reply_delay_seconds=4.0,
    )

    assert fluency_score(hesitant) == 42


def test_fluency_score_without_reply_delays_uses_speed_and_turn_length() -> None:
    no_delays = replace(
        STEADY_LEARNER, words_per_minute=100.0, median_reply_delay_seconds=None
    )

    assert fluency_score(no_delays) == 84


def test_a_few_fillers_cost_nothing() -> None:
    few_fillers = replace(STEADY_LEARNER, filler_count=2, fillers_per_100_words=2.0)

    assert fluency_score(few_fillers) == 100


@pytest.mark.parametrize(
    ("per_100_words", "expected"), [(5.0, 90), (10.0, 75), (25.0, 60)]
)
def test_frequent_fillers_lower_the_fluency_score(
    per_100_words: float, expected: int
) -> None:
    fillers = replace(
        STEADY_LEARNER, filler_count=20, fillers_per_100_words=per_100_words
    )

    assert fluency_score(fillers) == expected


@pytest.mark.parametrize(("english_share", "expected"), [(0.95, 90), (0.8, 65)])
def test_non_english_speech_lowers_the_fluency_score(
    english_share: float, expected: int
) -> None:
    mixed = replace(STEADY_LEARNER, non_english_words=10, english_share=english_share)

    assert fluency_score(mixed) == expected


def test_fluency_score_never_goes_below_zero() -> None:
    poor = replace(
        STEADY_LEARNER,
        words_per_minute=40.0,
        mean_words_per_turn=2.0,
        median_reply_delay_seconds=8.0,
        fillers_per_100_words=30.0,
        english_share=0.4,
    )

    assert fluency_score(poor) == 0


def test_fluency_summary_names_fillers_and_non_english_words() -> None:
    mixed = replace(
        STEADY_LEARNER,
        filler_count=12,
        fillers_per_100_words=10.0,
        non_english_words=30,
        english_share=0.8,
    )

    summary = fluency_result(mixed).summary

    assert "12 filler sounds" in summary
    assert "10 per 100 words" in summary
    assert "20% of your words were not English" in summary


def test_fluency_summary_states_the_measured_numbers() -> None:
    summary = fluency_result(STEADY_LEARNER).summary

    assert "60 seconds in 8 turns" in summary
    assert "130 words per minute" in summary
    assert "1.0 seconds" in summary
    assert "not English" not in summary


@pytest.mark.parametrize(
    ("quote", "expected"),
    [
        ("I has worked", True),
        ("we was using postgres", True),
        ("We’re using Postgres", False),
        ("has wor", False),
        ("আমি জানি না", True),
        ("", False),
    ],
)
def test_quotes_must_come_from_the_learner(quote: str, expected: bool) -> None:
    assert quote_is_from_learner(quote, LEARNER_TEXT) is expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [(72, 72), (71.6, 72), (140, 100), (-5, 0), (None, None), ("80", None)],
)
def test_scores_are_clamped_and_must_be_numbers(
    value: object, expected: int | None
) -> None:
    assert clean_score(value) == expected


def test_boolean_is_not_a_score() -> None:
    assert clean_score(True) is None


def test_judged_result_keeps_only_real_examples() -> None:
    raw = {
        "score": 64,
        "summary": "  Verb   agreement slips. ",
        "examples": [
            {"quote": "I has worked", "issue": "Agreement", "suggestion": "I have"},
            {"quote": "I goed home", "issue": "Past tense", "suggestion": "I went"},
            "not an example",
        ],
    }

    result = judged_result(raw, LEARNER_TEXT, has_enough=True)

    assert result.score == 64
    assert result.summary == "Verb agreement slips."
    assert result.examples == (Example("I has worked", "Agreement", "I have"),)


def test_judged_result_is_empty_without_evidence() -> None:
    result = judged_result({"score": 90}, LEARNER_TEXT, has_enough=False)

    assert result.score is None
    assert result.summary == NOT_ENOUGH_SPEECH


def test_judged_result_keeps_a_null_score_from_the_model() -> None:
    result = judged_result({"score": None, "summary": "Unclear."}, "", True)

    assert result.score is None


def test_examples_are_capped_per_skill() -> None:
    examples = [
        {"quote": "I has worked", "issue": "x", "suggestion": "y"} for _ in range(5)
    ]

    result = judged_result({"score": 50, "examples": examples}, LEARNER_TEXT, True)

    assert len(result.examples) == 3


def test_overall_score_needs_two_scored_skills() -> None:
    assert overall_score([70, None, None, None]) is None
    assert overall_score([70, 81, None, None]) == 76
    assert overall_score([None, None, None, None]) is None

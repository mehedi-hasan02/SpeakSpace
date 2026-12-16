from typing import Any

from app.integrations.llm.base import TokenUsage
from app.modules.reports.evaluator import (
    MemberLine,
    SessionEvidence,
    build_prompt,
    evaluate,
    response_schema,
    transcript,
)
from app.modules.reports.metrics import TimedLine
from app.modules.reports.pronunciation import NOT_CHECKED, Listening
from app.modules.reports.scoring import NOT_ENOUGH_SPEECH, Example, Skill

LEARNER_LINES = [
    "I has been working on the payment service for two years now.",
    "We was using Postgres and Redis, and the hardest part is the scaling.",
    "I think the main problem is that our team do not write enough tests.",
    "Next quarter we plan to split the service into smaller pieces.",
]


class FakeJudge:
    def __init__(self, answer: dict[str, Any]) -> None:
        self.model = "gemini-3.5-flash"
        self.usage = TokenUsage()
        self.answer = answer
        self.calls: list[tuple[str, str, dict[str, Any]]] = []

    async def generate_json(
        self, system: str, prompt: str, schema: dict[str, Any]
    ) -> dict[str, Any]:
        self.calls.append((system, prompt, schema))
        return self.answer


def evidence(learner_lines: list[str]) -> SessionEvidence:
    turns = [
        TimedLine(text, start_ms=10_000 * index + 4_000, end_ms=10_000 * index + 9_000)
        for index, text in enumerate(learner_lines)
    ]
    members = [
        MemberLine("Alex", f"Question {index}?", 10_000 * index, 10_000 * index + 3_000)
        for index in range(len(learner_lines))
    ]
    return SessionEvidence(
        learner_name="Rahim",
        english_level="intermediate",
        community_name="TechTalk",
        learner_turns=turns,
        member_lines=members,
    )


GOOD_ANSWER: dict[str, Any] = {
    "grammar": {
        "score": 58,
        "summary": "Subject and verb often disagree.",
        "examples": [
            {
                "quote": "I has been working",
                "issue": "Verb agreement",
                "suggestion": "I have been working",
            },
            {"quote": "I goes", "issue": "made up", "suggestion": "I go"},
        ],
    },
    "vocabulary": {"score": 70, "summary": "Clear technical words.", "examples": []},
    "coherence": {"score": 80, "summary": "Answers stay on topic.", "examples": []},
    "summary": "Good ideas, watch your verbs.",
    "strengths": ["Clear topic words", "", "Stays on topic", "a", "b"],
    "next_steps": ["Practise has and have"],
}


def test_transcript_marks_learner_lines_in_time_order() -> None:
    text = transcript(evidence(LEARNER_LINES[:2]))

    assert text.splitlines() == [
        "Alex: Question 0?",
        f"LEARNER: {LEARNER_LINES[0]}",
        "Alex: Question 1?",
        f"LEARNER: {LEARNER_LINES[1]}",
    ]


def test_prompt_and_schema_cover_only_the_skills_being_judged() -> None:
    skills = [Skill.GRAMMAR, Skill.COHERENCE]

    prompt = build_prompt(evidence(LEARNER_LINES), skills)
    schema = response_schema(skills)

    assert "grammar:" in prompt and "coherence:" in prompt
    assert "vocabulary:" not in prompt
    assert "stated level intermediate" in prompt
    assert set(schema["properties"]) == {
        "grammar",
        "coherence",
        "summary",
        "strengths",
        "next_steps",
    }
    assert schema["properties"]["grammar"]["properties"]["score"]["nullable"]


async def test_evaluation_combines_judged_skills_with_measured_fluency() -> None:
    judge = FakeJudge(GOOD_ANSWER)

    result = await evaluate(evidence(LEARNER_LINES * 2), judge)

    assert len(judge.calls) == 1
    assert result.skills[Skill.GRAMMAR].score == 58
    assert result.skills[Skill.GRAMMAR].examples == (
        Example("I has been working", "Verb agreement", "I have been working"),
    )
    assert result.skills[Skill.VOCABULARY].score == 70
    assert result.skills[Skill.FLUENCY].score is not None
    assert result.overall_score is not None
    assert result.strengths == ["Clear topic words", "Stays on topic", "a"]
    assert result.model == "gemini-3.5-flash"


async def test_too_little_speech_skips_the_model_and_scores_nothing() -> None:
    judge = FakeJudge(GOOD_ANSWER)

    result = await evaluate(evidence(LEARNER_LINES[:2]), judge)

    assert judge.calls == []
    assert all(result.skills[skill].score is None for skill in Skill)
    assert result.skills[Skill.GRAMMAR].summary == NOT_ENOUGH_SPEECH
    assert result.overall_score is None
    assert result.model is None
    assert result.metrics.learner_turns == 2


async def test_skill_without_enough_words_is_not_scored_even_if_the_model_does() -> (
    None
):
    judge = FakeJudge(GOOD_ANSWER)

    result = await evaluate(evidence(LEARNER_LINES), judge)

    schema = judge.calls[0][2]
    assert "vocabulary" not in schema["properties"]
    assert result.skills[Skill.GRAMMAR].score == 58
    assert result.skills[Skill.VOCABULARY].score is None


async def test_feedback_holds_every_skill() -> None:
    result = await evaluate(evidence(LEARNER_LINES * 2), FakeJudge(GOOD_ANSWER))

    feedback = result.feedback()

    assert set(feedback["skills"]) == {
        "grammar",
        "vocabulary",
        "coherence",
        "fluency",
        "pronunciation",
    }
    assert feedback["skills"]["grammar"]["examples"][0]["quote"] == (
        "I has been working"
    )
    assert feedback["summary"] == "Good ideas, watch your verbs."


async def test_judge_is_told_to_count_fillers_and_non_english_words() -> None:
    judge = FakeJudge(GOOD_ANSWER)

    await evaluate(evidence(LEARNER_LINES * 2), judge)

    system = judge.calls[0][0]
    assert "strict" in system
    assert "Filler sounds (um, uh)" in system
    assert "non-English" in system
    assert "Ignore punctuation and capital letters" in system


async def test_bangla_quote_is_kept_as_an_example() -> None:
    lines = [*LEARNER_LINES, "I like my job because আমি জানি না, it is hard."] * 2
    answer = {
        **GOOD_ANSWER,
        "vocabulary": {
            "score": 55,
            "summary": "You switched to Bangla.",
            "examples": [
                {
                    "quote": "আমি জানি না",
                    "issue": "Not English",
                    "suggestion": "I don't know",
                }
            ],
        },
    }

    result = await evaluate(evidence(lines), FakeJudge(answer))

    assert result.skills[Skill.VOCABULARY].examples == (
        Example("আমি জানি না", "Not English", "I don't know"),
    )


async def test_listening_gives_the_pronunciation_score() -> None:
    example = Example("jero", "Buzz the z.", "zero")
    listening = Listening(64, "Some words were unclear.", (example,), None)

    result = await evaluate(
        evidence(LEARNER_LINES * 2), FakeJudge(GOOD_ANSWER), listening, 90.0
    )

    pronunciation = result.skills[Skill.PRONUNCIATION]
    assert pronunciation.score == 64
    assert pronunciation.examples == (example,)
    assert result.feedback()["skills"]["pronunciation"]["score"] == 64


async def test_without_listening_pronunciation_is_not_checked() -> None:
    result = await evaluate(evidence(LEARNER_LINES * 2), FakeJudge(GOOD_ANSWER))

    assert result.skills[Skill.PRONUNCIATION].score is None
    assert result.skills[Skill.PRONUNCIATION].summary == NOT_ENOUGH_SPEECH


async def test_failed_listening_says_pronunciation_was_not_checked() -> None:
    result = await evaluate(
        evidence(LEARNER_LINES * 2), FakeJudge(GOOD_ANSWER), None, 90.0
    )

    assert result.skills[Skill.PRONUNCIATION].summary == NOT_CHECKED


async def test_fillers_heard_in_the_audio_replace_a_lower_transcript_count() -> None:
    listening = Listening(70, "Clear.", (), 12)

    result = await evaluate(
        evidence(LEARNER_LINES * 2), FakeJudge(GOOD_ANSWER), listening, 90.0
    )

    assert result.metrics.filler_count == 12
    assert result.metrics.fillers_per_100_words == 12.0


async def test_transcript_fillers_stay_when_the_audio_heard_fewer() -> None:
    lines = [f"Um, {line}" for line in LEARNER_LINES] * 2
    listening = Listening(70, "Clear.", (), 3)

    result = await evaluate(evidence(lines), FakeJudge(GOOD_ANSWER), listening, 90.0)

    assert result.metrics.filler_count == 8

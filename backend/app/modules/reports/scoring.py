import re
from dataclasses import asdict, dataclass, field
from enum import StrEnum
from statistics import mean
from typing import Any

from app.core.words import SOUTH_ASIAN_LETTERS
from app.modules.reports.metrics import FluencyMetrics
from app.modules.reports.models import MAX_SCORE, MIN_SCORE

MAX_EXAMPLES_PER_SKILL = 3
MIN_SCORED_SKILLS_FOR_OVERALL = 2
MIN_FLUENCY_SPEAKING_SECONDS = 20.0

SPEED_POINTS = ((40.0, 10.0), (70.0, 40.0), (100.0, 75.0), (130.0, 100.0))
TURN_LENGTH_POINTS = ((2.0, 10.0), (5.0, 40.0), (10.0, 75.0), (15.0, 100.0))
REPLY_DELAY_POINTS = ((1.0, 100.0), (2.0, 85.0), (4.0, 50.0), (8.0, 10.0))
FILLER_PENALTY_POINTS = ((2.0, 0.0), (5.0, 10.0), (10.0, 25.0), (20.0, 40.0))
NON_ENGLISH_PENALTY_POINTS = ((0.0, 0.0), (0.05, 10.0), (0.2, 35.0), (0.5, 60.0))
SPEED_WEIGHT = 0.5
TURN_LENGTH_WEIGHT = 0.3
REPLY_DELAY_WEIGHT = 0.2

SCORE_BANDS = """  90-100: near-native, almost no errors.
  75-89: good, occasional errors that never block meaning.
  60-74: adequate, noticeable errors, meaning stays clear.
  40-59: frequent errors, meaning sometimes unclear.
  0-39: hard to follow."""

NOT_ENOUGH_SPEECH = "Not enough English speech in this session to score this fairly."


class Skill(StrEnum):
    GRAMMAR = "grammar"
    VOCABULARY = "vocabulary"
    COHERENCE = "coherence"
    FLUENCY = "fluency"
    PRONUNCIATION = "pronunciation"


JUDGED_SKILLS = (Skill.GRAMMAR, Skill.VOCABULARY, Skill.COHERENCE)


@dataclass(frozen=True)
class Evidence:
    min_words: int
    min_turns: int


EVIDENCE_NEEDED = {
    Skill.GRAMMAR: Evidence(min_words=40, min_turns=3),
    Skill.VOCABULARY: Evidence(min_words=60, min_turns=3),
    Skill.COHERENCE: Evidence(min_words=40, min_turns=3),
    Skill.FLUENCY: Evidence(min_words=40, min_turns=3),
}


@dataclass(frozen=True)
class Example:
    quote: str
    issue: str
    suggestion: str


@dataclass(frozen=True)
class SkillResult:
    score: int | None
    summary: str
    examples: tuple[Example, ...] = field(default=())

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def has_evidence(skill: Skill, metrics: FluencyMetrics) -> bool:
    needed = EVIDENCE_NEEDED[skill]
    enough = (
        metrics.learner_words >= needed.min_words
        and metrics.learner_turns >= needed.min_turns
    )
    if skill is Skill.FLUENCY:
        return enough and metrics.speaking_seconds >= MIN_FLUENCY_SPEAKING_SECONDS
    return enough


def judged_skills_with_evidence(metrics: FluencyMetrics) -> list[Skill]:
    return [skill for skill in JUDGED_SKILLS if has_evidence(skill, metrics)]


def interpolate(points: tuple[tuple[float, float], ...], value: float) -> float:
    if value <= points[0][0]:
        return points[0][1]
    for (x1, y1), (x2, y2) in zip(points, points[1:], strict=False):
        if value <= x2:
            return y1 + (y2 - y1) * (value - x1) / (x2 - x1)
    return points[-1][1]


def fluency_score(metrics: FluencyMetrics) -> int | None:
    if not has_evidence(Skill.FLUENCY, metrics):
        return None
    if metrics.words_per_minute is None or metrics.mean_words_per_turn is None:
        return None
    parts = [
        (interpolate(SPEED_POINTS, metrics.words_per_minute), SPEED_WEIGHT),
        (
            interpolate(TURN_LENGTH_POINTS, metrics.mean_words_per_turn),
            TURN_LENGTH_WEIGHT,
        ),
    ]
    if metrics.median_reply_delay_seconds is not None:
        parts.append(
            (
                interpolate(REPLY_DELAY_POINTS, metrics.median_reply_delay_seconds),
                REPLY_DELAY_WEIGHT,
            )
        )
    total_weight = sum(weight for _, weight in parts)
    pace_score = sum(score * weight for score, weight in parts) / total_weight
    return round(max(0.0, pace_score - fluency_penalty(metrics)))


def non_english_share(metrics: FluencyMetrics) -> float:
    if metrics.english_share is None:
        return 0.0
    return 1.0 - metrics.english_share


def fluency_penalty(metrics: FluencyMetrics) -> float:
    fillers = metrics.fillers_per_100_words or 0.0
    return interpolate(FILLER_PENALTY_POINTS, fillers) + interpolate(
        NON_ENGLISH_PENALTY_POINTS, non_english_share(metrics)
    )


def fluency_summary(metrics: FluencyMetrics) -> str:
    if not has_evidence(Skill.FLUENCY, metrics):
        return NOT_ENOUGH_SPEECH
    sentences = [
        f"You spoke for {metrics.speaking_seconds:.0f} seconds "
        f"in {metrics.learner_turns} turns, "
        f"about {metrics.mean_words_per_turn:.0f} words per turn.",
        f"Your speaking speed was {metrics.words_per_minute:.0f} words per minute.",
    ]
    if metrics.median_reply_delay_seconds is not None:
        sentences.append(
            f"You usually started answering {metrics.median_reply_delay_seconds:.1f} "
            "seconds after a member finished."
        )
    if metrics.filler_count:
        sentences.append(
            f"You used {metrics.filler_count} filler sounds such as um and uh, "
            f"about {metrics.fillers_per_100_words:.0f} per 100 words."
        )
    if metrics.non_english_words:
        sentences.append(
            f"About {non_english_share(metrics):.0%} of your words were not English."
        )
    return " ".join(sentences)


def fluency_result(metrics: FluencyMetrics) -> SkillResult:
    return SkillResult(score=fluency_score(metrics), summary=fluency_summary(metrics))


def normalized(text: str) -> str:
    text = text.lower().replace("’", "'")
    return " ".join(re.sub(f"[^a-z0-9'{SOUTH_ASIAN_LETTERS} ]+", " ", text).split())


def quote_is_from_learner(quote: str, learner_text: str) -> bool:
    wanted = normalized(quote)
    return bool(wanted) and f" {wanted} " in f" {normalized(learner_text)} "


def clean_score(value: object) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return round(min(MAX_SCORE, max(MIN_SCORE, value)))


def clean_text(value: object) -> str:
    return " ".join(value.split()) if isinstance(value, str) else ""


def clean_examples(raw: object, learner_text: str) -> tuple[Example, ...]:
    if not isinstance(raw, list):
        return ()
    examples: list[Example] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        example = Example(
            quote=clean_text(item.get("quote")),
            issue=clean_text(item.get("issue")),
            suggestion=clean_text(item.get("suggestion")),
        )
        if quote_is_from_learner(example.quote, learner_text):
            examples.append(example)
    return tuple(examples[:MAX_EXAMPLES_PER_SKILL])


def judged_result(raw: object, learner_text: str, has_enough: bool) -> SkillResult:
    if not has_enough or not isinstance(raw, dict):
        return SkillResult(score=None, summary=NOT_ENOUGH_SPEECH)
    return SkillResult(
        score=clean_score(raw.get("score")),
        summary=clean_text(raw.get("summary")),
        examples=clean_examples(raw.get("examples"), learner_text),
    )


def overall_score(scores: list[int | None]) -> int | None:
    present = [score for score in scores if score is not None]
    if len(present) < MIN_SCORED_SKILLS_FOR_OVERALL:
        return None
    return round(mean(present))

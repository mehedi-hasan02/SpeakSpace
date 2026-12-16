from dataclasses import dataclass
from typing import Any

from app.integrations.llm.base import JSONModel
from app.modules.reports.metrics import (
    FluencyMetrics,
    TimedLine,
    fluency_metrics,
    with_filler_count,
)
from app.modules.reports.pronunciation import Listening, pronunciation_result
from app.modules.reports.scoring import (
    JUDGED_SKILLS,
    SCORE_BANDS,
    Skill,
    SkillResult,
    clean_text,
    fluency_result,
    judged_result,
    judged_skills_with_evidence,
    overall_score,
)

MAX_LIST_ITEMS = 3

SYSTEM_PROMPT = f"""You are a strict English speaking examiner, as in an IELTS \
speaking test.
You read the transcript of a group voice conversation between a LEARNER and AI \
community members, and you assess only the LEARNER's English.

Rules:
- The transcript comes from speech recognition. Ignore punctuation and capital \
letters. Do not invent mistakes: a word that makes no sense at all in its place is \
probably a recognition error, not the learner's.
- Filler sounds (um, uh), false starts and repeated words are part of how the \
learner spoke. Count them against coherence when they break up the answer.
- The learner is practising English. LEARNER lines may contain Bangla or other \
non-English words, written in their own script. Every non-English word is a gap in \
the learner's English: it lowers vocabulary and coherence. Quote such parts as \
examples and give the English way to say them.
- Be strict: never round a score up, and do not reward the learner's stated level.
- Judge only the LEARNER lines. Member lines are context only.
- Every quote must be copied word for word from a LEARNER line.
- Score each skill from 0 to 100 on an absolute scale, not relative to the \
learner's level:
{SCORE_BANDS}
- If the learner's lines do not show enough of a skill to judge it fairly, \
give that skill a null score. Never guess.
- Keep each summary to one or two plain sentences addressed to the learner as "you".
"""

SKILL_GUIDANCE = {
    Skill.GRAMMAR: "grammar: accuracy of tense, agreement, articles, word order. "
    "Examples are real mistakes with a corrected version.",
    Skill.VOCABULARY: "vocabulary: range and precision of word choice. "
    "Examples are words or phrases that could be more natural or precise.",
    Skill.COHERENCE: "coherence: whether answers stay on topic, follow from the "
    "question and connect ideas clearly. Examples are unclear or disconnected "
    "answers with a clearer way to say them.",
}


@dataclass(frozen=True)
class MemberLine:
    speaker: str
    text: str
    start_ms: int
    end_ms: int


@dataclass(frozen=True)
class SessionEvidence:
    learner_name: str
    english_level: str
    community_name: str
    learner_turns: list[TimedLine]
    member_lines: list[MemberLine]

    def member_timings(self) -> list[TimedLine]:
        return [
            TimedLine(line.text, line.start_ms, line.end_ms)
            for line in self.member_lines
        ]


@dataclass(frozen=True)
class Evaluation:
    skills: dict[Skill, SkillResult]
    overall_score: int | None
    metrics: FluencyMetrics
    summary: str
    strengths: list[str]
    next_steps: list[str]
    model: str | None

    def feedback(self) -> dict[str, Any]:
        return {
            "summary": self.summary,
            "skills": {skill.value: self.skills[skill].as_dict() for skill in Skill},
            "strengths": self.strengths,
            "next_steps": self.next_steps,
        }


def transcript(evidence: SessionEvidence) -> str:
    lines = [(turn.start_ms, "LEARNER", turn.text) for turn in evidence.learner_turns]
    lines += [
        (line.start_ms, line.speaker, line.text) for line in evidence.member_lines
    ]
    return "\n".join(
        f"{speaker}: {text}" for _, speaker, text in sorted(lines, key=lambda x: x[0])
    )


def learner_text(evidence: SessionEvidence) -> str:
    return "\n".join(turn.text for turn in evidence.learner_turns)


def build_prompt(evidence: SessionEvidence, skills: list[Skill]) -> str:
    guidance = "\n".join(f"- {SKILL_GUIDANCE[skill]}" for skill in skills)
    return (
        f"Community: {evidence.community_name}\n"
        f"Learner: {evidence.learner_name}, "
        f"stated level {evidence.english_level}\n\n"
        f"Assess these skills:\n{guidance}\n\n"
        "Also give up to 3 strengths and up to 3 next steps, each one short "
        "sentence, and a two-sentence overall summary.\n\n"
        f"Transcript:\n{transcript(evidence)}"
    )


def skill_schema() -> dict[str, Any]:
    example = {
        "type": "OBJECT",
        "properties": {
            "quote": {"type": "STRING"},
            "issue": {"type": "STRING"},
            "suggestion": {"type": "STRING"},
        },
        "required": ["quote", "issue", "suggestion"],
    }
    return {
        "type": "OBJECT",
        "properties": {
            "score": {"type": "INTEGER", "nullable": True},
            "summary": {"type": "STRING"},
            "examples": {"type": "ARRAY", "items": example},
        },
        "required": ["score", "summary", "examples"],
    }


def response_schema(skills: list[Skill]) -> dict[str, Any]:
    text_list = {"type": "ARRAY", "items": {"type": "STRING"}}
    properties: dict[str, Any] = {skill.value: skill_schema() for skill in skills}
    properties.update(
        {"summary": {"type": "STRING"}, "strengths": text_list, "next_steps": text_list}
    )
    return {
        "type": "OBJECT",
        "properties": properties,
        "required": [*(skill.value for skill in skills), "summary"],
    }


def text_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    items = [clean_text(item) for item in value]
    return [item for item in items if item][:MAX_LIST_ITEMS]


def heard_metrics(
    evidence: SessionEvidence, listening: Listening | None
) -> FluencyMetrics:
    metrics = fluency_metrics(evidence.learner_turns, evidence.member_timings())
    if listening is None or listening.filler_count is None:
        return metrics
    if listening.filler_count <= metrics.filler_count:
        return metrics
    return with_filler_count(metrics, listening.filler_count)


async def evaluate(
    evidence: SessionEvidence,
    judge: JSONModel,
    listening: Listening | None = None,
    audio_seconds: float = 0.0,
) -> Evaluation:
    metrics = heard_metrics(evidence, listening)
    skills_to_judge = judged_skills_with_evidence(metrics)
    answer: dict[str, Any] = {}
    if skills_to_judge:
        answer = await judge.generate_json(
            SYSTEM_PROMPT,
            build_prompt(evidence, skills_to_judge),
            response_schema(skills_to_judge),
        )

    spoken = learner_text(evidence)
    skills: dict[Skill, SkillResult] = {
        skill: judged_result(answer.get(skill.value), spoken, skill in skills_to_judge)
        for skill in JUDGED_SKILLS
    }
    skills[Skill.FLUENCY] = fluency_result(metrics)
    skills[Skill.PRONUNCIATION] = pronunciation_result(listening, audio_seconds)
    return Evaluation(
        skills=skills,
        overall_score=overall_score([skills[skill].score for skill in Skill]),
        metrics=metrics,
        summary=clean_text(answer.get("summary")),
        strengths=text_list(answer.get("strengths")),
        next_steps=text_list(answer.get("next_steps")),
        model=judge.model if skills_to_judge else None,
    )

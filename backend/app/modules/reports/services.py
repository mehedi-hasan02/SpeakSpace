import uuid

from app.core.exceptions.errors import NotFoundError
from app.modules.reports.models import SessionReport
from app.modules.reports.progress import average, trend
from app.modules.reports.repositories import ReportRepository, ReportRow
from app.modules.reports.schemas import (
    MetricsResponse,
    ProgressResponse,
    PronunciationResponse,
    ReportResponse,
    ReportSummaryResponse,
    ScorePoint,
    ScoresResponse,
    SkillProgressResponse,
    SkillResponse,
)
from app.modules.reports.scoring import Skill
from app.modules.users.models import User

PROGRESS_SESSIONS = 50
OVERALL = "overall"


def scores_of(report: SessionReport) -> ScoresResponse:
    return ScoresResponse(
        overall=report.overall_score,
        grammar=report.grammar_score,
        vocabulary=report.vocabulary_score,
        coherence=report.coherence_score,
        fluency=report.fluency_score,
    )


def report_response(report: SessionReport) -> ReportResponse:
    feedback = report.feedback
    skills = feedback.get("skills", {})
    return ReportResponse(
        id=report.id,
        session_id=report.session_id,
        status=report.status,
        scores=scores_of(report),
        skills={
            skill.value: SkillResponse.model_validate(skills[skill.value])
            for skill in Skill
            if skill.value in skills
        },
        pronunciation=PronunciationResponse(),
        summary=feedback.get("summary", ""),
        strengths=feedback.get("strengths", []),
        next_steps=feedback.get("next_steps", []),
        metrics=MetricsResponse.model_validate(report.metrics)
        if report.metrics
        else None,
        created_at=report.created_at,
        completed_at=report.completed_at,
    )


def summary_response(row: ReportRow) -> ReportSummaryResponse:
    return ReportSummaryResponse(
        id=row.report.id,
        session_id=row.report.session_id,
        community_id=row.community_id,
        community_name=row.community_name,
        session_started_at=row.session_started_at,
        status=row.report.status,
        scores=scores_of(row.report),
        completed_at=row.report.completed_at,
    )


def skill_progress(rows: list[ReportRow], skill: str) -> SkillProgressResponse:
    points = [
        ScorePoint(
            session_id=row.report.session_id,
            session_started_at=row.session_started_at,
            score=score,
        )
        for row in rows
        if (score := getattr(scores_of(row.report), skill)) is not None
    ]
    scores = [point.score for point in points]
    return SkillProgressResponse(
        latest=scores[-1] if scores else None,
        average=average(scores),
        trend=trend(scores),
        points=points,
    )


def progress_response(rows: list[ReportRow]) -> ProgressResponse:
    speaking_seconds = sum(
        row.report.metrics.get("speaking_seconds", 0.0) for row in rows
    )
    return ProgressResponse(
        sessions_evaluated=len(rows),
        speaking_minutes=round(speaking_seconds / 60, 1),
        skills={
            name: skill_progress(rows, name)
            for name in (OVERALL, *(skill.value for skill in Skill))
        },
    )


class ReportService:
    def __init__(self, repo: ReportRepository) -> None:
        self.repo = repo

    async def for_session(self, session_id: uuid.UUID, owner: User) -> ReportResponse:
        report = await self.repo.get_owned_for_session(session_id, owner.id)
        if report is None:
            raise NotFoundError("Report", session_id)
        return report_response(report)

    async def list_owned(self, owner: User, limit: int) -> list[ReportSummaryResponse]:
        rows = await self.repo.list_for_owner(owner.id, limit)
        return [summary_response(row) for row in rows]

    async def progress(self, owner: User) -> ProgressResponse:
        rows = await self.repo.completed_for_owner(owner.id, PROGRESS_SESSIONS)
        return progress_response(rows)

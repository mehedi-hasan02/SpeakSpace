import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from app.modules.reports.models import ReportStatus
from app.modules.reports.progress import Trend


class ExampleResponse(BaseModel):
    quote: str
    issue: str
    suggestion: str


class SkillResponse(BaseModel):
    score: int | None
    summary: str
    examples: list[ExampleResponse]


class PronunciationResponse(BaseModel):
    status: Literal["unavailable"] = "unavailable"
    reason: str = "No audio is stored, so pronunciation is not assessed."


class MetricsResponse(BaseModel):
    learner_turns: int
    learner_words: int
    speaking_seconds: float
    words_per_minute: float | None
    mean_words_per_turn: float | None
    short_turn_share: float | None
    median_reply_delay_seconds: float | None
    learner_talk_share: float | None
    filler_count: int
    fillers_per_100_words: float | None
    lexical_diversity: float | None
    non_english_words: int = 0
    english_share: float | None = None


class ScoresResponse(BaseModel):
    overall: int | None
    grammar: int | None
    vocabulary: int | None
    coherence: int | None
    fluency: int | None


class ReportResponse(BaseModel):
    id: uuid.UUID
    session_id: uuid.UUID
    status: ReportStatus
    scores: ScoresResponse
    skills: dict[str, SkillResponse]
    pronunciation: PronunciationResponse
    summary: str
    strengths: list[str]
    next_steps: list[str]
    metrics: MetricsResponse | None
    retries_left: int
    created_at: datetime
    completed_at: datetime | None


class ReportSummaryResponse(BaseModel):
    id: uuid.UUID
    session_id: uuid.UUID
    community_id: uuid.UUID
    community_name: str
    session_started_at: datetime
    status: ReportStatus
    scores: ScoresResponse
    completed_at: datetime | None


class ScorePoint(BaseModel):
    session_id: uuid.UUID
    session_started_at: datetime
    score: int


class SkillProgressResponse(BaseModel):
    latest: int | None
    average: float | None
    trend: Trend | None
    points: list[ScorePoint]


class ProgressResponse(BaseModel):
    sessions_evaluated: int
    speaking_minutes: float
    skills: dict[str, SkillProgressResponse]

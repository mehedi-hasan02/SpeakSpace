import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from httpx import AsyncClient
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.reports.models import ReportStatus, SessionReport
from app.modules.sessions.models import PracticeSession, SessionStatus
from tests.helpers import add_practice_session, sign_up

METRICS: dict[str, Any] = {
    "learner_turns": 9,
    "learner_words": 140,
    "speaking_seconds": 90.0,
    "words_per_minute": 93.3,
    "mean_words_per_turn": 15.6,
    "short_turn_share": 0.11,
    "median_reply_delay_seconds": 1.4,
    "learner_talk_share": 0.44,
    "filler_count": 2,
    "fillers_per_100_words": 1.4,
    "lexical_diversity": 0.81,
}

FEEDBACK: dict[str, Any] = {
    "summary": "Clear ideas, watch your verbs.",
    "skills": {
        "grammar": {
            "score": 64,
            "summary": "Some agreement slips.",
            "examples": [
                {
                    "quote": "We was using",
                    "issue": "Agreement",
                    "suggestion": "We were using",
                }
            ],
        },
        "vocabulary": {"score": 72, "summary": "Good range.", "examples": []},
        "coherence": {"score": 80, "summary": "On topic.", "examples": []},
        "fluency": {"score": 70, "summary": "Steady pace.", "examples": []},
    },
    "strengths": ["Stays on topic"],
    "next_steps": ["Check was and were"],
}

BASE_TIME = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)


async def add_report(
    client: AsyncClient,
    db_session: AsyncSession,
    headers: dict[str, str],
    *,
    days_after_base: int = 0,
    status: ReportStatus = ReportStatus.COMPLETED,
    scores: dict[str, int | None] | None = None,
    community_id: uuid.UUID | None = None,
) -> PracticeSession:
    practice_session = await add_practice_session(
        client,
        db_session,
        headers,
        status=SessionStatus.ENDED,
        community_id=community_id,
    )
    await db_session.execute(
        update(PracticeSession)
        .where(PracticeSession.id == practice_session.id)
        .values(created_at=BASE_TIME + timedelta(days=days_after_base))
    )
    completed = status is ReportStatus.COMPLETED
    db_session.add(
        SessionReport(
            session_id=practice_session.id,
            user_id=practice_session.user_id,
            status=status,
            metrics=METRICS if completed else {},
            feedback=FEEDBACK if completed else {},
            completed_at=BASE_TIME if completed else None,
            **{f"{skill}_score": value for skill, value in (scores or {}).items()},
        )
    )
    await db_session.flush()
    return practice_session


async def test_completed_report_has_scores_examples_and_metrics(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers = await sign_up(client)
    practice_session = await add_report(
        client,
        db_session,
        headers,
        scores={"overall": 72, "grammar": 64, "fluency": 70},
    )

    response = await client.get(
        f"/api/v1/sessions/{practice_session.id}/report", headers=headers
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "completed"
    assert body["scores"] == {
        "overall": 72,
        "grammar": 64,
        "vocabulary": None,
        "coherence": None,
        "fluency": 70,
        "pronunciation": None,
    }
    assert body["skills"]["grammar"]["examples"][0]["suggestion"] == "We were using"
    assert "pronunciation" not in body
    assert body["metrics"]["words_per_minute"] == 93.3
    assert body["strengths"] == ["Stays on topic"]
    assert "error" not in body


async def test_pending_report_has_status_and_no_results_yet(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers = await sign_up(client)
    practice_session = await add_report(
        client, db_session, headers, status=ReportStatus.PENDING
    )

    response = await client.get(
        f"/api/v1/sessions/{practice_session.id}/report", headers=headers
    )

    body = response.json()
    assert body["status"] == "pending"
    assert body["skills"] == {}
    assert body["metrics"] is None
    assert body["scores"]["overall"] is None
    assert body["scores"]["pronunciation"] is None


async def test_session_without_a_report_returns_404(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers = await sign_up(client)
    practice_session = await add_practice_session(client, db_session, headers)

    response = await client.get(
        f"/api/v1/sessions/{practice_session.id}/report", headers=headers
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "REPORT_NOT_FOUND"


async def test_another_users_report_returns_404(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    owner = await sign_up(client)
    practice_session = await add_report(client, db_session, owner)
    stranger = await sign_up(client, email="stranger@example.com")

    report = await client.get(
        f"/api/v1/sessions/{practice_session.id}/report", headers=stranger
    )
    reports = await client.get("/api/v1/reports", headers=stranger)
    progress = await client.get("/api/v1/progress", headers=stranger)

    assert report.status_code == 404
    assert reports.json() == []
    assert progress.json()["sessions_evaluated"] == 0


async def test_report_endpoints_need_a_login(client: AsyncClient) -> None:
    session_id = uuid.uuid4()

    for path in (f"/sessions/{session_id}/report", "/reports", "/progress"):
        response = await client.get(f"/api/v1{path}")
        assert response.status_code == 401


async def test_reports_list_newest_first_with_community_name(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers = await sign_up(client)
    older = await add_report(client, db_session, headers, scores={"overall": 60})
    newer = await add_report(
        client,
        db_session,
        headers,
        days_after_base=3,
        status=ReportStatus.PENDING,
        community_id=older.community_id,
    )

    response = await client.get("/api/v1/reports", headers=headers)

    body = response.json()
    assert [item["session_id"] for item in body] == [str(newer.id), str(older.id)]
    assert body[0]["status"] == "pending"
    assert body[1]["community_name"] == "TechTalk"
    assert body[1]["scores"]["overall"] == 60


async def test_reports_list_respects_the_limit(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers = await sign_up(client)
    first = await add_report(client, db_session, headers)
    await add_report(
        client, db_session, headers, days_after_base=1, community_id=first.community_id
    )

    limited = await client.get("/api/v1/reports?limit=1", headers=headers)
    too_many = await client.get("/api/v1/reports?limit=101", headers=headers)

    assert len(limited.json()) == 1
    assert too_many.status_code == 422


async def test_progress_without_reports_is_empty(client: AsyncClient) -> None:
    headers = await sign_up(client)

    response = await client.get("/api/v1/progress", headers=headers)

    body = response.json()
    assert body["sessions_evaluated"] == 0
    assert body["speaking_minutes"] == 0.0
    assert set(body["skills"]) == {
        "overall",
        "grammar",
        "vocabulary",
        "coherence",
        "fluency",
        "pronunciation",
    }
    assert body["skills"]["grammar"] == {
        "latest": None,
        "average": None,
        "trend": None,
        "points": [],
    }


async def test_progress_shows_trends_from_completed_reports_in_order(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers = await sign_up(client)
    first = await add_report(
        client, db_session, headers, scores={"grammar": 50, "fluency": 70}
    )
    community_id = first.community_id
    await add_report(
        client,
        db_session,
        headers,
        days_after_base=2,
        scores={"grammar": 62, "fluency": 69},
        community_id=community_id,
    )
    await add_report(
        client,
        db_session,
        headers,
        days_after_base=1,
        scores={"grammar": 58, "fluency": None},
        community_id=community_id,
    )
    await add_report(
        client,
        db_session,
        headers,
        days_after_base=3,
        status=ReportStatus.PENDING,
        community_id=community_id,
    )

    response = await client.get("/api/v1/progress", headers=headers)

    body = response.json()
    grammar = body["skills"]["grammar"]
    fluency = body["skills"]["fluency"]
    assert body["sessions_evaluated"] == 3
    assert body["speaking_minutes"] == 4.5
    assert [point["score"] for point in grammar["points"]] == [50, 58, 62]
    assert grammar["latest"] == 62
    assert grammar["average"] == 56.7
    assert grammar["trend"] == "up"
    assert [point["score"] for point in fluency["points"]] == [70, 69]
    assert fluency["trend"] == "steady"
    assert body["skills"]["vocabulary"]["trend"] is None

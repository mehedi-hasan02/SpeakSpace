from httpx import AsyncClient
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.reports.models import MAX_REPORT_RETRIES, ReportStatus, SessionReport
from app.modules.sessions.models import PracticeSession
from tests.conftest import FakeEvaluationQueue
from tests.helpers import sign_up
from tests.test_reports import add_report


async def add_failed_report(
    client: AsyncClient,
    db_session: AsyncSession,
    headers: dict[str, str],
    retries: int = 0,
) -> PracticeSession:
    practice_session = await add_report(
        client, db_session, headers, status=ReportStatus.FAILED
    )
    await db_session.execute(
        update(SessionReport)
        .where(SessionReport.session_id == practice_session.id)
        .values(error="Gemini is busy.", retries=retries)
    )
    return practice_session


async def retry(
    client: AsyncClient, headers: dict[str, str], practice_session: PracticeSession
) -> tuple[int, dict[str, object]]:
    response = await client.post(
        f"/api/v1/sessions/{practice_session.id}/report/retry", headers=headers
    )
    body: dict[str, object] = response.json()
    return response.status_code, body


async def test_failed_report_is_queued_again(
    client: AsyncClient, db_session: AsyncSession, evaluations: FakeEvaluationQueue
) -> None:
    headers = await sign_up(client)
    practice_session = await add_failed_report(client, db_session, headers)

    status_code, body = await retry(client, headers, practice_session)

    assert status_code == 202
    assert body["status"] == "pending"
    assert body["retries_left"] == MAX_REPORT_RETRIES - 1
    assert evaluations.session_ids == [practice_session.id]
    report = await db_session.scalar(
        select(SessionReport).where(SessionReport.session_id == practice_session.id)
    )
    assert report is not None
    assert report.status is ReportStatus.PENDING
    assert report.error is None
    assert report.retries == 1


async def test_report_that_did_not_fail_cannot_be_retried(
    client: AsyncClient, db_session: AsyncSession, evaluations: FakeEvaluationQueue
) -> None:
    headers = await sign_up(client)
    completed = await add_report(client, db_session, headers)

    status_code, body = await retry(client, headers, completed)

    assert status_code == 409
    assert body["error"] == {
        "code": "REPORT_NOT_FAILED",
        "message": "Only a report that could not be written can be tried again.",
        "details": None,
    }
    assert evaluations.session_ids == []


async def test_report_cannot_be_retried_more_than_the_limit(
    client: AsyncClient, db_session: AsyncSession, evaluations: FakeEvaluationQueue
) -> None:
    headers = await sign_up(client)
    practice_session = await add_failed_report(
        client, db_session, headers, retries=MAX_REPORT_RETRIES
    )

    report = await client.get(
        f"/api/v1/sessions/{practice_session.id}/report", headers=headers
    )
    status_code, body = await retry(client, headers, practice_session)

    assert report.json()["retries_left"] == 0
    assert status_code == 429
    assert isinstance(body["error"], dict)
    assert body["error"]["code"] == "REPORT_RETRY_LIMIT"
    assert evaluations.session_ids == []


async def test_another_users_report_cannot_be_retried(
    client: AsyncClient, db_session: AsyncSession, evaluations: FakeEvaluationQueue
) -> None:
    owner = await sign_up(client)
    practice_session = await add_failed_report(client, db_session, owner)
    stranger = await sign_up(client, email="stranger@example.com")

    status_code, body = await retry(client, stranger, practice_session)

    assert status_code == 404
    assert isinstance(body["error"], dict)
    assert body["error"]["code"] == "REPORT_NOT_FOUND"
    assert evaluations.session_ids == []


async def test_new_report_can_be_retried_three_times(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers = await sign_up(client)
    practice_session = await add_report(client, db_session, headers)

    response = await client.get(
        f"/api/v1/sessions/{practice_session.id}/report", headers=headers
    )

    assert response.json()["retries_left"] == MAX_REPORT_RETRIES

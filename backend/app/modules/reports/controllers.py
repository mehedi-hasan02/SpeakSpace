import uuid
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.modules.reports.dependencies import ReportServiceDep
from app.modules.reports.schemas import (
    ProgressResponse,
    ReportResponse,
    ReportSummaryResponse,
)
from app.modules.users.dependencies import CurrentUserDep

DEFAULT_REPORTS = 20
MAX_REPORTS = 100

session_report_router = APIRouter(prefix="/sessions", tags=["reports"])
reports_router = APIRouter(prefix="/reports", tags=["reports"])
progress_router = APIRouter(prefix="/progress", tags=["reports"])


@session_report_router.get("/{session_id}/report", response_model=ReportResponse)
async def get_session_report(
    session_id: uuid.UUID, user: CurrentUserDep, service: ReportServiceDep
) -> ReportResponse:
    return await service.for_session(session_id, user)


@session_report_router.post(
    "/{session_id}/report/retry",
    response_model=ReportResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def retry_session_report(
    session_id: uuid.UUID, user: CurrentUserDep, service: ReportServiceDep
) -> ReportResponse:
    return await service.retry(session_id, user)


@reports_router.get("", response_model=list[ReportSummaryResponse])
async def list_reports(
    user: CurrentUserDep,
    service: ReportServiceDep,
    limit: Annotated[int, Query(ge=1, le=MAX_REPORTS)] = DEFAULT_REPORTS,
) -> list[ReportSummaryResponse]:
    return await service.list_owned(user, limit)


@progress_router.get("", response_model=ProgressResponse)
async def get_progress(
    user: CurrentUserDep, service: ReportServiceDep
) -> ProgressResponse:
    return await service.progress(user)

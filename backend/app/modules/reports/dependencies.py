from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.modules.reports.repositories import ReportRepository
from app.modules.reports.services import ReportService
from app.workers.dependencies import EvaluationQueueDep


def get_report_service(
    session: SessionDep, evaluations: EvaluationQueueDep
) -> ReportService:
    return ReportService(ReportRepository(session), evaluations)


ReportServiceDep = Annotated[ReportService, Depends(get_report_service)]

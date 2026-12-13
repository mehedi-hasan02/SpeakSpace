from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.modules.reports.repositories import ReportRepository
from app.modules.reports.services import ReportService


def get_report_service(session: SessionDep) -> ReportService:
    return ReportService(ReportRepository(session))


ReportServiceDep = Annotated[ReportService, Depends(get_report_service)]

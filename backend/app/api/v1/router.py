from fastapi import APIRouter

from app.api.v1.health import router as health_router
from app.modules.communities.controllers import communities_router, templates_router
from app.modules.members.controllers import (
    community_members_router,
    members_router,
    voices_router,
)
from app.modules.reports.controllers import (
    progress_router,
    reports_router,
    session_report_router,
)
from app.modules.sessions.controllers import sessions_router
from app.modules.users.controllers import auth_router, users_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(templates_router)
api_router.include_router(communities_router)
api_router.include_router(community_members_router)
api_router.include_router(members_router)
api_router.include_router(voices_router)
api_router.include_router(sessions_router)
api_router.include_router(session_report_router)
api_router.include_router(reports_router)
api_router.include_router(progress_router)

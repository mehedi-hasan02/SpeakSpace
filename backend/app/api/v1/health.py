from fastapi import APIRouter
from sqlalchemy import text

from app.db.session import SessionDep

router = APIRouter(prefix="/health", tags=["health"])


@router.get("")
async def health_check(session: SessionDep) -> dict[str, str]:
    await session.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}

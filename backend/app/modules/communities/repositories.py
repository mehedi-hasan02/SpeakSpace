import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.communities.models import Community


class CommunityRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_for_owner(self, owner_id: uuid.UUID) -> list[Community]:
        stmt = (
            select(Community)
            .where(Community.owner_id == owner_id)
            .order_by(Community.created_at.desc(), Community.name)
        )
        return list((await self.session.scalars(stmt)).all())

    async def get_owned(
        self, community_id: uuid.UUID, owner_id: uuid.UUID
    ) -> Community | None:
        stmt = select(Community).where(
            Community.id == community_id, Community.owner_id == owner_id
        )
        return await self.session.scalar(stmt)

    async def add(self, community: Community) -> Community:
        self.session.add(community)
        return await self.save(community)

    async def save(self, community: Community) -> Community:
        await self.session.flush()
        await self.session.refresh(community)
        return community

    async def delete(self, community: Community) -> None:
        await self.session.delete(community)
        await self.session.flush()

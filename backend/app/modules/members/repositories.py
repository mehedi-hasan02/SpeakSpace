import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.communities.models import Community
from app.modules.members.models import CommunityMember, Voice


class MemberRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_for_community(
        self, community_id: uuid.UUID
    ) -> list[CommunityMember]:
        stmt = (
            select(CommunityMember)
            .where(CommunityMember.community_id == community_id)
            .order_by(CommunityMember.created_at, CommunityMember.name)
        )
        return list((await self.session.scalars(stmt)).all())

    async def count_for_community(self, community_id: uuid.UUID) -> int:
        stmt = select(func.count()).where(CommunityMember.community_id == community_id)
        return await self.session.scalar(stmt) or 0

    async def get_owned(
        self, member_id: uuid.UUID, owner_id: uuid.UUID
    ) -> CommunityMember | None:
        stmt = (
            select(CommunityMember)
            .join(Community, Community.id == CommunityMember.community_id)
            .where(CommunityMember.id == member_id, Community.owner_id == owner_id)
        )
        return await self.session.scalar(stmt)

    async def name_taken(
        self,
        community_id: uuid.UUID,
        name: str,
        except_member_id: uuid.UUID | None = None,
    ) -> bool:
        stmt = select(CommunityMember.id).where(
            CommunityMember.community_id == community_id,
            func.lower(CommunityMember.name) == name.lower(),
        )
        if except_member_id is not None:
            stmt = stmt.where(CommunityMember.id != except_member_id)
        return await self.session.scalar(stmt.limit(1)) is not None

    async def voice_taken(
        self,
        community_id: uuid.UUID,
        voice: Voice,
        except_member_id: uuid.UUID | None = None,
    ) -> bool:
        stmt = select(CommunityMember.id).where(
            CommunityMember.community_id == community_id,
            CommunityMember.voice == voice,
        )
        if except_member_id is not None:
            stmt = stmt.where(CommunityMember.id != except_member_id)
        return await self.session.scalar(stmt.limit(1)) is not None

    async def add(self, member: CommunityMember) -> CommunityMember:
        self.session.add(member)
        return await self.save(member)

    async def save(self, member: CommunityMember) -> CommunityMember:
        await self.session.flush()
        await self.session.refresh(member)
        return member

    async def delete(self, member: CommunityMember) -> None:
        await self.session.delete(member)
        await self.session.flush()

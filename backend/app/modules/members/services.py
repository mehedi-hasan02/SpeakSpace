import uuid

from app.core.exceptions.errors import BusinessRuleError, ConflictError, NotFoundError
from app.modules.communities.services import CommunityService
from app.modules.members.models import (
    MAX_MEMBERS_PER_COMMUNITY,
    CommunityMember,
    Voice,
)
from app.modules.members.repositories import MemberRepository
from app.modules.members.schemas import MemberCreate, MemberUpdate
from app.modules.users.models import User


class MemberService:
    def __init__(self, repo: MemberRepository, communities: CommunityService) -> None:
        self.repo = repo
        self.communities = communities

    async def list_for_community(
        self, community_id: uuid.UUID, owner: User
    ) -> list[CommunityMember]:
        community = await self.communities.get(community_id, owner)
        return await self.repo.list_for_community(community.id)

    async def get(self, member_id: uuid.UUID, owner: User) -> CommunityMember:
        member = await self.repo.get_owned(member_id, owner.id)
        if member is None:
            raise NotFoundError("Member", member_id)
        return member

    async def create(
        self, community_id: uuid.UUID, data: MemberCreate, owner: User
    ) -> CommunityMember:
        community = await self.communities.get(community_id, owner)
        member_count = await self.repo.count_for_community(community.id)
        if member_count >= MAX_MEMBERS_PER_COMMUNITY:
            raise BusinessRuleError(
                f"A community can have at most {MAX_MEMBERS_PER_COMMUNITY} AI members.",
                code="MEMBER_LIMIT_REACHED",
            )
        await self._ensure_unique(community.id, data.name, data.voice)

        values = data.model_dump()
        values["english_level"] = data.english_level or community.english_level
        member = CommunityMember(community_id=community.id, **values)
        return await self.repo.add(member)

    async def update(
        self, member_id: uuid.UUID, data: MemberUpdate, owner: User
    ) -> CommunityMember:
        member = await self.get(member_id, owner)
        await self._ensure_unique(
            member.community_id, data.name, data.voice, except_member_id=member.id
        )
        for field, value in data.changes().items():
            setattr(member, field, value)
        return await self.repo.save(member)

    async def delete(self, member_id: uuid.UUID, owner: User) -> None:
        member = await self.get(member_id, owner)
        await self.repo.delete(member)

    async def _ensure_unique(
        self,
        community_id: uuid.UUID,
        name: str | None,
        voice: Voice | None,
        except_member_id: uuid.UUID | None = None,
    ) -> None:
        if name and await self.repo.name_taken(community_id, name, except_member_id):
            raise ConflictError(
                f"This community already has a member called {name}.",
                code="MEMBER_NAME_TAKEN",
            )
        if voice and await self.repo.voice_taken(community_id, voice, except_member_id):
            raise ConflictError(
                "Another member of this community already uses this voice.",
                code="VOICE_TAKEN",
            )

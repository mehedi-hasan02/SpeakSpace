import uuid

from app.core.exceptions.errors import NotFoundError
from app.modules.communities.models import Community
from app.modules.communities.repositories import CommunityRepository
from app.modules.communities.schemas import CommunityCreate, CommunityUpdate
from app.modules.users.models import User


class CommunityService:
    def __init__(self, repo: CommunityRepository) -> None:
        self.repo = repo

    async def list_owned(self, owner: User) -> list[Community]:
        return await self.repo.list_for_owner(owner.id)

    async def get(self, community_id: uuid.UUID, owner: User) -> Community:
        community = await self.repo.get_owned(community_id, owner.id)
        if community is None:
            raise NotFoundError("Community", community_id)
        return community

    async def create(self, data: CommunityCreate, owner: User) -> Community:
        community = Community(owner_id=owner.id, **data.model_dump())
        return await self.repo.add(community)

    async def update(
        self, community_id: uuid.UUID, data: CommunityUpdate, owner: User
    ) -> Community:
        community = await self.get(community_id, owner)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(community, field, value)
        return await self.repo.save(community)

    async def delete(self, community_id: uuid.UUID, owner: User) -> None:
        community = await self.get(community_id, owner)
        await self.repo.delete(community)

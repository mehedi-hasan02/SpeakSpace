import uuid

from app.core.exceptions.errors import NotFoundError
from app.modules.communities.models import Community
from app.modules.communities.repositories import CommunityRepository
from app.modules.communities.schemas import (
    CommunityCreate,
    CommunityFromTemplate,
    CommunityUpdate,
)
from app.modules.communities.templates import TEMPLATES
from app.modules.members.models import CommunityMember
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

    async def create_from_template(
        self, data: CommunityFromTemplate, owner: User
    ) -> Community:
        template = TEMPLATES.get(data.template_key)
        if template is None:
            raise NotFoundError("Template", data.template_key)

        community = Community(
            owner_id=owner.id,
            name=data.name or template.name,
            description=template.description,
            community_type=template.community_type,
            topics=list(template.topics),
            english_level=template.english_level,
            conversation_style=template.conversation_style,
            session_minutes=template.session_minutes,
            members=[
                CommunityMember(
                    name=member.name,
                    role=member.role,
                    personality=member.personality,
                    speaking_style=member.speaking_style,
                    voice=member.voice,
                    english_level=template.english_level,
                )
                for member in template.members
            ],
        )
        return await self.repo.add(community)

    async def update(
        self, community_id: uuid.UUID, data: CommunityUpdate, owner: User
    ) -> Community:
        community = await self.get(community_id, owner)
        for field, value in data.changes().items():
            setattr(community, field, value)
        return await self.repo.save(community)

    async def delete(self, community_id: uuid.UUID, owner: User) -> None:
        community = await self.get(community_id, owner)
        await self.repo.delete(community)

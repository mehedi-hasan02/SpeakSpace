import uuid

from fastapi import APIRouter, status

from app.modules.communities.dependencies import CommunityServiceDep
from app.modules.communities.models import Community
from app.modules.communities.schemas import (
    CommunityCreate,
    CommunityFromTemplate,
    CommunityResponse,
    CommunityTemplateResponse,
    CommunityUpdate,
)
from app.modules.communities.templates import TEMPLATES, CommunityTemplate
from app.modules.users.dependencies import CurrentUserDep

communities_router = APIRouter(prefix="/communities", tags=["communities"])
templates_router = APIRouter(prefix="/community-templates", tags=["communities"])


@templates_router.get("", response_model=list[CommunityTemplateResponse])
async def list_templates() -> list[CommunityTemplate]:
    return list(TEMPLATES.values())


@communities_router.get("", response_model=list[CommunityResponse])
async def list_communities(
    user: CurrentUserDep, service: CommunityServiceDep
) -> list[Community]:
    return await service.list_owned(user)


@communities_router.post(
    "", response_model=CommunityResponse, status_code=status.HTTP_201_CREATED
)
async def create_community(
    data: CommunityCreate, user: CurrentUserDep, service: CommunityServiceDep
) -> Community:
    return await service.create(data, user)


@communities_router.post(
    "/from-template",
    response_model=CommunityResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_community_from_template(
    data: CommunityFromTemplate, user: CurrentUserDep, service: CommunityServiceDep
) -> Community:
    return await service.create_from_template(data, user)


@communities_router.get("/{community_id}", response_model=CommunityResponse)
async def get_community(
    community_id: uuid.UUID, user: CurrentUserDep, service: CommunityServiceDep
) -> Community:
    return await service.get(community_id, user)


@communities_router.patch("/{community_id}", response_model=CommunityResponse)
async def update_community(
    community_id: uuid.UUID,
    data: CommunityUpdate,
    user: CurrentUserDep,
    service: CommunityServiceDep,
) -> Community:
    return await service.update(community_id, data, user)


@communities_router.delete("/{community_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_community(
    community_id: uuid.UUID, user: CurrentUserDep, service: CommunityServiceDep
) -> None:
    await service.delete(community_id, user)

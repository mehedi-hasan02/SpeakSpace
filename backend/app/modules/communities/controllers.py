import uuid

from fastapi import APIRouter, status

from app.modules.communities.dependencies import CommunityServiceDep
from app.modules.communities.models import Community
from app.modules.communities.schemas import (
    CommunityCreate,
    CommunityResponse,
    CommunityUpdate,
)
from app.modules.users.dependencies import CurrentUserDep

router = APIRouter(prefix="/communities", tags=["communities"])


@router.get("", response_model=list[CommunityResponse])
async def list_communities(
    user: CurrentUserDep, service: CommunityServiceDep
) -> list[Community]:
    return await service.list_owned(user)


@router.post("", response_model=CommunityResponse, status_code=status.HTTP_201_CREATED)
async def create_community(
    data: CommunityCreate, user: CurrentUserDep, service: CommunityServiceDep
) -> Community:
    return await service.create(data, user)


@router.get("/{community_id}", response_model=CommunityResponse)
async def get_community(
    community_id: uuid.UUID, user: CurrentUserDep, service: CommunityServiceDep
) -> Community:
    return await service.get(community_id, user)


@router.patch("/{community_id}", response_model=CommunityResponse)
async def update_community(
    community_id: uuid.UUID,
    data: CommunityUpdate,
    user: CurrentUserDep,
    service: CommunityServiceDep,
) -> Community:
    return await service.update(community_id, data, user)


@router.delete("/{community_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_community(
    community_id: uuid.UUID, user: CurrentUserDep, service: CommunityServiceDep
) -> None:
    await service.delete(community_id, user)

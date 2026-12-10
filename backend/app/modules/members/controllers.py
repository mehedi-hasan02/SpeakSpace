import uuid

from fastapi import APIRouter, status

from app.modules.members.dependencies import MemberServiceDep
from app.modules.members.models import CommunityMember, Voice
from app.modules.members.schemas import MemberCreate, MemberResponse, MemberUpdate
from app.modules.users.dependencies import CurrentUserDep

community_members_router = APIRouter(
    prefix="/communities/{community_id}/members", tags=["members"]
)
members_router = APIRouter(prefix="/members", tags=["members"])
voices_router = APIRouter(prefix="/voices", tags=["members"])


@voices_router.get("", response_model=list[Voice])
async def list_voices() -> list[Voice]:
    return list(Voice)


@community_members_router.get("", response_model=list[MemberResponse])
async def list_members(
    community_id: uuid.UUID, user: CurrentUserDep, service: MemberServiceDep
) -> list[CommunityMember]:
    return await service.list_for_community(community_id, user)


@community_members_router.post(
    "", response_model=MemberResponse, status_code=status.HTTP_201_CREATED
)
async def create_member(
    community_id: uuid.UUID,
    data: MemberCreate,
    user: CurrentUserDep,
    service: MemberServiceDep,
) -> CommunityMember:
    return await service.create(community_id, data, user)


@members_router.get("/{member_id}", response_model=MemberResponse)
async def get_member(
    member_id: uuid.UUID, user: CurrentUserDep, service: MemberServiceDep
) -> CommunityMember:
    return await service.get(member_id, user)


@members_router.patch("/{member_id}", response_model=MemberResponse)
async def update_member(
    member_id: uuid.UUID,
    data: MemberUpdate,
    user: CurrentUserDep,
    service: MemberServiceDep,
) -> CommunityMember:
    return await service.update(member_id, data, user)


@members_router.delete("/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_member(
    member_id: uuid.UUID, user: CurrentUserDep, service: MemberServiceDep
) -> None:
    await service.delete(member_id, user)

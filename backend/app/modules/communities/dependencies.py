from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.modules.communities.repositories import CommunityRepository
from app.modules.communities.services import CommunityService


def get_community_repository(session: SessionDep) -> CommunityRepository:
    return CommunityRepository(session)


CommunityRepositoryDep = Annotated[
    CommunityRepository, Depends(get_community_repository)
]


def get_community_service(repo: CommunityRepositoryDep) -> CommunityService:
    return CommunityService(repo)


CommunityServiceDep = Annotated[CommunityService, Depends(get_community_service)]

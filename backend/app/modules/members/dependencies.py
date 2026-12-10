from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.modules.communities.dependencies import CommunityServiceDep
from app.modules.members.repositories import MemberRepository
from app.modules.members.services import MemberService


def get_member_repository(session: SessionDep) -> MemberRepository:
    return MemberRepository(session)


MemberRepositoryDep = Annotated[MemberRepository, Depends(get_member_repository)]


def get_member_service(
    repo: MemberRepositoryDep, communities: CommunityServiceDep
) -> MemberService:
    return MemberService(repo, communities)


MemberServiceDep = Annotated[MemberService, Depends(get_member_service)]

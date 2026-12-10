from typing import Annotated

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer

from app.db.session import SessionDep
from app.modules.users.models import User
from app.modules.users.repositories import UserRepository
from app.modules.users.services import UserService

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)


def get_user_repository(session: SessionDep) -> UserRepository:
    return UserRepository(session)


UserRepositoryDep = Annotated[UserRepository, Depends(get_user_repository)]


def get_user_service(repo: UserRepositoryDep) -> UserService:
    return UserService(repo)


UserServiceDep = Annotated[UserService, Depends(get_user_service)]


async def get_current_user(
    token: Annotated[str | None, Depends(oauth2_scheme)],
    service: UserServiceDep,
) -> User:
    return await service.get_user_from_token(token)


CurrentUserDep = Annotated[User, Depends(get_current_user)]

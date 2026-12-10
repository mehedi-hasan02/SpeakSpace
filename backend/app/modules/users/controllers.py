from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from app.modules.users.dependencies import CurrentUserDep, UserServiceDep
from app.modules.users.models import User
from app.modules.users.schemas import TokenResponse, UserCreate, UserResponse

auth_router = APIRouter(prefix="/auth", tags=["auth"])


@auth_router.post(
    "/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED
)
async def register(data: UserCreate, service: UserServiceDep) -> User:
    return await service.register(data)


@auth_router.post("/login", response_model=TokenResponse)
async def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()], service: UserServiceDep
) -> TokenResponse:
    user = await service.authenticate(form.username, form.password)
    return service.issue_token(user)


@auth_router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(user: CurrentUserDep, service: UserServiceDep) -> None:
    await service.end_all_sessions(user)


@auth_router.get("/me", response_model=UserResponse)
async def read_me(user: CurrentUserDep) -> User:
    return user

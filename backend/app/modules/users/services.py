import asyncio

from sqlalchemy.exc import IntegrityError

from app.core.exceptions.errors import (
    AuthenticationError,
    BusinessRuleError,
    ConflictError,
    PermissionDeniedError,
)
from app.core.security import (
    DUMMY_HASH,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.modules.users.models import User
from app.modules.users.repositories import UserRepository
from app.modules.users.schemas import (
    PasswordChange,
    ProfileUpdate,
    TokenResponse,
    UserCreate,
)

EMAIL_TAKEN_MESSAGE = "An account with this email already exists."
TOKEN_INVALID_MESSAGE = "Invalid or expired token."
ACCOUNT_DISABLED_MESSAGE = "This account has been deactivated."


class UserService:
    def __init__(self, repo: UserRepository) -> None:
        self.repo = repo

    async def register(self, data: UserCreate) -> User:
        if await self.repo.email_exists(data.email):
            raise ConflictError(EMAIL_TAKEN_MESSAGE, code="EMAIL_TAKEN")

        hashed = await asyncio.to_thread(hash_password, data.password)
        user = User(email=data.email, full_name=data.full_name, hashed_password=hashed)
        try:
            return await self.repo.add(user)
        except IntegrityError as exc:
            raise ConflictError(EMAIL_TAKEN_MESSAGE, code="EMAIL_TAKEN") from exc

    async def authenticate(self, email: str, password: str) -> User:
        user = await self.repo.get_by_email(email)
        if user is None:
            await asyncio.to_thread(verify_password, password, DUMMY_HASH)
            raise AuthenticationError()

        if not await asyncio.to_thread(verify_password, password, user.hashed_password):
            raise AuthenticationError()

        self._ensure_active(user)
        return user

    def issue_token(self, user: User) -> TokenResponse:
        token, expires_in = create_access_token(user.id, user.token_version)
        return TokenResponse(access_token=token, expires_in=expires_in)

    async def end_all_sessions(self, user: User) -> None:
        user.token_version += 1
        await self.repo.save(user)

    async def update_profile(self, user: User, data: ProfileUpdate) -> User:
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(user, field, value)
        return await self.repo.save(user)

    async def change_password(self, user: User, data: PasswordChange) -> TokenResponse:
        is_current = await asyncio.to_thread(
            verify_password, data.current_password, user.hashed_password
        )
        if not is_current:
            raise BusinessRuleError(
                "The current password is incorrect.", code="WRONG_CURRENT_PASSWORD"
            )

        user.hashed_password = await asyncio.to_thread(hash_password, data.new_password)
        user.token_version += 1
        await self.repo.save(user)
        return self.issue_token(user)

    async def get_user_from_token(self, token: str | None) -> User:
        if not token:
            raise AuthenticationError("Not authenticated.", code="NOT_AUTHENTICATED")

        claims = decode_access_token(token)
        if claims is None:
            raise AuthenticationError(TOKEN_INVALID_MESSAGE, code="TOKEN_INVALID")

        user = await self.repo.get_by_id(claims.user_id)
        if user is None or user.token_version != claims.token_version:
            raise AuthenticationError(TOKEN_INVALID_MESSAGE, code="TOKEN_INVALID")

        self._ensure_active(user)
        return user

    @staticmethod
    def _ensure_active(user: User) -> None:
        if not user.is_active:
            raise PermissionDeniedError(
                ACCOUNT_DISABLED_MESSAGE, code="ACCOUNT_DISABLED"
            )

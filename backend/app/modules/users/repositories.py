import uuid

from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.models import User


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, user_id: uuid.UUID) -> User | None:
        return await self.session.get(User, user_id)

    async def get_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email.strip().lower())
        return await self.session.scalar(stmt)

    async def email_exists(self, email: str) -> bool:
        stmt = select(exists().where(User.email == email.strip().lower()))
        return bool(await self.session.scalar(stmt))

    async def add(self, user: User) -> User:
        self.session.add(user)
        return await self.save(user)

    async def save(self, user: User) -> User:
        await self.session.flush()
        await self.session.refresh(user)
        return user

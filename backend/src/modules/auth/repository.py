from sqlalchemy import func, insert, literal_column, select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.database.models.auth import ApiSession, User, UserRole


class AuthRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_user_by_email(self, email: str) -> User | None:
        result = await self.session.scalars(select(User).where(User.email == email))
        return result.one_or_none()

    async def create_user(self, *, name: str, email: str, password_hash: str) -> User:
        user = User(name=name, email=email, password_hash=password_hash)
        self.session.add(user)
        await self.session.flush()
        return user

    async def add_session(
        self, *, user_id: int, token_hash: bytes, ttl_seconds: int
    ) -> None:
        await self.session.execute(
            insert(ApiSession).values(
                user_id=user_id,
                token_hash=func.unhex(token_hash.hex()),
                expires_at=func.timestampadd(
                    literal_column("SECOND"), ttl_seconds, func.current_timestamp()
                ),
            )
        )

    async def get_active_user(self, token_hash: bytes) -> tuple[int, str] | None:
        statement = (
            select(User.id, User.name)
            .join(ApiSession, ApiSession.user_id == User.id)
            .where(
                ApiSession.token_hash == func.unhex(token_hash.hex()),
                ApiSession.expires_at > func.current_timestamp(),
            )
        )
        row = (await self.session.execute(statement)).one_or_none()
        return (row.id, row.name) if row is not None else None

    async def revoke_session(self, token_hash: bytes) -> bool:
        statement = delete(ApiSession).where(
            ApiSession.token_hash == func.unhex(token_hash.hex()),
            ApiSession.expires_at > func.current_timestamp(),
        )
        result = await self.session.execute(
            statement.execution_options(synchronize_session=False)
        )
        return result.rowcount == 1

    async def get_role(self, user_id: int) -> str:
        role = await self.session.scalar(
            select(UserRole.role).where(UserRole.user_id == user_id)
        )
        return role or "user"

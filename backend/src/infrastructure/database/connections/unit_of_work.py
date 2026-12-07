from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, Self
from functools import cached_property

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.database.connections.session import get_async_session
from modules.auth.repository import AuthRepository
from modules.comments.repository import CommentRepository
from modules.movies.repository import MovieRepository


class UnitOfWork:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    @asynccontextmanager
    async def transaction(self) -> AsyncIterator[Self]:
        async with self.session.begin():
            yield self

    @cached_property
    def movies(self) -> MovieRepository:
        return MovieRepository(self.session)

    @cached_property
    def comments(self) -> CommentRepository:
        return CommentRepository(self.session)

    @cached_property
    def auth(self) -> AuthRepository:
        return AuthRepository(self.session)


async def get_unit_of_work(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> UnitOfWork:
    return UnitOfWork(session)

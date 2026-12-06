from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, Self

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from .session import get_async_session


class UnitOfWork:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    @asynccontextmanager
    async def transaction(self) -> AsyncIterator[Self]:
        async with self.session.begin():
            yield self


async def get_unit_of_work(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> UnitOfWork:
    return UnitOfWork(session)

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from .mysql import create_db_engine


@asynccontextmanager
async def database_lifespan(app: FastAPI) -> AsyncIterator[None]:
    try:
        yield
    finally:
        engine = getattr(app.state, "mysql_engine", None)
        if engine is not None:
            await engine.dispose()
            app.state.mysql_engine = None
            app.state.mysql_session_factory = None


async def get_async_session(request: Request) -> AsyncIterator[AsyncSession]:
    state = request.app.state
    session_factory = getattr(state, "mysql_session_factory", None)
    if session_factory is None:
        engine = create_db_engine()
        session_factory = async_sessionmaker(engine, expire_on_commit=False)
        state.mysql_engine = engine
        state.mysql_session_factory = session_factory

    async with session_factory() as session:
        yield session

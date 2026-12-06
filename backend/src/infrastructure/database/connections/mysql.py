from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from settings.mysql import get_mysql_url


def create_db_engine() -> AsyncEngine:
    return create_async_engine(get_mysql_url(), pool_pre_ping=True)

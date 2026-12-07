from time import time

from fastapi import HTTPException, status
from sqlalchemy import case, func, select
from sqlalchemy.dialects.mysql import insert

from infrastructure.database.connections.unit_of_work import UnitOfWork
from infrastructure.database.models.rate_limits import ApiRateLimit

WINDOW_SECONDS = 60
MAX_ATTEMPTS = 5


async def enforce_rate_limit(
    uow: UnitOfWork,
    *,
    scope: str,
    subject: str,
) -> None:
    now = int(time())
    window_expired = ApiRateLimit.window_start <= now - WINDOW_SECONDS

    statement = insert(ApiRateLimit).values(
        scope=scope,
        subject=subject,
        window_start=now,
        attempts=1,
    )
    statement = statement.on_duplicate_key_update([
        (
            "attempts",
            case(
                (window_expired, 1),
                else_=func.least(ApiRateLimit.attempts + 1, MAX_ATTEMPTS + 1),
            ),
        ),
        ("window_start", case((window_expired, now), else_=ApiRateLimit.window_start)),
    ])

    async with uow.transaction():
        await uow.session.execute(statement)
        result = await uow.session.execute(
            select(ApiRateLimit.attempts, ApiRateLimit.window_start).where(
                ApiRateLimit.scope == scope,
                ApiRateLimit.subject == subject,
            )
        )
        attempts, window_start = result.one()

    if attempts > MAX_ATTEMPTS:
        retry_after = max(1, window_start + WINDOW_SECONDS - int(time()))
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Слишком много запросов. Попробуй позже.",
            headers={"Retry-After": str(retry_after)},
        )
import re
from hashlib import sha256
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from infrastructure.database.connections.unit_of_work import (
    UnitOfWork,
    get_unit_of_work,
)

from modules.auth.schemas import CurrentUser

bearer = HTTPBearer(auto_error=False)


def invalid_token() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Требуется действующий токен",
        headers={"WWW-Authenticate": "Bearer"},
    )


async def get_token_hash(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> bytes:
    if credentials is None or re.fullmatch(
        r"[A-Za-z0-9_-]{43}", credentials.credentials
    ) is None:
        raise invalid_token()

    return sha256(credentials.credentials.encode("ascii")).digest()


TokenHash = Annotated[bytes, Depends(get_token_hash)]


async def get_current_user(
    token_hash: TokenHash,
    uow: Annotated[UnitOfWork, Depends(get_unit_of_work)],
) -> CurrentUser:
    async with uow.transaction():
        user = await uow.auth.get_active_user(token_hash)

    if user is None:
        raise invalid_token()

    user_id, name = user
    return CurrentUser(id=user_id, name=name)

async def require_catalog_admin(
    user: Annotated[CurrentUser, Depends(get_current_user)],
    uow: Annotated[UnitOfWork, Depends(get_unit_of_work)],
) -> None:
    async with uow.transaction():
        role = await uow.auth.get_role(user.id)

    if role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Управлять каталогом может только администратор",
        )

from hashlib import sha256
from secrets import token_bytes, token_urlsafe

import bcrypt
from starlette.concurrency import run_in_threadpool

from infrastructure.database.connections.unit_of_work import UnitOfWork

from modules.auth.schemas import LoginRequest, TokenResponse

TOKEN_TTL_SECONDS = 30 * 60
DUMMY_PASSWORD_HASH = bcrypt.hashpw(token_bytes(32), bcrypt.gensalt(rounds=12))


async def login(uow: UnitOfWork, credentials: LoginRequest) -> TokenResponse | None:
    email = credentials.email.strip().lower()
    password = credentials.password.get_secret_value().encode("utf-8")
    if len(password) > 72 or b"\0" in password:
        return None

    async with uow.transaction():
        user = await uow.auth.get_user_by_email(email)
        password_hash = (
            user.password_hash.encode("utf-8") if user else DUMMY_PASSWORD_HASH
        )
        verified = await run_in_threadpool(bcrypt.checkpw, password, password_hash)
        if user is None or not verified:
            return None

        token = token_urlsafe(32)
        await uow.auth.add_session(
            user_id=user.id,
            token_hash=sha256(token.encode("ascii")).digest(),
            ttl_seconds=TOKEN_TTL_SECONDS,
        )

    return TokenResponse(access_token=token, expires_in=TOKEN_TTL_SECONDS)
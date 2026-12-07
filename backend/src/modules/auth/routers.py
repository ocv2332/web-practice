from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status, Request

from infrastructure.api_errors import error_responses
from infrastructure.database.connections.unit_of_work import (
    UnitOfWork,
    get_unit_of_work,
)

from modules.auth.schemas import CurrentUser, LoginRequest, RegisterRequest, TokenResponse
from modules.auth.service import login, register
from modules.auth.dependencies import TokenHash, get_current_user, invalid_token
from modules.rate_limits.service import enforce_rate_limit

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Зарегистрироваться и получить Bearer-токен",
    responses=error_responses(409, 422, 429),
)
async def register_user(
    request: Request,
    payload: RegisterRequest,
    response: Response,
    uow: Annotated[UnitOfWork, Depends(get_unit_of_work)],
) -> TokenResponse:
    client_ip = request.client.host if request.client else "unknown"
    await enforce_rate_limit(uow, scope="register", subject=client_ip)
    token = await register(uow, payload)
    if token is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Этот email уже зарегистрирован. Войдите в аккаунт.",
        )

    response.headers["Cache-Control"] = "no-store"
    return token


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Получить Bearer-токен",
    description="До пяти запросов входа за 60 секунд с одного IP-адреса.",
    responses=error_responses(401, 422, 429),
)
async def login_user(
    request: Request,
    payload: LoginRequest,
    response: Response,
    uow: Annotated[UnitOfWork, Depends(get_unit_of_work)],
) -> TokenResponse:
    client_ip = request.client.host if request.client else "unknown"
    await enforce_rate_limit(uow, scope="login", subject=client_ip)
    token = await login(uow, payload)
    if token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный email или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )

    response.headers["Cache-Control"] = "no-store"
    return token

@router.get(
    "/me",
    response_model=CurrentUser,
    summary="Получить текущего пользователя",
    responses=error_responses(401),
)
async def read_me(
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> CurrentUser:
    return user


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Отозвать текущий Bearer-токен",
    responses=error_responses(401),
)
async def logout(
    token_hash: TokenHash,
    uow: Annotated[UnitOfWork, Depends(get_unit_of_work)],
) -> Response:
    async with uow.transaction():
        if not await uow.auth.revoke_session(token_hash):
            raise invalid_token()

    return Response(status_code=status.HTTP_204_NO_CONTENT)

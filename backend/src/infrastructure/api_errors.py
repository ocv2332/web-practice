import logging
from collections.abc import Mapping
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException

logger = logging.getLogger(__name__)


class ValidationIssue(BaseModel):
    location: list[str | int]
    code: str


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: list[ValidationIssue]


class ApiError(BaseModel):
    error: ErrorDetail


ERRORS = {
    400: ("bad_request", "Некорректный запрос"),
    401: ("unauthorized", "Требуется действующий токен"),
    403: ("forbidden", "Недостаточно прав"),
    404: ("not_found", "Ресурс не найден"),
    405: ("method_not_allowed", "Метод не поддерживается"),
    409: ("conflict", "Конфликт с текущим состоянием ресурса"),
    422: ("validation_error", "Проверьте параметры запроса"),
    429: ("rate_limited", "Слишком много запросов"),
    500: ("internal_error", "Внутренняя ошибка сервера"),
}
ERROR_HEADERS = {
    401: {"WWW-Authenticate": {"schema": {"type": "string", "example": "Bearer"}}},
    429: {"Retry-After": {"schema": {"type": "integer", "minimum": 1}}},
}


def error_responses(
    *status_codes: int, descriptions: dict[int, str] | None = None
) -> dict[int | str, dict[str, Any]]:
    responses: dict[int | str, dict[str, Any]] = {}
    for status_code in status_codes:
        description = (descriptions or {}).get(status_code, ERRORS[status_code][1])
        responses[status_code] = {"description": description, "model": ApiError}
        if status_code in ERROR_HEADERS:
            responses[status_code]["headers"] = ERROR_HEADERS[status_code]
    return responses


def error_response(
    status_code: int,
    *,
    message: str | None = None,
    details: list[ValidationIssue] | None = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    code, default_message = ERRORS.get(status_code, ("http_error", "Ошибка запроса"))
    if status_code >= 500:
        code, default_message = ERRORS[500]
        message = None
    payload = ApiError(
        error=ErrorDetail(code=code, message=message or default_message, details=details or [])
    )
    return JSONResponse(status_code=status_code, content=payload.model_dump(), headers=headers)


async def handle_http_error(_request: Request, exc: HTTPException) -> JSONResponse:
    message = exc.detail if isinstance(exc.detail, str) else None
    # Starlette generates English default messages for unmatched routes and methods.
    if message in {"Not Found", "Method Not Allowed"}:
        message = None
    return error_response(exc.status_code, message=message, headers=exc.headers)


async def handle_validation_error(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    details = []
    for issue in exc.errors():
        location = list(issue["loc"])
        if issue["type"] == "extra_forbidden":
            location = location[:-1]
        details.append(ValidationIssue(location=location, code=issue["type"]))
    return error_response(422, details=details)


async def handle_unexpected_error(_request: Request, exc: Exception) -> JSONResponse:
    logger.error("Unhandled API error (%s)", type(exc).__name__)
    return error_response(500)


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(HTTPException, handle_http_error)
    app.add_exception_handler(RequestValidationError, handle_validation_error)
    app.add_exception_handler(Exception, handle_unexpected_error)

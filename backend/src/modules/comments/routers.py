from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status, Response

from infrastructure.api_errors import error_responses
from infrastructure.database.connections.unit_of_work import (
    UnitOfWork,
    get_unit_of_work,
)
from infrastructure.database.models.comments import Comment

from modules.auth.dependencies import get_current_user
from modules.auth.schemas import CurrentUser
from modules.comments.schemas import CommentCreate, CommentListItem, CommentResponse
from modules.rate_limits.service import enforce_rate_limit
from modules.comments.service import get_editable_comment

router = APIRouter(tags=["Comments"])


@router.get(
    "/movies/{movie_id}/comments",
    response_model=list[CommentListItem],
    summary="Получить комментарии к фильму",
    responses=error_responses(404, 422, descriptions={404: "Фильм не найден"}),
)
async def get_comments(
    movie_id: Annotated[int, Path(ge=1, le=4_294_967_295)],
    uow: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    page: Annotated[int, Query(ge=1, le=1_000_000)] = 1,
    per_page: Annotated[int, Query(ge=1, le=50)] = 10,
) -> list[CommentListItem]:
    if await uow.movies.get(movie_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Фильм не найден",
        )

    comments = await uow.comments.get_page(
        movie_id,
        offset=(page - 1) * per_page,
        limit=per_page,
    )
    return [
        CommentListItem(
            id=comment.id, user_id=comment.user_id, body=comment.body,
            created_at=comment.created_at, name=name,
        )
        for comment, name in comments
    ]

@router.post(
    "/movies/{movie_id}/comments",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Опубликовать комментарий",
    description="До пяти запросов публикации за 60 секунд на пользователя.",
    responses=error_responses(401, 404, 422, 429, descriptions={404: "Фильм не найден"}),
)
async def publish_comment(
    movie_id: Annotated[int, Path(ge=1, le=4_294_967_295)],
    payload: CommentCreate,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    uow: Annotated[UnitOfWork, Depends(get_unit_of_work)],
) -> Comment:
    await enforce_rate_limit(uow, scope="comment", subject=str(user.id))
    async with uow.transaction():
        if await uow.movies.get(movie_id) is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Фильм не найден",
            )

        return await uow.comments.create(
            movie_id=movie_id,
            user_id=user.id,
            body=payload.body,
        )

CommentId = Annotated[int, Path(ge=1, le=4_294_967_295)]


@router.patch(
    "/comments/{comment_id}",
    response_model=CommentResponse,
    summary="Изменить комментарий",
    description="Доступно автору, модератору и администратору.",
    responses=error_responses(401, 403, 404, 422, descriptions={404: "Комментарий не найден"}),
)
async def update_comment(
    comment_id: CommentId,
    payload: CommentCreate,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    uow: Annotated[UnitOfWork, Depends(get_unit_of_work)],
) -> Comment:
    async with uow.transaction():
        comment = await get_editable_comment(
            uow, comment_id=comment_id, user_id=user.id
        )
        comment.body = payload.body

    return comment


@router.delete(
    "/comments/{comment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить комментарий",
    description="Доступно автору, модератору и администратору.",
    responses=error_responses(401, 403, 404, 422, descriptions={404: "Комментарий не найден"}),
)
async def delete_comment(
    comment_id: CommentId,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    uow: Annotated[UnitOfWork, Depends(get_unit_of_work)],
) -> Response:
    async with uow.transaction():
        comment = await get_editable_comment(
            uow, comment_id=comment_id, user_id=user.id
        )
        await uow.comments.delete(comment)

    return Response(status_code=status.HTTP_204_NO_CONTENT)

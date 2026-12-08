from typing import Annotated

from fastapi import APIRouter, Depends, Query, HTTPException, status, Path, Response, Body, Request
from sqlalchemy.exc import IntegrityError
from collections.abc import AsyncIterator
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser


from infrastructure.api_errors import error_responses
from infrastructure.database.connections.unit_of_work import UnitOfWork, get_unit_of_work
from infrastructure.database.models.movies import Movie
from modules.movies.schemas import MovieListItem, MovieDetail, MovieCreate, MoviePatch, MovieCatalogItem
from modules.movies.repository import MovieSortField, SortOrder
from modules.auth.dependencies import require_catalog_admin
from modules.movies.posters import MAX_POSTER_BYTES, InvalidPoster, save_poster

router = APIRouter(prefix="/movies", tags=["Movies"])

@router.post(
    "/posters",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_catalog_admin)],
    summary="Загрузить постер",
    responses=error_responses(400, 401, 403),
)
async def upload_poster(request: Request) -> dict[str, str]:
    content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if content_type != "multipart/form-data":
        raise HTTPException(400, "Отправьте файл в поле poster формы multipart/form-data.")

    async def limited_stream() -> AsyncIterator[bytes]:
        received = 0
        async for chunk in request.stream():
            received += len(chunk)
            if received > MAX_POSTER_BYTES + 16 * 1024:
                raise MultiPartException("Размер запроса превышает допустимый предел.")
            yield chunk

    try:
        form = await MultiPartParser(
            request.headers, limited_stream(), max_files=1, max_fields=0
        ).parse()
        try:
            poster = form.get("poster")
            if not isinstance(poster, UploadFile):
                raise InvalidPoster("Укажите один файл в поле poster.")

            data = await poster.read(MAX_POSTER_BYTES + 1)
            filename = await run_in_threadpool(save_poster, data, poster.content_type or "")
        finally:
            await form.close()
    except (InvalidPoster, MultiPartException) as exc:
        raise HTTPException(400, str(exc)) from exc

    return {"filename": filename}

@router.get(
    "",
    response_model=list[MovieCatalogItem],
    summary="Получить каталог фильмов",
    description="Поиск по названию, фильтр по жанру, сортировка и пагинация.",
    responses=error_responses(422) | {
        200: {
            "headers": {
                "X-Total-Count": {
                    "description": "Число подходящих фильмов при include_total=true.",
                    "schema": {"type": "integer"},
                },
            },
        },
    },
)
async def get_movies(
    uow: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    response: Response,
    page: Annotated[int, Query(ge=1, le=1_000_000)] = 1,
    per_page: Annotated[int, Query(ge=1, le=50)] = 10,
    q: Annotated[str | None, Query(min_length=1, max_length=120)] = None,
    genre: Annotated[str | None, Query(min_length=1, max_length=50)] = None,
    sort_by: MovieSortField = "id",
    order: SortOrder = "asc",
    include_total: bool = False,
) -> list[Movie]:
    q = q.strip() if q is not None else None
    genre = genre.strip() if genre is not None else None
    if include_total:
        response.headers["X-Total-Count"] = str(await uow.movies.count(q, genre))

    return await uow.movies.get_page(
        offset=(page - 1) * per_page,
        limit=per_page,
        q=q,
        genre=genre,
        sort_by=sort_by,
        order=order,
    )


@router.get("/genres", response_model=list[str], summary="Получить жанры каталога")
async def get_genres(
    uow: Annotated[UnitOfWork, Depends(get_unit_of_work)],
) -> list[str]:
    return await uow.movies.list_genres()


@router.get(
    "/{movie_id}",
    response_model=MovieDetail,
    summary="Получить карточку фильма",
    responses=error_responses(404, 422, descriptions={404: "Фильм не найден"}),
)
async def get_movie(
    movie_id: Annotated[int, Path(ge=1, le=4_294_967_295)],
    uow: Annotated[UnitOfWork, Depends(get_unit_of_work)],
) -> Movie:
    movie = await uow.movies.get(movie_id)
    if movie is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Фильм не найден",
        )
    return movie

def raise_artwork_conflict(exc: IntegrityError) -> None:
    if exc.orig.args[:1] == (1062,):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ключ artwork уже используется другим фильмом",
        ) from exc

@router.post(
    "",
    response_model=MovieListItem,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_catalog_admin)],
    summary="Добавить фильм",
    description="Доступно администратору.",
    responses=error_responses(
        401, 403, 409, 422, descriptions={409: "Ключ artwork уже используется"}
    ) | {
        201: {
            "description": "Фильм создан",
            "headers": {"Location": {"schema": {"type": "string"}}},
        },
    },
)
async def create_movie(
    payload: MovieCreate,
    response: Response,
    uow: Annotated[UnitOfWork, Depends(get_unit_of_work)],
) -> Movie:
    try:
        async with uow.transaction():
            movie = await uow.movies.create(Movie(**payload.model_dump()))
    except IntegrityError as exc:
        raise_artwork_conflict(exc)
        raise

    response.headers["Location"] = f"/api/v1/movies/{movie.id}"
    return movie

@router.patch(
    "/{movie_id}",
    response_model=MovieListItem,
    dependencies=[Depends(require_catalog_admin)],
    summary="Частично обновить фильм",
    description="Доступно администратору. Передайте поля, которые нужно изменить.",
    responses=error_responses(
        400, 401, 403, 404, 409, 422,
        descriptions={
            400: "Нет полей для обновления",
            404: "Фильм не найден",
            409: "Ключ artwork уже используется",
        },
    ),
)
async def update_movie(
    movie_id: Annotated[int, Path(ge=1, le=4_294_967_295)],
    payload: Annotated[MoviePatch, Body()],
    uow: Annotated[UnitOfWork, Depends(get_unit_of_work)],
) -> Movie:
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Укажи хотя бы одно поле для обновления",
        )

    try:
        async with uow.transaction():
            movie = await uow.movies.get_for_update(movie_id)
            if movie is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Фильм не найден",
                )

            for field, value in payload.items():
                setattr(movie, field, value)
    except IntegrityError as exc:
        raise_artwork_conflict(exc)
        raise

    return movie

@router.delete(
    "/{movie_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_catalog_admin)],
    summary="Удалить фильм",
    description="Доступно администратору. При наличии комментариев API вернёт 409.",
    responses=error_responses(
        401, 403, 404, 409, 422,
        descriptions={404: "Фильм не найден", 409: "У фильма есть комментарии"},
    ),
)
async def delete_movie(
    movie_id: Annotated[int, Path(ge=1, le=4_294_967_295)],
    uow: Annotated[UnitOfWork, Depends(get_unit_of_work)],
) -> Response:
    try:
        async with uow.transaction():
            movie = await uow.movies.get_for_update(movie_id)
            if movie is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Фильм не найден",
                )

            await uow.movies.delete(movie)
    except IntegrityError as exc:
        if exc.orig.args[:1] != (1451,):
            raise

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Сначала удалите комментарии к фильму",
        ) from exc

    return Response(status_code=status.HTTP_204_NO_CONTENT)

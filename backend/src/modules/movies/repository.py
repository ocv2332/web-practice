from typing import Literal
from sqlalchemy import func, or_, select, union
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import ColumnElement

from infrastructure.database.models.genres import Genre, movie_genres
from infrastructure.database.models.movies import Movie

MovieSortField = Literal["id", "title", "release_year"]
SortOrder = Literal["asc", "desc"]

class MovieRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_page(
        self,
        *,
        offset: int,
        limit: int,
        q: str | None = None,
        genre: str | None = None,
        sort_by: MovieSortField = "id",
        order: SortOrder = "asc",
    ) -> list[Movie]:
        statement = select(Movie).options(selectinload(Movie.genres))

        statement = statement.where(*self._filters(q, genre))

        sort_column = {
            "id": Movie.id,
            "title": Movie.title,
            "release_year": Movie.release_year,
        }[sort_by]
        statement = statement.order_by(
            sort_column.desc() if order == "desc" else sort_column.asc()
        )
        if sort_by != "id":
            statement = statement.order_by(Movie.id.asc())

        statement = statement.offset(offset).limit(limit)
        return list((await self.session.scalars(statement)).all())

    async def count(self, q: str | None, genre: str | None) -> int:
        statement = select(func.count()).select_from(Movie).where(*self._filters(q, genre))
        return (await self.session.execute(statement)).scalar_one()

    async def list_genres(self) -> list[str]:
        names = union(
            select(Movie.genre.label("name")),
            select(Genre.name).join(movie_genres, Genre.id == movie_genres.c.genre_id),
        ).subquery()
        return list((await self.session.scalars(select(names.c.name).order_by(names.c.name))).all())

    @staticmethod
    def _filters(q: str | None, genre: str | None) -> list[ColumnElement[bool]]:
        filters = []
        if q:
            filters.append(Movie.title.icontains(q, autoescape=True))
        if genre:
            filters.append(or_(Movie.genre == genre, Movie.genres.any(Genre.name == genre)))
        return filters

    async def get(self, movie_id: int) -> Movie | None:
        return await self.session.get(Movie, movie_id)

    async def create(self, movie: Movie) -> Movie:
        self.session.add(movie)
        await self.session.flush()
        return movie

    async def get_for_update(self, movie_id: int) -> Movie | None:
        return await self.session.get(Movie, movie_id, with_for_update=True)

    async def delete(self, movie: Movie) -> None:
        await self.session.delete(movie)

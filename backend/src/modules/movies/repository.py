from typing import Literal
from sqlalchemy import select, or_
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.database.models.genres import Genre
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

        if q:
            statement = statement.where(Movie.title.icontains(q, autoescape=True))
        if genre:
            statement = statement.where(
                or_(Movie.genre == genre, Movie.genres.any(Genre.name == genre))
            )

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

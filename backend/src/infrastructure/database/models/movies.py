from sqlalchemy import Integer, String, SmallInteger, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from infrastructure.database.models.base import Base
from infrastructure.database.models.genres import Genre, movie_genres


class Movie(Base):
    __tablename__ = "movies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(120))
    genre: Mapped[str] = mapped_column(String(50))
    release_year: Mapped[int] = mapped_column(SmallInteger)
    duration_seconds: Mapped[int] = mapped_column(SmallInteger)
    description: Mapped[str] = mapped_column(Text)
    artwork: Mapped[str] = mapped_column(String(60), unique=True)

    genres: Mapped[list[Genre]] = relationship(
        secondary=movie_genres,
        order_by=Genre.name,
        lazy="raise",
        viewonly=True,
    )

    @property
    def genre_names(self) -> list[str]:
        return list(dict.fromkeys([self.genre, *(genre.name for genre in self.genres)]))

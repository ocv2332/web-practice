from sqlalchemy import Column, ForeignKey, String, Table, UniqueConstraint
from sqlalchemy.dialects.mysql import INTEGER
from sqlalchemy.orm import Mapped, mapped_column

from infrastructure.database.models.base import Base


class Genre(Base):
    __tablename__ = "genres"
    __table_args__ = (UniqueConstraint("name", name="uq_genres_name"),)

    id: Mapped[int] = mapped_column(INTEGER(unsigned=True), primary_key=True)
    name: Mapped[str] = mapped_column(String(50))


movie_genres = Table(
    "movie_genres",
    Base.metadata,
    Column(
        "movie_id",
        INTEGER(unsigned=True),
        ForeignKey("movies.id", name="fk_movie_genres_movie", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "genre_id",
        INTEGER(unsigned=True),
        ForeignKey("genres.id", name="fk_movie_genres_genre"),
        primary_key=True,
    ),
)
from sqlalchemy import Integer, String, SmallInteger, Text
from sqlalchemy.orm import Mapped, mapped_column

from infrastructure.database.models.base import Base


class Movie(Base):
    __tablename__ = "movies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(120))
    genre: Mapped[str] = mapped_column(String(50))
    release_year: Mapped[int] = mapped_column(SmallInteger)
    duration_seconds: Mapped[int] = mapped_column(SmallInteger)
    description: Mapped[str] = mapped_column(Text)
    artwork: Mapped[str] = mapped_column(String(60), unique=True)

from typing import Annotated, TypedDict

from pydantic import BaseModel, ConfigDict, Field, with_config


class MovieListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    genre: str
    release_year: int

class MovieDetail(MovieListItem):
    duration_seconds: int
    description: str
    artwork: str

MovieTitle = Annotated[str, Field(min_length=1, max_length=120)]
MovieGenre = Annotated[str, Field(min_length=1, max_length=50)]
MovieYear = Annotated[int, Field(ge=1, le=9999)]
MovieDuration = Annotated[int, Field(ge=1, le=65_535)]
MovieDescription = Annotated[str, Field(min_length=1, max_length=10_000)]
MovieArtwork = Annotated[
    str,
    Field(min_length=1, max_length=60, pattern=r"^[a-z0-9][a-z0-9_-]*$"),
]


class MovieCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: MovieTitle
    genre: MovieGenre
    release_year: MovieYear
    duration_seconds: MovieDuration
    description: MovieDescription
    artwork: MovieArtwork


@with_config(ConfigDict(extra="forbid", str_strip_whitespace=True))
class MoviePatch(TypedDict, total=False):
    title: MovieTitle
    genre: MovieGenre
    release_year: MovieYear
    duration_seconds: MovieDuration
    description: MovieDescription
    artwork: MovieArtwork

class MovieCatalogItem(MovieDetail):
    genres: list[str] = Field(validation_alias="genre_names")

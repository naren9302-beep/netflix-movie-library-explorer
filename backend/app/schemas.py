from __future__ import annotations

from pydantic import BaseModel, Field

from .domain import Movie, MovieSource


class MovieDTO(BaseModel):
    id: str
    title: str
    release_year: int | None = None
    genres: list[str] = Field(default_factory=list)
    rating: float | None = None
    source: MovieSource
    extra: dict


def movie_to_dto(m: Movie) -> MovieDTO:
    extra = m.extra if isinstance(m.extra, dict) else {}
    return MovieDTO(
        id=m.id,
        title=m.title,
        release_year=m.release_year,
        genres=list(m.genres),
        rating=m.rating,
        source=m.source,
        extra=dict(extra),
    )


class MovieCreate(BaseModel):
    title: str = Field(..., min_length=1)
    release_year: int | None = None
    genres: list[str] = Field(default_factory=list)
    rating: float | None = Field(None, ge=0, le=10)


class PaginatedMovies(BaseModel):
    items: list[MovieDTO]
    total: int
    offset: int
    limit: int


class DashboardStats(BaseModel):
    total_movie_count: int
    average_rating: float | None
    movies_with_rating: int
    manual_movie_count: int
    top_genres: list[dict]
    movies_by_year: list[dict]


class SyncResult(BaseModel):
    mode: str
    files_processed: list[str]
    titles_imported: int
    warnings: list[str]


class AuthStatus(BaseModel):
    authenticated: bool
    message: str

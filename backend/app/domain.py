from __future__ import annotations

import uuid
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator


class MovieSource(str, Enum):
    drive = "drive"
    manual = "manual"


def _flatten_genres(raw: Any) -> list[str]:
    if raw is None:
        return []
    if isinstance(raw, list):
        return [str(g).strip() for g in raw if str(g).strip()]
    s = str(raw).strip()
    if not s:
        return []
    if "," in s:
        return [p.strip() for p in s.split(",") if p.strip()]
    return [s]


def _first_number(year_val: Any) -> int | None:
    if year_val is None:
        return None
    try:
        y = int(str(year_val).strip()[:4])
        if 1800 <= y <= 2100:
            return y
    except (TypeError, ValueError):
        pass
    digits = "".join(ch for ch in str(year_val) if ch.isdigit())
    if len(digits) >= 4:
        try:
            y = int(digits[:4])
            if 1800 <= y <= 2100:
                return y
        except ValueError:
            pass
    return None


def _rating_float(val: Any) -> float | None:
    if val is None:
        return None
    try:
        r = float(val)
        if 0 <= r <= 10:
            return round(r, 2)
        if 1 <= r <= 100:
            return round(min(10.0, r / 10), 2)
    except (TypeError, ValueError):
        pass
    return None


TITLE_KEYS = ("title", "movie_title", "name", "Movie Title", "Title")
YEAR_KEYS = ("year", "release_year", "releaseYear", "Year", "ReleaseYear")
GENRE_KEYS = ("genres", "genre", "Genres", "Genre", "categories", "Categories")
RATING_KEYS = (
    "rating",
    "imdb_rating",
    "imdbRating",
    "score",
    "average_rating",
    "Rating",
)


def _get_first(d: dict[str, Any], keys: tuple[str, ...]) -> Any:
    for k in keys:
        if k in d and d[k] not in (None, "", []):
            return d[k]
    lower = {str(k).lower(): v for k, v in d.items()}
    for key in keys:
        lk = key.lower()
        if lk in lower and lower[lk] not in (None, "", []):
            return lower[lk]
    return None


class Movie(BaseModel):
    id: str
    title: str
    release_year: int | None = None
    genres: list[str] = Field(default_factory=list)
    rating: float | None = None
    source: MovieSource = MovieSource.drive
    drive_file_id: str | None = None
    extra: dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def from_raw_dict(cls, raw: dict[str, Any], source: MovieSource, drive_file_id: str | None) -> Movie | None:
        title_raw = _get_first(raw, TITLE_KEYS)
        if title_raw is None:
            return None
        title = str(title_raw).strip()
        if not title:
            return None

        year = _first_number(_get_first(raw, YEAR_KEYS))
        genres = _flatten_genres(_get_first(raw, GENRE_KEYS))
        rating = _rating_float(_get_first(raw, RATING_KEYS))

        known = set(TITLE_KEYS + YEAR_KEYS + GENRE_KEYS + RATING_KEYS)
        extras: dict[str, Any] = {}
        for k, v in raw.items():
            if k not in known and isinstance(k, str):
                extras[k] = v

        movie_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"netflix-explorer:{title}:{year}:{drive_file_id or ''}"))
        return cls(
            id=movie_id,
            title=title,
            release_year=year,
            genres=genres,
            rating=rating,
            source=source,
            drive_file_id=drive_file_id,
            extra=extras,
        )


def iter_movie_dicts(blob: Any) -> list[dict[str, Any]]:
    """Extract dict candidates from arbitrary nested JSON."""
    out: list[dict[str, Any]] = []

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            if _looks_like_movie_row(node):
                out.append(node)
                return
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(blob)
    return out


def _looks_like_movie_row(d: dict[str, Any]) -> bool:
    if _get_first(d, TITLE_KEYS) is not None:
        return True
    return False

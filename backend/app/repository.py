from __future__ import annotations

from collections import defaultdict
from threading import RLock
from typing import Iterable

from .domain import Movie, MovieSource


class InMemoryMovieRepository:
    """Thread-safe in-memory store with light indexes for filters."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._by_id: dict[str, Movie] = {}

    def clear(self) -> None:
        with self._lock:
            self._by_id.clear()

    def upsert_many(self, movies: Iterable[Movie]) -> int:
        with self._lock:
            n = 0
            for m in movies:
                self._by_id[m.id] = m
                n += 1
            return n

    def add_manual(self, movie: Movie) -> Movie:
        with self._lock:
            self._by_id[movie.id] = movie
            return movie

    def get(self, movie_id: str) -> Movie | None:
        with self._lock:
            return self._by_id.get(movie_id)

    def all_movies(self) -> list[Movie]:
        with self._lock:
            return list(self._by_id.values())

    def search_title(self, q: str) -> list[Movie]:
        qn = q.strip().lower()
        if not qn:
            return []
        with self._lock:
            return [m for m in self._by_id.values() if qn in m.title.lower()]

    def filter_movies(
        self,
        *,
        genre: str | None = None,
        min_rating: float | None = None,
        year: int | None = None,
    ) -> list[Movie]:
        genre_lower = genre.strip().lower() if genre else None
        with self._lock:
            movies = list(self._by_id.values())

        def match(m: Movie) -> bool:
            if genre_lower:
                genres = [g.lower() for g in m.genres]
                if not any(genre_lower in g or g == genre_lower for g in genres):
                    return False
            if min_rating is not None:
                if m.rating is None or m.rating < min_rating:
                    return False
            if year is not None and m.release_year != year:
                return False
            return True

        return [m for m in movies if match(m)]

    def top_by_rating(self, limit: int, offset: int) -> tuple[list[Movie], int]:
        with self._lock:
            ranked = sorted(
                self._by_id.values(),
                key=lambda x: (-(x.rating or -1), x.title.lower()),
            )
            total = len(ranked)
        chunk = ranked[offset : offset + limit]
        return chunk, total

    def stats(self) -> dict:
        with self._lock:
            movies = list(self._by_id.values())

        total = len(movies)
        rated = [m for m in movies if m.rating is not None]
        avg_rating = round(sum(m.rating for m in rated) / len(rated), 2) if rated else None

        genre_counts: defaultdict[str, int] = defaultdict(int)
        for m in movies:
            gens = m.genres or ["Uncategorized"]
            for g in gens:
                genre_counts[g] += 1

        top_genres = sorted(genre_counts.items(), key=lambda x: (-x[1], x[0]))[:5]
        top_genres_payload = [{"name": name, "count": count} for name, count in top_genres]

        by_year: defaultdict[int, list[Movie]] = defaultdict(list)
        for m in movies:
            if m.release_year is not None:
                by_year[m.release_year].append(m)

        year_summary = sorted(
            (
                {
                    "year": y,
                    "count": len(items),
                    "movie_ids": [mm.id for mm in sorted(items, key=lambda mm: mm.title.lower())],
                }
                for y, items in by_year.items()
            ),
            key=lambda row: row["year"],
            reverse=True,
        )

        manual_added = sum(1 for m in movies if m.source == MovieSource.manual)

        return {
            "total_movie_count": total,
            "average_rating": avg_rating,
            "movies_with_rating": len(rated),
            "manual_movie_count": manual_added,
            "top_genres": top_genres_payload,
            "movies_by_year": year_summary,
        }

    def reload_drive_keeps_manual(self, drive_movies: Iterable[Movie]) -> None:
        """Replace all Drive-ingested titles while preserving user-added movies."""
        with self._lock:
            kept = [m for m in self._by_id.values() if m.source == MovieSource.manual]
            self._by_id.clear()
            for m in kept:
                self._by_id[m.id] = m
            for m in drive_movies:
                self._by_id[m.id] = m

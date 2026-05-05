from __future__ import annotations

import json
from pathlib import Path

from .domain import Movie, MovieSource, iter_movie_dicts


def load_movies_from_sample_tree(root: Path) -> tuple[list[str], list[Movie], list[str]]:
    """
    Walk `root` for *.json files, parse flexible shapes, normalize to Movies.
    Returns (files_read, movies, warnings).
    """
    warnings: list[str] = []
    movies: list[Movie] = []
    seen_files: list[str] = []

    if not root.is_dir():
        warnings.append(f"Sample data directory missing: {root}")
        return seen_files, movies, warnings

    for path in sorted(root.rglob("*.json")):
        rel = str(path.relative_to(root))
        seen_files.append(rel)
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            warnings.append(f"{rel}: invalid JSON ({e})")
            continue

        for row in iter_movie_dicts(raw):
            m = Movie.from_raw_dict(row, MovieSource.drive, drive_file_id=f"sample:{rel}")
            if m is None:
                warnings.append(f"{rel}: skipped row without title")
                continue
            movies.append(m)

    return seen_files, movies, warnings

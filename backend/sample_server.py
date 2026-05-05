from __future__ import annotations

import json
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent
SAMPLE_ROOT = ROOT / "sample_data" / "google_drive_mirror"

TITLE_KEYS = ("title", "movie_title", "name", "Movie Title", "Title")
YEAR_KEYS = ("year", "release_year", "releaseYear", "Year", "ReleaseYear")
GENRE_KEYS = ("genres", "genre", "Genres", "Genre", "categories", "Categories")
RATING_KEYS = ("rating", "imdb_rating", "imdbRating", "score", "average_rating", "Rating")

movies: list[dict] = []
last_sync: dict = {}


def get_first(row: dict, keys: tuple[str, ...]):
    lowered = {str(k).lower(): v for k, v in row.items()}
    for key in keys:
        if key in row and row[key] not in (None, "", []):
            return row[key]
        if key.lower() in lowered and lowered[key.lower()] not in (None, "", []):
            return lowered[key.lower()]
    return None


def flatten_genres(raw) -> list[str]:
    if raw is None:
        return []
    if isinstance(raw, list):
        return [str(item).strip() for item in raw if str(item).strip()]
    text = str(raw).strip()
    if not text:
        return []
    return [part.strip() for part in text.split(",") if part.strip()]


def parse_year(raw):
    if raw is None:
        return None
    digits = "".join(ch for ch in str(raw) if ch.isdigit())
    if len(digits) < 4:
        return None
    year = int(digits[:4])
    return year if 1800 <= year <= 2100 else None


def parse_rating(raw):
    if raw is None:
        return None
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return None
    if 0 <= value <= 10:
        return round(value, 2)
    if 10 < value <= 100:
        return round(value / 10, 2)
    return None


def iter_rows(blob):
    if isinstance(blob, dict):
        if get_first(blob, TITLE_KEYS) is not None:
            yield blob
            return
        for value in blob.values():
            yield from iter_rows(value)
    elif isinstance(blob, list):
        for item in blob:
            yield from iter_rows(item)


def normalize(row: dict, rel: str):
    title = str(get_first(row, TITLE_KEYS) or "").strip()
    if not title:
        return None
    year = parse_year(get_first(row, YEAR_KEYS))
    mid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"netflix-explorer:{title}:{year}:sample:{rel}"))
    return {
        "id": mid,
        "title": title,
        "release_year": year,
        "genres": flatten_genres(get_first(row, GENRE_KEYS)),
        "rating": parse_rating(get_first(row, RATING_KEYS)),
        "source": "drive",
        "extra": {},
    }


def load_samples() -> None:
    global movies, last_sync
    files: list[str] = []
    loaded: list[dict] = []
    warnings: list[str] = ["USE_SAMPLE_DATA_ONLY=true - loading bundled sample Drive mirror."]
    for path in sorted(SAMPLE_ROOT.rglob("*.json")):
        rel = str(path.relative_to(SAMPLE_ROOT))
        files.append(rel)
        try:
            blob = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            warnings.append(f"{rel}: invalid JSON ({exc})")
            continue
        for row in iter_rows(blob):
            movie = normalize(row, rel)
            if movie:
                loaded.append(movie)
    movies = loaded
    last_sync = {
        "mode": "sample_data",
        "files_processed": files,
        "titles_imported": len(loaded),
        "warnings": warnings,
    }


def stats() -> dict:
    rated = [m["rating"] for m in movies if m["rating"] is not None]
    genre_counts: dict[str, int] = {}
    year_map: dict[int, list[str]] = {}
    for movie in movies:
        for genre in movie["genres"]:
            genre_counts[genre] = genre_counts.get(genre, 0) + 1
        if movie["release_year"] is not None:
            year_map.setdefault(movie["release_year"], []).append(movie["id"])
    return {
        "total_movie_count": len(movies),
        "average_rating": round(sum(rated) / len(rated), 2) if rated else None,
        "movies_with_rating": len(rated),
        "manual_movie_count": sum(1 for m in movies if m["source"] == "manual"),
        "top_genres": [
            {"name": name, "count": count}
            for name, count in sorted(genre_counts.items(), key=lambda item: (-item[1], item[0]))
        ],
        "movies_by_year": [
            {"year": year, "count": len(ids), "movie_ids": ids}
            for year, ids in sorted(year_map.items(), reverse=True)
        ],
    }


def filter_movies(query: dict[str, list[str]]) -> list[dict]:
    result = list(movies)
    if query.get("genre", [""])[0]:
        genre = query["genre"][0].lower()
        result = [m for m in result if any(g.lower() == genre for g in m["genres"])]
    if query.get("min_rating", [""])[0]:
        minimum = float(query["min_rating"][0])
        result = [m for m in result if m["rating"] is not None and m["rating"] >= minimum]
    if query.get("year", [""])[0]:
        year = int(query["year"][0])
        result = [m for m in result if m["release_year"] == year]
    return result


class Handler(BaseHTTPRequestHandler):
    def send_json(self, body, status: int = 200):
        data = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)
        path = parsed.path
        if path == "/health":
            return self.send_json({"ok": True})
        if path == "/api/auth/status":
            return self.send_json({"authenticated": False, "message": "Sample-data mode is active."})
        if path == "/api/sync/last":
            return self.send_json(last_sync)
        if path == "/api/dashboard/stats":
            return self.send_json(stats())
        if path == "/api/movies/search":
            needle = query.get("title", [""])[0].lower()
            return self.send_json([m for m in movies if needle in m["title"].lower()])
        if path == "/api/movies/filter":
            return self.send_json(filter_movies(query))
        if path == "/api/movies/top-rated":
            limit = int(query.get("limit", ["10"])[0])
            offset = int(query.get("offset", ["0"])[0])
            ranked = sorted(
                [m for m in movies if m["rating"] is not None],
                key=lambda m: m["rating"],
                reverse=True,
            )
            return self.send_json({"items": ranked[offset : offset + limit], "total": len(ranked), "offset": offset, "limit": limit})
        if path == "/api/movies":
            limit = int(query.get("limit", ["50"])[0])
            offset = int(query.get("offset", ["0"])[0])
            ids = query.get("ids", [])
            result = [m for m in movies if not ids or m["id"] in ids]
            return self.send_json({"items": result[offset : offset + limit], "total": len(result), "offset": offset, "limit": limit})
        if path.startswith("/api/movies/"):
            mid = path.rsplit("/", 1)[-1]
            for movie in movies:
                if movie["id"] == mid:
                    return self.send_json(movie)
            return self.send_json({"detail": "Movie not found"}, 404)
        return self.send_json({"detail": "Not found"}, 404)

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/bootstrap/samples":
            load_samples()
            return self.send_json(last_sync)
        if parsed.path == "/api/sync/drive":
            return self.send_json({"detail": "Google Drive sync is unavailable in sample-data mode."}, 401)
        if parsed.path == "/api/movies":
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length) or b"{}")
            movie = {
                "id": str(uuid.uuid4()),
                "title": str(body.get("title", "")).strip(),
                "release_year": body.get("release_year"),
                "genres": [str(g).strip() for g in body.get("genres", []) if str(g).strip()],
                "rating": parse_rating(body.get("rating")),
                "source": "manual",
                "extra": {"note": "Created via Movie Library Explorer UI/API"},
            }
            movies.append(movie)
            return self.send_json(movie, 201)
        return self.send_json({"detail": "Not found"}, 404)


if __name__ == "__main__":
    load_samples()
    server = ThreadingHTTPServer(("127.0.0.1", 8000), Handler)
    print("Sample backend running on http://127.0.0.1:8000", flush=True)
    server.serve_forever()

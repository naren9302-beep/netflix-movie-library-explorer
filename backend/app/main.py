from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse

from .config import settings
from .domain import Movie, MovieSource
from .repository import InMemoryMovieRepository
from .sample_loader import load_movies_from_sample_tree
from .schemas import (
    AuthStatus,
    DashboardStats,
    MovieCreate,
    MovieDTO,
    PaginatedMovies,
    SyncResult,
    movie_to_dto,
)

APP_DIR = Path(__file__).resolve().parent
BACKEND_ROOT = APP_DIR.parent
TOKEN_PATH = BACKEND_ROOT / "token.json"
SAMPLE_MIRROR = BACKEND_ROOT / "sample_data" / "google_drive_mirror"

repo = InMemoryMovieRepository()
_last_sync: SyncResult | None = None
_oauth_code_verifiers: dict[str, str] = {}


def get_drive_loader_module():
    try:
        from . import drive_loader
    except ModuleNotFoundError as e:
        if e.name and e.name.startswith("google"):
            raise RuntimeError(
                "Google Drive dependencies are not installed in this sample-data runtime."
            ) from e
        raise
    return drive_loader


def bootstrap_from_movies(files: list[str], movies: list[Movie], warnings: list[str], mode: str) -> None:
    repo.reload_drive_keeps_manual(movies)
    global _last_sync
    _last_sync = SyncResult(mode=mode, files_processed=files, titles_imported=len(movies), warnings=warnings)


def try_load_drive_or_samples() -> None:
    def load_samples_fallback(reason: str) -> None:
        msgs: list[str] = [reason]
        s_files, movies, sw = load_movies_from_sample_tree(SAMPLE_MIRROR)
        msgs.extend(sw)
        bootstrap_from_movies(s_files, movies, msgs, mode="sample_data")

    if settings.use_sample_data_only:
        load_samples_fallback("USE_SAMPLE_DATA_ONLY=true — loading bundled sample Drive mirror.")
        return

    drive_loader = get_drive_loader_module()
    creds = drive_loader.credentials_from_token_file(str(TOKEN_PATH))
    if creds is None or not getattr(creds, "valid", False):
        load_samples_fallback("No usable Google OAuth token yet — sampling bundled JSON until authenticated.")
        return

    loader = drive_loader.DriveMovieLoader(creds)
    drive_files, movies, dw = loader.sync_from_folder(settings.drive_root_folder_id)
    bootstrap_from_movies(
        [str(x) for x in drive_files],
        movies,
        list(dw),
        mode="google_drive",
    )


@asynccontextmanager
async def lifespan(_: FastAPI):
    try_load_drive_or_samples()
    yield


app = FastAPI(
    title="Netflix Movie Library Explorer API",
    version="1.0.0",
    description="Backend for importing nested JSON movies from Drive (read-only OAuth) "
    "and querying them purely in-memory.",
    lifespan=lifespan,
)

_cors_origins = [p.strip() for p in settings.cors_origins.split(",") if p.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins or ["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def propagate_errors(request: Request, call_next):
    try:
        return await call_next(request)
    except RuntimeError as e:
        msg = str(e)
        status = 400 if "OAuth" in msg or "credentials" in msg.lower() else 500
        return JSONResponse({"detail": msg}, status_code=status)


@app.get("/health")
async def health() -> dict:
    return {"ok": True}


@app.get("/api/auth/status", response_model=AuthStatus)
async def auth_status() -> AuthStatus:
    try:
        drive_loader = get_drive_loader_module()
    except RuntimeError:
        return AuthStatus(
            authenticated=False,
            message="Google Drive dependencies are not installed; sample-data mode is active.",
        )
    creds = drive_loader.credentials_from_token_file(str(TOKEN_PATH))
    if creds is not None and creds.valid:
        return AuthStatus(authenticated=True, message="Stored OAuth token looks valid.")
    if creds is not None:
        return AuthStatus(authenticated=False, message="Token present but not valid — authorize again.")
    return AuthStatus(
        authenticated=False,
        message="No token.json yet. Visit /api/auth/start after configuring GCP OAuth client variables.",
    )


@app.get("/api/auth/start")
async def auth_start() -> RedirectResponse:
    """Redirect visitors to Google's consent URL (requires client id/secret in env)."""
    flow = get_drive_loader_module().build_flow()
    authorization_url, _state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
    )
    if getattr(flow, "code_verifier", None):
        _oauth_code_verifiers[_state] = flow.code_verifier
    return RedirectResponse(authorization_url)


@app.get("/api/auth/callback")
async def auth_callback(
    code: str | None = None,
    error: str | None = None,
    state: str | None = None,
) -> RedirectResponse:
    frontend = settings.frontend_origin.rstrip("/")
    if error:
        return RedirectResponse(f"{frontend}/#/auth/error?reason={error}")
    if not code:
        raise HTTPException(status_code=400, detail="Missing authorization code")

    drive_loader = get_drive_loader_module()
    code_verifier = _oauth_code_verifiers.pop(state or "", None)
    creds = drive_loader.exchange_code_for_credentials(code, code_verifier=code_verifier)
    drive_loader.save_credentials_json(creds, str(TOKEN_PATH))

    try:
        warns: list[str] = []
        loader = drive_loader.DriveMovieLoader(creds)
        drive_files, movies, dw = loader.sync_from_folder(settings.drive_root_folder_id)
        warns.extend(dw)
        if not movies:
            warns.append(
                "Drive synced but zero movies normalized — nested JSON may omit recognizable title fields.",
            )
        bootstrap_from_movies([str(x) for x in drive_files], movies, warns, mode="google_drive")
    except Exception as e:
        return RedirectResponse(f"{frontend}/#/auth/error?reason={type(e).__name__}")

    return RedirectResponse(f"{frontend}/#/auth/success")


@app.get("/api/sync/last")
async def sync_last():
    if _last_sync is None:
        return {"detail": "No sync captured yet."}
    return _last_sync


@app.post("/api/sync/drive", response_model=SyncResult)
async def sync_drive_manual() -> SyncResult:
    drive_loader = get_drive_loader_module()
    creds = drive_loader.credentials_from_token_file(str(TOKEN_PATH))
    if creds is None or not getattr(creds, "valid", False):
        raise HTTPException(
            status_code=401,
            detail="Authenticate first via GET /api/auth/start (stores token.json beside the backend).",
        )

    loader = drive_loader.DriveMovieLoader(creds)
    drive_files, movies, dw = loader.sync_from_folder(settings.drive_root_folder_id)

    merged_warnings = list(dw)
    if not movies:
        merged_warnings.append("No movies normalized from Drive.")

    bootstrap_from_movies([str(x) for x in drive_files], movies, merged_warnings, mode="google_drive")
    assert _last_sync is not None
    return _last_sync


@app.get("/api/dashboard/stats", response_model=DashboardStats)
async def dashboard_stats():
    stats = repo.stats()
    return DashboardStats.model_validate(stats)


@app.get("/api/movies/top-rated", response_model=PaginatedMovies)
async def movies_top_rated(limit: int = Query(10, ge=1, le=500), offset: int = Query(0, ge=0)):
    items, total = repo.top_by_rating(limit=limit, offset=offset)
    return PaginatedMovies(
        items=[movie_to_dto(m) for m in items],
        total=total,
        offset=offset,
        limit=limit,
    )


@app.get("/api/movies/search", response_model=list[MovieDTO])
async def movies_search(title: str = Query(..., min_length=2)):
    return [movie_to_dto(m) for m in repo.search_title(title)]


@app.get("/api/movies/filter", response_model=list[MovieDTO])
async def movies_filter(
    genre: str | None = None,
    min_rating: float | None = Query(None, ge=0, le=10),
    year: int | None = Query(None, ge=1800, le=2100),
):
    return [movie_to_dto(m) for m in repo.filter_movies(genre=genre, min_rating=min_rating, year=year)]


@app.get("/api/movies", response_model=PaginatedMovies)
async def movies_list(
    ids: list[str] | None = Query(None),
    title: str | None = Query(None),
    genre: str | None = Query(None),
    min_rating: float | None = Query(None, ge=0, le=10),
    year: int | None = Query(None, ge=1800, le=2100),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    """
    General-purpose listing/search used by integrations:
    - `ids` retrieves known titles cheaply for UI drill downs.
    - `title` runs a simple substring lookup.
    - otherwise filters mirror GET /movies/filter semantics.
    """
    if ids:
        wanted = ids[offset : offset + limit]
        found: list[Movie] = []
        for pid in wanted:
            m = repo.get(pid)
            if m:
                found.append(m)
        return PaginatedMovies(
            items=[movie_to_dto(m) for m in found],
            total=len(ids),
            offset=offset,
            limit=limit,
        )

    if title and title.strip():
        matches = repo.search_title(title.strip())
        page = matches[offset : offset + limit]
        return PaginatedMovies(
            items=[movie_to_dto(m) for m in page],
            total=len(matches),
            offset=offset,
            limit=limit,
        )

    filtered = repo.filter_movies(genre=genre, min_rating=min_rating, year=year)
    sliced = filtered[offset : offset + limit]
    return PaginatedMovies(
        items=[movie_to_dto(m) for m in sliced],
        total=len(filtered),
        offset=offset,
        limit=limit,
    )


@app.get("/api/movies/{movie_id}", response_model=MovieDTO)
async def movie_detail(movie_id: str):
    m = repo.get(movie_id)
    if not m:
        raise HTTPException(status_code=404, detail="Movie not found")
    return movie_to_dto(m)


@app.post("/api/movies", response_model=MovieDTO, status_code=201)
async def create_movie(body: MovieCreate):
    gens = [g.strip() for g in body.genres if g.strip()]
    mid = str(uuid.uuid4())
    rating = round(body.rating, 2) if body.rating is not None else None
    manual = Movie(
        id=mid,
        title=body.title.strip(),
        release_year=body.release_year,
        genres=gens,
        rating=rating,
        source=MovieSource.manual,
        drive_file_id=None,
        extra={"note": "Created via Movie Library Explorer UI/API"},
    )
    repo.add_manual(manual)
    return movie_to_dto(manual)


@app.post("/api/bootstrap/samples", response_model=SyncResult)
async def bootstrap_samples(force: bool = Query(False)):
    """
    Convenience endpoint for demos if Drive data is unreachable.
    Passing force=true rewires the in-memory datastore with bundle.json samples again.
    """
    if force or settings.use_sample_data_only:
        s_files, movies, sw = load_movies_from_sample_tree(SAMPLE_MIRROR)
        bootstrap_from_movies(s_files, movies, sw, mode="sample_data")
        assert _last_sync is not None
        return _last_sync
    raise HTTPException(
        status_code=409,
        detail="Refusing to wipe live Drive import unless forced or USE_SAMPLE_DATA_ONLY=true.",
    )

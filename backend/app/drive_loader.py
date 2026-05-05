from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

from .config import settings
from .domain import Movie, MovieSource, iter_movie_dicts


MIME_FOLDER = "application/vnd.google-apps.folder"


def build_flow(code_verifier: str | None = None) -> Flow:
    if not settings.google_client_id or not settings.google_client_secret:
        raise RuntimeError("GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET must be set for Google auth.")
    client_config: dict[str, Any] = {
        "web": {
            "client_id": settings.google_client_id,
            "client_secret": settings.google_client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [settings.google_redirect_uri],
        }
    }
    kwargs: dict[str, Any] = {
        "redirect_uri": settings.google_redirect_uri,
    }
    if code_verifier:
        # Google now enables PKCE for OAuth clients. The verifier generated when
        # login starts must be reused when the callback exchanges the code.
        kwargs["code_verifier"] = code_verifier
        kwargs["autogenerate_code_verifier"] = False

    return Flow.from_client_config(
        client_config,
        scopes=list(settings.scopes),
        **kwargs,
    )


def credentials_from_token_file(path: str) -> Credentials | None:
    p = Path(path)
    if not p.is_file():
        return None
    try:
        creds = Credentials.from_authorized_user_file(str(p), list(settings.scopes))
    except (OSError, ValueError):
        return None
    if creds and creds.valid:
        return creds
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        p.write_text(creds.to_json(), encoding="utf-8")
        return creds
    return creds


def save_credentials_json(creds: Credentials, path: str) -> None:
    Path(path).write_text(creds.to_json(), encoding="utf-8")


def exchange_code_for_credentials(code: str, code_verifier: str | None = None) -> Credentials:
    flow = build_flow(code_verifier=code_verifier)
    flow.fetch_token(code=code)
    return flow.credentials


class DriveMovieLoader:
    def __init__(self, creds: Credentials) -> None:
        self.service = build("drive", "v3", credentials=creds, cache_discovery=False)

    def sync_from_folder(self, folder_id: str) -> tuple[list[str], list[Movie], list[str]]:
        warnings: list[str] = []
        movies: list[Movie] = []
        touched_files: list[str] = []

        def recurse(fid: str) -> None:
            page_token = None
            query = f"'{fid}' in parents and trashed = false"
            while True:
                try:
                    res = (
                        self.service.files()
                        .list(
                            q=query,
                            spaces="drive",
                            fields="nextPageToken, files(id, name, mimeType)",
                            pageToken=page_token,
                            supportsAllDrives=True,
                            includeItemsFromAllDrives=True,
                        )
                        .execute()
                    )
                except Exception as e:
                    warnings.append(f"Drive list failed for folder {fid}: {e}")
                    return

                for f in res.get("files", []):
                    mid = f["id"]
                    name = f.get("name", "")
                    mime = f.get("mimeType", "")
                    if mime == MIME_FOLDER:
                        recurse(mid)
                        continue

                    dl_name = name.lower()
                    if not (mime == "application/json" or dl_name.endswith(".json")):
                        continue

                    try:
                        text = self._download_utf8(mid)
                    except Exception as e:
                        warnings.append(f"{name} ({mid}): download failed: {e}")
                        continue

                    touched_files.append(f"{mid}:{name}")
                    try:
                        raw = json.loads(text)
                    except json.JSONDecodeError as e:
                        warnings.append(f"{name}: invalid JSON ({e})")
                        continue

                    for row in iter_movie_dicts(raw):
                        m = Movie.from_raw_dict(row, MovieSource.drive, drive_file_id=mid)
                        if m is None:
                            warnings.append(f"{name}: skipped row without recognizable title")
                            continue
                        movies.append(m)

                page_token = res.get("nextPageToken")
                if not page_token:
                    break

        recurse(folder_id)
        return touched_files, movies, warnings

    def _download_utf8(self, file_id: str) -> str:
        metadata = (
            self.service.files()
            .get(fileId=file_id, supportsAllDrives=True)
            .execute()
        )
        mime = metadata.get("mimeType", "")
        if mime.startswith("application/vnd.google-apps"):
            name = metadata.get("name", file_id)
            raise ValueError(f"Google Workspace native file '{name}' is not downloadable as JSON.")

        req = (
            self.service.files()
            .get_media(fileId=file_id)
        )
        buf = io.BytesIO()
        downloader = MediaIoBaseDownload(buf, req)
        done = False
        while not done:
            _, done = downloader.next_chunk()
        return buf.getvalue().decode("utf-8")

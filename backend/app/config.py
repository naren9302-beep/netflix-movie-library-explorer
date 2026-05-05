from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application configuration (env overrides)."""

    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:8000/api/auth/callback"
    drive_root_folder_id: str = "1Z-Bqt69UgrGkwo0ArjHaNrA7uUmUm2r6"

    #: When True, skips Google Drive and loads nested JSON under sample_data/.
    use_sample_data_only: bool = False

    frontend_origin: str = "http://localhost:5173"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    token_file: str = "token.json"

    scopes: tuple[str, ...] = (
        "https://www.googleapis.com/auth/drive.readonly",
    )

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


settings = Settings()

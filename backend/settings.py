from __future__ import annotations

from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://relay:relay@localhost:5432/relay"
    auto_create_db: bool = False

    discord_bot_token: Optional[str] = None
    discord_api_base_url: str = "https://discord.com/api/v10"

    discord_oauth_client_id: Optional[str] = None
    discord_oauth_client_secret: Optional[str] = None
    discord_oauth_redirect_uri: Optional[str] = None
    auth_session_secret: str = "dev-change-me"

    cors_allowed_origins: str = "http://127.0.0.1:3000,http://localhost:3000"

    frontend_base_url: str = "http://127.0.0.1:3000"
    post_login_redirect_url: str = "http://127.0.0.1:3000/orgs"

    discord_worker_enabled: bool = True
    discord_worker_poll_seconds: float = 2.0
    discord_worker_max_attempts: int = 10
    discord_worker_processing_timeout_seconds: float = 120.0
    discord_worker_job_timeout_seconds: float = 30.0


settings = Settings()

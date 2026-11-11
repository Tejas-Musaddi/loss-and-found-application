"""
Application settings loaded from environment variables.
"""

from pydantic_settings import BaseSettings
from pydantic import Field
from functools import lru_cache
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
_ROOT_DIR = _BACKEND_DIR.parent
_env_files = [
    _BACKEND_DIR / ".env",
    _ROOT_DIR / ".env",
    Path(".env"),
]
_env_file = next((str(p) for p in _env_files if p.exists()), ".env")


class Settings(BaseSettings):
    """Application configuration — values come from .env file or environment."""

    # Application
    app_name: str = Field(default="Lost & Found Management System")
    app_env: str = Field(default="development")
    debug: bool = Field(default=False)

    # Supabase
    supabase_url: str = Field(..., description="Supabase project URL")
    supabase_anon_key: str = Field(..., description="Supabase anon/public key")
    supabase_service_role_key: str = Field(
        ..., description="Supabase service role key (server-side only)"
    )

    # CORS
    cors_origins: str = Field(
        default="http://localhost:3000,http://127.0.0.1:3000,http://localhost:5500,http://127.0.0.1:5500,http://localhost:8000,http://127.0.0.1:8000",
        description="Comma-separated allowed origins",
    )

    # Gemini (Phase 9)
    gemini_api_key: str = Field(default="", description="Google Gemini API key")

    @property
    def cors_origin_list(self) -> list[str]:
        """Parse comma-separated CORS origins into a list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    model_config = {
        "env_file": _env_file,
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
    }


@lru_cache()
def get_settings() -> Settings:
    """Cached settings singleton. Call this to access configuration."""
    return Settings()

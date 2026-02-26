"""Application configuration from environment."""
import os
from functools import lru_cache
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment."""

    # App
    app_name: str = "AI Landscape Lighting Designer"
    debug: bool = False

    # Database (SQLite works without PostgreSQL; use postgresql+asyncpg://... for production)
    database_url: str = "sqlite+aiosqlite:///./lighting.db"

    # S3 / Storage (local fallback: ./uploads)
    s3_bucket: Optional[str] = os.getenv("S3_BUCKET")
    s3_region: Optional[str] = os.getenv("AWS_REGION", "us-east-1")
    s3_access_key: Optional[str] = os.getenv("AWS_ACCESS_KEY_ID")
    s3_secret_key: Optional[str] = os.getenv("AWS_SECRET_ACCESS_KEY")
    use_local_storage: bool = True  # Set False when S3 is configured
    upload_dir: str = "uploads"

    # OpenAI (for explanation generation)
    openai_api_key: Optional[str] = os.getenv("OPENAI_API_KEY")

    # Cost defaults (configurable)
    installation_cost_per_fixture: float = 75.0
    wiring_cost_per_meter: float = 15.0

    # Optional AI: SAM 2 for precise masks, SD Inpainting for realistic preview
    use_sam2: bool = Field(False, validation_alias="USE_SAM2")
    use_inpainting: bool = Field(False, validation_alias="USE_INPAINTING")

    class Config:
        env_file = ".env"
        extra = "ignore"
        env_file_encoding = "utf-8"
        # Accept both env and .env file; alias makes USE_SAM2 / USE_INPAINTING explicit
        populate_by_name = True


@lru_cache
def get_settings() -> Settings:
    return Settings()

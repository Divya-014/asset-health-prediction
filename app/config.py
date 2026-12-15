import os
from functools import lru_cache

from dotenv import load_dotenv


load_dotenv()


class Settings:
    """Small settings object that reads all configuration from environment variables."""

    def __init__(self) -> None:
        self.app_name = os.getenv("APP_NAME", "AI Asset Health Prediction")
        self.database_url = os.getenv("DATABASE_URL", "sqlite:///./asset_health.db")
        self.jwt_secret = os.getenv("JWT_SECRET", "change-this-secret-in-production")
        self.jwt_algorithm = os.getenv("JWT_ALGORITHM", "HS256")
        self.access_token_minutes = int(os.getenv("ACCESS_TOKEN_MINUTES", "60"))
        self.stale_reading_hours = int(os.getenv("STALE_READING_HOURS", "24"))
        self.llm_api_key = os.getenv("LLM_API_KEY")
        self.gemini_model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")


@lru_cache
def get_settings() -> Settings:
    return Settings()

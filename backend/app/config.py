from pathlib import Path

from pydantic_settings import BaseSettings

# Project root: backend/app/config.py -> parents[2]
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATASET = PROJECT_ROOT / "data" / "email-data-advanced.json"


class Settings(BaseSettings):
    database_url: str = "sqlite+aiosqlite:///./crm_intelligence.db"
    dataset_path: str = str(DEFAULT_DATASET)
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    use_mock_llm: bool = True
    stream_emails_per_sec: float = 1.0
    max_body_chars: int = 10000
    low_confidence_threshold: float = 0.70
    sentiment_window_days: int = 30
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()

"""Application configuration using Pydantic Settings (100% offline local-first)."""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    app_name: str = "SCHEDULYX X"
    app_version: str = "0.1.0"
    app_env: str = "local"
    offline_mode: bool = True

    # SQLite default for zero-config hackathon execution; PostgreSQL-ready via DATABASE_URL.
    database_url: str = f"sqlite:///{(ROOT_DIR / 'backend' / 'schedulyx.db').as_posix()}"

    # CP-SAT optimization defaults
    solver_time_limit_seconds: float = 6.0
    default_max_teaching_days: int = 2
    far_commute_earliest_start: str = "09:30"
    far_commute_latest_end: str = "15:30"

    # Paths
    data_dir: Path = ROOT_DIR / "data" / "synthetic_faculty"
    regulations_dir: Path = ROOT_DIR / "data" / "regulations"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()

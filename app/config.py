from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.constants import APP_NAME


class Settings(BaseSettings):
    openai_api_key: str = ""
    database_url: str = "sqlite:///./knowledge_base.db"
    app_name: str = APP_NAME
    debug: bool = True
    upload_dir: Path = Path("uploads")
    vector_store_dir: Path = Path("vector_store")
    log_dir: Path = Path("logs")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("debug", mode="before")
    @classmethod
    def parse_debug(cls, value: object) -> bool:
        if isinstance(value, bool):
            return value

        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in {"1", "true", "yes", "on"}:
                return True
            if normalized in {"0", "false", "no", "off", "prod", "production", "release"}:
                return False

        return True

    @property
    def log_file(self) -> Path:
        return self.log_dir / "app.log"


@lru_cache
def get_settings() -> Settings:
    return Settings()

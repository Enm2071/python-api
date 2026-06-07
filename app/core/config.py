from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Salesforce Concept CRUD API"
    app_version: str = "0.1.0"
    database_url: str = "sqlite+aiosqlite:///./demo.db"
    api_keys: str = (
        "demo-admin-token:admin,demo-sales-token:sales,"
        "demo-read-token:readonly,demo-sync-token:integration"
    )
    rate_limit_requests: int = 120
    rate_limit_window_seconds: int = 60
    auth_failure_limit: int = 5
    auth_failure_window_seconds: int = 300
    max_request_bytes: int = 1_000_000

    model_config = SettingsConfigDict(extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()

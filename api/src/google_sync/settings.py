from functools import lru_cache

from pydantic_settings import SettingsConfigDict

from src.core.env import EnvSettings


class GoogleSyncSettings(EnvSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = ""
    meelu_google_sync_disabled: str = "0"
    meelu_google_sync_every_hours: float = 24
    meelu_google_sync_tick_seconds: float = 1800
    meelu_google_sync_poll_seconds: float = 5
    meelu_google_sync_first_poll_seconds: float = 60


@lru_cache
def google_sync_settings() -> GoogleSyncSettings:
    return GoogleSyncSettings()

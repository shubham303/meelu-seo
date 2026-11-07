from functools import lru_cache

from pydantic_settings import SettingsConfigDict

from src.core.env import EnvSettings


class CrawlerSettings(EnvSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = ""
    meelu_crawl_disabled: str = "0"
    meelu_crawl_max_pages: int = 10_000
    meelu_crawl_every_hours: float = 24
    meelu_crawl_skip_recent_hours: float = 12
    meelu_crawl_schedule_tick_seconds: float = 1800
    meelu_crawl_poll_seconds: float = 5
    meelu_crawl_parallel_sites: int = 2
    meelu_crawl_heartbeat_seconds: float = 20
    meelu_crawl_request_timeout_seconds: float = 30
    meelu_crawl_image_probe_budget: int = 3000
    meelu_crawl_allow_private: str = "0"
    meelu_crawl_browser: str = "1"
    meelu_render_sample: int = 50


@lru_cache
def crawler_settings() -> CrawlerSettings:
    return CrawlerSettings()

"""Runtime settings. Every value comes from the environment; nothing secret has a real default."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="TURAQ_", env_file=None)

    env: str = "local"
    database_url: str = "postgresql+psycopg://turaq:turaq-local@localhost:55432/turaq"
    jwt_secret: str = "change-me-local-only"  # noqa: S105  local default, overridden in every deployed env
    jwt_ttl_minutes: int = 60 * 24
    cors_origins: str = "http://localhost:5173"
    # External APIs
    nominatim_url: str = "https://nominatim.openstreetmap.org"
    overpass_url: str = "https://overpass-api.de/api"
    telegram_api_url: str = "https://api.telegram.org"
    telegram_bot_token: str = ""
    telegram_webhook_secret: str = ""
    http_user_agent: str = (
        "turaq-course-project/0.1 (+https://github.com/saym05/ai-native-production-engineering)"
    )
    external_apis_enabled: bool = True
    # Funnel events accepted per minute and per process (the endpoint is anonymous)
    funnel_events_per_minute: int = 600
    # Telemetry
    otel_enabled: bool = False
    otel_endpoint: str = "http://localhost:4318"
    service_name: str = "turaq-api"


@lru_cache
def get_settings() -> Settings:
    return Settings()

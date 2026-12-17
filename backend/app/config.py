"""Runtime settings. Every value comes from the environment; nothing secret has a real default."""

import os
from functools import lru_cache
from typing import Any, Literal, Self

from pydantic import model_validator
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
    # Google sign-in; off until both are set. public_url is where the browser reaches the app.
    google_client_id: str = ""
    google_client_secret: str = ""
    google_auth_url: str = "https://accounts.google.com/o/oauth2/v2/auth"
    google_token_url: str = "https://oauth2.googleapis.com/token"  # noqa: S105  a URL
    google_keys_url: str = "https://www.googleapis.com/oauth2/v3/certs"
    public_url: str = "http://localhost:5173"
    external_apis_enabled: bool = True
    # Outgoing mail (password recovery); off until a server is named. Any SMTP provider works.
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_security: Literal["starttls", "tls", "none"] = "starttls"
    smtp_username: str = ""
    smtp_password: str = ""
    mail_from: str = "Turaq <no-reply@turaq.invalid>"
    password_reset_minutes: int = 30
    # Whether the made-up demonstration catalogue is shown. Unset: shown on a developer machine
    # (local, compose) and hidden everywhere else, so real listings never sit beside invented ones.
    demo_catalogue: bool | None = None
    # Rental advisor (OpenAI); off until a key is set. Every question costs money, hence the caps.
    openai_api_key: str = ""
    openai_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-6-luna"
    ai_enabled: bool = True
    advisor_questions_per_user_hour: int = 10
    advisor_questions_per_hour: int = 100
    # Daily spending ceiling per process, estimated from the token counts the provider reports.
    # The prices are gpt-6-luna's standard rates on 2026-12-17; change them with the model.
    advisor_daily_usd: float = 0.50
    openai_input_usd_per_mtok: float = 0.10
    openai_output_usd_per_mtok: float = 0.50
    # Funnel events accepted per minute and per process (the endpoint is anonymous)
    funnel_events_per_minute: int = 600
    # Database pool per process, and how many requests may use it at once. The difference is
    # spare for background notification delivery and the readiness probe.
    db_pool_size: int = 10
    db_max_overflow: int = 20
    max_in_flight: int = 24
    admission_wait_seconds: float = 10.0
    worker_poll_seconds: float = 5.0
    # Telemetry
    otel_enabled: bool = False
    otel_endpoint: str = "http://localhost:4318"
    service_name: str = "turaq-api"

    @model_validator(mode="before")
    @classmethod
    def accept_conventional_ai_names(cls, data: Any) -> Any:
        """OPENAI_API_KEY, OPENAI_MODEL and AI_ENABLED work too; a non-empty TURAQ_ name wins."""
        if isinstance(data, dict):
            for field, name in (
                ("openai_api_key", "OPENAI_API_KEY"),
                ("openai_model", "OPENAI_MODEL"),
                ("ai_enabled", "AI_ENABLED"),
            ):
                if data.get(field) in (None, ""):
                    data.pop(field, None)
                    if value := os.environ.get(name):
                        data[field] = value
        return data

    @property
    def demo_visible(self) -> bool:
        if self.demo_catalogue is not None:
            return self.demo_catalogue
        return self.env in ("local", "compose")

    @model_validator(mode="after")
    def refuse_public_secret(self) -> Self:
        """The default secret is in the public repository; only a developer machine may use it."""
        if self.env not in ("local", "compose") and self.jwt_secret == "change-me-local-only":  # noqa: S105
            raise ValueError("TURAQ_JWT_SECRET must be set outside local and compose")
        return self


def mail_problems(s: Settings) -> list[str]:
    """What stops a password-reset mail from reaching a real inbox. Empty when nothing does."""
    problems: list[str] = []
    if not s.smtp_host:
        problems.append("TURAQ_SMTP_HOST is not set: no mail leaves the server")
    elif s.smtp_host in ("mailpit", "localhost", "127.0.0.1"):
        problems.append(f"TURAQ_SMTP_HOST={s.smtp_host} is a local test inbox, not a mail provider")
    sender = s.mail_from.rpartition("<")[2].rstrip(">").strip()
    if "@" not in sender or sender.endswith((".invalid", ".example", ".test", ".localhost")):
        problems.append("TURAQ_MAIL_FROM is not a real sender address on a domain you control")
    if s.smtp_security == "none" and s.smtp_host not in ("", "mailpit", "localhost", "127.0.0.1"):
        problems.append("TURAQ_SMTP_SECURITY=none sends the password in the clear")
    host = s.public_url.split("://", 1)[-1].split("/", 1)[0].split(":", 1)[0]
    if not s.public_url.startswith("https://") or host in ("localhost", "127.0.0.1"):
        problems.append("TURAQ_PUBLIC_URL must be the public https address, or links point nowhere")
    return problems


@lru_cache
def get_settings() -> Settings:
    return Settings()

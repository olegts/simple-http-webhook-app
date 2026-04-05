"""Application configuration loaded from environment variables.

Uses pydantic-settings so any field can be overridden via env var.
Import the singleton `settings` everywhere — never instantiate Settings directly.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """App-wide configuration. Override via environment variables."""

    app_host: str = "0.0.0.0"
    app_port: int = 8000
    # Base URL used when constructing webhook URLs in responses
    base_url: str = "http://localhost:8000"
    log_level: str = "INFO"

    model_config = {"env_file": ".env"}


# Singleton — import this in all modules that need config
settings = Settings()

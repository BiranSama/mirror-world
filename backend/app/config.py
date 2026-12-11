"""
Mirror World - Configuration Management
"""

from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict
from typing import Literal


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)

    # Application
    app_env: str = "development"
    debug: bool = True
    log_level: str = "INFO"

    # Database
    database_url: str = "sqlite+aiosqlite:///./mirror_world.db"

    # LLM APIs
    minimax_api_key: str = ""
    minimax_group_id: str = ""
    kimi_api_key: str = ""
    anthropic_api_key: str = ""  # Future support
    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = ""

    # LLM Provider
    default_llm_provider: Literal[
        "minimax",
        "kimi",
        "anthropic",
        "fake",
        "local",
        "openai_compatible",
    ] = "kimi"

    # Cost Control
    daily_cost_limit_cny: float = 10.0
    monthly_cost_limit_cny: float = 300.0

    # Server
    host: str = "0.0.0.0"
    port: int = 8000


# Global settings instance
settings = Settings()

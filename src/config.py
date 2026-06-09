"""Application configuration loaded from environment variables."""
from functools import lru_cache
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Database
    database_url: str = "postgresql://mrp_user:mrp_password@localhost:5432/model_risk_db"

    # Azure OpenAI
    azure_openai_endpoint: Optional[str] = None
    azure_openai_api_key: Optional[str] = None
    azure_openai_api_version: str = "2024-02-01"
    azure_openai_deployment: str = "gpt-4"

    # App
    app_env: str = "development"
    secret_key: str = "change-this-secret"
    log_level: str = "INFO"

    # File storage
    upload_dir: str = "./uploads"
    max_upload_size_mb: int = 50

    # RBAC
    default_admin_user: str = "admin"
    default_admin_password: str = "admin"

    # Azure AI Search (optional)
    azure_search_endpoint: Optional[str] = None
    azure_search_api_key: Optional[str] = None
    azure_search_index_name: Optional[str] = None

    @property
    def ai_enabled(self) -> bool:
        return bool(self.azure_openai_endpoint and self.azure_openai_api_key)

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

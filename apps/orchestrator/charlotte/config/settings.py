from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import yaml
from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(Path(__file__).resolve().parents[4] / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = Field(alias="DATABASE_URL")
    redis_url: str = Field(alias="REDIS_URL")
    openrouter_api_key: str = Field(default="", alias="OPENROUTER_API_KEY")
    openrouter_base_url: str = Field(alias="OPENROUTER_BASE_URL")
    openrouter_default_model: str = Field(alias="OPENROUTER_DEFAULT_MODEL")
    github_token: str = Field(default="", alias="GITHUB_TOKEN")
    github_base_url: str = Field(default="https://api.github.com", alias="GITHUB_BASE_URL")
    langsmith_enabled: bool = Field(default=False, alias="LANGSMITH_ENABLED")
    langsmith_api_key: str = Field(default="", alias="LANGSMITH_API_KEY")
    second_brain_enabled: bool = Field(default=True, alias="SECOND_BRAIN_ENABLED")
    second_brain_store_path: str = Field(alias="SECOND_BRAIN_STORE_PATH")
    sandbox_provider: str = Field(alias="SANDBOX_PROVIDER")
    sandbox_root: str = Field(alias="SANDBOX_ROOT")
    enable_internal_control_api: bool = Field(default=False, alias="ENABLE_INTERNAL_CONTROL_API")
    log_level: str = Field(default="debug", alias="LOG_LEVEL")
    environment: str = Field(default="development", alias="ENVIRONMENT")

    @computed_field
    @property
    def repo_root(self) -> Path:
        return Path(__file__).resolve().parents[4]

    @computed_field
    @property
    def apps_root(self) -> Path:
        return self.repo_root / "apps"

    @computed_field
    @property
    def config_root(self) -> Path:
        return self.repo_root / "packages" / "config"

    @computed_field
    @property
    def prompts_root(self) -> Path:
        return self.repo_root / "packages" / "prompts"

    @computed_field
    @property
    def second_brain_path(self) -> Path:
        return (self.repo_root / self.second_brain_store_path).resolve()

    @computed_field
    @property
    def sandbox_root_path(self) -> Path:
        return (self.repo_root / self.sandbox_root).resolve()

    def config_path(self, file_name: str) -> Path:
        return self.config_root / file_name

    @computed_field
    @property
    def sqlalchemy_database_url(self) -> str:
        return self._normalize_database_url(add_sqlalchemy_driver=True)

    @computed_field
    @property
    def psycopg_database_url(self) -> str:
        return self._normalize_database_url(add_sqlalchemy_driver=False)

    def load_yaml(self, file_name: str) -> dict[str, Any]:
        with self.config_path(file_name).open("r", encoding="utf-8") as handle:
            return yaml.safe_load(handle) or {}

    @property
    def models_config(self) -> dict[str, Any]:
        return self.load_yaml("models.yaml")

    @property
    def agents_config(self) -> dict[str, Any]:
        return self.load_yaml("agents.yaml")

    @property
    def capabilities_config(self) -> dict[str, Any]:
        return self.load_yaml("capabilities.yaml")

    @property
    def goals_config(self) -> dict[str, Any]:
        return self.load_yaml("goals.yaml")

    @property
    def triggers_config(self) -> dict[str, Any]:
        return self.load_yaml("triggers.yaml")

    @property
    def sandbox_config(self) -> dict[str, Any]:
        return self.load_yaml("sandbox.yaml")

    @property
    def observability_config(self) -> dict[str, Any]:
        return self.load_yaml("observability.yaml")

    @property
    def autonomy_config(self) -> dict[str, Any]:
        return self.load_yaml("autonomy.yaml")

    @property
    def dashboard_config(self) -> dict[str, Any]:
        return self.load_yaml("dashboard.yaml")

    def require_openrouter_api_key(self) -> None:
        if not self.openrouter_api_key.strip():
            raise RuntimeError("OPENROUTER_API_KEY is required for live OpenRouter calls.")

    def _normalize_database_url(self, *, add_sqlalchemy_driver: bool) -> str:
        if not self.database_url.startswith("postgresql"):
            return self.database_url

        parsed = urlparse(self.database_url)
        query = dict(parse_qsl(parsed.query, keep_blank_values=True))
        query.pop("schema", None)
        scheme = parsed.scheme
        if add_sqlalchemy_driver and scheme == "postgresql":
            scheme = "postgresql+psycopg"

        return urlunparse(
            (
                scheme,
                parsed.netloc,
                parsed.path,
                parsed.params,
                urlencode(query),
                parsed.fragment,
            )
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

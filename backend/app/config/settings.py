from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]
BACKEND_ROOT = REPO_ROOT / "backend"
DATA_ROOT = REPO_ROOT / "data"

BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
EMBEDDING_DIMENSIONS = 384


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env",
        extra="ignore",
    )

    database_url: str
    ollama_base_url: str = "http://127.0.0.1:11434/v1"
    ollama_model: str = "qwen2.5:14b"
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    ollama_timeout_seconds: float = 180.0
    include_fixture_data: bool = False
    tavily_api_key: str = ""
    company_search_domains: str = "insidefpv.com"
    cors_origins: str = "http://localhost:5173"
    session_ttl_hours: int = 168
    max_message_chars: int = 4000
    app_env: str = "local"

    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    def company_domains(self) -> list[str]:
        return [domain.strip() for domain in self.company_search_domains.split(",") if domain.strip()]

    def visible_approval_statuses(self) -> list[str]:
        statuses = ["approved"]
        if self.include_fixture_data:
            statuses.append("fixture")
        return statuses


def load_settings() -> Settings:
    return Settings()

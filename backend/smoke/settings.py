from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = REPO_ROOT / "backend"

BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
EXPECTED_SOURCE_NAME = "aether_scout_s1.md"
FACT_QUESTION = "What is the endurance of the Aether Scout S1?"
EXPECTED_FACT = "42"
MISSING_QUESTION = "What is the warranty period of the Aether Scout S1?"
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


def load_settings() -> Settings:
    return Settings()

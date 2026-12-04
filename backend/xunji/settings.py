from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Process configuration. Environment variables use the XUNJI_ prefix."""

    model_config = SettingsConfigDict(
        env_prefix="XUNJI_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    host: str = "0.0.0.0"
    port: int = 8741
    max_steps: int = 24
    model_timeout_seconds: float = 120
    openai_base_url: str = "http://127.0.0.1:11434/v1"
    openai_api_key: str = "ollama"
    openai_model: str = "qwen2.5:7b"

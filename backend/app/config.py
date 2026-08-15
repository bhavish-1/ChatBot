import os

# Central place for every env-driven setting; nothing else in the app should call os.getenv directly.


class Settings:
    database_url: str = os.getenv("DATABASE_URL", "postgresql://user:pass@localhost:5432/chatbot")
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379")

    secret_key: str = os.getenv("SECRET_KEY", "dev-secret-change-me")
    jwt_algorithm: str = "HS256"
    jwt_expiry_hours: int = 24

    llm_provider: str = os.getenv("LLM_PROVIDER", "ollama")
    llm_model: str = os.getenv("LLM_MODEL", "gemma3:4b")
    ollama_url: str = os.getenv("OLLAMA_URL", "http://localhost:11434")
    anthropic_api_key: str | None = os.getenv("ANTHROPIC_API_KEY")
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY")

    chat_lock_ttl_seconds: int = 300

    default_system_prompt: str = "You are a helpful, friendly assistant."

    cors_origins: list[str] = os.getenv("CORS_ORIGINS", "http://localhost:8501").split(",")


settings = Settings()

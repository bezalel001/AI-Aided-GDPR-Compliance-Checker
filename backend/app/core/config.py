from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AI-Aided GDPR Transparency Checker API"
    app_version: str = "0.1.0"
    environment: str = "local"
    api_prefix: str = "/api/v1"
    requirements_csv_path: str = "data/gdpr_requirements.csv"
    database_url: str = (
        "postgresql+psycopg://compliance_checker:compliance_checker@localhost:5432/"
        "compliance_checker"
    )
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "gemma2:2b"
    ollama_timeout_seconds: float = 300.0
    judge_prompt_version: str = "judge_v1"
    embedding_backend: str = "sentence_transformers"
    sentence_transformer_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    sentence_transformer_local_files_only: bool = False
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="COMPLIANCE_CHECKER_",
    )


settings = Settings()

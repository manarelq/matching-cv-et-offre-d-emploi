"""Configuration centralisée (variables d'environnement / fichier .env)."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Agentic Recruitment"
    database_url: str = "sqlite:///./recruitment.db"
    secret_key: str = "change-me"
    access_token_expire_minutes: int = 480
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # URL publique du frontend (utilisée dans les liens des emails, ex. choix de la date d'entretien)
    frontend_url: str = "http://localhost:5173"

    # Fichiers
    upload_dir: str = "./uploads"
    max_upload_mb: int = 5
    ocr_enabled: bool = False  # nécessite pytesseract + Tesseract

    # Compte administrateur créé au démarrage
    admin_email: str = "admin@recruitment.local"
    admin_password: str = "Admin12345!"
    admin_first_name: str = "Admin"
    admin_last_name: str = "Recruteur"

    # LLM : "mock" (heuristiques, sans clé) | "anthropic" | "ollama"
    llm_provider: str = "mock"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-5-5"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1"
    llm_timeout_seconds: int = 90
    # Confidentialité : par défaut, diplôme et CIN ne sont JAMAIS envoyés à un LLM externe
    llm_send_identity_documents: bool = False

    # Emails : si smtp_host est vide, les emails sont simulés (logs)
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_use_tls: bool = True
    smtp_from: str = "no-reply@agentic-recruitment.local"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

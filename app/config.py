from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_SECRET_KEY = "change-me"


class Settings(BaseSettings):
    # Read variables from the environment first, then from a local .env file.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./tasky.db"
    secret_key: str = DEFAULT_SECRET_KEY
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    google_client_id: str = ""
    # Comma-separated list of allowed frontend origins, e.g.
    # "https://task-hive-frontend-seven.vercel.app,http://localhost:5173".
    # "*" allows any origin (fine for token-based auth, but restrict it in production).
    cors_origins: str = "*"

    @field_validator("database_url")
    @classmethod
    def _use_psycopg_driver(cls, value: str) -> str:
        """Hosting platforms hand out postgres:// or postgresql:// URLs.

        This project uses the psycopg (v3) driver, so rewrite them to
        postgresql+psycopg:// instead of requiring a manual edit.
        """
        value = value.strip()
        if value.startswith("postgres://"):
            value = "postgresql://" + value[len("postgres://"):]
        if value.startswith("postgresql://"):
            value = "postgresql+psycopg://" + value[len("postgresql://"):]
        return value

    @model_validator(mode="after")
    def _require_real_secret_for_real_database(self):
        if not self.database_url.startswith("sqlite") and self.secret_key == DEFAULT_SECRET_KEY:
            raise ValueError(
                "SECRET_KEY is not set. Set it to a long random value "
                "(for example: python -c \"import secrets; print(secrets.token_hex(32))\") "
                "before running against PostgreSQL."
            )
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        origins = [o.strip().rstrip("/") for o in self.cors_origins.split(",") if o.strip()]
        return origins or ["*"]


settings = Settings()

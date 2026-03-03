import os
from pathlib import Path
from pydantic_settings import BaseSettings
from typing import Optional

# Obtener la ruta raíz del proyecto
BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = (
        "postgresql+asyncpg://postgres:adminp@localhost:5432/billing_system_v3"
    )

    # Application
    APP_ENV: str = "development"
    APP_NAME: str = "Server Billing System"
    LOG_LEVEL: str = "INFO"

    # Domain
    DOMAIN: str = "localhost"
    USE_SSL: bool = False

    # Security
    SECRET_KEY: str = "default-secret-key-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480  # 8 horas (jornada laboral)

    # OpenAI
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "gpt-4o"
    EMBEDDING_MODEL: str = "text-embedding-3-small"

    # Rate Limiting
    RATE_LIMIT_PUBLIC_RPM: int = 10
    RATE_LIMIT_PUBLIC_RPH: int = 100
    RATE_LIMIT_AUTH_RPM: int = 5
    RATE_LIMIT_AUTH_RPH: int = 20
    RATE_LIMIT_WS_RPM: int = 30
    RATE_LIMIT_WS_RPH: int = 500

    # CORS
    CORS_ORIGIN_1: str = "http://localhost:4321"
    CORS_ORIGIN_2: str = "http://localhost:5173"  # Vite dev server
    CORS_ORIGIN_3: str = "http://localhost:5173"
    CORS_ORIGIN_4: Optional[str] = None

    # Email
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = "default@email.com"
    SMTP_PASSWORD: str = "default-password"
    EMAIL_VENTAS: str = "ventas@example.com"
    EMAIL_SOPORTE: str = "soporte@example.com"

    # R2 Storage
    R2_ENDPOINT_URL: Optional[str] = None
    R2_ACCESS_KEY_ID: Optional[str] = None
    R2_SECRET_ACCESS_KEY: Optional[str] = None

    # Company
    NOMBRE_EMPRESA: str = "NexWebs"
    SITIO_WEB: str = "https://nextwebs.soy.pe"
    TELEFONO_SOPORTE: str = "+51 907 321 211"

    # SUNAT - Facturación Electrónica
    SUNAT_CLIENT_ID: Optional[str] = None
    SUNAT_CLIENT_SECRET: Optional[str] = None
    SUNAT_BASE_URL: str = "https://api.sunat.gob.pe"
    RUC_EMISOR: Optional[str] = None
    RAZON_SOCIAL_EMISOR: str = ""
    DIRECCION_FISCAL: str = ""
    CERTIFICADO_PFX_PATH: Optional[str] = None
    CERTIFICADO_PASSWORD: Optional[str] = None

    # System Limits
    DB_POOL_SIZE: int = 1
    DB_MAX_OVERFLOW: int = 1
    MAX_CONCURRENT_REQUESTS: int = 2
    MAX_WEBSOCKET_CONNECTIONS: int = 3
    EMBEDDING_CACHE_SIZE: int = 10

    model_config = {
        "env_file": BASE_DIR / ".env",
        "case_sensitive": True,
        "extra": "ignore",
    }


settings = Settings()

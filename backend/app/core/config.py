from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BASE_DIR.parent


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    APP_NAME: str = "Student Cyber Shield"
    APP_ENV: str = "development"
    DEBUG: bool = False
    API_PREFIX: str = "/api"

    # Security & JWT
    JWT_SECRET_KEY: str = "dev-only-insecure-key-override-in-env"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    COOKIE_SECURE: bool = False

    # Encryption Key Management (kept separate from the database)
    # 32-byte base64 URL-safe master key for AES-256-GCM key-wrapping in Mode A
    FILE_ENCRYPTION_MASTER_KEY: str = ""
    STORAGE_BACKEND: str = "database"  # database | local_disk
    ENCRYPTED_STORAGE_DIR: str = str(BASE_DIR / "encrypted_vault")
    GOOGLE_SAFE_BROWSING_API_KEY: str = ""
    VIRUSTOTAL_API_KEY: str = ""

    # Database
    DATABASE_URL: str = (
        "postgresql+psycopg://scs_admin:scs_local_dev@127.0.0.1:5433/student_cyber_shield"
    )

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Email OTP
    EMAIL_PROVIDER: str = "none"  # none | smtp | resend
    EMAIL_FROM: str = "security@studentcybershield.local"
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_USE_TLS: bool = True
    RESEND_API_KEY: str = ""

    # SMS OTP (Twilio)
    SMS_PROVIDER: str = "none"  # none | twilio
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_FROM_NUMBER: str = ""

    # OCR
    TESSERACT_CMD: str = ""

    # Limits
    MAX_UPLOAD_SIZE_MB: int = 5
    OTP_EXPIRY_SECONDS: int = 300
    OTP_MAX_ATTEMPTS: int = 5
    OTP_RESEND_COOLDOWN_SECONDS: int = 60

    # Optional admin bootstrap
    BOOTSTRAP_ADMIN_EMAIL: str = ""
    BOOTSTRAP_ADMIN_PASSWORD: str = ""

    @property
    def sqlalchemy_database_url(self) -> str:
        url = self.DATABASE_URL.strip()
        if url.startswith("postgres://"):
            return "postgresql+psycopg://" + url[len("postgres://") :]
        if url.startswith("postgresql://") and "+psycopg" not in url:
            return "postgresql+psycopg://" + url[len("postgresql://") :]
        return url

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    @property
    def is_email_otp_configured(self) -> bool:
        provider = self.EMAIL_PROVIDER.lower().strip()
        if provider == "smtp":
            return bool(self.SMTP_HOST and self.SMTP_USERNAME and self.SMTP_PASSWORD)
        if provider == "resend":
            return bool(self.RESEND_API_KEY)
        return False

    @property
    def is_sms_otp_configured(self) -> bool:
        provider = self.SMS_PROVIDER.lower().strip()
        if provider == "twilio":
            return bool(
                self.TWILIO_ACCOUNT_SID
                and self.TWILIO_AUTH_TOKEN
                and self.TWILIO_FROM_NUMBER
            )
        return False


@lru_cache
def get_settings() -> Settings:
    return Settings()

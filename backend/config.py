import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


def _required(name: str) -> str:
    value = os.getenv(name)
    if not value:
        if os.getenv("FLASK_ENV") == "production":
            raise RuntimeError(f"Missing required environment variable: {name}")
        return f"placeholder-missing-{name}"
    return value


def _csv(name: str, default: str = "") -> list:
    return [item.strip() for item in os.getenv(name, default).split(",") if item.strip()]


class BaseConfig:
    ENV = os.getenv("FLASK_ENV", "development")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    CORS_ORIGINS = _csv("CORS_ORIGINS", "http://localhost:3000,http://localhost:5000")
    JWT_EXPIRY = timedelta(hours=int(os.getenv("JWT_EXPIRY_HOURS", "24")))

    UPLOAD_ROOT = os.getenv("UPLOAD_ROOT", "uploads")
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_UPLOAD_MB", "5")) * 1024 * 1024

    TESSERACT_CMD = os.getenv("TESSERACT_CMD") or None
    OCR_ALLOW_MOCK = os.getenv("OCR_ALLOW_MOCK", "false").lower() == "true"

    NOTIFIER_BACKEND = os.getenv("NOTIFIER_BACKEND", "console")
    SMTP_HOST = os.getenv("SMTP_HOST")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER = os.getenv("SMTP_USER")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
    MAIL_FROM = os.getenv("MAIL_FROM", "no-reply@mediflow.local")

    CHATBOT_ARTIFACT_DIR = os.getenv("CHATBOT_ARTIFACT_DIR", "chatbot/artifacts")


    PAYMENT_PROVIDER = os.getenv("PAYMENT_PROVIDER", "cod")


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", "postgresql://postgres:1234@localhost/msms_db"
    )
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-secret")
    STAFF_JWT_SECRET_KEY = os.getenv("STAFF_JWT_SECRET_KEY", "dev-only-staff-secret")
    CUSTOMER_JWT_SECRET_KEY = os.getenv("CUSTOMER_JWT_SECRET_KEY", "dev-only-customer-secret")
    # Legacy alias so existing auth_routes.py reading Config.JWT_SECRET_KEY still works
    JWT_SECRET_KEY = os.getenv("STAFF_JWT_SECRET_KEY", "dev-only-staff-secret")


class ProductionConfig(BaseConfig):
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = _required("DATABASE_URL")
    SECRET_KEY = _required("SECRET_KEY")
    STAFF_JWT_SECRET_KEY = _required("STAFF_JWT_SECRET_KEY")
    CUSTOMER_JWT_SECRET_KEY = _required("CUSTOMER_JWT_SECRET_KEY")
    JWT_SECRET_KEY = _required("STAFF_JWT_SECRET_KEY")  # legacy alias
    OCR_ALLOW_MOCK = False  # never silently fake OCR in production

    if os.getenv("FLASK_ENV") == "production" and os.getenv("PAYMENT_PROVIDER") == "simulated":
        raise RuntimeError("Simulated payments are not allowed in production")


class TestingConfig(DevelopmentConfig):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "TEST_DATABASE_URL", "sqlite:///:memory:"
    )


CONFIG_BY_ENV = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
}


def get_config():
    return CONFIG_BY_ENV.get(os.getenv("FLASK_ENV", "development"), DevelopmentConfig)


# Backwards compatibility alias
Config = get_config()


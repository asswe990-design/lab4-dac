"""Конфигурация приложения: все значения берутся из переменных окружения (.env)."""
import os

APP_ENV = os.getenv("APP_ENV", "development")
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./dev.db")
HASH_SCHEME = os.getenv("HASH_SCHEME", "argon2id")
SECRET_KEY = os.getenv("SECRET_KEY", "change-me-change-me-change-me-change-me")
PORT = int(os.getenv("PORT", "8000"))
TOKEN_TTL_MINUTES = int(os.getenv("TOKEN_TTL_MINUTES", "60"))

ARGON2_TIME_COST = int(os.getenv("ARGON2_TIME_COST", "3"))
ARGON2_MEMORY_COST = int(os.getenv("ARGON2_MEMORY_COST", "65536"))  # КиБ
ARGON2_PARALLELISM = int(os.getenv("ARGON2_PARALLELISM", "2"))
ARGON2_SALT_LEN = 16

CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:8080").split(",") if o.strip()]

PLACEHOLDER_KEY = "change-me-change-me-change-me-change-me"


def check_config() -> None:
    """Не даём запуститься в production с ключом-заглушкой или коротким ключом."""
    if len(SECRET_KEY) < 32:
        raise RuntimeError("SECRET_KEY должен быть не короче 32 символов")
    if APP_ENV == "production" and SECRET_KEY == PLACEHOLDER_KEY:
        raise RuntimeError("В production нельзя использовать SECRET_KEY-заглушку")
    if HASH_SCHEME != "argon2id":
        raise RuntimeError("Поддерживается только HASH_SCHEME=argon2id")

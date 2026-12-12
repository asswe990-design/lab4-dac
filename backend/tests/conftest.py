import os

# Переменные окружения нужно задать до импорта приложения.
os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL", "sqlite://")  # тесты не трогают рабочую базу
os.environ.setdefault("ARGON2_MEMORY_COST", "8192")
os.environ.setdefault("ARGON2_TIME_COST", "1")

import pytest
from fastapi.testclient import TestClient

from app.db import Base, engine
from app.main import app

PASSWORD = "Str0ng!Pass"


@pytest.fixture()
def client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with TestClient(app) as c:
        yield c


def register(client, login, password=PASSWORD):
    return client.post("/api/register", json={"login": login, "password": password})


def auth(client, login, password=PASSWORD):
    """Регистрирует пользователя (если нужно) и возвращает заголовок Authorization."""
    register(client, login, password)
    token = client.post("/api/login", json={"login": login, "password": password}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

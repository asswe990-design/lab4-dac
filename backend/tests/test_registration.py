import logging

from sqlalchemy import select

from app.db import SessionLocal
from app.models import User

from .conftest import PASSWORD, register


def test_register_success(client, capfd):
    r = register(client, "alice")
    assert r.status_code == 201
    assert r.json() == {"message": "user создан"}
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.login == "alice"))
        assert user.password_hash.startswith("$argon2id$")
        assert PASSWORD not in user.password_hash
    assert PASSWORD not in capfd.readouterr().out


def test_register_duplicate_login(client):
    assert register(client, "alice").status_code == 201
    r = register(client, "alice")
    assert r.status_code == 409


def test_register_weak_password(client, capfd):
    r = register(client, "alice", "weakpass")
    assert r.status_code == 422
    assert "weakpass" not in r.text
    assert "weakpass" not in capfd.readouterr().out


def test_register_invalid_login(client):
    assert register(client, "a b!").status_code == 422


def test_login_wrong_password(client):
    register(client, "alice")
    r = client.post("/api/login", json={"login": "alice", "password": "Wrong!Pass1"})
    assert r.status_code == 401
    unknown = client.post("/api/login", json={"login": "nobody", "password": "Wrong!Pass1"})
    assert unknown.status_code == 401 and unknown.json() == r.json()

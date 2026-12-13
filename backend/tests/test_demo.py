"""The shared evaluator login: seeded on every boot, public credentials, locked against changes."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.core.config import settings
from app.core.db import get_db
from app.core.passwords import verify_password
from app.main import app
from app.models import User
from app.seed.run import run

API = "/api/v1"


@pytest.fixture
def client(db, monkeypatch):
    monkeypatch.setattr(settings, "demo_account", True)
    monkeypatch.setattr(settings, "auth_required", True)
    run(db)
    db.commit()
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()


def _login(c):
    return c.post(f"{API}/auth/login", json={"username": "demo", "password": settings.demo_password})


def test_demo_info_is_off_by_default(db, monkeypatch):
    monkeypatch.setattr(settings, "demo_account", False)
    app.dependency_overrides[get_db] = lambda: db
    assert TestClient(app).get(f"{API}/auth/demo").json() == {"enabled": False}
    run(db)
    assert db.scalar(select(User).where(User.username == "demo")) is None
    app.dependency_overrides.clear()


def test_demo_is_seeded_once_and_can_log_in(client, db):
    info = client.get(f"{API}/auth/demo").json()
    assert info["enabled"] and info["username"] == "demo" and info["password"] == settings.demo_password
    run(db)
    db.commit()                                                              # second boot: no duplicate
    assert db.scalar(select(func.count()).select_from(User).where(User.username == "demo")) == 1
    assert _login(client).status_code == 200
    me = client.get(f"{API}/me").json()
    assert me["is_demo"] is True and me["username"] == "demo"
    assert client.get(f"{API}/me/stats").json()["streak"]["count"] == 3     # has believable progress


def test_demo_password_follows_the_setting(client, db, monkeypatch):
    monkeypatch.setattr(settings, "demo_password", "another-pass-9")
    run(db)
    db.commit()
    assert verify_password("another-pass-9", db.scalar(select(User).where(User.username == "demo")).password_hash)


def test_demo_is_locked_but_can_restart(client, db):
    _login(client)
    pw = client.post(f"{API}/auth/password", json={"current_password": settings.demo_password, "new_password": "hijacked pass"})
    assert pw.json()["error"]["code"] == "DEMO_ACCOUNT_LOCKED"
    assert client.patch(f"{API}/me/account", json={"username": "renamed"}).json()["error"]["code"] == "DEMO_ACCOUNT_LOCKED"
    assert client.patch(f"{API}/me/account", json={"email": "x@example.com", "current_password": "x"}).status_code == 403
    assert client.request("DELETE", f"{API}/me", json={"password": settings.demo_password}).status_code == 403
    assert client.post(f"{API}/auth/forgot", json={"email": "demo@example.com"}).json() == {"ok": True}  # nothing is created
    assert client.patch(f"{API}/me/account", json={"display_name": "Evaluator"}).status_code == 200      # harmless edits are fine
    assert client.post(f"{API}/me/restart", json={"password": settings.demo_password}).status_code == 200
    db.commit()
    assert db.scalar(select(User).where(User.username == "demo")) is not None
    assert _login(client).status_code == 200                                 # password unchanged


def test_nobody_can_register_the_demo_name(client):
    r = client.post(f"{API}/auth/register", json={"username": "demo", "password": "long enough pw", "email": "z@example.com"})
    assert r.json()["error"]["code"] == "USERNAME_TAKEN"

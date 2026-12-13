"""Email, login by email, forgot/reset password, profile edits, restart progress, delete account."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.api.v1 import auth as auth_api
from app.core.config import settings
from app.core.db import get_db
from app.main import app
from app.models import User, UserSkillProgress
from app.models.user import PasswordReset
from app.seed.run import run
from app.services import mailer

API = "/api/v1"
PW = "correct horse"


@pytest.fixture
def client(db, monkeypatch):
    run(db)
    db.commit()
    app.dependency_overrides[get_db] = lambda: db
    monkeypatch.setattr(settings, "auth_required", True)
    auth_api._fails.clear()
    auth_api._asks.clear()
    sent = []
    monkeypatch.setattr(mailer, "send", lambda to, subject, body: sent.append((to, subject, body)) or True)
    c = TestClient(app)
    c.sent = sent
    yield c
    app.dependency_overrides.clear()


def _reg(c, name="lena", email="lena@example.com", **extra):
    return c.post(f"{API}/auth/register", json={"username": name, "password": PW, "email": email, **extra})


def _token(c):
    body = c.sent[-1][2]
    return body.split("token=")[1].split()[0]


def test_register_needs_a_valid_unique_email_and_stores_country(client):
    assert _reg(client, email="nope").json()["error"]["code"] == "INVALID_INPUT"
    assert _reg(client, country="india").json()["error"]["code"] == "INVALID_INPUT"
    assert _reg(client, email="Lena@Example.com", country="in", timezone="Asia/Kolkata").status_code == 200
    me = client.get(f"{API}/me").json()
    assert me["email"] == "lena@example.com" and me["country"] == "IN" and me["timezone"] == "Asia/Kolkata"
    other = TestClient(app)
    assert _reg(other, "ben", "LENA@example.com").json()["error"]["code"] == "EMAIL_TAKEN"


def test_login_with_email(client):
    _reg(client)
    c2 = TestClient(app)
    assert c2.post(f"{API}/auth/login", json={"username": "Lena@Example.com", "password": PW}).status_code == 200
    assert c2.get(f"{API}/me").json()["username"] == "lena"


def test_forgot_and_reset_flow(client, db):
    _reg(client)
    assert client.post(f"{API}/auth/forgot", json={"email": "ghost@example.com"}).json() == {"ok": True}  # same answer
    assert client.sent == []
    assert client.post(f"{API}/auth/forgot", json={"email": "lena@example.com"}).json() == {"ok": True}
    assert len(client.sent) == 1 and "/reset?token=" in client.sent[0][2]
    token = _token(client)
    stored = db.scalar(select(PasswordReset))
    assert stored.token_hash != token                                   # only the hash is stored
    c2 = TestClient(app)
    assert c2.post(f"{API}/auth/reset", json={"token": token, "new_password": "short"}).status_code == 422
    assert c2.post(f"{API}/auth/reset", json={"token": token, "new_password": "brand new pass"}).status_code == 200
    again = c2.post(f"{API}/auth/reset", json={"token": token, "new_password": "another pass1"})
    assert again.json()["error"]["code"] == "INVALID_RESET_LINK"                     # works only once
    assert client.get(f"{API}/me").status_code == 401                   # the old session is logged out
    assert c2.post(f"{API}/auth/login", json={"username": "lena", "password": "brand new pass"}).status_code == 200


def test_reset_link_expires_and_forgot_is_throttled(client, db, monkeypatch):
    _reg(client)
    for _ in range(5):
        client.post(f"{API}/auth/forgot", json={"email": "lena@example.com"})
    assert len(client.sent) == 3
    token = _token(client)
    monkeypatch.setattr(settings, "reset_minutes", 60)
    for row in db.scalars(select(PasswordReset)):
        row.expires_at = row.expires_at.replace(year=2000)
    db.commit()
    r = TestClient(app).post(f"{API}/auth/reset", json={"token": token, "new_password": "brand new pass"})
    assert r.json()["error"]["code"] == "INVALID_RESET_LINK"


def test_edit_profile(client):
    _reg(client)
    _reg(TestClient(app), "ben", "ben@example.com")
    r = client.patch(f"{API}/me/account", json={"display_name": " Lena K ", "country": "DE", "timezone": "Europe/Berlin"})
    assert r.status_code == 200 and r.json()["display_name"] == "Lena K" and r.json()["country"] == "DE"
    assert client.patch(f"{API}/me/account", json={"username": "BEN"}).json()["error"]["code"] == "USERNAME_TAKEN"
    assert client.patch(f"{API}/me/account", json={"username": "lena_k"}).json()["username"] == "lena_k"
    assert client.get(f"{API}/me").json()["username"] == "lena_k"       # session still valid after the rename
    # email change needs the password and a free address
    assert client.patch(f"{API}/me/account", json={"email": "new@example.com"}).status_code == 401
    taken = client.patch(f"{API}/me/account", json={"email": "ben@example.com", "current_password": PW})
    assert taken.json()["error"]["code"] == "EMAIL_TAKEN"
    ok = client.patch(f"{API}/me/account", json={"email": "new@example.com", "current_password": PW})
    assert ok.json()["email"] == "new@example.com"
    assert client.patch(f"{API}/me/account", json={"country": ""}).json()["country"] is None


def test_restart_progress_keeps_the_account(client, db):
    _reg(client)
    uid = client.get(f"{API}/me").json()["id"]
    client.post(f"{API}/dev/reset")  # 404 here (DEV_TOOLS off): progress is created by the lesson flow below
    path = client.get(f"{API}/courses/1/path").json()
    lesson = path["next_lesson_id"]
    a = client.post(f"{API}/lessons/{lesson}/start").json()
    assert a["attempt_id"]
    u = db.get(User, uid)
    u.stats.total_xp, u.stats.gems, u.stats.streak_count = 50, 20, 3
    db.commit()
    assert client.post(f"{API}/me/restart", json={"password": "wrong"}).status_code == 401
    assert client.post(f"{API}/me/restart", json={"password": PW}).status_code == 200
    db.commit()  # the real get_db commits; this test override does not
    db.expire_all()
    u = db.get(User, uid)
    assert (u.stats.total_xp, u.stats.gems, u.stats.streak_count, u.stats.hearts) == (0, 0, 0, 5)
    assert u.username == "lena" and client.get(f"{API}/me").status_code == 200


def test_delete_account_removes_everything(client, db):
    _reg(client)
    uid = client.get(f"{API}/me").json()["id"]
    client.post(f"{API}/lessons/{client.get(f'{API}/courses/1/path').json()['next_lesson_id']}/start")
    client.post(f"{API}/auth/forgot", json={"email": "lena@example.com"})
    assert client.request("DELETE", f"{API}/me", json={"password": "nope"}).status_code == 401
    assert client.request("DELETE", f"{API}/me", json={"password": PW}).status_code == 200
    db.expire_all()
    assert db.get(User, uid) is None
    assert db.scalar(select(func.count()).select_from(PasswordReset)) == 0
    assert db.scalar(select(func.count()).select_from(UserSkillProgress).where(UserSkillProgress.user_id == uid)) == 0
    assert client.get(f"{API}/me").status_code == 401                    # cookie cleared / user gone
    assert TestClient(app).post(f"{API}/auth/login", json={"username": "lena", "password": PW}).status_code == 401
    assert _reg(TestClient(app)).status_code == 200                      # the name and email are free again


def test_seeded_learners_cannot_be_edited_or_deleted(client, monkeypatch):
    monkeypatch.setattr(settings, "auth_required", False)               # opens as maya, who has no password
    assert client.patch(f"{API}/me/account", json={"display_name": "x"}).status_code == 422
    assert client.request("DELETE", f"{API}/me", json={"password": ""}).status_code == 422
    assert client.post(f"{API}/me/restart", json={"password": ""}).status_code == 422

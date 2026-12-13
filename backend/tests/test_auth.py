"""Accounts: hashing, register/login/logout, session expiry, password change, and the AUTH_REQUIRED gate."""
import time

import pytest
from fastapi.testclient import TestClient

from app.api.v1 import auth as auth_api
from app.core import deps
from app.core.config import settings
from app.core.db import get_db
from app.core.passwords import hash_password, verify_password
from app.main import app
from app.seed.run import run

API = "/api/v1"


@pytest.fixture
def client(db, monkeypatch):
    run(db)
    db.commit()
    app.dependency_overrides[get_db] = lambda: db
    monkeypatch.setattr(settings, "auth_required", True)
    auth_api._fails.clear()
    yield TestClient(app)
    app.dependency_overrides.clear()


def _register(c, name="lena", pw="correct horse"):
    return c.post(f"{API}/auth/register", json={"username": name, "password": pw, "display_name": "Lena",
                                                "email": f"{name.lower()}@example.com"})


def test_password_hash_roundtrip():
    h = hash_password("s3cret-pass")
    assert h != "s3cret-pass" and h.startswith("scrypt$")
    assert verify_password("s3cret-pass", h) and not verify_password("wrong", h)
    assert not verify_password("x", None) and not verify_password("x", "garbage")
    assert hash_password("s3cret-pass") != h  # random salt


def test_cookie_expiry_and_password_binding():
    c = deps.sign_cookie(5, "hashA", now=1000)
    assert deps.verify_cookie(c, "hashA", now=1000) == 5
    assert deps.verify_cookie(c, "hashB", now=1000) is None          # password changed
    assert deps.verify_cookie(c, "hashA", now=1000 + 31 * 86400) is None   # expired
    assert deps.verify_cookie(c.replace("5.", "6.", 1), "hashA", now=1000) is None  # forged id
    assert deps.verify_cookie("garbage") is None and deps.verify_cookie(None) is None


def test_gate_blocks_anonymous_requests(client):
    for path in ("/me", "/me/stats", "/shop", "/courses/1/path"):
        r = client.get(f"{API}{path}")
        assert r.status_code == 401 and r.json()["error"]["code"] == "NOT_AUTHENTICATED", path
    assert client.get("/health").status_code == 200


def test_register_logs_in_and_gets_own_empty_progress(client):
    r = _register(client)
    assert r.status_code == 200 and r.json()["username"] == "lena"
    assert "password" not in r.text and "scrypt" not in r.text
    assert client.get(f"{API}/me").json()["username"] == "lena"
    st = client.get(f"{API}/me/stats").json()
    assert st["total_xp"] == 0 and st["hearts"] == 5
    assert client.get(f"{API}/courses/1/path").status_code == 200


def test_register_validation(client):
    bad = [("ab", "longenough"), ("Has Space", "longenough"), ("x" * 21, "longenough"), ("fine_name", "short")]
    for name, pw in bad:
        r = client.post(f"{API}/auth/register", json={"username": name, "password": pw, "email": "x@example.com"})
        assert r.status_code == 422 and r.json()["error"]["code"] == "INVALID_INPUT", (name, pw)
    assert _register(client, "Lena").status_code == 200                      # stored lower-case
    assert _register(client, "LENA").json()["error"]["code"] == "USERNAME_TAKEN"
    assert _register(client, "maya").json()["error"]["code"] == "USERNAME_TAKEN"   # seeded learner
    assert _register(client, "admin").json()["error"]["code"] == "USERNAME_TAKEN"  # reserved


def test_login_logout_flow(client):
    _register(client)
    client.post(f"{API}/auth/logout")
    client.cookies.clear()
    assert client.get(f"{API}/me").status_code == 401
    r = client.post(f"{API}/auth/login", json={"username": "LENA", "password": "correct horse"})
    assert r.status_code == 200 and client.get(f"{API}/me").json()["username"] == "lena"


def test_wrong_password_and_unknown_user_look_the_same(client):
    _register(client)
    client.cookies.clear()
    a = client.post(f"{API}/auth/login", json={"username": "lena", "password": "nope nope"})
    b = client.post(f"{API}/auth/login", json={"username": "ghost", "password": "nope nope"})
    assert a.status_code == b.status_code == 401 and a.json() == b.json()
    # seeded demo learners have no password and cannot be logged into
    assert client.post(f"{API}/auth/login", json={"username": "maya", "password": ""}).status_code == 401


def test_login_throttle_locks_after_repeated_failures(client):
    _register(client)
    client.cookies.clear()
    for _ in range(auth_api.MAX_FAILS):
        assert client.post(f"{API}/auth/login", json={"username": "lena", "password": "bad bad bad"}).status_code == 401
    r = client.post(f"{API}/auth/login", json={"username": "lena", "password": "correct horse"})
    assert r.status_code == 429 and r.json()["error"]["code"] == "RATE_LIMITED"
    auth_api._fails["lena"] = [time.time() - auth_api.WINDOW_S - 1] * auth_api.MAX_FAILS  # window passed
    assert client.post(f"{API}/auth/login", json={"username": "lena", "password": "correct horse"}).status_code == 200


def test_change_password_logs_out_other_devices(client, db):
    _register(client)
    old_cookie = client.cookies.get("ll_session")
    def change(cur, new):
        return client.post(f"{API}/auth/password", json={"current_password": cur, "new_password": new}).status_code

    assert change("wrong", "brand new pass") == 401
    assert change("correct horse", "tiny") == 422
    assert change("correct horse", "brand new pass") == 200
    assert client.get(f"{API}/me").status_code == 200                 # this device got a fresh cookie
    other = TestClient(app)
    other.cookies.set("ll_session", old_cookie)
    assert other.get(f"{API}/me").status_code == 401                  # the old session is dead
    client.cookies.clear()
    assert client.post(f"{API}/auth/login", json={"username": "lena", "password": "correct horse"}).status_code == 401
    assert client.post(f"{API}/auth/login", json={"username": "lena", "password": "brand new pass"}).status_code == 200


def test_users_cannot_see_each_others_progress(client):
    _register(client, "anna")
    a = client.get(f"{API}/me/stats").json()
    client.cookies.clear()
    _register(client, "ben")
    assert client.get(f"{API}/me").json()["username"] == "ben" and client.get(f"{API}/me/stats").json() == a


def test_dev_switcher_is_off_when_auth_is_required(client, monkeypatch):
    monkeypatch.setattr(settings, "dev_tools", True)
    assert client.post(f"{API}/session/bootstrap", json={"username": "maya"}).status_code == 404
    assert client.get(f"{API}/session/learners").status_code == 404


def test_without_auth_required_old_behaviour_is_kept(client, monkeypatch):
    monkeypatch.setattr(settings, "auth_required", False)
    assert client.get(f"{API}/me").json()["username"] == "maya"

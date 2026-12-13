"""Tests for AI tutor (/ai/explain)."""
import hashlib

import pytest
from fastapi.testclient import TestClient

from app.core.db import get_db
from app.main import app
from app.models import TutorCache
from app.seed.run import run
from app.services.tutor import _request_times

API = "/api/v1"


@pytest.fixture
def client(db):
    run(db)
    db.commit()
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_ai_explain_fallback(client, db):
    """Without LLM_API_KEY, explain returns fallback text (neutral, not cached)."""
    _request_times.clear()
    r = client.post(f"{API}/ai/explain", json={"exercise_id": 1, "wrong_answer": "wrong"})
    assert r.status_code == 200
    data = r.json()
    assert "explanation" in data
    # Neutral fallback (no exercise_id, no "close")
    assert "clearer with more practice" in data["explanation"].lower()
    # Second call should NOT hit cache (fallback not cached)
    r2 = client.post(f"{API}/ai/explain", json={"exercise_id": 1, "wrong_answer": "wrong"})
    assert r2.status_code == 200
    assert r2.json()["explanation"] == data["explanation"]
    # Cache row does NOT exist for fallback
    key = hashlib.sha1(b"1|wrong").hexdigest()
    db.expire_all()
    assert db.get(TutorCache, key) is None


def test_ai_explain_rate_limit(client, db):
    """Rate limit: 10 requests per minute per user -> 429 RATE_LIMITED."""
    _request_times.clear()
    for _ in range(10):
        r = client.post(f"{API}/ai/explain", json={"exercise_id": 1, "wrong_answer": "x"})
        assert r.status_code == 200
    # 11th should be rate limited
    r = client.post(f"{API}/ai/explain", json={"exercise_id": 1, "wrong_answer": "y"})
    assert r.status_code == 429
    assert r.json()["error"]["code"] == "RATE_LIMITED"


def test_ai_explain_not_found(client):
    """Return 404 if exercise_id does not exist."""
    _request_times.clear()
    r = client.post(f"{API}/ai/explain", json={"exercise_id": 99999, "wrong_answer": "x"})
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "NOT_FOUND"
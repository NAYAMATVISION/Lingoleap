"""API-level guarantees from the dossier (section 11): no leaked solutions, replayed complete awards XP once."""
import pytest
from fastapi.testclient import TestClient

from app.core.db import get_db
from app.main import app
from app.models import Exercise
from app.schemas.exercise import parse_payload
from app.seed.run import run

API = "/api/v1"
SECRETS = ("correct_ids", "accepted")


@pytest.fixture
def client(db):
    run(db)
    db.commit()
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()


def _answer(row):
    p = parse_payload(row.payload)
    return {"choice": lambda: p.correct_ids[0], "fill_blank": lambda: p.correct_ids[0],
            "translate_bank": lambda: p.accepted[0].split(), "type_answer": lambda: p.accepted[0],
            "listen_type": lambda: p.accepted[0], "speak": lambda: p.accepted[0],
            "match_pairs": lambda: {"mistakes": 0}}[p.kind]()


def _start(client):
    lesson = client.get(f"{API}/courses/1/path").json()["next_lesson_id"]
    return client.post(f"{API}/lessons/{lesson}/start").json()


def _walk(obj):
    """Yield every dict key anywhere in a JSON value."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from _walk(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _walk(v)


def test_start_response_never_contains_solutions(client):
    keys = set(_walk(_start(client)["exercises"]))
    assert not keys & set(SECRETS)


def test_complete_replay_over_http_awards_xp_once(client, db):
    s = _start(client)
    for item in s["exercises"]:
        r = client.post(f"{API}/attempts/{s['attempt_id']}/answer", json={
            "exercise_id": item["id"], "answer": _answer(db.get(Exercise, item["id"])), "time_ms": 2000})
        assert r.status_code == 200 and r.json()["correct"], r.text
    first = client.post(f"{API}/attempts/{s['attempt_id']}/complete").json()
    after_first = client.get(f"{API}/me/stats").json()["total_xp"]
    again = client.post(f"{API}/attempts/{s['attempt_id']}/complete")
    assert again.status_code == 200
    assert client.get(f"{API}/me/stats").json()["total_xp"] == after_first
    assert again.json()["xp"]["total"] == first["xp"]["total"]
    assert again.json()["already_completed"] is True


def test_answer_response_reveals_solution_only_after_grading(client):
    s = _start(client)
    r = client.post(f"{API}/attempts/{s['attempt_id']}/answer", json={
        "exercise_id": s["queue"][0], "answer": "zzz-definitely-wrong", "time_ms": 1000}).json()
    assert r["correct"] is False and r["correct_answer"]

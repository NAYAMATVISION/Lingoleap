"""Dev tools (/dev/*), the profile switcher (/session/*) and the health check."""
import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.db import get_db
from app.main import app
from app.models import Exercise
from app.schemas.exercise import parse_payload
from app.seed.run import run

API = "/api/v1"


@pytest.fixture
def client(db):
    run(db)
    db.commit()
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def dev_on(monkeypatch):
    monkeypatch.setattr(settings, "dev_tools", True)


def solve(row):
    p = parse_payload(row.payload)
    return {"choice": lambda: p.correct_ids[0], "fill_blank": lambda: p.correct_ids[0],
            "translate_bank": lambda: p.accepted[0].split(), "type_answer": lambda: p.accepted[0],
            "listen_type": lambda: p.accepted[0], "speak": lambda: p.accepted[0],
            "match_pairs": lambda: {"mistakes": 0}}[p.kind]()


def finish_next_lesson(client, db) -> dict:
    me = client.get(f"{API}/me").json()
    lesson = client.get(f"{API}/courses/{me['active_course_id']}/path").json()["next_lesson_id"]
    s = client.post(f"{API}/lessons/{lesson}/start").json()
    for item in s["exercises"]:
        r = client.post(f"{API}/attempts/{s['attempt_id']}/answer", json={
            "exercise_id": item["id"], "answer": solve(db.get(Exercise, item["id"])), "time_ms": 2000})
        assert r.status_code == 200 and r.json()["correct"], r.text
    r = client.post(f"{API}/attempts/{s['attempt_id']}/complete")
    assert r.status_code == 200, r.text
    return r.json()


def test_dev_routes_are_404_unless_dev_tools(client):
    for method, path in (("get", "/dev/status"), ("post", "/dev/time-travel"), ("post", "/dev/reset"),
                         ("get", "/dev/attempts/1/next-solution")):
        r = getattr(client, method)(API + path)
        assert r.status_code == 404 and r.json()["error"]["code"] == "NOT_FOUND", path


def test_time_travel_plus_one_day_then_lesson_raises_streak(client, db, dev_on):
    first = finish_next_lesson(client, db)  # maya already played today, so her streak stays at 6
    assert first["streak"] == {"count": 6, "extended": False}
    t = client.post(f"{API}/dev/time-travel", json={"days": 1})
    assert t.status_code == 200 and t.json()["offset_s"] == 86400
    assert client.get(f"{API}/me/stats").json()["streak"]["state"] == "at_risk"
    second = finish_next_lesson(client, db)
    assert second["streak"] == {"count": 7, "extended": True}


def test_time_travel_three_days_loses_the_streak(client, dev_on):
    client.post(f"{API}/dev/time-travel", json={"days": 3})
    assert client.get(f"{API}/me/stats").json()["streak"]["count"] == 0


def test_time_travel_rejects_backwards_and_huge_jumps(client, dev_on):
    for body in ({"days": -1}, {"days": 0}, {"days": 31}):
        r = client.post(f"{API}/dev/time-travel", json=body)
        assert r.status_code == 422 and r.json()["error"]["code"] == "BAD_TIME_TRAVEL", body


def test_reset_restores_seeded_state(client, db, dev_on):
    finish_next_lesson(client, db)
    client.patch(f"{API}/me/settings", json={"theme": "dark"})
    client.post(f"{API}/dev/time-travel", json={"days": 2})
    assert client.post(f"{API}/dev/reset").json()["offset_s"] == 0
    s = client.get(f"{API}/me/stats").json()
    # maya's seeded state: total_xp=131, hearts=5, gems=120, streak=6, xp_today=15
    assert (s["total_xp"], s["hearts"], s["gems"], s["streak"]["count"], s["xp_today"]) == (131, 5, 120, 6, 15)
    assert client.get(f"{API}/me").json()["settings"]["theme"] == "system"
    # progress should be back to seeded state:
    # basics-1 (skill 1): level 2, lessons_done=1 -> completed
    # greetings (skill 2): level 1, lessons_done=0 -> completed
    # food (skill 3): level 0 -> current skill (first available)
    path = client.get(f"{API}/courses/1/path").json()
    assert path["current_skill_id"] == 3  # food (first skill at level 0)
    # next_lesson_id should be first lesson of food
    finish_next_lesson(client, db)  # and the app still works afterwards


def test_next_solution_matches_queue_head(client, dev_on):
    s = client.post(f"{API}/lessons/{client.get(f'{API}/courses/1/path').json()['next_lesson_id']}/start").json()
    sol = client.get(f"{API}/dev/attempts/{s['attempt_id']}/next-solution").json()
    assert sol["exercise_id"] == s["queue"][0]
    assert any(k in sol for k in ("texts", "tokens", "pairs", "text"))


def test_profile_switcher(client, dev_on):
    names = [u["username"] for u in client.get(f"{API}/session/learners").json()]
    assert names[:2] == ["maya", "new_user"] and not any(n.startswith("bot") for n in names)
    assert client.post(f"{API}/session/bootstrap", json={"username": "arjun"}).status_code == 200
    assert client.get(f"{API}/me").json()["username"] == "arjun"
    assert client.get(f"{API}/me/stats").json()["hearts"] == 1
    bad = client.post(f"{API}/session/bootstrap", json={"username": "nobody"})
    assert bad.status_code == 404 and bad.json()["error"]["code"] == "NOT_FOUND"
    assert client.post(f"{API}/session/bootstrap").json()["username"] == "maya"  # no body = default learner


def test_health_pings_the_db(client):
    assert client.get("/health").json()["db"] is True

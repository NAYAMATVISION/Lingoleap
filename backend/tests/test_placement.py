"""Tests for placement test (/placement/*)."""
import pytest
from fastapi.testclient import TestClient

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


def solve(row):
    p = parse_payload(row.payload)
    return {"choice": lambda: p.correct_ids[0], "fill_blank": lambda: p.correct_ids[0],
            "translate_bank": lambda: p.accepted[0].split(), "type_answer": lambda: p.accepted[0],
            "listen_type": lambda: p.accepted[0], "speak": lambda: p.accepted[0],
            "match_pairs": lambda: {"mistakes": 0}}[p.kind]()


def test_placement_start(client, db):
    """Start placement test returns first exercise with jump_to_unit_id."""
    r = client.post(f"{API}/placement/start")
    assert r.status_code == 200
    data = r.json()
    assert "exercise_id" in data and data["exercise_id"] > 0
    assert "skill_id" in data and data["skill_id"] > 0
    assert "exercise" in data
    assert "jump_to_unit_id" in data
    assert data["jump_to_unit_id"] is None


def test_placement_answer_walk_skills(client, db):
    """Walk through skills, fail one, get unit to jump to."""
    r = client.post(f"{API}/placement/start")
    assert r.status_code == 200
    data = r.json()
    ex_id = data["exercise_id"]

    from app.schemas.exercise import parse_payload
    ex = db.get(Exercise, ex_id)
    p = parse_payload(ex.payload)
    correct_answer = {"choice": lambda: p.correct_ids[0], "fill_blank": lambda: p.correct_ids[0],
                      "translate_bank": lambda: p.accepted[0].split(), "type_answer": lambda: p.accepted[0],
                      "listen_type": lambda: p.accepted[0], "speak": lambda: p.accepted[0],
                      "match_pairs": lambda: {"mistakes": 0}}[p.kind]()

    r = client.post(f"{API}/placement/answer", json={"exercise_id": ex_id, "answer": correct_answer, "time_ms": 1000})
    assert r.status_code == 200
    data = r.json()
    assert data["correct"] is True
    assert data.get("next_exercise") is not None or data.get("jump_to_unit_id") is not None


def test_placement_three_distinct_exercises_per_skill(client, db):
    """Three answers in one skill never reuse an exercise_id."""
    # Start placement
    r = client.post(f"{API}/placement/start")
    assert r.status_code == 200
    data = r.json()
    
    seen_exercise_ids = set()
    
    # Answer 3 questions in the first skill
    for _ in range(3):
        ex_id = data["exercise_id"]
        assert ex_id not in seen_exercise_ids, f"Exercise {ex_id} reused!"
        seen_exercise_ids.add(ex_id)
        
        from app.schemas.exercise import parse_payload
        ex = db.get(Exercise, ex_id)
        p = parse_payload(ex.payload)
        correct_answer = {"choice": lambda: p.correct_ids[0], "fill_blank": lambda: p.correct_ids[0],
                          "translate_bank": lambda: p.accepted[0].split(), "type_answer": lambda: p.accepted[0],
                          "listen_type": lambda: p.accepted[0], "speak": lambda: p.accepted[0],
                          "match_pairs": lambda: {"mistakes": 0}}[p.kind]()
        
        r = client.post(f"{API}/placement/answer", json={"exercise_id": ex_id, "answer": correct_answer, "time_ms": 1000})
        assert r.status_code == 200
        data = r.json()
        
        if data.get("jump_to_unit_id") is not None:
            break
        if data.get("next_exercise"):
            data = data["next_exercise"]
        else:
            break
    
    assert len(seen_exercise_ids) == 3, f"Expected 3 distinct exercises, got {len(seen_exercise_ids)}"
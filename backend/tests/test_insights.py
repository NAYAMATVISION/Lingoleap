"""Insights, forecast maths and the tap-to-translate vocabulary endpoint."""
import pytest
from fastapi.testclient import TestClient

from app.core.db import get_db
from app.main import app
from app.seed.run import run
from app.services import insights

API = "/api/v1"


def test_forecast_math():
    days = [{"date": f"d{i}", "xp": 0} for i in range(7)] + [{"date": f"e{i}", "xp": 30} for i in range(7)]
    f = insights.forecast(days, goal=20, total_xp=950)
    assert f["avg_daily_xp"] == 30.0 and f["on_track"] and f["goal_days_last_7"] == 7
    assert f["projected_week_xp"] == 210 and f["xp_to_next_thousand"] == 50 and f["days_to_next_thousand"] == 2


def test_forecast_with_no_activity():
    f = insights.forecast([{"date": "x", "xp": 0}] * 14, 20, 0)
    assert f["days_to_next_thousand"] is None and not f["on_track"] and f["xp_to_next_thousand"] == 1000


@pytest.fixture
def client(db):
    run(db)
    db.commit()
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_insights_endpoint_shape(client):
    r = client.get(f"{API}/insights").json()
    assert len(r["xp_per_day"]) == 14 and sum(d["xp"] for d in r["xp_per_day"]) >= 0
    assert {"avg_daily_xp", "goal", "on_track", "projected_week_xp"} <= set(r["forecast"])
    assert isinstance(r["skills"], list) and isinstance(r["weakest_words"], list)
    assert all(0 <= s["accuracy"] <= 1 for s in r["skills"])


def test_hints_endpoint_lists_vocabulary_only(client):
    words = client.get(f"{API}/courses/1/hints").json()
    assert len(words) == 96 and {"lemma", "translation", "pos"} <= set(words[0])
    assert any(w["lemma"] == "hola" and w["translation"] == "hello" for w in words)
    assert client.get(f"{API}/courses/999/hints").status_code == 404

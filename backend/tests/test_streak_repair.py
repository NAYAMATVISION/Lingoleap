from datetime import UTC, date, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.clock import local_date, now_for
from app.core.db import get_db
from app.main import app
from app.models import StreakDay, User
from app.seed.run import run
from app.services import streak

D0 = datetime(2026, 3, 1, 10, tzinfo=UTC)
API = "/api/v1"


def _lose(db, user, missed):
    """3-day streak, then `missed` idle days; returns today's local date."""
    for i in range(3):
        streak.record_activity(db, user, 10, D0 + timedelta(days=i))
    return date(2026, 3, 3) + timedelta(days=missed + 1)


def test_lost_streak_is_repairable_then_extends(db, user):
    today = _lose(db, user, 2)
    assert streak.displayed_streak(user.stats, today) == (0, "lost")
    assert streak.repairable(user.stats, today)
    assert streak.repair(db, user, today) == 3
    assert streak.displayed_streak(user.stats, today) == (3, "at_risk")
    db.flush()
    assert len(db.scalars(select(StreakDay).where(StreakDay.frozen)).all()) == 2
    streak.record_activity(db, user, 10, D0 + timedelta(days=5))
    assert user.stats.streak_count == 4


def test_not_repairable_when_safe_or_too_old_or_new(db, user):
    assert not streak.repairable(user.stats, date(2026, 3, 1))  # never active
    today = _lose(db, user, 0)
    assert not streak.repairable(user.stats, today)  # at risk, not lost
    assert not streak.repairable(user.stats, _lose(db, user, streak.REPAIR_MAX_MISSED + 1))


@pytest.fixture
def client(db):
    run(db)
    db.commit()
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_purchase_repair_over_http(client, db):
    u = db.scalars(select(User).where(User.username == "maya")).one()
    u.stats.gems, u.stats.streak_count, u.stats.streak_freezes = 1000, 7, 0
    u.stats.last_active_date = local_date(now_for(u), u.timezone) - timedelta(days=3)
    db.commit()
    items = {i["id"]: i for i in client.get(f"{API}/shop").json()["items"]}
    assert items["streak_repair"]["available"] is True
    r = client.post(f"{API}/shop/purchase", json={"item": "streak_repair"})
    assert r.status_code == 200 and r.json()["streak"] == 7 and r.json()["gems"] == 700
    again = client.post(f"{API}/shop/purchase", json={"item": "streak_repair"})
    assert again.status_code == 409 and again.json()["error"]["code"] == "NOT_REPAIRABLE"
    assert client.get(f"{API}/shop").json()["items"][-1]["available"] is False

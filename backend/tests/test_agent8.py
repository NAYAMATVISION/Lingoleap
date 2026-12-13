from datetime import date, timedelta

import pytest

from app.api.v1.shop import HeartsFull, refill
from app.core.errors import InsufficientGems
from app.models import Achievement, LeagueTier, QuestDefinition
from app.services import achievements, league, quests
from tests.conftest import T0


def test_refill_restores_hearts_and_charges_gems(db, user):
    user.stats.hearts, user.stats.gems = 0, 400
    r = refill(db, user, T0)
    assert r == {"hearts": 5, "gems": 50, "seconds_to_next_heart": None}


def test_refill_needs_gems_and_missing_hearts(db, user):
    user.stats.hearts, user.stats.gems = 0, 100
    with pytest.raises(InsufficientGems) as e:
        refill(db, user, T0)
    assert e.value.code == "INSUFFICIENT_GEMS" and e.value.details["needed"] == 350
    user.stats.hearts, user.stats.gems = 5, 999
    with pytest.raises(HeartsFull):
        refill(db, user, T0)


def test_quest_bump_caps_and_claims_once(db, user):
    db.add(QuestDefinition(code="earn_30", title="Earn 30 XP", metric="xp", target=30, reward_gems=10))
    db.flush()
    day = date(2026, 3, 1)
    assert quests.bump(db, user.id, day, "xp", 20)[0]["progress"] == 20
    assert quests.bump(db, user.id, day, "xp", 50)[0]["progress"] == 30  # capped at target
    q = quests.today(db, user, T0, day)["quests"][0]
    assert q["completed"] and not q["claimed"]
    assert quests.claim(db, user, q["id"], T0)["gems"] == 10
    with pytest.raises(Exception) as e:
        quests.claim(db, user, q["id"], T0)
    assert e.value.code == "ALREADY_CLAIMED"


def test_achievement_tiers_unlock_once(db, user):
    db.add(Achievement(code="xp", title="Scholar", metric="total_xp", tiers=[100, 500]))
    db.flush()
    user.stats.total_xp = 120
    assert [u["tier"] for u in achievements.evaluate(db, user.id, T0)] == [1]
    assert achievements.evaluate(db, user.id, T0) == []  # no repeat
    user.stats.total_xp = 600
    assert [u["tier"] for u in achievements.evaluate(db, user.id, T0)] == [2]


def _tiers(db):
    for i, n in enumerate(["Bronze", "Silver"], 1):
        db.add(LeagueTier(rank=i, name=n))
    db.flush()


def test_league_table_has_30_rows_and_rank_moves(db, user):
    _tiers(db)
    league.add_weekly_xp(db, user, 5, T0)
    t = league.table(db, user, T0)
    assert len(t["rows"]) == 30 and t["tier"]["name"] == "Bronze"
    assert t["rows"][0]["zone"] == "promotion" and t["rows"][-1]["zone"] == "safe"  # Bronze never demotes
    league.add_weekly_xp(db, user, 100000, T0)
    assert league.table(db, user, T0)["my_rank"] == 1


def test_bot_target_is_deterministic_and_grows(db, user):
    _tiers(db)
    s = league.current_season(db, T0)
    a = league.bot_target(30, 7, s, s.starts_at + timedelta(days=2, hours=12))
    assert a == league.bot_target(30, 7, s, s.starts_at + timedelta(days=2, hours=12))
    assert a < league.bot_target(30, 7, s, s.starts_at + timedelta(days=3, hours=12))


def test_settlement_promotes_the_top_and_starts_new_season(db, user):
    _tiers(db)
    league.add_weekly_xp(db, user, 500, T0)
    league.table(db, user, T0)
    later = T0 + timedelta(days=8)
    t = league.table(db, user, later)
    assert t["tier"]["name"] == "Silver"  # top of the cohort moved up
    assert len(t["rows"]) == 30

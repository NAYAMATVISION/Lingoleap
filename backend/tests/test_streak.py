from datetime import UTC, date, datetime, timedelta

from sqlalchemy import select

from app.models import StreakDay
from app.services import streak

UTC = UTC
D0 = datetime(2026, 3, 1, 10, tzinfo=UTC)


def test_same_day_does_not_double_increment(db, user):
    streak.record_activity(db, user, 10, D0)
    r = streak.record_activity(db, user, 10, D0 + timedelta(hours=2))
    assert user.stats.streak_count == 1 and not r.extended
    assert db.get(StreakDay, (user.id, date(2026, 3, 1))).lessons == 2


def test_consecutive_days(db, user):
    for i in range(3):
        streak.record_activity(db, user, 10, D0 + timedelta(days=i))
    assert user.stats.streak_count == 3 and user.stats.longest_streak == 3


def test_two_missed_days_reset_streak(db, user):
    streak.record_activity(db, user, 10, D0)
    streak.record_activity(db, user, 10, D0 + timedelta(days=1))
    assert user.stats.streak_count == 2
    streak.record_activity(db, user, 10, D0 + timedelta(days=4))
    assert user.stats.streak_count == 1 and user.stats.longest_streak == 2


def test_freeze_covers_single_missed_day(db, user):
    user.stats.streak_freezes = 1
    streak.record_activity(db, user, 10, D0)
    streak.record_activity(db, user, 10, D0 + timedelta(days=2))
    assert user.stats.streak_count == 2 and user.stats.streak_freezes == 0
    db.flush()
    assert db.scalars(select(StreakDay).where(StreakDay.frozen)).one().local_date == date(2026, 3, 2)


def test_freeze_not_enough_for_two_days(db, user):
    user.stats.streak_freezes = 1
    streak.record_activity(db, user, 10, D0)
    streak.record_activity(db, user, 10, D0 + timedelta(days=3))
    assert user.stats.streak_count == 1 and user.stats.streak_freezes == 1


def test_local_midnight_boundary_kolkata(db, user):  # 18:29 UTC is 23:59 IST
    user.timezone = "Asia/Kolkata"
    a = datetime(2026, 3, 1, 18, 29, tzinfo=UTC)
    b = datetime(2026, 3, 1, 18, 31, tzinfo=UTC)
    streak.record_activity(db, user, 10, a)
    streak.record_activity(db, user, 10, b)
    assert user.stats.streak_count == 2  # 00:01 IST is the next local day


def test_same_instants_in_utc_are_one_day(db, user):
    a = datetime(2026, 3, 1, 18, 29, tzinfo=UTC)
    b = datetime(2026, 3, 1, 18, 31, tzinfo=UTC)
    streak.record_activity(db, user, 10, a)
    streak.record_activity(db, user, 10, b)
    assert user.stats.streak_count == 1


def test_dst_change_new_york(db, user):  # US spring forward 2026-03-08
    user.timezone = "America/New_York"
    streak.record_activity(db, user, 10, datetime(2026, 3, 8, 4, 30, tzinfo=UTC))   # 23:30 EST Mar 7
    streak.record_activity(db, user, 10, datetime(2026, 3, 9, 3, 30, tzinfo=UTC))   # 23:30 EDT Mar 8
    assert user.stats.streak_count == 2


def test_displayed_streak(db, user):
    streak.record_activity(db, user, 10, D0)
    st, today = user.stats, date(2026, 3, 1)
    assert streak.displayed_streak(st, today) == (1, "safe")
    assert streak.displayed_streak(st, today + timedelta(days=1)) == (1, "at_risk")
    assert streak.displayed_streak(st, today + timedelta(days=3)) == (0, "lost")
    st.streak_freezes = 1
    assert streak.displayed_streak(st, today + timedelta(days=2)) == (1, "protected")


def test_displayed_streak_none(user):
    assert streak.displayed_streak(user.stats, date(2026, 3, 1)) == (0, "none")

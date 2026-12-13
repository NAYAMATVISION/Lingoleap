from dataclasses import dataclass
from datetime import timedelta

from app.core.clock import local_date
from app.models import StreakDay


@dataclass
class StreakResult:
    count: int
    extended: bool


def record_activity(db, user, xp, now) -> StreakResult:
    st, today = user.stats, local_date(now, user.timezone)
    row = db.get(StreakDay, (user.id, today)) or StreakDay(user_id=user.id, local_date=today)
    row.xp = (row.xp or 0) + xp
    row.lessons = (row.lessons or 0) + 1
    db.add(row)
    last = st.last_active_date
    if last == today:
        return StreakResult(st.streak_count, extended=False)
    if last is None:
        st.streak_count = 1
    else:
        missed = (today - last).days - 1
        if missed <= 0:
            st.streak_count += 1
        elif missed <= st.streak_freezes:  # freezes cover every missed day
            for i in range(missed):
                db.merge(StreakDay(user_id=user.id, local_date=last + timedelta(days=i + 1),
                                   xp=0, lessons=0, frozen=True))
            st.streak_freezes -= missed
            st.streak_count += 1
        else:
            st.streak_count = 1  # streak lost
    st.longest_streak = max(st.longest_streak, st.streak_count)
    st.last_active_date = today
    return StreakResult(st.streak_count, extended=True)


def displayed_streak(st, today) -> tuple[int, str]:
    if st.last_active_date is None:
        return 0, "none"
    gap = (today - st.last_active_date).days
    if gap <= 0:
        return st.streak_count, "safe"
    if gap == 1:
        return st.streak_count, "at_risk"
    if gap - 1 <= st.streak_freezes:
        return st.streak_count, "protected"
    return 0, "lost"


REPAIR_MAX_MISSED = 3  # a lost streak can be repaired for up to 3 missed days


def repairable(st, today) -> bool:
    """True when the streak was lost only recently and had a count worth saving."""
    if st.last_active_date is None or st.streak_count < 1:
        return False
    return displayed_streak(st, today)[1] == "lost" and (today - st.last_active_date).days - 1 <= REPAIR_MAX_MISSED


def repair(db, user, today) -> int:
    """Back-fill the missed days as frozen so the old streak is alive again (at risk today)."""
    st = user.stats
    for i in range((today - st.last_active_date).days - 1):
        db.merge(StreakDay(user_id=user.id, local_date=st.last_active_date + timedelta(days=i + 1),
                           xp=0, lessons=0, frozen=True))
    st.last_active_date = today - timedelta(days=1)
    return st.streak_count

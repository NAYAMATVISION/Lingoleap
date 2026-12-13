from datetime import timedelta

from app.core.config import settings
from app.core.errors import OutOfHearts
from app.models import HeartEvent

HEART_MAX = 5
REGEN = settings.heart_regen_seconds  # 4h default; set 300 for live demos


def sync(stats, now) -> None:
    if stats.hearts >= HEART_MAX:
        stats.hearts, stats.hearts_anchor_at = HEART_MAX, now  # keep anchor fresh while full
        return
    gained = int((now - stats.hearts_anchor_at).total_seconds() // REGEN)
    if gained > 0:
        stats.hearts = min(HEART_MAX, stats.hearts + gained)
        stats.hearts_anchor_at = now if stats.hearts == HEART_MAX else \
            stats.hearts_anchor_at + timedelta(seconds=gained * REGEN)  # carry the remainder


def seconds_to_next(stats, now) -> int | None:
    if stats.hearts >= HEART_MAX:
        return None
    return max(0, REGEN - int((now - stats.hearts_anchor_at).total_seconds()))


def lose(db, user, now, reason="wrong_answer") -> int:
    st = user.stats
    sync(st, now)
    if st.hearts == 0:
        raise OutOfHearts("Out of hearts", seconds_to_next=seconds_to_next(st, now))
    if st.hearts == HEART_MAX:
        st.hearts_anchor_at = now  # timer starts leaving full
    st.hearts -= 1
    db.add(HeartEvent(user_id=user.id, delta=-1, reason=reason, occurred_at=now))
    return st.hearts


def gain(db, user, n, now, reason) -> None:  # practice reward or gem refill
    st = user.stats
    sync(st, now)
    st.hearts = min(HEART_MAX, st.hearts + n)
    db.add(HeartEvent(user_id=user.id, delta=n, reason=reason, occurred_at=now))

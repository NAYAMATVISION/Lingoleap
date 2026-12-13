"""Account-level actions: wipe progress, delete an account."""
from datetime import UTC, datetime

from sqlalchemy import delete

from app.models import (
    GemTransaction,
    HeartEvent,
    LeagueMembership,
    LessonAttempt,
    StreakDay,
    UserAchievement,
    UserConceptMemory,
    UserQuest,
    UserSkillProgress,
    XpEvent,
)

PROGRESS_TABLES = (XpEvent, StreakDay, HeartEvent, GemTransaction, LeagueMembership, UserSkillProgress,
                   UserConceptMemory, UserQuest, UserAchievement, LessonAttempt)


def reset_progress(db, user) -> None:
    """Back to a brand-new learner: same login, profile and settings, all learning data gone."""
    for model in PROGRESS_TABLES:
        db.execute(delete(model).where(model.user_id == user.id))
    db.expire_all()
    st = user.stats
    st.total_xp = st.gems = st.streak_count = st.longest_streak = st.streak_freezes = 0
    st.hearts, st.hearts_anchor_at = 5, datetime.now(UTC)
    st.last_active_date = st.xp_boost_until = None
    user.time_offset_s = 0


def delete_account(db, user) -> None:
    """Remove the user and everything they own (foreign keys cascade)."""
    for model in PROGRESS_TABLES:
        db.execute(delete(model).where(model.user_id == user.id))
    db.expire_all()
    db.delete(user)

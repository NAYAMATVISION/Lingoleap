from sqlalchemy import func, select

from app.models import Achievement, LessonAttempt, User, UserAchievement


def _passed(db, u, perfect=False):
    q = select(func.count()).select_from(LessonAttempt).where(LessonAttempt.user_id == u.id,
                                                              LessonAttempt.status == "passed")
    return db.scalar(q.where(LessonAttempt.wrong_count == 0) if perfect else q) or 0


METRICS = {
    "streak_days": lambda db, u: u.stats.longest_streak,
    "total_xp": lambda db, u: u.stats.total_xp,
    "lessons": lambda db, u: _passed(db, u),
    "perfect_lessons": lambda db, u: _passed(db, u, perfect=True),
}


def evaluate(db, user_id, now) -> list[dict]:
    """Recomputes every badge; returns the ones that reached a new tier."""
    user, unlocked = db.get(User, user_id), []
    for ach in db.scalars(select(Achievement).order_by(Achievement.id)):
        fn = METRICS.get(ach.metric)
        if fn is None:
            continue
        value = fn(db, user)
        tier = sum(1 for t in ach.tiers if value >= t)
        row = db.get(UserAchievement, (user_id, ach.id))
        if row is None:
            row = UserAchievement(user_id=user_id, achievement_id=ach.id, tier=0, progress=0)
            db.add(row)
        row.progress = value
        if tier > row.tier:
            row.tier, row.unlocked_at = tier, now
            unlocked.append({"code": ach.code, "title": ach.title, "name": ach.title, "icon": ach.icon,
                             "tier": tier})
    db.flush()
    return unlocked


def listing(db, user) -> list[dict]:
    """All badges with this learner's tier and progress (read-only)."""
    out = []
    for ach in db.scalars(select(Achievement).order_by(Achievement.id)):
        fn = METRICS.get(ach.metric)
        value = fn(db, user) if fn else 0
        tier = sum(1 for t in ach.tiers if value >= t)
        row = db.get(UserAchievement, (user.id, ach.id))
        out.append({"code": ach.code, "title": ach.title, "description": ach.description, "icon": ach.icon,
                    "tiers": ach.tiers, "tier": tier, "progress": value,
                    "next_target": ach.tiers[tier] if tier < len(ach.tiers) else None,
                    "unlocked_at": row.unlocked_at.isoformat() if row and row.unlocked_at else None})
    return out

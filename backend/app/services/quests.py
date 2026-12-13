from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select, update

from app.core.errors import DomainError, NotFound
from app.models import GemTransaction, QuestDefinition, UserQuest


class AlreadyClaimed(DomainError):
    status = 409
    code = "ALREADY_CLAIMED"


class NotComplete(DomainError):
    status = 409
    code = "QUEST_NOT_COMPLETE"


def ensure_today(db, user_id, day) -> list[tuple[UserQuest, QuestDefinition]]:
    """Lazily creates today's quest rows (one per daily definition)."""
    out = []
    for d in db.scalars(select(QuestDefinition).where(QuestDefinition.period == "daily")
                        .order_by(QuestDefinition.id)):
        q = db.scalar(select(UserQuest).where(UserQuest.user_id == user_id, UserQuest.definition_id == d.id,
                                              UserQuest.local_date == day))
        if q is None:
            q = UserQuest(user_id=user_id, definition_id=d.id, local_date=day, progress=0, claimed=False)
            db.add(q)
            db.flush()
        out.append((q, d))
    return out


def bump(db, user_id, day, metric, n) -> list[dict]:
    """Adds n to every quest of this metric. Returns the quests that changed."""
    changed = []
    for q, d in ensure_today(db, user_id, day):
        if d.metric != metric or q.progress >= d.target:
            continue
        q.progress = min(d.target, q.progress + n)
        changed.append(dto(q, d))
    db.flush()
    return changed


def dto(q, d) -> dict:
    return {"id": q.id, "code": d.code, "title": d.title, "metric": d.metric, "progress": q.progress,
            "target": d.target, "reward_gems": d.reward_gems, "completed": q.progress >= d.target,
            "claimed": q.claimed}


def today(db, user, now, day) -> dict:
    end = datetime.combine(day + timedelta(days=1), time.min, tzinfo=ZoneInfo(user.timezone))
    return {"date": day.isoformat(), "seconds_left": max(0, int((end - now).total_seconds())),
            "quests": [dto(q, d) for q, d in ensure_today(db, user.id, day)]}


def claim(db, user, quest_id, now) -> dict:
    q = db.get(UserQuest, quest_id)
    if q is None or q.user_id != user.id:
        raise NotFound("Quest not found")
    d = db.get(QuestDefinition, q.definition_id)
    if q.progress < d.target:
        raise NotComplete("Finish the quest first")
    won = db.execute(update(UserQuest).where(UserQuest.id == q.id, UserQuest.claimed.is_(False))
                     .values(claimed=True))  # atomic: a double click pays once
    if won.rowcount == 0:
        raise AlreadyClaimed("Reward already claimed")
    db.refresh(q)
    user.stats.gems += d.reward_gems
    db.add(GemTransaction(user_id=user.id, delta=d.reward_gems, reason="quest", ref=d.code, occurred_at=now))
    return {"gems": user.stats.gems, "quest": dto(q, d)}

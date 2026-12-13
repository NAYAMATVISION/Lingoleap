from dataclasses import dataclass

from sqlalchemy import func, select

from app.core.clock import local_date
from app.models import XpEvent
from app.services import league

BASE = {"lesson": 10, "practice": 6, "test": 20}


@dataclass
class XpLine:
    label: str
    xp: int


def breakdown(a, stats, now, kind="lesson") -> list[XpLine]:
    total_q = a.correct_count + a.wrong_count
    acc = a.correct_count / total_q if total_q else 1.0
    lines = [XpLine("Lesson", BASE[kind])]
    bonus = round(5 * max(0.0, (acc - 0.7) / 0.3))  # 0 at 70% or less, 5 at 100%
    if bonus:
        lines.append(XpLine("Accuracy", bonus))
    if a.max_combo >= 8:
        lines.append(XpLine("Combo", 3))
    elif a.max_combo >= 5:
        lines.append(XpLine("Combo", 2))
    if a.wrong_count == 0:
        lines.append(XpLine("Flawless", 2))
    if stats.xp_boost_until and stats.xp_boost_until > now:
        lines.append(XpLine("Double XP", sum(l.xp for l in lines)))
    return lines


def award(db, user, amount, source, ref_id, now) -> None:
    d = local_date(now, user.timezone)
    db.add(XpEvent(user_id=user.id, amount=amount, source=source, ref_id=ref_id,
                   occurred_at=now, local_date=d))
    user.stats.total_xp += amount
    league.add_weekly_xp(db, user, amount, now)


def xp_today(db, user, now) -> int:
    return db.scalar(select(func.coalesce(func.sum(XpEvent.amount), 0)).where(
        XpEvent.user_id == user.id, XpEvent.local_date == local_date(now, user.timezone)))

# Goal crossing is detected inside complete(): crossed = before < user.daily_goal_xp <= before + gained

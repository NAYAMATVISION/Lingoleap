"""Learner insights: XP per day, accuracy per skill, weakest words and a forecast. Everything comes from existing ledgers."""
from collections import defaultdict
from datetime import timedelta

from sqlalchemy import func, select

from app.core.clock import local_date
from app.models import AttemptAnswer, Concept, Exercise, Lesson, LessonAttempt, Skill, UserConceptMemory, XpEvent
from app.services import srs

DAYS = 14


def xp_per_day(db, user, today) -> list[dict]:
    start = today - timedelta(days=DAYS - 1)
    rows = db.execute(select(XpEvent.local_date, func.sum(XpEvent.amount)).where(
        XpEvent.user_id == user.id, XpEvent.local_date >= start).group_by(XpEvent.local_date)).all()
    by_day = {d: int(total) for d, total in rows}
    days = [start + timedelta(days=i) for i in range(DAYS)]
    return [{"date": d.isoformat(), "xp": by_day.get(d, 0)} for d in days]


def skill_accuracy(db, user) -> list[dict]:
    q = (select(Skill.id, Skill.title, AttemptAnswer.is_correct)
         .join(Lesson, Lesson.skill_id == Skill.id).join(Exercise, Exercise.lesson_id == Lesson.id)
         .join(AttemptAnswer, AttemptAnswer.exercise_id == Exercise.id)
         .join(LessonAttempt, LessonAttempt.id == AttemptAnswer.attempt_id)
         .where(LessonAttempt.user_id == user.id))
    tally: dict[int, list] = defaultdict(lambda: [0, 0, ""])
    for sid, title, ok in db.execute(q):
        t = tally[sid]
        t[0] += 1
        t[1] += 1 if ok else 0
        t[2] = title
    return [{"skill_id": sid, "title": t[2], "answers": t[0], "accuracy": round(t[1] / t[0], 3)}
            for sid, t in sorted(tally.items())]


def weakest_words(db, user, now, n=5) -> list[dict]:
    rows = db.execute(
        select(Concept.lemma, Concept.translation, UserConceptMemory)
        .join(UserConceptMemory, UserConceptMemory.concept_id == Concept.id)
        .where(UserConceptMemory.user_id == user.id, UserConceptMemory.last_seen_at.is_not(None))).all()
    scored = [(m.lapses, srs.retrievability(m, now), lemma, tr) for lemma, tr, m in rows]
    scored.sort(key=lambda r: (-r[0], r[1]))  # most lapses first, then the faintest memory
    return [{"lemma": lemma, "translation": tr, "lapses": lapses, "strength": round(r, 2)}
            for lapses, r, lemma, tr in scored[:n] if lapses > 0 or r < 0.8]


def forecast(days: list[dict], goal: int, total_xp: int) -> dict:
    last7 = [d["xp"] for d in days[-7:]]
    avg = sum(last7) / 7
    to_next = 1000 - total_xp % 1000
    return {"avg_daily_xp": round(avg, 1), "goal": goal, "goal_days_last_7": sum(1 for x in last7 if x >= goal),
            "projected_week_xp": round(avg * 7), "on_track": avg >= goal, "xp_to_next_thousand": to_next,
            "days_to_next_thousand": None if avg <= 0 else -(-to_next // max(1, round(avg)))}


def build(db, user, now) -> dict:
    days = xp_per_day(db, user, local_date(now, user.timezone))
    return {"xp_per_day": days, "skills": skill_accuracy(db, user), "weakest_words": weakest_words(db, user, now),
            "forecast": forecast(days, user.daily_goal_xp, user.stats.total_xp)}

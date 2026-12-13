from datetime import timedelta

from sqlalchemy import select

from app.models import Exercise, ExerciseConcept, Lesson, UserConceptMemory


def quality(v, time_ms) -> int:
    if not v.correct:
        return 1
    if v.flag == "typo":
        return 3
    return 5 if time_ms < 4000 else 4


def sm2_update(m, q, now) -> None:
    if q < 3:
        m.repetitions, m.interval_days, m.lapses = 0, 1, m.lapses + 1
    else:
        m.repetitions += 1
        m.interval_days = 1 if m.repetitions == 1 else 6 if m.repetitions == 2 \
            else max(1, round(m.interval_days * m.ease))
    m.ease = max(1.3, m.ease + 0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))
    m.due_at, m.last_seen_at, m.last_result = now + timedelta(days=m.interval_days), now, q >= 3


def retrievability(m, now) -> float:
    t = (now - m.last_seen_at).total_seconds() / 86400
    return 0.9 ** (t / max(m.interval_days, 0.5))


def record(db, user, ex, v, time_ms, now) -> None:
    """Update memory for every concept the exercise tests (feeds Practice Hub)."""
    q = quality(v, time_ms)
    for cid in db.scalars(select(ExerciseConcept.concept_id).where(ExerciseConcept.exercise_id == ex.id)):
        m = db.get(UserConceptMemory, (user.id, cid))
        if m is None:  # explicit values: column defaults only apply at flush
            m = UserConceptMemory(user_id=user.id, concept_id=cid, ease=2.5, interval_days=0,
                                  repetitions=0, lapses=0)
            db.add(m)
        sm2_update(m, q, now)


def skill_strength(db, user, skill_id, now) -> float:
    """Average retrievability of all concepts in a skill (0.0 to 1.0)."""
    # Get all concepts for this skill (via exercises in its lessons)
    concept_ids = set()
    for cid in db.scalars(select(ExerciseConcept.concept_id)
                          .join(Exercise, ExerciseConcept.exercise_id == Exercise.id)
                          .join(Lesson, Exercise.lesson_id == Lesson.id)
                          .where(Lesson.skill_id == skill_id)):
        concept_ids.add(cid)
    if not concept_ids:
        return 0.0
    total = 0.0
    count = 0
    for cid in concept_ids:
        m = db.get(UserConceptMemory, (user.id, cid))
        if m:
            total += retrievability(m, now)
        else:
            total += 0.0  # never seen = 0 retrievability
        count += 1
    return total / count if count else 0.0

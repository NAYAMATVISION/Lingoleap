from random import Random

from sqlalchemy import select

from app.core.errors import NotFound
from app.models import (
    AttemptAnswer,
    Exercise,
    ExerciseConcept,
    Lesson,
    LessonAttempt,
    Skill,
    Unit,
    UserConceptMemory,
    UserSkillProgress,
)

N = 10


def _practiced_skill_ids(db, user) -> list[int]:
    ids = db.scalars(select(UserSkillProgress.skill_id).where(UserSkillProgress.user_id == user.id)).all()
    if ids:
        return list(ids)
    first = db.scalar(select(Skill.id).join(Unit, Unit.id == Skill.unit_id).where(
        Unit.course_id == user.active_course_id).order_by(Unit.position, Skill.position))
    return [first] if first else []


def build(db, user, kind, now, n=N) -> list[int]:
    """Exercise ids for a practice session: due reviews, then past mistakes, then random ones."""
    rng = Random(user.id * 1009 + now.toordinal())
    picks: list[int] = []

    def add(ids):
        for i in ids:
            if i not in picks and len(picks) < n:
                picks.append(i)

    if kind in ("review", "hearts"):
        due = db.scalars(select(UserConceptMemory.concept_id).where(
            UserConceptMemory.user_id == user.id, UserConceptMemory.due_at <= now)
            .order_by(UserConceptMemory.due_at).limit(n * 2)).all()
        for cid in due:  # one exercise per due concept
            ids = db.scalars(select(ExerciseConcept.exercise_id).where(ExerciseConcept.concept_id == cid)).all()
            if ids:
                add([rng.choice(sorted(ids))])
    if kind in ("mistakes", "hearts", "review"):
        wrong = db.scalars(select(AttemptAnswer.exercise_id).join(LessonAttempt, LessonAttempt.id ==
                           AttemptAnswer.attempt_id).where(LessonAttempt.user_id == user.id,
                           AttemptAnswer.is_correct.is_(False)).order_by(AttemptAnswer.id.desc())
                           .limit(n * 2)).all()
        add(wrong)
    if len(picks) < n:  # top up from the lessons of skills the learner has started
        pool = db.scalars(select(Exercise.id).join(Lesson, Lesson.id == Exercise.lesson_id).where(
            Lesson.skill_id.in_(_practiced_skill_ids(db, user))).order_by(Exercise.id)).all()
        rng.shuffle(pool)
        add(pool)
    return picks


def start(db, user, kind, now) -> LessonAttempt:
    """Resume an open practice attempt, or create one. Hearts do not matter: this is how you earn one."""
    open_ = db.scalar(select(LessonAttempt).where(LessonAttempt.user_id == user.id,
                      LessonAttempt.kind == "practice", LessonAttempt.status == "in_progress"))
    if open_:
        return open_
    ids = build(db, user, kind, now)
    if not ids:
        raise NotFound("Nothing to practice yet")
    anchor = db.get(Exercise, ids[0]).lesson_id  # the attempt row needs a lesson; XP never touches it
    a = LessonAttempt(user_id=user.id, lesson_id=anchor, kind="practice", queue=ids, base_len=len(ids),
                      requeued_ids=[], combo=0, started_at=now)
    db.add(a)
    db.flush()
    return a

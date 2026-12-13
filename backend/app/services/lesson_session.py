from dataclasses import dataclass
from random import Random

from sqlalchemy import select, update

from app.core.clock import local_date
from app.core.errors import AttemptClosed, BadAnswer, NotFinished, NotFound, OutOfHearts, OutOfOrder, SkillLocked
from app.domain import bus
from app.domain.events import LessonCompleted
from app.models import AttemptAnswer, Concept, Exercise, Lesson, LessonAttempt, Skill, Unit, UserSkillProgress, XpEvent
from app.schemas.exercise import parse_payload, to_public
from app.services import grading, hearts, path, progress, srs, streak, xp
from app.services.grading import norm


@dataclass
class AnswerResult:
    correct: bool
    flag: str | None
    correct_answer: str
    hearts: int
    seconds_to_next_heart: int | None
    combo: int
    progress: float
    requeued: bool
    status: str
    explanation: str | None
    queue: list[int]


def _get_attempt(db, user, attempt_id) -> LessonAttempt:
    a = db.get(LessonAttempt, attempt_id)
    if a is None or a.user_id != user.id:
        raise NotFound("Attempt not found")
    return a


def progress_of(a) -> float:
    if a.status == "passed" or (a.status == "in_progress" and not a.queue):
        return 1.0
    total = a.base_len + len(a.requeued_ids)  # grows on requeue; the client keeps max(prev, next)
    return min(1.0, a.correct_count / total) if total else 0.0


def public_exercises(db, a) -> list[dict]:
    """Remaining exercises in queue order. Seeded shuffle keeps a refresh stable."""
    out = []
    for eid in a.queue:
        ex = db.get(Exercise, eid)
        out.append({"id": ex.id, "type": ex.type,
                    "payload": to_public(parse_payload(ex.payload), Random(a.id * 1_000_003 + ex.id))})
    return out


def start(db, user, lesson_id, now) -> LessonAttempt:
    lesson = db.get(Lesson, lesson_id)
    if lesson is None:
        raise NotFound("Lesson not found")
    hearts.sync(user.stats, now)
    if user.stats.hearts == 0:
        raise OutOfHearts("Out of hearts", seconds_to_next=hearts.seconds_to_next(user.stats, now))
    open_ = db.scalar(select(LessonAttempt).where(
        LessonAttempt.user_id == user.id, LessonAttempt.lesson_id == lesson_id,
        LessonAttempt.status == "in_progress", LessonAttempt.kind == "lesson"))
    if open_:
        return open_  # resume
    if not path.is_unlocked(db, user, lesson.skill_id):
        raise SkillLocked("Finish the previous skill first")
    ids = db.scalars(select(Exercise.id).where(Exercise.lesson_id == lesson_id)
                     .order_by(Exercise.position)).all()
    a = LessonAttempt(user_id=user.id, lesson_id=lesson_id, queue=list(ids), base_len=len(ids),
                      requeued_ids=[], combo=0, started_at=now)
    db.add(a)
    db.flush()
    return a


def vocab_for(db, ex) -> set[str]:
    """Known words of the course (normalised), for the typo collision guard."""
    if ex.type not in ("type_answer", "listen_type", "speak"):
        return set()
    cid = db.scalar(select(Unit.course_id).join(Skill, Skill.unit_id == Unit.id)
                    .join(Lesson, Lesson.skill_id == Skill.id).where(Lesson.id == ex.lesson_id))
    words = set()
    for c in db.scalars(select(Concept).where(Concept.course_id == cid)):
        for w in (c.lemma, c.translation):
            words |= {norm(w), norm(w, keep_accents=False)}
    return words


def answer(db, user, attempt_id, exercise_id, given, time_ms, now) -> AnswerResult:
    a = _get_attempt(db, user, attempt_id)
    if a.status != "in_progress":
        raise AttemptClosed("Attempt is closed")
    if not a.queue or a.queue[0] != exercise_id:
        raise OutOfOrder("Answer the first exercise in the queue")
    ex = db.get(Exercise, exercise_id)
    # "Can't speak/listen now": leaves the queue with no score and no heart lost
    skipped = given == "__skip__" and ex.type in ("speak", "listen_type")
    try:
        v = grading.Verdict(True, "", "skipped") if skipped else grading.grade(ex, given, vocab_for(db, ex))
    except (TypeError, ValueError, AttributeError, KeyError):
        raise BadAnswer("Answer has the wrong shape for this exercise") from None
    queue, requeued = a.queue[1:], False
    if skipped:
        pass
    elif v.correct:
        a.correct_count += 1
        a.combo += 1
        a.max_combo = max(a.max_combo, a.combo)
    else:
        a.wrong_count += 1
        a.combo = 0
        left = user.stats.hearts if a.kind == "practice" else hearts.lose(db, user, now)  # practice is free
        a.hearts_lost += 0 if a.kind == "practice" else 1
        if exercise_id not in a.requeued_ids:
            queue.append(exercise_id)
            a.requeued_ids = a.requeued_ids + [exercise_id]  # reassign so the JSON change is detected
            requeued = True
        if left == 0 and a.kind != "practice":
            a.status, a.finished_at = "failed", now
    a.queue = queue
    db.add(AttemptAnswer(attempt_id=a.id, exercise_id=ex.id, seq=a.correct_count + a.wrong_count,
                         answer=given, is_correct=v.correct, flag=v.flag, time_ms=time_ms, created_at=now))
    if not skipped:
        srs.record(db, user, ex, v, time_ms, now)
    st = user.stats
    return AnswerResult(v.correct, v.flag, v.correct_answer, st.hearts, hearts.seconds_to_next(st, now),
                        a.combo, progress_of(a), requeued, a.status, ex.explanation, queue)


def abandon(db, user, attempt_id, now) -> str:
    a = _get_attempt(db, user, attempt_id)
    if a.status == "abandoned":
        return a.status  # idempotent
    if a.status != "in_progress":
        raise AttemptClosed("Attempt is closed")
    a.status, a.finished_at = "abandoned", now  # no XP, hearts kept
    return a.status


def _accuracy(a) -> float:
    n = a.correct_count + a.wrong_count
    return round(a.correct_count / n, 3) if n else 1.0


def _skill_result(db, user, skill_id, leveled=False) -> dict:
    p = db.get(UserSkillProgress, (user.id, skill_id))
    if p is None:  # practice on a skill the learner has no row for
        return {"id": skill_id, "level": 0, "lessons_done": 0, "leveled_up": False}
    return {"id": skill_id, "level": p.level, "lessons_done": p.lessons_done, "leveled_up": leveled}


def complete(db, user, attempt_id, now) -> dict:
    a = _get_attempt(db, user, attempt_id)
    if a.status == "passed":
        return stored_result(db, user, a)  # idempotent replay
    if a.status != "in_progress":
        raise AttemptClosed("Attempt is closed")
    if a.queue:  # checked in Python: the dossier's JSON-equals-in-SQL check is not portable
        raise NotFinished("Finish every exercise first", remaining=len(a.queue))
    claimed = db.execute(update(LessonAttempt).where(
        LessonAttempt.id == a.id, LessonAttempt.status == "in_progress"
    ).values(status="passed", finished_at=now))  # atomic claim: a concurrent double-click loses
    db.refresh(a)
    if claimed.rowcount == 0:
        if a.status == "passed":
            return stored_result(db, user, a)
        raise AttemptClosed("Attempt is closed")
    lesson = db.get(Lesson, a.lesson_id)
    if a.kind == "practice":  # never moves the path; pays practice XP and one heart
        prog = progress.ProgressResult(lesson.skill_id, 0, 0, False, False)
        kind = "practice"
        hearts.gain(db, user, 1, now, "refill_practice")
    else:
        prog = progress.advance(db, user, lesson, now)
        kind = "lesson" if prog.was_frontier else "practice"
    lines = xp.breakdown(a, user.stats, now, kind)
    total = sum(l.xp for l in lines)
    before = xp.xp_today(db, user, now)
    xp.award(db, user, total, kind, a.id, now)
    if a.kind != "practice":
        db.get(UserSkillProgress, (user.id, prog.skill_id)).xp_earned += total
    st = streak.record_activity(db, user, total, now)
    a.xp_earned, a.duration_ms = total, max(0, int((now - a.started_at).total_seconds() * 1000))
    evt = LessonCompleted(user_id=user.id, attempt_id=a.id, xp=total, now=now, perfect=a.wrong_count == 0,
                          local_date=local_date(now, user.timezone), skill_id=prog.skill_id,
                          leveled=prog.leveled_up)
    bus.emit(db, evt)
    db.flush()
    return {"xp": {"total": total, "lines": [{"label": l.label, "xp": l.xp} for l in lines]},
            "accuracy": _accuracy(a), "duration_ms": a.duration_ms,
            "streak": {"count": st.count, "extended": st.extended},
            "skill": _skill_result(db, user, prog.skill_id, prog.leveled_up),
            "unlocked_skill_ids": prog.unlocked_skill_ids,
            "achievements": evt.achievements, "quests": evt.quests, "league": evt.league,
            "goal_hit": before < user.daily_goal_xp <= before + total,
            "xp_today": before + total, "already_completed": False}


def stored_result(db, user, a) -> dict:
    """Replay of complete(): nothing is awarded twice. Lines are rebuilt from the attempt."""
    src = db.scalar(select(XpEvent.source).where(XpEvent.ref_id == a.id, XpEvent.user_id == user.id,
                                                 XpEvent.source.in_(("lesson", "practice"))))
    lines = xp.breakdown(a, user.stats, a.finished_at, src or "lesson")
    now = a.finished_at
    return {"xp": {"total": a.xp_earned, "lines": [{"label": l.label, "xp": l.xp} for l in lines]},
            "accuracy": _accuracy(a), "duration_ms": a.duration_ms,
            "streak": {"count": user.stats.streak_count, "extended": False},
            "skill": _skill_result(db, user, db.get(Lesson, a.lesson_id).skill_id),
            "unlocked_skill_ids": [], "achievements": [], "quests": [], "league": None,
            "goal_hit": False, "xp_today": xp.xp_today(db, user, now), "already_completed": True}

"""Demo tools. Every route answers 404 unless DEV_TOOLS=1, so a production deploy exposes nothing."""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.clock import local_date, now_for
from app.core.config import settings
from app.core.db import get_db
from app.core.deps import current_user
from app.core.errors import DomainError, ErrorOut_responses, NotFound
from app.models import (
    Course,
    Exercise,
    LessonAttempt,
)
from app.schemas.common import ApiModel
from app.schemas.exercise import parse_payload
from app.seed.run import seed_learner


def dev_only():
    if not settings.dev_tools:
        raise NotFound("Not found")


router = APIRouter(tags=["dev"], dependencies=[Depends(dev_only)], responses=ErrorOut_responses)


class BadTimeTravel(DomainError):
    status = 422
    code = "BAD_TIME_TRAVEL"


class TimeTravelIn(ApiModel):
    days: int = 1
    hours: int = 0


def _clock(user) -> dict:
    now = now_for(user)
    return {"offset_s": user.time_offset_s, "now": now.isoformat(), "local_date": local_date(now, user.timezone).isoformat()}


@router.get("/dev/status")
def status(user=Depends(current_user)):
    return {"enabled": True, **_clock(user)}


@router.post("/dev/time-travel")
def time_travel(body: TimeTravelIn, user=Depends(current_user)):
    """Moves this learner's clock forward (never backwards: bots and weekly XP only grow)."""
    secs = body.days * 86400 + body.hours * 3600
    if not 0 < secs <= 30 * 86400:
        raise BadTimeTravel("Pick between 1 hour and 30 days forward")
    user.time_offset_s += secs  # get_db commits
    return _clock(user)


@router.post("/dev/reset")
def reset(user=Depends(current_user), db: Session = Depends(get_db, scope="function")):
    """Restore this learner to their seeded state (progress, hearts, gems, streak, etc.)."""
    course = db.execute(select(Course).filter_by(slug="es-en")).scalar_one()
    seed_learner(db, course, user.username)
    return _clock(user)


@router.get("/dev/attempts/{attempt_id}/next-solution")
def next_solution(attempt_id: int, user=Depends(current_user), db: Session = Depends(get_db, scope="function")):
    """The solution of the exercise at the head of the queue, for the Playwright test."""
    a = db.get(LessonAttempt, attempt_id)
    if a is None or a.user_id != user.id or not a.queue:
        raise NotFound("No open exercise")
    ex = db.get(Exercise, a.queue[0])
    p = parse_payload(ex.payload)
    out = {"exercise_id": ex.id, "kind": p.kind}
    if p.kind in ("choice", "fill_blank"):
        out["texts"] = [c.text for c in p.choices if c.id in p.correct_ids]
    elif p.kind == "translate_bank":
        out["tokens"] = p.accepted[0].split()
    elif p.kind == "match_pairs":
        out["pairs"] = [list(x) for x in p.pairs]
    else:
        out["text"] = p.accepted[0]
    return out

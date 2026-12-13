"""Placement test endpoints."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import current_user
from app.core.errors import ErrorOut_responses
from app.models import Exercise, Lesson, Skill, Unit, UserSkillProgress
from app.services.placement import PlacementState, answer_placement, get_skills_in_order, start_placement

router = APIRouter(tags=["placement"], responses=ErrorOut_responses)


class PlacementStartOut(BaseModel):
    exercise_id: int
    skill_id: int
    exercise: dict  # public payload
    jump_to_unit_id: int | None = None


class PlacementAnswerIn(BaseModel):
    exercise_id: int = Field(..., ge=1)
    answer: dict | list | str
    time_ms: int = 0


class PlacementAnswerOut(BaseModel):
    correct: bool
    next_exercise: dict | None = None
    jump_to_unit_id: int | None = None


# In-memory state store (in production, use Redis or DB)
_placement_states: dict[int, PlacementState] = {}


def _exercise_to_public(ex: Exercise) -> dict:
    from random import Random

    from app.schemas.exercise import parse_payload, to_public
    p = parse_payload(ex.payload)
    return to_public(p, Random(ex.id))


def _get_skill_for_exercise(db: Session, ex: Exercise) -> Skill | None:
    """Get the skill for an exercise via its lesson."""
    lesson = db.get(Lesson, ex.lesson_id)
    if lesson:
        return db.get(Skill, lesson.skill_id)
    return None


def _unlock_before(db: Session, user_id: int, unit_id: int) -> None:
    """Mark every skill in earlier units as level 1, which opens the chosen unit."""
    target = db.get(Unit, unit_id)
    earlier = db.scalars(select(Skill).join(Unit, Skill.unit_id == Unit.id).where(
        Unit.course_id == target.course_id, Unit.position < target.position))
    for s in earlier:
        p = db.get(UserSkillProgress, (user_id, s.id))
        if p is None:
            db.add(UserSkillProgress(user_id=user_id, skill_id=s.id, level=1, lessons_done=0, xp_earned=0))
        else:
            p.level = max(p.level, 1)


@router.post("/placement/start", response_model=PlacementStartOut)
def placement_start(user=Depends(current_user), db: Session = Depends(get_db, scope="function")):
    """Start a placement test. Returns the first exercise."""
    state, ex = start_placement(db)
    if ex is None:
        # No skills/exercises - return first unit
        unit = db.scalars(select(Unit).order_by(Unit.position)).first()
        return PlacementStartOut(exercise_id=0, skill_id=0, exercise={}, jump_to_unit_id=unit.id if unit else 1)
    _placement_states[user.id] = state
    skill = _get_skill_for_exercise(db, ex)
    return PlacementStartOut(
        exercise_id=ex.id,
        skill_id=skill.id if skill else 0,
        exercise=_exercise_to_public(ex),
        jump_to_unit_id=None
    )


@router.post("/placement/answer", response_model=PlacementAnswerOut)
def placement_answer(body: PlacementAnswerIn, user=Depends(current_user), db: Session = Depends(get_db, scope="function")):
    """Answer a placement exercise. Returns next exercise or unit to jump to."""
    state = _placement_states.get(user.id)
    if state is None:
        # Start fresh if no state
        state, ex = start_placement(db)
        _placement_states[user.id] = state
        if ex is None:
            unit = db.scalars(select(Unit).order_by(Unit.position)).first()
            return PlacementAnswerOut(correct=False, jump_to_unit_id=unit.id if unit else 1)

    ex = db.get(Exercise, body.exercise_id)
    if ex is None:
        return PlacementAnswerOut(correct=False)

    # Grade the answer using the same logic as lessons
    from app.schemas.exercise import parse_payload
    from app.services.grading import grade
    parse_payload(ex.payload)
    # For placement, use empty vocab (no typo collision guard needed)
    v = grade(ex, body.answer, set())

    skill = _get_skill_for_exercise(db, ex)
    state, next_ex, jump_unit = answer_placement(db, state, skill.id if skill else 0, ex.id, v.correct)

    if jump_unit is not None:
        _unlock_before(db, user.id, jump_unit)
        # Placement complete
        _placement_states.pop(user.id, None)
        return PlacementAnswerOut(correct=v.correct, jump_to_unit_id=jump_unit)

    if next_ex:
        next_skill = _get_skill_for_exercise(db, next_ex)
        return PlacementAnswerOut(
            correct=v.correct,
            next_exercise={
                "exercise_id": next_ex.id,
                "skill_id": next_skill.id if next_skill else 0,
                "exercise": _exercise_to_public(next_ex)
            }
        )

    # No more exercises
    _placement_states.pop(user.id, None)
    last_skill = get_skills_in_order(db)[-1] if get_skills_in_order(db) else None
    unit = db.get(Unit, last_skill.unit_id) if last_skill else None
    return PlacementAnswerOut(correct=v.correct, jump_to_unit_id=unit.id if unit else 1)
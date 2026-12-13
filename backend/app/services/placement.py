"""Placement test: walk skills in order, return the unit to jump to."""
from dataclasses import dataclass
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Exercise, Lesson, Skill, Unit


@dataclass
class PlacementState:
    skill_index: int = 0
    exercise_index: int = 0
    correct: int = 0
    total: int = 0
    skill_results: dict[int, tuple[int, int]] = None  # skill_id -> (correct, total)

    def __post_init__(self):
        if self.skill_results is None:
            self.skill_results = {}


def get_skills_in_order(db: Session) -> list[Skill]:
    """Get all skills ordered by unit position then skill position."""
    return list(db.scalars(select(Skill).join(Unit).order_by(Unit.position, Skill.position)))


def get_exercises_for_skill(db: Session, skill_id: int) -> list[Exercise]:
    """Get exercises from the first level of a skill (up to 3)."""
    lessons = db.scalars(select(Lesson).where(
        Lesson.skill_id == skill_id, Lesson.level_index == 1
    ).order_by(Lesson.position)).all()
    lesson_ids = [l.id for l in lessons]
    if not lesson_ids:
        return []
    exercises = db.scalars(select(Exercise).where(
        Exercise.lesson_id.in_(lesson_ids)
    ).order_by(Exercise.lesson_id, Exercise.position).limit(3)).all()
    return list(exercises)


def start_placement(db: Session) -> tuple[PlacementState, Optional[Exercise]]:
    """Initialize placement test and return first exercise."""
    state = PlacementState()
    skills = get_skills_in_order(db)
    if not skills:
        return state, None
    exercises = get_exercises_for_skill(db, skills[0].id)
    if not exercises:
        return state, None
    state.exercise_index = 1  # Advance to next exercise for next call
    return state, exercises[0]


def answer_placement(db: Session, state: PlacementState, skill_id: int, exercise_id: int,
                     is_correct: bool) -> tuple[PlacementState, Optional[Exercise], Optional[int]]:
    """
    Process an answer and return updated state, next exercise (or None if done),
    and the unit to jump to (or None if not done).
    """
    # Update state
    state.total += 1
    if is_correct:
        state.correct += 1

    # Track per-skill results
    if skill_id not in state.skill_results:
        state.skill_results[skill_id] = (0, 0)
    c, t = state.skill_results[skill_id]
    state.skill_results[skill_id] = (c + (1 if is_correct else 0), t + 1)

    skills = get_skills_in_order(db)
    current_skill = skills[state.skill_index] if state.skill_index < len(skills) else None

    # Check if current skill is done (enough exercises answered)
    if current_skill and state.skill_results.get(current_skill.id, (0, 0))[1] >= 3:
        c, t = state.skill_results[current_skill.id]
        # If less than 2/3 correct, fail this skill -> return its unit
        if c < 2:
            unit = db.get(Unit, current_skill.unit_id)
            return state, None, unit.id if unit else 1
        # Passed this skill, move to next
        state.skill_index += 1
        state.exercise_index = 0
        if state.skill_index >= len(skills):
            # All skills passed -> return last unit
            last_skill = skills[-1]
            unit = db.get(Unit, last_skill.unit_id)
            return state, None, unit.id if unit else 1

    # Get next exercise for current skill
    if state.skill_index < len(skills):
        next_skill = skills[state.skill_index]
        exercises = get_exercises_for_skill(db, next_skill.id)
        if exercises and state.exercise_index < len(exercises):
            ex = exercises[state.exercise_index]
            state.exercise_index += 1
            return state, ex, None

    # No more exercises -> return last unit
    last_skill = skills[-1] if skills else None
    unit = db.get(Unit, last_skill.unit_id) if last_skill else None
    return state, None, unit.id if unit else 1
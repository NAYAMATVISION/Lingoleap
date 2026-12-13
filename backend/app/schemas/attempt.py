from typing import Any

from pydantic import Field

from app.schemas.common import ApiModel


class PublicExercise(ApiModel):
    id: int
    type: str
    payload: dict  # built by schemas.exercise.to_public: never holds solutions


class StartOut(ApiModel):
    attempt_id: int
    hearts: int
    seconds_to_next_heart: int | None
    progress: float
    base_len: int
    combo: int
    queue: list[int]
    exercises: list[PublicExercise]  # in queue order, so a resume continues where the learner stopped


class AnswerIn(ApiModel):
    exercise_id: int
    answer: Any
    time_ms: int = Field(0, ge=0, le=3_600_000)


class AnswerOut(ApiModel):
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


class XpLineOut(ApiModel):
    label: str
    xp: int


class XpOut(ApiModel):
    total: int
    lines: list[XpLineOut]


class StreakResultOut(ApiModel):
    count: int
    extended: bool


class SkillResultOut(ApiModel):
    id: int
    level: int
    lessons_done: int
    leveled_up: bool


class CompleteOut(ApiModel):
    xp: XpOut
    accuracy: float
    duration_ms: int
    streak: StreakResultOut
    skill: SkillResultOut
    unlocked_skill_ids: list[int]
    achievements: list[dict]
    quests: list[dict]
    league: dict | None
    goal_hit: bool
    xp_today: int
    already_completed: bool = False


class AbandonOut(ApiModel):
    status: str

from datetime import datetime

from sqlalchemy import JSON, CheckConstraint, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.clock import UTCDateTime
from app.core.db import Base


class UserSkillProgress(Base):
    __tablename__ = "user_skill_progress"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    skill_id: Mapped[int] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True)
    level: Mapped[int] = mapped_column(default=0)
    lessons_done: Mapped[int] = mapped_column(default=0)
    xp_earned: Mapped[int] = mapped_column(default=0)
    unlocked_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    last_practiced_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    __table_args__ = (CheckConstraint("level BETWEEN 0 AND 5", name="ck_usp_level"),)


class LessonAttempt(Base):
    __tablename__ = "lesson_attempts"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    lesson_id: Mapped[int] = mapped_column(ForeignKey("lessons.id", ondelete="CASCADE"))
    status: Mapped[str] = mapped_column(String(12), default="in_progress")
    queue: Mapped[list] = mapped_column(JSON, default=list)
    base_len: Mapped[int] = mapped_column(default=0)
    started_at: Mapped[datetime] = mapped_column(UTCDateTime)
    finished_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    xp_earned: Mapped[int] = mapped_column(default=0)
    hearts_lost: Mapped[int] = mapped_column(default=0)
    correct_count: Mapped[int] = mapped_column(default=0)
    wrong_count: Mapped[int] = mapped_column(default=0)
    max_combo: Mapped[int] = mapped_column(default=0)
    combo: Mapped[int] = mapped_column(default=0)
    requeued_ids: Mapped[list] = mapped_column(JSON, default=list)
    kind: Mapped[str] = mapped_column(String(10), default="lesson")  # lesson | practice
    duration_ms: Mapped[int] = mapped_column(default=0)
    __table_args__ = (
        CheckConstraint("status IN ('in_progress','passed','failed','abandoned')", name="ck_attempt_status"),
        Index("ix_attempts_user_started", "user_id", "started_at"),
    )


class AttemptAnswer(Base):
    __tablename__ = "attempt_answers"
    id: Mapped[int] = mapped_column(primary_key=True)
    attempt_id: Mapped[int] = mapped_column(ForeignKey("lesson_attempts.id", ondelete="CASCADE"), index=True)
    exercise_id: Mapped[int] = mapped_column(ForeignKey("exercises.id", ondelete="CASCADE"))
    seq: Mapped[int] = mapped_column(default=0)
    answer: Mapped[dict | list | str | None] = mapped_column(JSON)
    is_correct: Mapped[bool]
    flag: Mapped[str | None] = mapped_column(String(12))
    time_ms: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    __table_args__ = (Index("ix_answers_exercise_correct", "exercise_id", "is_correct"),)


class UserConceptMemory(Base):
    __tablename__ = "user_concept_memory"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    concept_id: Mapped[int] = mapped_column(ForeignKey("concepts.id", ondelete="CASCADE"), primary_key=True)
    ease: Mapped[float] = mapped_column(default=2.5)
    interval_days: Mapped[int] = mapped_column(default=0)
    repetitions: Mapped[int] = mapped_column(default=0)
    lapses: Mapped[int] = mapped_column(default=0)
    due_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    last_result: Mapped[bool | None]
    last_seen_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    __table_args__ = (Index("ix_memory_user_due", "user_id", "due_at"),)


class TutorCache(Base):
    """AI tutor explanations keyed by sha1(exercise_id|normalised wrong answer)."""
    __tablename__ = "tutor_cache"
    key: Mapped[str] = mapped_column(String(40), primary_key=True)
    text: Mapped[str]

from sqlalchemy import JSON, CheckConstraint, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class Course(Base):
    __tablename__ = "courses"
    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(32), unique=True)
    from_lang: Mapped[str] = mapped_column(String(8))
    to_lang: Mapped[str] = mapped_column(String(8))
    title: Mapped[str] = mapped_column(String(64))
    cefr_start: Mapped[str] = mapped_column(String(4), default="A1")


class Unit(Base):
    __tablename__ = "units"
    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    position: Mapped[int]
    title: Mapped[str] = mapped_column(String(80))
    description: Mapped[str] = mapped_column(String(200), default="")
    theme_color: Mapped[str] = mapped_column(String(16), default="#58cc02")
    guidebook_md: Mapped[str] = mapped_column(Text, default="")
    skills: Mapped[list["Skill"]] = relationship(back_populates="unit", order_by="Skill.position")
    __table_args__ = (UniqueConstraint("course_id", "position"),)


class Skill(Base):
    __tablename__ = "skills"
    id: Mapped[int] = mapped_column(primary_key=True)
    unit_id: Mapped[int] = mapped_column(ForeignKey("units.id", ondelete="CASCADE"), index=True)
    position: Mapped[int]
    slug: Mapped[str] = mapped_column(String(64), unique=True)
    title: Mapped[str] = mapped_column(String(80))
    icon: Mapped[str] = mapped_column(String(32), default="star")
    max_level: Mapped[int] = mapped_column(default=5)
    lessons_per_level: Mapped[int] = mapped_column(default=4)
    unit: Mapped["Unit"] = relationship(back_populates="skills")
    lessons: Mapped[list["Lesson"]] = relationship(order_by="Lesson.level_index, Lesson.position")
    __table_args__ = (UniqueConstraint("unit_id", "position"),)


class SkillPrerequisite(Base):
    __tablename__ = "skill_prerequisites"
    skill_id: Mapped[int] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True)
    requires_skill_id: Mapped[int] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True)
    __table_args__ = (CheckConstraint("skill_id != requires_skill_id", name="ck_prereq_self"),)


class Lesson(Base):
    __tablename__ = "lessons"
    id: Mapped[int] = mapped_column(primary_key=True)
    skill_id: Mapped[int] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), index=True)
    level_index: Mapped[int]
    position: Mapped[int]
    kind: Mapped[str] = mapped_column(String(12), default="lesson")
    exercises: Mapped[list["Exercise"]] = relationship(order_by="Exercise.position")
    __table_args__ = (
        UniqueConstraint("skill_id", "level_index", "position"),
        CheckConstraint("level_index BETWEEN 1 AND 5", name="ck_lesson_level"),
        CheckConstraint("kind IN ('lesson','practice','test')", name="ck_lesson_kind"),
    )


class Exercise(Base):
    __tablename__ = "exercises"
    id: Mapped[int] = mapped_column(primary_key=True)
    lesson_id: Mapped[int] = mapped_column(ForeignKey("lessons.id", ondelete="CASCADE"))
    position: Mapped[int]
    type: Mapped[str] = mapped_column(String(24))
    difficulty: Mapped[int] = mapped_column(default=1)
    payload: Mapped[dict] = mapped_column(JSON)
    explanation: Mapped[str | None]
    __table_args__ = (
        UniqueConstraint("lesson_id", "position"),
        CheckConstraint("type IN ('choice','translate_bank','match_pairs','fill_blank',"
                        "'type_answer','listen_type','speak')", name="ck_exercise_type"),
        CheckConstraint("difficulty BETWEEN 1 AND 5", name="ck_exercise_diff"),
    )


class Concept(Base):
    __tablename__ = "concepts"
    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"))
    lemma: Mapped[str] = mapped_column(String(64))
    translation: Mapped[str] = mapped_column(String(64))
    pos: Mapped[str | None] = mapped_column(String(16))
    example_sentence: Mapped[str | None]
    audio_text: Mapped[str | None]
    __table_args__ = (UniqueConstraint("course_id", "lemma"),)


class ExerciseConcept(Base):
    __tablename__ = "exercise_concepts"
    exercise_id: Mapped[int] = mapped_column(ForeignKey("exercises.id", ondelete="CASCADE"), primary_key=True)
    concept_id: Mapped[int] = mapped_column(ForeignKey("concepts.id", ondelete="CASCADE"), primary_key=True)

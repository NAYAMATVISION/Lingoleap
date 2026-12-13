# Import every model so Base.metadata is complete (Alembic, create_all).
from app.models.activity import GemTransaction, HeartEvent, StreakDay, XpEvent  # noqa: F401
from app.models.content import Concept, Course, Exercise, ExerciseConcept, Lesson, Skill, SkillPrerequisite, Unit  # noqa: F401
from app.models.league import LeagueCohort, LeagueMembership, LeagueSeason, LeagueTier  # noqa: F401
from app.models.progress import AttemptAnswer, LessonAttempt, TutorCache, UserConceptMemory, UserSkillProgress  # noqa: F401
from app.models.quest import Achievement, QuestDefinition, UserAchievement, UserQuest  # noqa: F401
from app.models.user import PasswordReset, User, UserSettings, UserStats  # noqa: F401

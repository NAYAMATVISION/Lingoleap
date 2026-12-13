from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Date, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.clock import UTCDateTime
from app.core.db import Base


class QuestDefinition(Base):
    __tablename__ = "quest_definitions"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True)
    title: Mapped[str] = mapped_column(String(80))
    metric: Mapped[str] = mapped_column(String(32))
    target: Mapped[int]
    reward_gems: Mapped[int] = mapped_column(default=10)
    period: Mapped[str] = mapped_column(String(12), default="daily")


class UserQuest(Base):
    __tablename__ = "user_quests"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    definition_id: Mapped[int] = mapped_column(ForeignKey("quest_definitions.id", ondelete="CASCADE"))
    local_date: Mapped[date] = mapped_column(Date)
    progress: Mapped[int] = mapped_column(default=0)
    claimed: Mapped[bool] = mapped_column(Boolean, default=False)
    __table_args__ = (UniqueConstraint("user_id", "definition_id", "local_date"),)


class Achievement(Base):
    __tablename__ = "achievements"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True)
    title: Mapped[str] = mapped_column(String(80))
    description: Mapped[str] = mapped_column(String(200), default="")
    icon: Mapped[str] = mapped_column(String(32), default="trophy")
    metric: Mapped[str] = mapped_column(String(32))
    tiers: Mapped[list] = mapped_column(JSON)


class UserAchievement(Base):
    __tablename__ = "user_achievements"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    achievement_id: Mapped[int] = mapped_column(ForeignKey("achievements.id", ondelete="CASCADE"), primary_key=True)
    tier: Mapped[int] = mapped_column(default=0)
    progress: Mapped[int] = mapped_column(default=0)
    unlocked_at: Mapped[datetime | None] = mapped_column(UTCDateTime)

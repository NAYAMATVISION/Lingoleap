from datetime import UTC, date, datetime

from sqlalchemy import Boolean, CheckConstraint, Date, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.clock import UTCDateTime
from app.core.db import Base


def _utcnow() -> datetime:
    return datetime.now(UTC)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(32), unique=True)
    display_name: Mapped[str] = mapped_column(String(64))
    avatar_seed: Mapped[str] = mapped_column(String(32), default="")
    timezone: Mapped[str] = mapped_column(String(48), default="UTC")
    time_offset_s: Mapped[int] = mapped_column(default=0)
    daily_goal_xp: Mapped[int] = mapped_column(default=20)
    active_course_id: Mapped[int | None] = mapped_column(ForeignKey("courses.id", ondelete="SET NULL"))
    password_hash: Mapped[str | None] = mapped_column(String(256))  # null for seeded demo learners (cannot log in)
    email: Mapped[str | None] = mapped_column(String(254), unique=True)  # lower case; null for seeded demo learners
    country: Mapped[str | None] = mapped_column(String(2))              # ISO 3166 alpha-2, e.g. "IN"
    is_bot: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=_utcnow)
    settings: Mapped["UserSettings"] = relationship(uselist=False, cascade="all, delete-orphan")
    stats: Mapped["UserStats"] = relationship(uselist=False, cascade="all, delete-orphan")
    __table_args__ = (CheckConstraint("daily_goal_xp IN (10,20,30,50)", name="ck_user_goal"),)

    @property
    def is_demo(self) -> bool:
        """The shared demo login: its name, email and password are locked so one visitor cannot break it for the next."""
        from app.core.config import settings as cfg
        return cfg.demo_account and self.username == cfg.demo_username


class UserSettings(Base):
    __tablename__ = "user_settings"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    sound_on: Mapped[bool] = mapped_column(Boolean, default=True)
    haptics_on: Mapped[bool] = mapped_column(Boolean, default=True)
    theme: Mapped[str] = mapped_column(String(8), default="system")
    reduce_motion: Mapped[bool] = mapped_column(Boolean, default=False)
    speaking_on: Mapped[bool] = mapped_column(Boolean, default=True)
    __table_args__ = (CheckConstraint("theme IN ('system','light','dark')", name="ck_settings_theme"),)


class UserStats(Base):
    __tablename__ = "user_stats"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    total_xp: Mapped[int] = mapped_column(default=0)
    gems: Mapped[int] = mapped_column(default=0)
    hearts: Mapped[int] = mapped_column(default=5)
    hearts_anchor_at: Mapped[datetime] = mapped_column(UTCDateTime, default=_utcnow)
    streak_count: Mapped[int] = mapped_column(default=0)
    longest_streak: Mapped[int] = mapped_column(default=0)
    last_active_date: Mapped[date | None] = mapped_column(Date)
    streak_freezes: Mapped[int] = mapped_column(default=0)
    xp_boost_until: Mapped[datetime | None] = mapped_column(UTCDateTime)
    __table_args__ = (CheckConstraint("hearts BETWEEN 0 AND 5", name="ck_stats_hearts"),)


class PasswordReset(Base):
    """One-time reset link. Only the SHA-256 of the token is stored, so a database leak cannot be used to reset accounts."""
    __tablename__ = "password_resets"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=_utcnow)

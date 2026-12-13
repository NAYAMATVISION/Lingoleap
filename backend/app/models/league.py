from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.clock import UTCDateTime
from app.core.db import Base


class LeagueTier(Base):
    __tablename__ = "league_tiers"
    id: Mapped[int] = mapped_column(primary_key=True)
    rank: Mapped[int] = mapped_column(unique=True)
    name: Mapped[str] = mapped_column(String(24))


class LeagueSeason(Base):
    __tablename__ = "league_seasons"
    id: Mapped[int] = mapped_column(primary_key=True)
    starts_at: Mapped[datetime] = mapped_column(UTCDateTime)
    ends_at: Mapped[datetime] = mapped_column(UTCDateTime)
    status: Mapped[str] = mapped_column(String(8), default="active")
    __table_args__ = (CheckConstraint("status IN ('active','settled')", name="ck_season_status"),)


class LeagueCohort(Base):
    __tablename__ = "league_cohorts"
    id: Mapped[int] = mapped_column(primary_key=True)
    season_id: Mapped[int] = mapped_column(ForeignKey("league_seasons.id", ondelete="CASCADE"), index=True)
    tier_id: Mapped[int] = mapped_column(ForeignKey("league_tiers.id"))


class LeagueMembership(Base):
    __tablename__ = "league_memberships"
    id: Mapped[int] = mapped_column(primary_key=True)
    cohort_id: Mapped[int] = mapped_column(ForeignKey("league_cohorts.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    weekly_xp: Mapped[int] = mapped_column(default=0)
    final_rank: Mapped[int | None]
    result: Mapped[str | None] = mapped_column(String(10))
    __table_args__ = (
        UniqueConstraint("cohort_id", "user_id"),
        CheckConstraint("result IS NULL OR result IN ('promoted','stayed','demoted')", name="ck_member_result"),
        Index("ix_members_cohort_xp", "cohort_id", text("weekly_xp DESC")),
    )

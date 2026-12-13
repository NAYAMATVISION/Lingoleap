from datetime import timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.clock import local_date, now_for
from app.core.db import get_db
from app.core.deps import current_user
from app.core.errors import ErrorOut_responses, NotFound
from app.models import LeagueCohort, LeagueSeason, LeagueTier, LessonAttempt, User, XpEvent
from app.services import achievements, league, streak

router = APIRouter(tags=["profile"], responses=ErrorOut_responses)


@router.get("/achievements")
def all_achievements(user=Depends(current_user), db: Session = Depends(get_db, scope="function")):
    return {"achievements": achievements.listing(db, user)}


@router.get("/profile/{username}")
def profile(username: str, viewer=Depends(current_user), db: Session = Depends(get_db, scope="function")):
    u = db.scalar(select(User).where(User.username == username, User.is_bot.is_(False)))
    if u is None:
        raise NotFound("No such learner")
    now = now_for(viewer)
    today = local_date(now, u.timezone)
    rows = db.execute(select(XpEvent.local_date, func.sum(XpEvent.amount)).where(
        XpEvent.user_id == u.id, XpEvent.local_date > today - timedelta(days=120))
        .group_by(XpEvent.local_date)).all()
    passed = select(func.count()).select_from(LessonAttempt).where(LessonAttempt.user_id == u.id,
                                                                    LessonAttempt.status == "passed")
    season = db.scalars(select(LeagueSeason).where(LeagueSeason.status == "active")
                        .order_by(LeagueSeason.id.desc())).first()
    m = league.membership_of(db, u, season) if season else None
    tier = db.scalar(select(LeagueTier.name).join(LeagueCohort, LeagueCohort.tier_id == LeagueTier.id)
                     .where(LeagueCohort.id == m.cohort_id)) if m else None
    count, state = streak.displayed_streak(u.stats, today)
    return {"username": u.username, "display_name": u.display_name, "avatar_seed": u.avatar_seed,
            "is_me": u.id == viewer.id, "joined": u.created_at.isoformat(),
            "stats": {"total_xp": u.stats.total_xp, "streak": count, "streak_state": state,
                      "longest_streak": u.stats.longest_streak,
                      "lessons": db.scalar(passed) or 0,
                      "perfect_lessons": db.scalar(passed.where(LessonAttempt.wrong_count == 0)) or 0,
                      "league": tier},
            "heatmap": [{"date": d.isoformat(), "xp": int(x)} for d, x in sorted(rows)],
            "achievements": achievements.listing(db, u)}

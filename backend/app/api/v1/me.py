from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.clock import local_date, now_for
from app.core.db import get_db
from app.core.deps import current_user
from app.schemas.common import MeOut, StatsOut
from app.schemas.profile import SettingsPatch
from app.services import hearts, streak, xp

router = APIRouter(tags=["me"])


@router.get("/me", response_model=MeOut)
def me(user=Depends(current_user)):
    return user


@router.get("/me/stats", response_model=StatsOut)
def me_stats(user=Depends(current_user), db: Session = Depends(get_db, scope="function")):
    now, st = now_for(user), user.stats
    hearts.sync(st, now)  # runs on read; committed by get_db
    count, state = streak.displayed_streak(st, local_date(now, user.timezone))
    return StatsOut(hearts=st.hearts, seconds_to_next_heart=hearts.seconds_to_next(st, now),
                    streak={"count": count, "state": state}, total_xp=st.total_xp, gems=st.gems,
                    xp_today=xp.xp_today(db, user, now), goal=user.daily_goal_xp)


@router.patch("/me/settings", response_model=MeOut)
def patch_settings(body: SettingsPatch, user=Depends(current_user)):
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(user if k == "daily_goal_xp" else user.settings, k, v)  # validated enums; get_db commits
    return user

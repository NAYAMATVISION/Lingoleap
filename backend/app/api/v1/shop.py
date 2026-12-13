from datetime import timedelta

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.clock import local_date, now_for
from app.core.db import get_db
from app.core.deps import current_user
from app.core.errors import DomainError, ErrorOut_responses, InsufficientGems
from app.models import GemTransaction
from app.schemas.profile import PurchaseIn
from app.services import hearts, streak

router = APIRouter(tags=["shop"], responses=ErrorOut_responses)

REFILL_COST = 350
ITEMS = {  # id: (title, cost, description)
    "heart_refill": ("Heart refill", REFILL_COST, "Fill all your hearts"),
    "streak_freeze": ("Streak freeze", 200, "Protects your streak for one missed day (max 2)"),
    "xp_boost": ("Double XP", 100, "Double XP on lessons for 15 minutes"),
    "streak_repair": ("Streak repair", 300, "Win back a streak lost in the last 3 days"),
}


class HeartsFull(DomainError):
    status = 409
    code = "HEARTS_FULL"


class FreezeLimit(DomainError):
    status = 409
    code = "FREEZE_LIMIT"


class NotRepairable(DomainError):
    status = 409
    code = "NOT_REPAIRABLE"


def _pay(db, user, item, now):
    st, cost = user.stats, ITEMS[item][1]
    if st.gems < cost:
        raise InsufficientGems("Not enough gems", needed=cost, have=st.gems)
    st.gems -= cost
    db.add(GemTransaction(user_id=user.id, delta=-cost, reason=f"shop_{item}", ref=item, occurred_at=now))


def refill(db, user, now) -> dict:
    st = user.stats
    hearts.sync(st, now)
    if st.hearts >= hearts.HEART_MAX:
        raise HeartsFull("Your hearts are already full")
    _pay(db, user, "heart_refill", now)
    hearts.gain(db, user, hearts.HEART_MAX, now, "refill_gems")  # full hearts, so the lesson can restart
    return {"hearts": st.hearts, "gems": st.gems, "seconds_to_next_heart": hearts.seconds_to_next(st, now)}


@router.post("/hearts/refill")
def refill_hearts(user=Depends(current_user), db: Session = Depends(get_db, scope="function")):
    return refill(db, user, now_for(user))


@router.get("/shop")
def shop(user=Depends(current_user)):
    st = user.stats
    can_repair = streak.repairable(st, local_date(now_for(user), user.timezone))
    return {"gems": st.gems, "streak_freezes": st.streak_freezes, "hearts": st.hearts,
            "items": [{"id": k, "title": t, "cost": c, "description": d, "available": k != "streak_repair" or can_repair}
                      for k, (t, c, d) in ITEMS.items()]}


@router.post("/shop/purchase")
def purchase(body: PurchaseIn, user=Depends(current_user), db: Session = Depends(get_db, scope="function")):
    now, st = now_for(user), user.stats
    if body.item == "heart_refill":
        refill(db, user, now)
    elif body.item == "streak_freeze":
        if st.streak_freezes >= 2:
            raise FreezeLimit("You already have 2 streak freezes")
        _pay(db, user, "streak_freeze", now)
        st.streak_freezes += 1
    elif body.item == "streak_repair":
        today = local_date(now, user.timezone)
        if not streak.repairable(st, today):
            raise NotRepairable("There is no recent streak to repair")
        _pay(db, user, "streak_repair", now)
        streak.repair(db, user, today)
    else:
        _pay(db, user, "xp_boost", now)
        st.xp_boost_until = max(st.xp_boost_until or now, now) + timedelta(minutes=15)
    return {"gems": st.gems, "hearts": st.hearts, "streak_freezes": st.streak_freezes,
            "streak": streak.displayed_streak(st, local_date(now, user.timezone))[0],
            "xp_boost_until": st.xp_boost_until.isoformat() if st.xp_boost_until else None}

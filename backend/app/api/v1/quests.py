from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.clock import local_date, now_for
from app.core.db import get_db
from app.core.deps import current_user
from app.core.errors import ErrorOut_responses
from app.services import quests

router = APIRouter(tags=["quests"], responses=ErrorOut_responses)


@router.get("/quests")
def list_quests(user=Depends(current_user), db: Session = Depends(get_db, scope="function")):
    now = now_for(user)
    return quests.today(db, user, now, local_date(now, user.timezone))


@router.post("/quests/{quest_id}/claim")
def claim_quest(quest_id: int, user=Depends(current_user), db: Session = Depends(get_db, scope="function")):
    return quests.claim(db, user, quest_id, now_for(user))

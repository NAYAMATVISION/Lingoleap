from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.clock import now_for
from app.core.db import get_db
from app.core.deps import current_user
from app.services import league

router = APIRouter(tags=["league"])


@router.get("/leaderboard")
def leaderboard(user=Depends(current_user), db: Session = Depends(get_db, scope="function")):
    return league.table(db, user, now_for(user))  # lazy bot catch-up and settlement; committed by get_db

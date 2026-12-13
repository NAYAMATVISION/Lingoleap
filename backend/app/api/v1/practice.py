from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.clock import now_for
from app.core.db import get_db
from app.core.deps import current_user
from app.core.errors import ErrorOut_responses
from app.schemas.attempt import StartOut
from app.schemas.profile import PracticeIn
from app.services import hearts, lesson_session, practice

router = APIRouter(tags=["practice"])


@router.post("/practice/start", response_model=StartOut, responses=ErrorOut_responses)
def start_practice(body: PracticeIn | None = None, user=Depends(current_user), db: Session = Depends(get_db, scope="function")):
    now = now_for(user)
    a = practice.start(db, user, (body.type if body else "hearts"), now)
    hearts.sync(user.stats, now)
    return StartOut(attempt_id=a.id, hearts=user.stats.hearts,
                    seconds_to_next_heart=hearts.seconds_to_next(user.stats, now),
                    progress=lesson_session.progress_of(a), base_len=a.base_len, combo=a.combo,
                    queue=list(a.queue), exercises=lesson_session.public_exercises(db, a))

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.clock import now_for
from app.core.db import get_db
from app.core.deps import current_user
from app.core.errors import ErrorOut_responses
from app.schemas.attempt import AbandonOut, AnswerIn, AnswerOut, CompleteOut
from app.services import lesson_session

router = APIRouter(tags=["attempts"], responses=ErrorOut_responses)


@router.post("/attempts/{attempt_id}/answer", response_model=AnswerOut)
def answer(attempt_id: int, body: AnswerIn, user=Depends(current_user), db: Session = Depends(get_db, scope="function")):
    r = lesson_session.answer(db, user, attempt_id, body.exercise_id, body.answer, body.time_ms, now_for(user))
    return AnswerOut(**r.__dict__)


@router.post("/attempts/{attempt_id}/complete", response_model=CompleteOut)
def complete(attempt_id: int, user=Depends(current_user), db: Session = Depends(get_db, scope="function")):
    return lesson_session.complete(db, user, attempt_id, now_for(user))


@router.post("/attempts/{attempt_id}/abandon", response_model=AbandonOut)
def abandon(attempt_id: int, user=Depends(current_user), db: Session = Depends(get_db, scope="function")):
    return AbandonOut(status=lesson_session.abandon(db, user, attempt_id, now_for(user)))

"""AI tutor endpoint: explain a wrong answer."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import current_user
from app.core.errors import ErrorOut_responses
from app.services.tutor import explain

router = APIRouter(tags=["ai"], responses=ErrorOut_responses)


class ExplainIn(BaseModel):
    exercise_id: int = Field(..., ge=1)
    wrong_answer: str = Field(..., min_length=1, max_length=500)


class ExplainOut(BaseModel):
    explanation: str


@router.post("/ai/explain", response_model=ExplainOut)
def explain_endpoint(body: ExplainIn, user=Depends(current_user), db: Session = Depends(get_db, scope="function")):
    """Return an explanation for a wrong answer. Cached, rate-limited, with fallback."""
    text = explain(db, user.id, body.exercise_id, body.wrong_answer)
    return ExplainOut(explanation=text)
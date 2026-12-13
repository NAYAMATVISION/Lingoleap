from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.clock import now_for
from app.core.db import get_db
from app.core.deps import current_user
from app.core.errors import ErrorOut_responses, NotFound
from app.models import Concept, Course
from app.services import insights

router = APIRouter(tags=["insights"], responses=ErrorOut_responses)


@router.get("/insights")
def my_insights(user=Depends(current_user), db: Session = Depends(get_db, scope="function")):
    return insights.build(db, user, now_for(user))


@router.get("/courses/{course_id}/hints")
def hints(course_id: int, user=Depends(current_user), db: Session = Depends(get_db, scope="function")):
    """Vocabulary for tap-to-translate: the same word list the learner already sees in lessons, never exercise answers."""
    if db.get(Course, course_id) is None:
        raise NotFound("Course not found")
    rows = db.execute(select(Concept.lemma, Concept.translation, Concept.pos).where(Concept.course_id == course_id)).all()
    return [{"lemma": a, "translation": b, "pos": c} for a, b, c in rows]

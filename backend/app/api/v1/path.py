from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import current_user
from app.core.errors import NotFound
from app.models import Course, Lesson, Skill, Unit
from app.schemas.path import LessonRef, PathOut, SkillDetail
from app.services import path as path_svc

router = APIRouter(tags=["path"])


@router.get("/courses/{course_id}/path", response_model=PathOut)
def course_path(course_id: int, user=Depends(current_user), db: Session = Depends(get_db, scope="function")):
    if db.get(Course, course_id) is None:
        raise NotFound("Course not found")
    return path_svc.build_path(db, user, course_id)


@router.get("/skills/{skill_id}", response_model=SkillDetail)
def skill_detail(skill_id: int, user=Depends(current_user), db: Session = Depends(get_db, scope="function")):
    skill = db.get(Skill, skill_id)
    if skill is None:
        raise NotFound("Skill not found")
    course_id = db.get(Unit, skill.unit_id).course_id
    node = next(n for u in path_svc.build_path(db, user, course_id).units for n in u.skills if n.id == skill_id)
    lessons = db.scalars(select(Lesson).where(Lesson.skill_id == skill_id)
                         .order_by(Lesson.level_index, Lesson.position)).all()
    return SkillDetail(node=node, lessons=[LessonRef.model_validate(l) for l in lessons])

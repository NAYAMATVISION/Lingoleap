"""Profile switcher: pick one of the seeded learners. The cookie is signed, so a client cannot invent a user id."""
from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.db import get_db
from app.core.deps import DEFAULT_USER_ID, sign_cookie
from app.core.errors import ErrorOut_responses, NotFound
from app.models import User
from app.schemas.common import ApiModel


def dev_only():
    if not settings.dev_tools or settings.auth_required:  # the learner switcher would bypass login
        raise NotFound("Not found")


router = APIRouter(tags=["session"], responses=ErrorOut_responses)


class BootstrapIn(ApiModel):
    username: str | None = None


def _learners(db) -> list[User]:
    return list(db.scalars(select(User).where(User.is_bot.is_(False)).order_by(User.id)))


@router.get("/session/learners", dependencies=[Depends(dev_only)])
def learners(db: Session = Depends(get_db, scope="function")):
    return [{"id": u.id, "username": u.username, "display_name": u.display_name, "avatar_seed": u.avatar_seed}
            for u in _learners(db)]


@router.post("/session/bootstrap", dependencies=[Depends(dev_only)])
def bootstrap(response: Response, body: BootstrapIn | None = None, db: Session = Depends(get_db, scope="function")):
    """Sets the `ll_session` cookie for the chosen learner (default: maya)."""
    name = body.username if body and body.username else None
    user = db.scalar(select(User).where(User.username == name)) if name else db.get(User, DEFAULT_USER_ID)
    if user is None or user.is_bot:
        raise NotFound("No such learner")
    response.set_cookie("ll_session", sign_cookie(user.id, user.password_hash), httponly=True, samesite="lax",
                        max_age=60 * 60 * 24 * 30, path="/")
    return {"id": user.id, "username": user.username, "display_name": user.display_name}

"""Edit your profile, restart your progress, delete your account."""
from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.v1.auth import (
    BadCredentials,
    InvalidInput,
    clean_country,
    clean_email,
    clean_timezone,
    clean_username,
    demo_guard,
    email_free,
    username_free,
)
from app.core.config import settings
from app.core.db import get_db
from app.core.deps import COOKIE, current_user
from app.core.passwords import verify_password
from app.schemas.common import ApiModel, MeOut
from app.services import account

router = APIRouter(tags=["account"])


class AccountPatch(ApiModel):
    display_name: str | None = None
    username: str | None = None
    email: str | None = None
    country: str | None = None       # "" clears it
    timezone: str | None = None
    current_password: str | None = None  # required to change the email


class PasswordBody(ApiModel):
    password: str


def _confirm(user, password: str) -> None:
    if not user.password_hash:
        raise InvalidInput("This demo learner has no password, so it cannot be changed or deleted")
    if not verify_password(password, user.password_hash):
        raise BadCredentials("Wrong password")


@router.patch("/me/account", response_model=MeOut)
def patch_account(body: AccountPatch, user=Depends(current_user), db: Session = Depends(get_db, scope="function")):
    if not user.password_hash:
        raise InvalidInput("This demo learner cannot be edited")
    if user.is_demo and (body.username is not None or body.email is not None):
        demo_guard(user)                                    # the name and email of the shared login stay fixed
    if body.display_name is not None:
        name = body.display_name.strip()[:40]
        if not name:
            raise InvalidInput("Enter a display name", field="display_name")
        user.display_name = name
    if body.username is not None and body.username.strip().lower() != user.username:
        new = clean_username(body.username)
        username_free(db, new, user.id)
        user.username = new
    if body.email is not None and body.email.strip().lower() != user.email:
        _confirm(user, body.current_password or "")        # changing the reset address needs the password
        new = clean_email(body.email)
        email_free(db, new, user.id)
        user.email = new
    if body.country is not None:
        user.country = clean_country(body.country)
    if body.timezone is not None:
        user.timezone = clean_timezone(body.timezone, user.timezone)
    db.flush()
    return user


@router.post("/me/restart")
def restart(body: PasswordBody, user=Depends(current_user), db: Session = Depends(get_db, scope="function")):
    _confirm(user, body.password)
    account.reset_progress(db, user)
    return {"ok": True}


@router.delete("/me")
def delete_me(body: PasswordBody, response: Response, user=Depends(current_user),
              db: Session = Depends(get_db, scope="function")):
    demo_guard(user)
    _confirm(user, body.password)
    account.delete_account(db, user)
    response.delete_cookie(COOKIE, path="/", samesite="lax", secure=settings.cookie_secure, httponly=True)
    return {"ok": True}

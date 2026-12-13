import hashlib
import hmac
import time

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.db import get_db
from app.models.user import User

DEFAULT_USER_ID = 1  # only used when AUTH_REQUIRED is off (local dev, demos, tests)
COOKIE = "ll_session"


def _sig(uid: int, exp: int, pw_hash: str | None) -> str:
    # The password hash is part of the signed text, so changing the password logs out every other device.
    fp = hashlib.sha256((pw_hash or "").encode()).hexdigest()[:16]
    return hmac.new(settings.session_secret.encode(), f"{uid}.{exp}.{fp}".encode(), hashlib.sha256).hexdigest()[:32]


def sign_cookie(uid: int, pw_hash: str | None = None, now: float | None = None) -> str:
    exp = int((now if now is not None else time.time()) + settings.session_days * 86400)
    return f"{uid}.{exp}.{_sig(uid, exp, pw_hash)}"


def cookie_uid(value: str | None) -> int | None:
    """The user id named in the cookie. NOT proof of anything until verify_cookie passes."""
    parts = (value or "").split(".")
    return int(parts[0]) if len(parts) == 3 and parts[0].isdigit() else None


def verify_cookie(value: str | None, pw_hash: str | None = None, now: float | None = None) -> int | None:
    parts = (value or "").split(".")
    if len(parts) != 3 or not parts[0].isdigit() or not parts[1].isdigit():
        return None
    uid, exp = int(parts[0]), int(parts[1])
    if exp < (now if now is not None else time.time()):
        return None
    return uid if hmac.compare_digest(_sig(uid, exp, pw_hash), parts[2]) else None


def current_user(request: Request, db: Session = Depends(get_db, scope="function")) -> User:
    raw = request.cookies.get(COOKIE)
    uid = cookie_uid(raw)
    user = db.get(User, uid) if uid else None
    if user is not None and (user.is_bot or verify_cookie(raw, user.password_hash) is None):
        user = None
    if user is None:
        if settings.auth_required:
            raise HTTPException(401, "NOT_AUTHENTICATED")
        user = db.get(User, DEFAULT_USER_ID)
        if user is None:
            raise HTTPException(401, "UNKNOWN_USER")
    return user

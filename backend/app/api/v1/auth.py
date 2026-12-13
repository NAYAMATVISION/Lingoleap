"""Accounts: register, log in (username or email), log out, change password, forgot/reset password.
The session is a signed, expiring cookie (core/deps.py)."""
import hashlib
import re
import secrets
import time
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Response
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.db import get_db
from app.core.deps import COOKIE, current_user, sign_cookie
from app.core.errors import DomainError, ErrorOut_responses, RateLimited
from app.core.passwords import DUMMY_HASH, hash_password, verify_password
from app.models import Course, User
from app.models.user import PasswordReset
from app.schemas.common import ApiModel
from app.seed.run import _new_user
from app.services import mailer

router = APIRouter(tags=["auth"], responses=ErrorOut_responses)

USERNAME_RE = re.compile(r"^[a-z0-9_]{3,20}$")
EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}$")
COUNTRY_RE = re.compile(r"^[A-Z]{2}$")
RESERVED = {"admin", "root", "support", "system", "me", "api", "null", "undefined"}
MIN_PW, MAX_PW = 8, 128
MAX_FAILS, WINDOW_S = 8, 600


class InvalidInput(DomainError):
    status = 422
    code = "INVALID_INPUT"


class BadCredentials(DomainError):
    status = 401
    code = "BAD_CREDENTIALS"


class UsernameTaken(DomainError):
    status = 409
    code = "USERNAME_TAKEN"


class EmailTaken(DomainError):
    status = 409
    code = "EMAIL_TAKEN"


class DemoLocked(DomainError):
    status = 403
    code = "DEMO_ACCOUNT_LOCKED"


def demo_guard(user: User) -> None:
    if user.is_demo:
        raise DemoLocked("The shared demo account is locked so it stays usable for everyone. "
                         "Create your own account to try this.")


class BadResetLink(DomainError):
    status = 400
    code = "INVALID_RESET_LINK"


class RegisterIn(ApiModel):
    username: str
    password: str
    email: str
    display_name: str | None = None
    timezone: str | None = None
    country: str | None = None


class LoginIn(ApiModel):
    username: str  # a username or an email address
    password: str


class PasswordIn(ApiModel):
    current_password: str
    new_password: str


class ForgotIn(ApiModel):
    email: str


class ResetIn(ApiModel):
    token: str
    new_password: str


# --- throttles: in-memory (single worker, like the tutor limiter). ---
_fails: dict[str, list[float]] = {}
_asks: dict[str, list[float]] = {}


def _recent(store: dict[str, list[float]], key: str) -> list[float]:
    now = time.time()
    keep = [t for t in store.get(key, []) if now - t < WINDOW_S]
    if keep:
        store[key] = keep
    else:
        store.pop(key, None)
    return keep


# --- validation shared with api/v1/account.py ---
def check_password_rules(pw: str) -> None:
    if len(pw) < MIN_PW:
        raise InvalidInput(f"Use at least {MIN_PW} characters for your password", field="password")
    if len(pw) > MAX_PW:
        raise InvalidInput(f"Use at most {MAX_PW} characters for your password", field="password")


def clean_username(raw: str) -> str:
    name = raw.strip().lower()
    if not USERNAME_RE.match(name):
        raise InvalidInput("Username: 3 to 20 letters, numbers or underscores", field="username")
    return name


def clean_email(raw: str) -> str:
    email = raw.strip().lower()
    if len(email) > 254 or not EMAIL_RE.match(email):
        raise InvalidInput("Enter a valid email address", field="email")
    return email


def clean_country(raw: str | None) -> str | None:
    code = (raw or "").strip().upper()
    if not code:
        return None
    if not COUNTRY_RE.match(code):
        raise InvalidInput("Pick a country from the list", field="country")
    return code


def clean_timezone(raw: str | None, default: str = "UTC") -> str:
    if not raw:
        return default
    try:
        ZoneInfo(raw)
        return raw
    except Exception:  # unknown zone name
        return default


def username_free(db: Session, name: str, except_id: int | None = None) -> None:
    other = db.scalar(select(User.id).where(User.username == name))
    if name in RESERVED or (other is not None and other != except_id):
        raise UsernameTaken("That username is taken", field="username")


def email_free(db: Session, email: str, except_id: int | None = None) -> None:
    other = db.scalar(select(User.id).where(User.email == email))
    if other is not None and other != except_id:
        raise EmailTaken("An account with that email already exists", field="email")


def _set_session(response: Response, user: User) -> None:
    response.set_cookie(COOKIE, sign_cookie(user.id, user.password_hash), httponly=True, samesite="lax",
                        secure=settings.cookie_secure, max_age=settings.session_days * 86400, path="/")


def _public(user: User) -> dict:
    return {"id": user.id, "username": user.username, "display_name": user.display_name}


@router.post("/auth/register")
def register(body: RegisterIn, response: Response, db: Session = Depends(get_db, scope="function")):
    name = clean_username(body.username)
    username_free(db, name)
    email = clean_email(body.email)
    email_free(db, email)
    check_password_rules(body.password)
    display = (body.display_name or "").strip()[:40] or name
    course = db.scalar(select(Course).order_by(Course.id))
    if course is None:
        raise InvalidInput("The course content is not loaded yet")
    try:
        user = _new_user(db, course, name, display, clean_timezone(body.timezone), email=email,
                         country=clean_country(body.country), password_hash=hash_password(body.password))
    except IntegrityError:  # two sign-ups with the same name or email at once
        db.rollback()
        raise UsernameTaken("That username or email is taken") from None
    _set_session(response, user)
    return _public(user)


@router.post("/auth/login")
def login(body: LoginIn, response: Response, db: Session = Depends(get_db, scope="function")):
    ident = body.username.strip().lower()
    fails = _recent(_fails, ident)
    if len(fails) >= MAX_FAILS:
        wait = int(WINDOW_S - (time.time() - fails[0]))
        raise RateLimited("Too many attempts. Try again in a few minutes.", retry_after_s=wait)
    col = User.email if "@" in ident else User.username
    user = db.scalar(select(User).where(col == ident, User.is_bot.is_(False)))
    ok = verify_password(body.password, user.password_hash if user else DUMMY_HASH)  # same work either way
    if not (user and ok):
        _fails.setdefault(ident, []).append(time.time())
        raise BadCredentials("Wrong username or password")
    _fails.pop(ident, None)
    _set_session(response, user)
    return _public(user)


@router.get("/auth/demo")
def demo_info():
    """What the login screen shows to evaluators. Empty unless DEMO_ACCOUNT=1; the password is public on purpose."""
    if not settings.demo_account:
        return {"enabled": False}
    return {"enabled": True, "username": settings.demo_username, "password": settings.demo_password,
            "repo_url": settings.repo_url}


@router.post("/auth/logout")
def logout(response: Response):
    response.delete_cookie(COOKIE, path="/", samesite="lax", secure=settings.cookie_secure, httponly=True)
    return {"ok": True}


@router.post("/auth/password")
def change_password(body: PasswordIn, response: Response, user=Depends(current_user)):
    demo_guard(user)
    if not user.password_hash:
        raise InvalidInput("This demo learner has no password")
    if not verify_password(body.current_password, user.password_hash):
        raise BadCredentials("Your current password is wrong")
    check_password_rules(body.new_password)
    user.password_hash = hash_password(body.new_password)  # other devices' cookies stop verifying
    _set_session(response, user)                            # this device stays logged in
    return {"ok": True}


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


@router.post("/auth/forgot")
def forgot(body: ForgotIn, db: Session = Depends(get_db, scope="function")):
    """Always answers the same way, so nobody can find out which emails have accounts."""
    email = body.email.strip().lower()
    if len(_recent(_asks, email)) >= 3:                      # at most 3 emails per address per 10 minutes
        return {"ok": True}
    _asks.setdefault(email, []).append(time.time())
    user = db.scalar(select(User).where(User.email == email, User.is_bot.is_(False)))
    if user is not None and user.password_hash and not user.is_demo:
        token = secrets.token_urlsafe(32)
        db.add(PasswordReset(user_id=user.id, token_hash=_digest(token),
                             expires_at=datetime.now(UTC) + timedelta(minutes=settings.reset_minutes)))
        db.commit()  # the link must exist before the email goes out
        link = f"{settings.app_url.rstrip('/')}/reset?token={token}"
        mailer.send(email, "Reset your LingoLeap password",
                    f"Hi {user.display_name},\n\nChoose a new password here (valid for {settings.reset_minutes} minutes):\n"
                    f"{link}\n\nIf you did not ask for this, ignore this email: your password stays the same.\n")
    return {"ok": True}


@router.post("/auth/reset")
def reset(body: ResetIn, db: Session = Depends(get_db, scope="function")):
    row = db.scalar(select(PasswordReset).where(PasswordReset.token_hash == _digest(body.token.strip())))
    if row is None or row.expires_at < datetime.now(UTC):
        raise BadResetLink("This reset link is invalid or has expired. Ask for a new one.")
    check_password_rules(body.new_password)
    user = db.get(User, row.user_id)
    user.password_hash = hash_password(body.new_password)    # every old session cookie stops verifying
    db.execute(delete(PasswordReset).where(PasswordReset.user_id == user.id))  # the link works once
    _fails.pop(user.username, None)
    return {"ok": True}

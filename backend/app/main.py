import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api.v1 import (
    account,
    ai,
    attempts,
    auth,
    dev,
    insights,
    leaderboard,
    lessons,
    me,
    path,
    placement,
    practice,
    profile,
    quests,
    session,
    shop,
)
from app.core.config import settings
from app.core.db import engine
from app.core.errors import install_error_handlers
from app.domain import handlers  # noqa: F401  (registers event handlers)

_weak = settings.session_secret in ("dev-secret-change-me", "change-me") or len(settings.session_secret) < 16
if settings.auth_required and _weak:
    raise RuntimeError("AUTH_REQUIRED is on: set SESSION_SECRET to a long random value (16+ characters)")

app = FastAPI(title="LingoLeap")
install_error_handlers(app)
app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in settings.cors_origins.split(",")],
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
for module in (auth, account, me, insights, path, lessons, attempts, leaderboard, quests, profile, shop,
               practice, session, dev, ai, placement):
    app.include_router(module.router, prefix="/api/v1")


@app.get("/health")
def health():
    """Liveness plus a database ping, for platform health checks."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        return JSONResponse({"ok": False, "db": False}, status_code=503)
    return {"ok": True, "db": True, "sha": os.getenv("GIT_SHA", "dev")}

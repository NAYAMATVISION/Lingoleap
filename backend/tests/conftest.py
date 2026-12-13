from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.db import Base, _sqlite_pragmas
from app.models import User, UserSettings, UserStats

T0 = datetime(2026, 3, 1, 10, tzinfo=UTC)


@pytest.fixture
def db():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    event.listen(engine, "connect", _sqlite_pragmas)
    Base.metadata.create_all(engine)
    with sessionmaker(engine, expire_on_commit=False)() as s:
        yield s


@pytest.fixture
def user(db):
    u = User(username="t", display_name="T", timezone="UTC",
             settings=UserSettings(), stats=UserStats(hearts_anchor_at=T0))
    db.add(u)
    db.flush()
    return u


@pytest.fixture
def stats(user):
    return user.stats

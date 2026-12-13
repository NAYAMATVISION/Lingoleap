from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings

_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=_args)


@event.listens_for(engine, "connect")
def _sqlite_pragmas(conn, _):
    if not settings.database_url.startswith("sqlite"):
        return
    cur = conn.cursor()
    cur.execute("PRAGMA foreign_keys=ON")     # SQLite ignores FKs unless enabled per connection
    cur.execute("PRAGMA journal_mode=WAL")    # readers do not block the writer
    cur.execute("PRAGMA synchronous=NORMAL")
    cur.execute("PRAGMA busy_timeout=5000")
    cur.close()


SessionLocal = sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    with SessionLocal() as db:
        try:
            yield db
            db.commit()  # one transaction per request
        except Exception:
            db.rollback()
            raise

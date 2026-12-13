from random import Random

from sqlalchemy import create_engine, event, func, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.db import Base, _sqlite_pragmas
from app.models import Concept, Exercise, ExerciseConcept, LeagueMembership, Lesson, Skill, StreakDay, User, UserStats, XpEvent
from app.schemas.exercise import parse_payload, to_public
from app.seed.run import run


def make_db():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    event.listen(engine, "connect", _sqlite_pragmas)
    Base.metadata.create_all(engine)
    return sessionmaker(engine, expire_on_commit=False)()


def counts(db):
    return [db.scalar(select(func.count()).select_from(m)) for m in
            (Lesson, Exercise, Concept, ExerciseConcept, Skill, User, LeagueMembership, XpEvent, StreakDay)]


def test_seed_twice_has_no_duplicates():
    db = make_db()
    run(db); db.commit()
    first = counts(db)
    run(db); db.commit()
    assert counts(db) == first
    assert first[0] == 240 and first[1] == 2400        # 12 skills x 5 levels x 4 lessons, 10 exercises each


def test_every_lesson_has_ten_valid_exercises():
    db = make_db()
    run(db); db.commit()
    for lesson in db.scalars(select(Lesson)).all():
        assert [e.position for e in lesson.exercises] == list(range(1, 11))
        for e in lesson.exercises:
            p = parse_payload(e.payload)
            assert p.kind == e.type
            if p.kind in ("translate_bank", "type_answer", "listen_type", "speak"):
                assert p.accepted and all(a.strip() for a in p.accepted)
            if p.kind == "translate_bank":
                assert all(t in p.bank for t in p.accepted[0].split())
            if p.kind in ("choice", "fill_blank"):
                assert len(p.correct_ids) == 1 and p.correct_ids[0] in {c.id for c in p.choices}


def test_public_view_strips_solutions():
    db = make_db()
    run(db); db.commit()
    for e in db.scalars(select(Exercise)).all():
        d = to_public(parse_payload(e.payload), Random(1))
        assert "correct_ids" not in d and "accepted" not in d


def test_learners_and_ledgers():
    db = make_db()
    run(db); db.commit()
    names = {u.username for u in db.scalars(select(User).where(User.is_bot.is_(False)))}
    assert names == {"maya", "new_user", "arjun", "sofia", "dev"}
    assert db.scalar(select(User.id).where(User.username == "maya")) == 1
    for st in db.scalars(select(UserStats)).all():                # counter == SUM(ledger)
        total = db.scalar(select(func.coalesce(func.sum(XpEvent.amount), 0)).where(XpEvent.user_id == st.user_id))
        if st.user_id <= 5:
            assert st.total_xp == total

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.core.db import get_db
from app.core.deps import sign_cookie
from app.core.errors import AttemptClosed, NotFinished, OutOfHearts, OutOfOrder, SkillLocked
from app.main import app
from app.models import Course, Exercise, Lesson, Skill, SkillPrerequisite, Unit, User, UserSkillProgress, XpEvent
from app.schemas.exercise import parse_payload
from app.seed.run import run
from app.services import lesson_session as ls
from app.services import xp
from tests.conftest import T0


def choice(i):
    return dict(kind="choice", prompt=f"q{i}", correct_ids=["a"],
                choices=[dict(id="a", text="yes"), dict(id="b", text="no")])


@pytest.fixture
def world(db, user):
    """Skill A (2 lessons per level) -> skill B. Each lesson has 3 choice exercises (right answer: 'a')."""
    c = Course(slug="t", from_lang="en", to_lang="es", title="T")
    db.add(c)
    db.flush()
    u = Unit(course_id=c.id, position=1, title="U")
    db.add(u)
    db.flush()
    a = Skill(unit_id=u.id, position=1, slug="a", title="A", lessons_per_level=2)
    b = Skill(unit_id=u.id, position=2, slug="b", title="B", lessons_per_level=2)
    db.add_all([a, b])
    db.flush()
    db.add(SkillPrerequisite(skill_id=b.id, requires_skill_id=a.id))
    lessons = {}
    for s, name in ((a, "a"), (b, "b")):
        for pos in (1, 2):
            les = Lesson(skill_id=s.id, level_index=1, position=pos)
            db.add(les)
            db.flush()
            for i in range(3):
                db.add(Exercise(lesson_id=les.id, position=i + 1, type="choice", payload=choice(i)))
            lessons[f"{name}{pos}"] = les.id
    db.flush()
    return SimpleNamespace(a=a.id, b=b.id, **lessons)


def play(db, user, a, answers, now=T0):
    """Answer the queue head with each value in `answers` ('a' right, 'b' wrong)."""
    for given in answers:
        ls.answer(db, user, a.id, a.queue[0], given, 3000, now)


def finish(db, user, lesson_id, now=T0):
    a = ls.start(db, user, lesson_id, now)
    play(db, user, a, ["a"] * 3, now)
    return a, ls.complete(db, user, a.id, now)


def xp_events(db):
    return db.scalar(select(func.count()).select_from(XpEvent))


def test_full_lesson_awards_xp_streak_and_progress(db, user, world):
    a, r = finish(db, user, world.a1)
    assert r["xp"]["total"] == 17  # lesson 10 + accuracy 5 + flawless 2
    assert [l["label"] for l in r["xp"]["lines"]] == ["Lesson", "Accuracy", "Flawless"]
    assert user.stats.total_xp == 17 and r["streak"] == {"count": 1, "extended": True}
    assert r["skill"]["lessons_done"] == 1 and r["accuracy"] == 1.0 and a.status == "passed"


def test_complete_twice_awards_xp_once(db, user, world):
    a, first = finish(db, user, world.a1)
    again = ls.complete(db, user, a.id, T0 + timedelta(minutes=5))
    assert xp_events(db) == 1 and user.stats.total_xp == 17
    assert again["xp"]["total"] == first["xp"]["total"] and again["already_completed"] is True
    assert db.get(UserSkillProgress, (user.id, world.a)).lessons_done == 1  # progress not advanced twice


def test_complete_before_finished_is_rejected(db, user, world):
    a = ls.start(db, user, world.a1, T0)
    play(db, user, a, ["a"])
    with pytest.raises(NotFinished):
        ls.complete(db, user, a.id, T0)
    assert xp_events(db) == 0


def test_wrong_answer_costs_heart_and_requeues_once(db, user, world):
    a = ls.start(db, user, world.a1, T0)
    first = a.queue[0]
    r = ls.answer(db, user, a.id, first, "b", 1000, T0)
    assert (r.correct, r.hearts, r.requeued, r.queue[-1]) == (False, 4, True, first) and len(r.queue) == 3
    assert r.correct_answer == "yes" and r.combo == 0
    play(db, user, a, ["a", "a"])  # clear the other two; the requeued one is now the head
    r = ls.answer(db, user, a.id, first, "b", 1000, T0)  # wrong again: lose a heart, no second requeue
    assert (r.requeued, r.queue, r.hearts) == (False, [], 3)
    out = ls.complete(db, user, a.id, T0)
    assert out["xp"]["total"] == 10 and out["accuracy"] == 0.5  # 2 of 4 right: no bonuses


def test_progress_never_below_one_at_the_end(db, user, world):
    a = ls.start(db, user, world.a1, T0)
    play(db, user, a, ["b", "a", "a"])
    r = ls.answer(db, user, a.id, a.queue[0], "b", 0, T0)  # requeued item wrong again
    assert r.queue == [] and r.progress == 1.0


def test_out_of_order_and_closed(db, user, world):
    a = ls.start(db, user, world.a1, T0)
    with pytest.raises(OutOfOrder):
        ls.answer(db, user, a.id, a.queue[1], "a", 0, T0)
    ls.abandon(db, user, a.id, T0)
    assert ls.abandon(db, user, a.id, T0) == "abandoned"  # idempotent
    with pytest.raises(AttemptClosed):
        ls.answer(db, user, a.id, 1, "a", 0, T0)
    assert user.stats.hearts == 5 and xp_events(db) == 0  # hearts kept, no XP


def test_start_resumes_open_attempt(db, user, world):
    a = ls.start(db, user, world.a1, T0)
    play(db, user, a, ["a"])
    again = ls.start(db, user, world.a1, T0)
    assert again.id == a.id and len(again.queue) == 2


def test_start_at_zero_hearts_raises_with_timer(db, user, world):
    user.stats.hearts, user.stats.hearts_anchor_at = 0, T0
    with pytest.raises(OutOfHearts) as e:
        ls.start(db, user, world.a1, T0 + timedelta(seconds=60))
    assert e.value.details["seconds_to_next"] > 0


def test_last_heart_fails_the_attempt(db, user, world):
    user.stats.hearts = 1
    a = ls.start(db, user, world.a1, T0)
    r = ls.answer(db, user, a.id, a.queue[0], "b", 0, T0)
    assert r.status == "failed" and r.hearts == 0
    with pytest.raises(AttemptClosed):
        ls.complete(db, user, a.id, T0)
    assert xp_events(db) == 0


def test_locked_skill_cannot_start_and_level_up_unlocks_it(db, user, world):
    with pytest.raises(SkillLocked):
        ls.start(db, user, world.b1, T0)
    finish(db, user, world.a1)
    _, r = finish(db, user, world.a2)
    assert r["skill"]["leveled_up"] and r["skill"]["level"] == 1 and r["unlocked_skill_ids"] == [world.b]
    ls.start(db, user, world.b1, T0)  # now allowed


def test_replay_is_practice_and_changes_nothing(db, user, world):
    finish(db, user, world.a1)
    _, r = finish(db, user, world.a1)  # lesson 1 again; frontier is lesson 2
    assert r["xp"]["lines"][0] == {"label": "Lesson", "xp": 6} and r["skill"]["lessons_done"] == 1
    assert [e.source for e in db.scalars(select(XpEvent).order_by(XpEvent.id))] == ["lesson", "practice"]


@pytest.mark.parametrize("right,wrong,has_bonus,bonus", [(7, 3, False, 0), (10, 0, True, 5), (9, 1, True, 3)])
def test_xp_accuracy_boundary(stats, right, wrong, has_bonus, bonus):
    a = SimpleNamespace(correct_count=right, wrong_count=wrong, max_combo=0)
    lines = {l.label: l.xp for l in xp.breakdown(a, stats, T0)}
    assert ("Accuracy" in lines) is has_bonus and lines.get("Accuracy", 0) == bonus


def test_xp_combo_and_double_xp(stats):
    a = SimpleNamespace(correct_count=9, wrong_count=1, max_combo=8)
    stats.xp_boost_until = T0 + timedelta(hours=1)
    lines = {l.label: l.xp for l in xp.breakdown(a, stats, T0)}
    assert lines["Combo"] == 3 and lines["Double XP"] == 10 + 3 + 3


# --- HTTP level, real seed: a full lesson through the API ---

@pytest.fixture
def client(db):
    run(db)
    db.commit()
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()


def solve(ex_row):
    p = parse_payload(ex_row.payload)
    return {"choice": lambda: p.correct_ids[0], "fill_blank": lambda: p.correct_ids[0],
            "translate_bank": lambda: p.accepted[0].split(), "type_answer": lambda: p.accepted[0],
            "listen_type": lambda: p.accepted[0], "speak": lambda: p.accepted[0],
            "match_pairs": lambda: {"mistakes": 0}}[p.kind]()


def test_health_and_full_lesson_over_http(client, db):
    assert client.get("/health").json()["ok"] is True
    me = client.get("/api/v1/me").json()
    assert me["username"] == "maya"
    path = client.get(f"/api/v1/courses/{me['active_course_id']}/path").json()
    lesson_id = path["next_lesson_id"]
    assert lesson_id is not None and sum(n["is_current"] for u in path["units"] for n in u["skills"]) == 1
    start = client.post(f"/api/v1/lessons/{lesson_id}/start")
    assert start.status_code == 200
    body = start.text
    assert "correct_ids" not in body and "accepted" not in body  # answers never leave in start
    s = start.json()
    assert s["base_len"] == 10 and len(s["exercises"]) == 10
    before = client.get("/api/v1/me/stats").json()
    for item in s["exercises"]:
        r = client.post(f"/api/v1/attempts/{s['attempt_id']}/answer", json={
            "exercise_id": item["id"], "answer": solve(db.get(Exercise, item["id"])), "time_ms": 2000})
        assert r.status_code == 200 and r.json()["correct"], r.text
    c1 = client.post(f"/api/v1/attempts/{s['attempt_id']}/complete").json()
    c2 = client.post(f"/api/v1/attempts/{s['attempt_id']}/complete").json()
    after = client.get("/api/v1/me/stats").json()
    assert after["total_xp"] - before["total_xp"] == c1["xp"]["total"] == c2["xp"]["total"] > 0
    assert c2["already_completed"] is True


def test_http_errors_use_the_envelope(client, db):
    user_1 = db.get(Exercise, 1)  # any real exercise id
    assert client.post("/api/v1/lessons/99999/start").json()["error"]["code"] == "NOT_FOUND"
    lesson_id = user_1.lesson_id
    s = client.post(f"/api/v1/lessons/{lesson_id}/start").json()
    r = client.post(f"/api/v1/attempts/{s['attempt_id']}/answer",
                    json={"exercise_id": s["exercises"][1]["id"], "answer": "a"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "OUT_OF_ORDER"
    r = client.post(f"/api/v1/attempts/{s['attempt_id']}/answer",
                    json={"exercise_id": s["exercises"][0]["id"], "answer": {"x": 1}, "time_ms": 5})
    assert r.status_code == 422 and r.json()["error"]["code"] == "BAD_ANSWER"  # unhashable answer, not a 500
    arjun = db.scalar(select(User).where(User.username == "arjun"))
    arjun.stats.hearts, arjun.stats.hearts_anchor_at = 0, datetime.now(UTC)
    db.flush()
    c = TestClient(app)
    c.cookies.set("ll_session", sign_cookie(arjun.id))
    r = c.post(f"/api/v1/lessons/{lesson_id}/start")
    assert r.status_code == 409 and r.json()["error"]["code"] == "OUT_OF_HEARTS"
    assert r.json()["error"]["details"]["seconds_to_next"] > 0

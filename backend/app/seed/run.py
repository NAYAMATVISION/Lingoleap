"""Idempotent seed: `python -m app.seed.run`. Existing rows are never duplicated."""
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from random import Random

from sqlalchemy import delete, select

from app.core.clock import local_date
from app.core.config import settings
from app.core.db import SessionLocal
from app.core.passwords import hash_password, verify_password
from app.models import (
    Achievement,
    Concept,
    Course,
    Exercise,
    ExerciseConcept,
    GemTransaction,
    HeartEvent,
    LeagueCohort,
    LeagueMembership,
    LeagueSeason,
    LeagueTier,
    Lesson,
    LessonAttempt,
    QuestDefinition,
    Skill,
    SkillPrerequisite,
    StreakDay,
    Unit,
    User,
    UserAchievement,
    UserConceptMemory,
    UserQuest,
    UserSettings,
    UserSkillProgress,
    UserStats,
    XpEvent,
)
from app.schemas.exercise import parse_payload
from app.seed.bots import bot_specs
from app.seed.generator import C, SkillContent, key, lesson_exercises

CONTENT = json.loads((Path(__file__).parent / "content" / "es_en.json").read_text(encoding="utf-8"))


def _now() -> datetime:
    return datetime.now(UTC)


def upsert(db, model, defaults=None, **keys):
    obj = db.execute(select(model).filter_by(**keys)).scalar_one_or_none()
    if obj is None:
        obj = model(**keys, **(defaults or {}))
        db.add(obj)
    else:
        for k, v in (defaults or {}).items():
            setattr(obj, k, v)
    db.flush()
    return obj


def link_prerequisite(db, skill, prev):
    upsert(db, SkillPrerequisite, skill_id=skill.id, requires_skill_id=prev.id)


def write_exercises(db, lesson, items, concept_ids):
    for it in items:
        payload = parse_payload(it["payload"])           # validates against the union
        assert payload.kind == it["kind"], (payload.kind, it["kind"])
        ex = Exercise(lesson_id=lesson.id, position=it["position"], type=it["kind"],
                      difficulty=it["difficulty"], payload=payload.model_dump(mode="json"),
                      explanation=it.get("explanation"))
        db.add(ex)
        db.flush()
        for lemma in dict.fromkeys(it["concepts"]):
            if lemma in concept_ids:
                db.add(ExerciseConcept(exercise_id=ex.id, concept_id=concept_ids[lemma]))
    db.flush()


def seed_content(db) -> Course:
    course = upsert(db, Course, slug="es-en",
                    defaults=dict(from_lang="en", to_lang="es", title="Spanish", cefr_start="A1"))
    prev = None
    for u in CONTENT["units"]:
        unit = upsert(db, Unit, course_id=course.id, position=u["pos"], defaults=u["meta"])
        for s in u["skills"]:
            skill = upsert(db, Skill, slug=s["slug"],
                           defaults=dict(unit_id=unit.id, position=s["pos"], title=s["title"], icon=s["icon"]))
            if prev:
                link_prerequisite(db, skill, prev)       # linear path = chain of edges
            content = SkillContent([C(**c) for c in s["concepts"]], [tuple(x) for x in s["sentences"]])
            concept_ids = {}
            for c in content.concepts:
                ex_s = next((es for _, es in content.sentences
                             if key(c) in [t.lower() for t in es.split()]), None)
                concept_ids[c.lemma] = upsert(db, Concept, course_id=course.id, lemma=c.lemma, defaults=dict(
                    translation=c.translation, pos=c.pos, example_sentence=ex_s, audio_text=c.lemma)).id
            for level in range(1, skill.max_level + 1):
                for k in range(1, skill.lessons_per_level + 1):
                    lesson = upsert(db, Lesson, skill_id=skill.id, level_index=level, position=k)
                    if not lesson.exercises:             # never regenerate existing content
                        rng = Random(skill.id * 100 + level * 10 + k)
                        write_exercises(db, lesson, lesson_exercises(content, level, k, rng), concept_ids)
            prev = skill
    return course


def seed_achievements(db):
    for code, title, metric, tiers in [
        ("streak", "Wildfire", "streak_days", [3, 7, 14, 30]),
        ("xp", "Scholar", "total_xp", [100, 500, 1000, 5000]),
        ("perfect", "Sharpshooter", "perfect_lessons", [1, 5, 10, 25]),
        ("student", "Student", "lessons", [1, 10, 25, 50]),
    ]:
        upsert(db, Achievement, code=code, defaults=dict(title=title, metric=metric, tiers=tiers,
                                                         description=f"Progress in {metric}"))


def seed_quests(db):
    # metrics: xp, lessons, perfect_lessons
    for code, title, metric, target, gems in [
        ("earn_30", "Earn 30 XP", "xp", 30, 10),
        ("lessons_2", "Complete 2 lessons", "lessons", 2, 10),
        ("perfect_1", "Finish a lesson without mistakes", "perfect_lessons", 1, 15),
    ]:
        upsert(db, QuestDefinition, code=code,
               defaults=dict(title=title, metric=metric, target=target, reward_gems=gems, period="daily"))


# (level, lessons_done, xp_earned) per skill slug
LEARNERS = [
    dict(username="maya", name="Maya Chen", tz="America/New_York", streak=6, days=range(6), hearts=5,
         gems=120, progress={"basics-1": (2, 1, 80), "greetings": (1, 0, 20)}),
    dict(username="new_user", name="New User", tz="UTC", streak=0, days=range(0), hearts=5, gems=0,
         progress={}),
    dict(username="arjun", name="Arjun Rao", tz="UTC", streak=4, days=range(1, 5), hearts=1, gems=15,
         progress={"basics-1": (1, 2, 40)}),
    dict(username="sofia", name="Sofia Rossi", tz="Europe/Madrid", streak=30, days=range(30), hearts=5,
         gems=400, progress={"basics-1": (5, 0, 300), "greetings": (2, 1, 60)}),
    dict(username="dev", name="Dev Tester", tz="UTC", streak=0, days=range(0), hearts=5, gems=9999,
         progress="all"),
]


def _new_user(db, course, username, name, tz, **extra) -> User:
    u = User(username=username, display_name=name, avatar_seed=username, timezone=tz,
             active_course_id=course.id, daily_goal_xp=20, **extra)
    u.settings = UserSettings()
    u.stats = UserStats(hearts=5, hearts_anchor_at=_now())
    db.add(u)
    db.flush()
    return u


def seed_learners(db, course):
    now = _now()
    skills = {s.slug: s for s in db.execute(select(Skill)).scalars()}
    for spec in LEARNERS:
        if db.execute(select(User).filter_by(username=spec["username"])).scalar_one_or_none():
            continue                                     # sample learners only inserted if absent
        u = _new_user(db, course, spec["username"], spec["name"], spec["tz"])
        _apply_learner_spec(db, u, spec, now, skills)
    db.flush()


def _apply_learner_spec(db, u, spec, now, skills):
    """Apply a learner spec to an existing user (for seeding or restoring)."""
    st, total = u.stats, 0
    for d in spec["days"]:
        at = now - timedelta(days=d)
        ld, xp = local_date(at, u.timezone), 15 + (d * 7) % 16
        total += xp
        db.add(XpEvent(user_id=u.id, amount=xp, source="lesson", occurred_at=at, local_date=ld))
        db.add(StreakDay(user_id=u.id, local_date=ld, xp=xp, lessons=1))
        st.last_active_date = st.last_active_date or ld   # first (most recent) day wins
    st.total_xp, st.streak_count, st.longest_streak = total, spec["streak"], spec["streak"]
    st.gems, st.hearts, st.hearts_anchor_at = spec["gems"], spec["hearts"], now
    if spec["gems"]:
        db.add(GemTransaction(user_id=u.id, delta=spec["gems"], reason="seed", occurred_at=now))
    for _ in range(5 - spec["hearts"]):
        db.add(HeartEvent(user_id=u.id, delta=-1, reason="wrong_answer", occurred_at=now))
    prog = {s: (1, 0, 0) for s in skills} if spec["progress"] == "all" else spec["progress"]
    for slug, (level, done, xp) in prog.items():
        db.add(UserSkillProgress(user_id=u.id, skill_id=skills[slug].id, level=level, lessons_done=done,
                                 xp_earned=xp, unlocked_at=now, last_practiced_at=now))
    # Add lesson attempts for completed lessons (idempotent: only if no attempts exist)
    _seed_lesson_attempts(db, u, spec, now, skills)


def _seed_lesson_attempts(db, u, spec, now, skills):
    """Create LessonAttempt records for completed lessons based on skill progress."""
    prog = {s: (1, 0, 0) for s in skills} if spec["progress"] == "all" else spec["progress"]
    # Get lesson IDs for all lessons
    lesson_ids = {}
    for l in db.execute(select(Lesson).join(Skill)).scalars():
        lesson_ids[(l.skill_id, l.level_index, l.position)] = l.id
    # For each skill in progress, add attempts for completed lessons
    for slug, (level, done, _xp) in prog.items():
        skill = skills.get(slug)
        if not skill:
            continue
        # Completed levels: 0 to level-1 (each has lessons_per_level lessons)
        # Plus 'done' lessons in current level
        completed_count = level * skill.lessons_per_level + done
        if completed_count == 0:
            continue
        # Check if attempts already exist for this user/skill
        existing = db.execute(select(LessonAttempt).join(Lesson).where(
            LessonAttempt.user_id == u.id, Lesson.skill_id == skill.id,
            LessonAttempt.status == "passed")).scalars().all()
        if existing:
            continue  # idempotent: already seeded
        # Create one attempt per completed lesson
        base_time = now - timedelta(days=spec["streak"] + 1)  # before streak days
        for i in range(completed_count):
            lvl = i // skill.lessons_per_level
            pos = (i % skill.lessons_per_level) + 1
            lesson_id = lesson_ids.get((skill.id, lvl + 1, pos))
            if not lesson_id:
                continue
            at = base_time + timedelta(hours=i)
            la = LessonAttempt(
                user_id=u.id, lesson_id=lesson_id, status="passed",
                queue=[], base_len=10, started_at=at, finished_at=at,
                xp_earned=20, hearts_lost=0, correct_count=10, wrong_count=0,
                max_combo=5, combo=0, requeued_ids=[], kind="lesson", duration_ms=60000
            )
            db.add(la)


def seed_learner(db, course, username: str):
    """Restore a specific learner to their seeded state (idempotent)."""
    now = _now()
    skills = {s.slug: s for s in db.execute(select(Skill)).scalars()}
    spec = next((s for s in LEARNERS if s["username"] == username), None)
    if spec is None:
        return
    u = db.execute(select(User).filter_by(username=username)).scalar_one_or_none()
    if u is None:
        u = _new_user(db, course, spec["username"], spec["name"], spec["tz"])
    else:
        # Clear existing progress data
        for model in (XpEvent, StreakDay, HeartEvent, GemTransaction, LeagueMembership, UserSkillProgress,
                      UserConceptMemory, UserQuest, UserAchievement, LessonAttempt):
            db.execute(delete(model).where(model.user_id == u.id))
        db.expire_all()
        u.time_offset_s = 0
        u.stats.last_active_date = None
        u.stats.streak_freezes = 0
        u.stats.xp_boost_until = None
        u.settings = UserSettings(user_id=u.id)
        for k in ("sound_on", "haptics_on", "reduce_motion", "speaking_on"):
            setattr(u.settings, k, k != "reduce_motion")
        u.settings.theme = "system"
    _apply_learner_spec(db, u, spec, now, skills)
    # Re-add to league if needed
    seed_leagues_and_bots(db, course)
    db.flush()


def seed_leagues_and_bots(db, course):
    now = _now()
    tiers = [upsert(db, LeagueTier, rank=i, defaults=dict(name=n))
             for i, n in enumerate(["Bronze", "Silver", "Gold", "Sapphire", "Diamond"], 1)]
    season = db.execute(select(LeagueSeason).filter_by(status="active")).scalars().first()
    if season is None:
        monday = (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
        season = LeagueSeason(starts_at=monday, ends_at=monday + timedelta(days=7), status="active")
        db.add(season)
        db.flush()
    cohort = db.execute(select(LeagueCohort).filter_by(season_id=season.id, tier_id=tiers[0].id)).scalars().first()
    if cohort is None:
        cohort = LeagueCohort(season_id=season.id, tier_id=tiers[0].id)
        db.add(cohort)
        db.flush()
    members = {m.user_id for m in db.execute(select(LeagueMembership).filter_by(cohort_id=cohort.id)).scalars()}
    for b in bot_specs():
        bot = db.execute(select(User).filter_by(username=b["username"])).scalar_one_or_none()
        if bot is None:
            bot = _new_user(db, course, b["username"], b["display_name"], "UTC", is_bot=True)
        if bot.id not in members:
            db.add(LeagueMembership(cohort_id=cohort.id, user_id=bot.id, weekly_xp=b["weekly_xp"]))
    maya = db.execute(select(User).filter_by(username="maya")).scalar_one_or_none()
    if maya and maya.id not in members:                   # cohort holds 29 bots + maya = 30
        week_xp = db.query(XpEvent).filter(XpEvent.user_id == maya.id,
                                           XpEvent.occurred_at >= season.starts_at).with_entities(
            XpEvent.amount).all()
        db.add(LeagueMembership(cohort_id=cohort.id, user_id=maya.id, weekly_xp=sum(a for (a,) in week_xp)))
    db.flush()


DEMO = dict(name="Demo Learner", tz="Asia/Kolkata", streak=3, days=range(3), hearts=5, gems=150,
            progress={"basics-1": (1, 2, 40)})


def seed_demo(db, course):
    """The shared evaluator login (DEMO_ACCOUNT=1). Re-created on every boot, so it exists even after a wipe."""
    if not settings.demo_account:
        return
    skills = {s.slug: s for s in db.execute(select(Skill)).scalars()}
    u = db.execute(select(User).filter_by(username=settings.demo_username)).scalar_one_or_none()
    if u is None:
        u = _new_user(db, course, settings.demo_username, DEMO["name"], DEMO["tz"], email="demo@example.com")
        _apply_learner_spec(db, u, DEMO, _now(), skills)
    if not verify_password(settings.demo_password, u.password_hash):   # follows DEMO_PASSWORD if it changes
        u.password_hash = hash_password(settings.demo_password)
    db.flush()


def run(db):
    course = seed_content(db)
    seed_achievements(db)
    seed_quests(db)
    seed_learners(db, course)          # before bots so maya gets id 1 (DEFAULT_USER_ID)
    seed_leagues_and_bots(db, course)
    seed_demo(db, course)


def main():
    with SessionLocal() as db:
        run(db)
        db.commit()


if __name__ == "__main__":
    main()

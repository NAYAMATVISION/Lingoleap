"""Event handlers register here with @on(LessonCompleted). Imported once by main.py.

They append to evt.quests / evt.achievements and set evt.league; complete() returns them.
"""
from app.domain.bus import on
from app.domain.events import LessonCompleted
from app.models import User
from app.services import achievements, league, quests


@on(LessonCompleted)
def update_quests(db, e):
    for metric, n in (("lessons", 1), ("xp", e.xp), ("perfect_lessons", 1 if e.perfect else 0)):
        if n > 0:
            e.quests += quests.bump(db, e.user_id, e.local_date, metric, n)
    seen = {}
    for q in e.quests:  # one entry per quest: the latest progress
        seen[q["code"]] = q
    e.quests[:] = list(seen.values())


@on(LessonCompleted)
def update_achievements(db, e):
    e.achievements += achievements.evaluate(db, e.user_id, e.now)


@on(LessonCompleted)
def update_league(db, e):
    if e.xp > 0 and league.has_leagues(db):  # weekly XP was already added by xp.award; this reads the rank change
        e.league = league.rank_change(db, db.get(User, e.user_id), e.xp, e.now)

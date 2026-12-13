from datetime import timedelta
from random import Random

from sqlalchemy import func, select

from app.models import LeagueCohort, LeagueMembership, LeagueSeason, LeagueTier, User, UserSettings, UserStats

PROMOTE, DEMOTE, COHORT = 10, 5, 30


def week_bounds(now):
    start = (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    return start, start + timedelta(days=7)


def smoothstep(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def bot_rate(bot_id: int) -> int:
    return Random(bot_id * 7919).randint(15, 60)  # typical daily XP of this bot


def bot_target(rate, bot_id, season, now) -> int:
    """Deterministic weekly XP of a bot at `now`, with a daily rhythm (active 07:00 to 22:00)."""
    el = now - season.starts_at
    days, hour = max(0, el.days), el.seconds / 3600

    def wob(d):
        return 0.8 + 0.4 * Random(bot_id * 1009 + season.id * 31 + d).random()
    total = sum(rate * wob(d) for d in range(days))
    return int(total + rate * wob(days) * smoothstep((hour - 7) / 15))


def max_tier(db) -> int:
    return db.scalar(select(func.max(LeagueTier.rank))) or 1


def _new_bot(db) -> User:
    n = (db.scalar(select(func.max(User.id))) or 0) + 1
    names = ["Luna", "Mateo", "Zoe", "Hugo", "Iris", "Leo", "Nora", "Omar", "Pia", "Quinn", "Rosa", "Sam"]
    bot = User(username=f"bot_x{n}", display_name=Random(n).choice(names), avatar_seed=f"bot_x{n}",
               timezone="UTC", is_bot=True)
    bot.settings, bot.stats = UserSettings(), UserStats()
    db.add(bot)
    db.flush()
    return bot


def _new_cohort(db, season, tier_rank) -> LeagueCohort:
    tier = db.scalar(select(LeagueTier).where(LeagueTier.rank == tier_rank))
    c = LeagueCohort(season_id=season.id, tier_id=tier.id)
    db.add(c)
    db.flush()
    return c


def _members(db, cohort_id):
    return db.scalars(select(LeagueMembership).where(LeagueMembership.cohort_id == cohort_id)).all()


def _top_up(db, cohort):
    for _ in range(COHORT - len(_members(db, cohort.id))):
        db.add(LeagueMembership(cohort_id=cohort.id, user_id=_new_bot(db).id, weekly_xp=0))
    db.flush()


def start_season(db, now) -> LeagueSeason:
    start, end = week_bounds(now)
    s = LeagueSeason(starts_at=start, ends_at=end, status="active")
    db.add(s)
    db.flush()
    return s


def settle(db, season, now) -> LeagueSeason:
    """Lazy settlement: promote the top, demote the bottom, shuffle into next week's cohorts."""
    top, buckets = max_tier(db), {}
    for cohort in db.scalars(select(LeagueCohort).where(LeagueCohort.season_id == season.id)):
        tier = db.get(LeagueTier, cohort.tier_id).rank
        rows = sorted(_members(db, cohort.id), key=lambda m: (-m.weekly_xp, m.user_id))
        n = len(rows)
        for i, m in enumerate(rows, 1):
            if i <= PROMOTE and m.weekly_xp > 0 and tier < top:
                res, nt = "promoted", tier + 1
            elif i > n - DEMOTE and tier > 1:
                res, nt = "demoted", tier - 1
            else:
                res, nt = "stayed", tier
            m.final_rank, m.result = i, res
            buckets.setdefault(nt, []).append(m.user_id)
    season.status = "settled"
    new = start_season(db, now)
    for tier_rank, uids in buckets.items():
        Random(season.id * 97 + tier_rank).shuffle(uids)
        for i in range(0, len(uids), COHORT):
            cohort = _new_cohort(db, new, tier_rank)
            for uid in uids[i:i + COHORT]:
                db.add(LeagueMembership(cohort_id=cohort.id, user_id=uid, weekly_xp=0))
            db.flush()
            _top_up(db, cohort)
    return new


def current_season(db, now) -> LeagueSeason:
    s = db.scalars(select(LeagueSeason).where(LeagueSeason.status == "active")
                   .order_by(LeagueSeason.id.desc())).first()
    if s is None:
        return start_season(db, now)
    if now >= s.ends_at:
        return settle(db, s, now)
    return s


def membership_of(db, user, season):
    return db.scalars(select(LeagueMembership).join(LeagueCohort, LeagueCohort.id == LeagueMembership.cohort_id)
                      .where(LeagueMembership.user_id == user.id, LeagueCohort.season_id == season.id)).first()


def ensure_membership(db, user, season) -> LeagueMembership:
    """A learner with no cohort this week joins the first Bronze cohort that has room (or a new one)."""
    m = membership_of(db, user, season)
    if m:
        return m
    bronze = db.scalar(select(LeagueTier).where(LeagueTier.rank == 1))
    cohort = None
    for c in db.scalars(select(LeagueCohort).where(LeagueCohort.season_id == season.id,
                                                   LeagueCohort.tier_id == bronze.id)):
        if len(_members(db, c.id)) < COHORT:
            cohort = c
            break
    if cohort is None:
        cohort = _new_cohort(db, season, 1)
        _top_up(db, cohort)
    # a bot gives up its seat so the cohort stays at 30
    seats = [x for x in _members(db, cohort.id) if db.get(User, x.user_id).is_bot]
    if len(_members(db, cohort.id)) >= COHORT and seats:
        db.delete(min(seats, key=lambda x: x.weekly_xp))
        db.flush()
    m = LeagueMembership(cohort_id=cohort.id, user_id=user.id, weekly_xp=0)
    db.add(m)
    db.flush()
    return m


def catch_up_bots(db, cohort, season, now) -> None:
    """Bots never write on their own: on every read they move to their deterministic target."""
    for m in _members(db, cohort.id):
        if db.get(User, m.user_id).is_bot:
            m.weekly_xp = max(m.weekly_xp, bot_target(bot_rate(m.user_id), m.user_id, season, now))


def has_leagues(db) -> bool:
    return db.scalar(select(LeagueTier).where(LeagueTier.rank == 1)) is not None


def add_weekly_xp(db, user, amount, now) -> None:
    if not has_leagues(db):
        return  # no leagues seeded (bare unit-test database)
    season = current_season(db, now)
    m = ensure_membership(db, user, season)
    m.weekly_xp += amount
    db.flush()


def table(db, user, now) -> dict:
    season = current_season(db, now)
    me = ensure_membership(db, user, season)
    cohort = db.get(LeagueCohort, me.cohort_id)
    catch_up_bots(db, cohort, season, now)
    db.flush()
    tier = db.get(LeagueTier, cohort.tier_id)
    ms = sorted(_members(db, cohort.id), key=lambda m: (-m.weekly_xp, m.user_id))
    n, top, rows = len(ms), max_tier(db), []
    for i, m in enumerate(ms, 1):
        u = db.get(User, m.user_id)
        zone = "promotion" if i <= PROMOTE and tier.rank < top else \
            "demotion" if i > n - DEMOTE and tier.rank > 1 else "safe"
        rows.append({"rank": i, "user_id": u.id, "username": u.username, "display_name": u.display_name,
                     "avatar_seed": u.avatar_seed, "weekly_xp": m.weekly_xp, "is_me": u.id == user.id,
                     "is_bot": u.is_bot, "zone": zone})
    mine = next(r for r in rows if r["is_me"])
    return {"tier": {"rank": tier.rank, "name": tier.name}, "tiers": [t.name for t in db.scalars(
        select(LeagueTier).order_by(LeagueTier.rank))], "ends_at": season.ends_at.isoformat(),
        "seconds_left": max(0, int((season.ends_at - now).total_seconds())), "promote": PROMOTE,
        "demote": DEMOTE, "my_rank": mine["rank"], "rows": rows}


def rank_change(db, user, gained, now) -> dict | None:
    """Result for /complete: rank before and after the XP that was just added."""
    t = table(db, user, now)
    after = t["my_rank"]
    mine = next(r for r in t["rows"] if r["is_me"])
    before_xp = mine["weekly_xp"] - gained
    before = 1 + sum(1 for r in t["rows"] if not r["is_me"] and
                     (r["weekly_xp"] > before_xp or (r["weekly_xp"] == before_xp and r["user_id"] < user.id)))
    return {"tier": t["tier"]["name"], "rank_before": before, "rank_after": after, "weekly_xp": mine["weekly_xp"],
            "zone": mine["zone"], "name": t["tier"]["name"], "title": t["tier"]["name"] + " League"}

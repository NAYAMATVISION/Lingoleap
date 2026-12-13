from dataclasses import dataclass, field

from sqlalchemy import select

from app.models import Skill, SkillPrerequisite, UserSkillProgress


@dataclass
class ProgressResult:
    skill_id: int
    level: int
    lessons_done: int
    leveled_up: bool
    was_frontier: bool
    unlocked_skill_ids: list[int] = field(default_factory=list)


def newly_unlocked_skills(db, user, skill_id) -> list[int]:
    """Skills that depend on `skill_id` and now have every prerequisite at level 1+."""
    reached = set(db.scalars(select(UserSkillProgress.skill_id).where(
        UserSkillProgress.user_id == user.id, UserSkillProgress.level >= 1)))
    deps = db.scalars(select(SkillPrerequisite.skill_id).where(
        SkillPrerequisite.requires_skill_id == skill_id)).all()
    out = []
    for sid in deps:
        reqs = db.scalars(select(SkillPrerequisite.requires_skill_id).where(
            SkillPrerequisite.skill_id == sid)).all()
        if all(r in reached for r in reqs):
            out.append(sid)
    return sorted(out)


def advance(db, user, lesson, now) -> ProgressResult:
    skill = db.get(Skill, lesson.skill_id)
    p = db.get(UserSkillProgress, (user.id, skill.id))
    if p is None:
        p = UserSkillProgress(user_id=user.id, skill_id=skill.id, level=0, lessons_done=0,
                              xp_earned=0, unlocked_at=now)
        db.add(p)
    frontier = lesson.level_index == p.level + 1 and lesson.position == p.lessons_done + 1
    leveled = False
    if frontier and p.level < skill.max_level:  # replaying old lessons never regresses state
        p.lessons_done += 1
        if p.lessons_done >= skill.lessons_per_level:
            p.level += 1
            p.lessons_done = 0
            leveled = True
    else:
        frontier = False
    p.last_practiced_at = now
    db.flush()
    unlocked = newly_unlocked_skills(db, user, skill.id) if leveled and p.level == 1 else []
    return ProgressResult(skill.id, p.level, p.lessons_done, leveled, frontier, unlocked)

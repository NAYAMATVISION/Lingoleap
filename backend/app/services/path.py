from collections import defaultdict
from datetime import UTC, datetime

from sqlalchemy import select

from app.models import Lesson, Skill, SkillPrerequisite, Unit, UserSkillProgress
from app.schemas.path import PathOut, SkillNodeDTO, UnitDTO
from app.services.srs import skill_strength


def is_unlocked(db, user, skill_id) -> bool:
    reqs = db.scalars(select(SkillPrerequisite.requires_skill_id).where(
        SkillPrerequisite.skill_id == skill_id)).all()
    if not reqs:
        return True
    done = set(db.scalars(select(UserSkillProgress.skill_id).where(
        UserSkillProgress.user_id == user.id, UserSkillProgress.level >= 1,
        UserSkillProgress.skill_id.in_(reqs))))
    return all(r in done for r in reqs)


def build_path(db, user, course_id) -> PathOut:
    now = datetime.now(UTC)
    units = db.scalars(select(Unit).where(Unit.course_id == course_id).order_by(Unit.position)).all()
    skills = db.scalars(select(Skill).join(Unit).where(Unit.course_id == course_id)
                        .order_by(Unit.position, Skill.position)).all()
    prog = {p.skill_id: p for p in db.scalars(
        select(UserSkillProgress).where(UserSkillProgress.user_id == user.id))}
    prereq = defaultdict(list)
    for e in db.scalars(select(SkillPrerequisite)):
        prereq[e.skill_id].append(e.requires_skill_id)
    lesson_id = {(l.skill_id, l.level_index, l.position): l.id for l in db.scalars(select(Lesson))}
    frontier_set, nodes = False, defaultdict(list)
    current_skill = next_lesson = None
    for s in skills:  # position order is a valid topological order: one forward pass
        p = prog.get(s.id)
        level, done = (p.level, p.lessons_done) if p else (0, 0)
        unlocked = all(prog.get(r) and prog[r].level >= 1 for r in prereq[s.id])
        if not unlocked:
            status = "locked"
        elif level >= s.max_level:
            status = "legendary"
        elif level >= 1:
            status = "completed"  # gold node, can still level up
        elif done > 0:
            status = "in_progress"
        else:
            status = "available"
        # Cracked flag: skill strength < 0.5 and skill is unlocked/completed
        cracked = False
        if unlocked and level > 0:
            strength = skill_strength(db, user, s.id, now)
            cracked = strength < 0.5
        current = unlocked and level < s.max_level and not frontier_set and level == 0
        nxt = None if not unlocked or level >= s.max_level else lesson_id.get((s.id, level + 1, done + 1))
        if current:
            frontier_set, current_skill, next_lesson = True, s.id, nxt  # exactly one START bubble
        nodes[s.unit_id].append(SkillNodeDTO(
            id=s.id, unit_id=s.unit_id, title=s.title, icon=s.icon, status=status, level=level,
            max_level=s.max_level, lessons_done=done, lessons_per_level=s.lessons_per_level,
            ring_fraction=1.0 if level >= s.max_level else done / s.lessons_per_level,
            is_current=current, next_lesson_id=nxt, cracked=cracked))
    return PathOut(course_id=course_id, current_skill_id=current_skill, next_lesson_id=next_lesson,
                   units=[UnitDTO(id=u.id, position=u.position, title=u.title, description=u.description,
                                  theme_color=u.theme_color, skills=nodes[u.id]) for u in units])

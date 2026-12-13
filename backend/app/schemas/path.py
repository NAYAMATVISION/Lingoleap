from app.schemas.common import ApiModel


class SkillNodeDTO(ApiModel):
    id: int
    unit_id: int
    title: str
    icon: str
    status: str  # locked | available | in_progress | completed | legendary
    level: int
    max_level: int
    lessons_done: int
    lessons_per_level: int
    ring_fraction: float
    is_current: bool
    next_lesson_id: int | None
    cracked: bool = False


class UnitDTO(ApiModel):
    id: int
    position: int
    title: str
    description: str
    theme_color: str
    skills: list[SkillNodeDTO]


class PathOut(ApiModel):
    course_id: int
    units: list[UnitDTO]
    current_skill_id: int | None
    next_lesson_id: int | None


class LessonRef(ApiModel):
    id: int
    level_index: int
    position: int
    kind: str


class SkillDetail(ApiModel):
    node: SkillNodeDTO
    lessons: list[LessonRef]

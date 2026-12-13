from dataclasses import dataclass, field
from datetime import date, datetime


@dataclass
class LessonCompleted:
    user_id: int
    attempt_id: int
    xp: int
    now: datetime
    perfect: bool
    local_date: date
    skill_id: int
    leveled: bool
    # Handlers append here; complete() returns them to the client.
    achievements: list = field(default_factory=list)   # e.g. {"code": "xp", "tier": 1}
    quests: list = field(default_factory=list)         # e.g. {"code": "earn_30", "progress": 17, "target": 30}
    league: dict | None = None                         # rank change, set by the league handler

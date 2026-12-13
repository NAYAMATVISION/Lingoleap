from pydantic import BaseModel, ConfigDict


class ApiModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ErrorBody(ApiModel):
    code: str
    message: str
    details: dict = {}


class ErrorOut(ApiModel):
    error: ErrorBody


class SettingsOut(ApiModel):
    sound_on: bool
    haptics_on: bool
    theme: str
    reduce_motion: bool
    speaking_on: bool


class MeOut(ApiModel):
    id: int
    username: str
    display_name: str
    avatar_seed: str
    timezone: str
    email: str | None = None
    country: str | None = None
    is_demo: bool = False
    daily_goal_xp: int
    active_course_id: int | None
    settings: SettingsOut


class StreakOut(ApiModel):
    count: int
    state: str  # none | safe | at_risk | protected | lost


class StatsOut(ApiModel):
    hearts: int
    seconds_to_next_heart: int | None
    streak: StreakOut
    total_xp: int
    gems: int
    xp_today: int
    goal: int

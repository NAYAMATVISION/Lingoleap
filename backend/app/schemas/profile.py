from typing import Literal

from app.schemas.common import ApiModel


class SettingsPatch(ApiModel):
    daily_goal_xp: Literal[10, 20, 30, 50] | None = None
    sound_on: bool | None = None
    haptics_on: bool | None = None
    theme: Literal["system", "light", "dark"] | None = None
    reduce_motion: bool | None = None
    speaking_on: bool | None = None


class PracticeIn(ApiModel):
    type: Literal["review", "mistakes", "hearts"] = "hearts"


class PurchaseIn(ApiModel):
    item: Literal["heart_refill", "streak_freeze", "xp_boost", "streak_repair"]

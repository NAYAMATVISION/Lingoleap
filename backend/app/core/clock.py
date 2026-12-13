from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import DateTime
from sqlalchemy.types import TypeDecorator


def now_for(user) -> datetime:
    return datetime.now(UTC) + timedelta(seconds=user.time_offset_s)


def local_date(dt: datetime, tz_name: str) -> date:
    return dt.astimezone(ZoneInfo(tz_name)).date()  # DST-safe


class UTCDateTime(TypeDecorator):
    """SQLite drops tzinfo: store naive UTC, re-attach UTC on read."""
    impl = DateTime
    cache_ok = True

    def process_bind_param(self, v, _):
        return v.astimezone(UTC).replace(tzinfo=None) if v else v

    def process_result_value(self, v, _):
        return v.replace(tzinfo=UTC) if v else v

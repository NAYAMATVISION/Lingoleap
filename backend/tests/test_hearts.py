from datetime import timedelta

import pytest
from sqlalchemy import select

from app.core.errors import OutOfHearts
from app.models import HeartEvent
from app.services import hearts
from app.services.hearts import REGEN
from tests.conftest import T0


@pytest.mark.parametrize("elapsed,expect", [(0, 3), (REGEN - 1, 3), (REGEN, 4), (2.7 * REGEN, 5), (99 * REGEN, 5)])
def test_regen(stats, elapsed, expect):
    stats.hearts, stats.hearts_anchor_at = 3, T0
    hearts.sync(stats, T0 + timedelta(seconds=elapsed))
    assert stats.hearts == expect


def test_remainder_carried(stats):
    stats.hearts, stats.hearts_anchor_at = 1, T0
    hearts.sync(stats, T0 + timedelta(seconds=2.7 * REGEN))
    assert stats.hearts == 3
    assert stats.hearts_anchor_at == T0 + timedelta(seconds=2 * REGEN)
    assert hearts.seconds_to_next(stats, T0 + timedelta(seconds=2.7 * REGEN)) == pytest.approx(0.3 * REGEN, abs=1)


def test_full_has_no_timer(stats):
    assert hearts.seconds_to_next(stats, T0) is None


def test_lose_from_full_resets_anchor(db, user):
    later = T0 + timedelta(hours=9)
    assert hearts.lose(db, user, later) == 4
    assert user.stats.hearts_anchor_at == later
    assert db.scalars(select(HeartEvent)).one().delta == -1


def test_lose_at_zero_raises(db, user):
    user.stats.hearts = 0
    with pytest.raises(OutOfHearts) as e:
        hearts.lose(db, user, T0 + timedelta(seconds=10))
    assert e.value.details["seconds_to_next"] == REGEN - 10


def test_gain_caps_at_max(db, user):
    user.stats.hearts = 4
    hearts.gain(db, user, 3, T0, "refill_gems")
    assert user.stats.hearts == 5

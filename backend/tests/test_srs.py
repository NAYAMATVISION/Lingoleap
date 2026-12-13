from datetime import timedelta
from types import SimpleNamespace

from app.services import srs
from tests.conftest import T0


def mem():
    return SimpleNamespace(ease=2.5, interval_days=0, repetitions=0, lapses=0, due_at=None,
                           last_seen_at=None, last_result=None)


def test_quality_scale():
    v = lambda ok, flag=None: SimpleNamespace(correct=ok, flag=flag)
    assert [srs.quality(v(False), 0), srs.quality(v(True, "typo"), 0), srs.quality(v(True), 5000),
            srs.quality(v(True), 1000)] == [1, 3, 4, 5]


def test_intervals_grow_then_lapse_resets():
    m = mem()
    seen = []
    for _ in range(3):
        srs.sm2_update(m, 5, T0)
        seen.append(m.interval_days)
    assert seen == [1, 6, 16]  # third interval = round(6 * ease 2.7)
    srs.sm2_update(m, 1, T0)
    assert (m.repetitions, m.interval_days, m.lapses, m.last_result) == (0, 1, 1, False)
    assert m.due_at == T0 + timedelta(days=1) and m.ease >= 1.3


def test_retrievability_is_ninety_percent_when_due():
    m = mem()
    srs.sm2_update(m, 5, T0)
    assert abs(srs.retrievability(m, T0 + timedelta(days=m.interval_days)) - 0.9) < 1e-9

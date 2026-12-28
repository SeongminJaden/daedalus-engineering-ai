import pytest

from scripts import workcell_cable_packets as study


def explicit(size, hits, offset, lost):
    run = 0
    for i in range(100):
        packet, slot = divmod(i + offset, size)
        run = 0 if packet == lost else run + 1
        if slot == size - 1 and run >= hits:
            return i + 1
    raise AssertionError("Insufficient test window")


@pytest.mark.parametrize("size", range(1, 10))
def test_worst_matches_independent_tick_enumeration(size):
    for hits in range(1, 13):
        worst = study.worst_case(size, hits)
        assert worst["ticks"] == max(explicit(size, hits, phase, lost)
                                     for phase in range(size) for lost in range(16))
        assert worst["ticks"] == explicit(size, hits, worst["offset"], worst["lost_packet"])


def test_tilt_limits_delivery_at_500hz():
    rows = study.report()["rows"]
    assert len(rows) == 8
    assert [r["sufficient_hz"] for r in rows if r["tilt_deg"] == 1.25] == [429, 514, 685, 857]
    assert [r["margin_at_500hz_ms"] >= 0 for r in rows] == [True]*5 + [False]*3

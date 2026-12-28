import math

import pytest

from projects.manipulator import embodiment_annular_mix_duty as duty


def phase(duration, levels):
    return dict(duration_s=duration, integral_nm2_s=[duration*t*t for t in levels])


def test_unequal_duration_opposing_monotonic_axes():
    arbor = phase(2, [1, 3, 0, 1, 1, 0])
    index = phase(4, [-3, 1, 0, 1, 1, 0])
    r = duty.envelope(arbor, index, .25, .75)
    mid = r["midpoint"]
    assert mid["rms_nm"][:2] == pytest.approx([math.sqrt(38/6), math.sqrt(22/6)])
    assert mid["index_active_time_fraction"] == pytest.approx(2/3)
    low, high = r["endpoints"]
    assert r["axes"][0]["max_nm"] == high["rms_nm"][0]
    assert r["axes"][1]["max_nm"] == low["rms_nm"][1]
    assert r["axes"][2]["max_nm"] == 0


@pytest.mark.parametrize("lo,hi", [(True, 1), (-.01, .1), (.8, .6), (0, 2), (0, math.nan)])
def test_invalid_fraction(lo, hi):
    p = phase(2, [1]*6)
    with pytest.raises(ValueError, match="fraction"):
        duty.envelope(p, p, lo, hi)


def test_invalid_phase_and_duplicate_evidence():
    p = phase(1, [1]*6)
    for bad in (dict(p, duration_s=0), dict(p, integral_nm2_s=[-1]*6), dict(p, integral_nm2_s=[1]*5)):
        with pytest.raises(ValueError, match="six"):
            duty.envelope(p, bad)
    with pytest.raises(ValueError, match="duplicated"):
        duty.moments(["a", "a"], {})


def test_setup_once_and_null_transition_assumption():
    r = duty.report()["results"]
    for arm in ("125.462_mm", "145.462_mm"):
        for ref in ("endpoint", "segmented"):
            a,b = [r[f"{arm}/{ref}/{mode}"] for mode in ("task_only", "with_index_setup")]
            assert a["arbor"] == b["arbor"]
            assert a["index"]["duration_s"] == 2 and b["index"]["duration_s"] == 4.5
            assert b["index"]["trace_ids"][2:] == a["index"]["trace_ids"]

import math
from copy import deepcopy

import pytest

from projects.manipulator import embodiment_annular_arc_replay as arc


@pytest.mark.parametrize("direction", [-1, 1])
def test_finite_arc_distance_handles_wrap_caps_and_out_of_plane(direction):
    center = [0.4, -0.1, 0.2]
    radius = 0.060
    start = math.radians(359 if direction == 1 else 1)
    sweep = direction * math.radians(30)
    p = arc.circle_point(center, radius, start)
    end = arc.circle_point(center, radius, start + sweep)
    chord_mid = (p + end) / 2
    assert arc.arc_distance(chord_mid, center, radius, start, sweep) == pytest.approx(radius * (1 - math.cos(sweep / 2)))
    end[2] += .001
    assert arc.arc_distance(end, center, radius, start, sweep) == pytest.approx(.001)
    beyond = arc.circle_point(center, radius, start - sweep / 2)
    assert arc.arc_distance(beyond, center, radius, start, sweep) == pytest.approx(math.dist(p, beyond))


def test_segment_checks_deadline_and_only_releases_passing_trace(monkeypatch):
    source = arc.arms.io.pinned(arc.arms.SHORT)
    state = source["release"]
    run = deepcopy(source["tasks"]["encoder"]["run"])
    target = run["trace"][-1]["reference_q_rad"]
    cap = source["plan"]["caps"]
    mass = source["plan"]["design"]["mass_kg"]
    run["checks"].update({k: True for k in run["checks"]})
    monkeypatch.setattr(arc.arms.loaded.enc.comparison, "verify_trace", lambda *args: None)
    with pytest.raises(ValueError, match="deadline"):
        arc.advance(run, state, target, cap, mass)
    run["trace"][-1]["tick"] = arc.TICKS
    checks, end = arc.advance(run, state, target, cap, mass)
    assert all(checks.values())
    assert end == {k: run["trace"][-1][k] for k in state}
    run["peak_requested_nm"] = cap["requested_torque_nm"] + .001
    checks, end = arc.advance(run, state, target, cap, mass)
    assert not checks["torque_budget"] and end is None

import math

import pytest

from projects.manipulator import embodiment_annular_opposite_first as study


@pytest.mark.parametrize("sign", [-1,1])
def test_signed_arc_scores_inside_and_opposite_direction(sign):
    center = [0,0,0]
    start = math.pi - .1
    sweep = sign * .4
    def score(angle):
        point = study.w.arc.circle_point(center,1.,angle)
        return study.w.arc.arc_distance(point,center,1.,start,sweep)
    assert score(start + sweep/2) == pytest.approx(0,abs=1e-12)
    assert score(start - sweep/2) == pytest.approx(2*math.sin(abs(sweep)/4))


@pytest.mark.parametrize("changed", ["state","status","direction",None])
def test_source_admission(changed):
    io = study.w.io
    static = io.read(io.ROOT,*study.SOURCE)
    reg = io.read(io.ROOT,*study.ik.SOURCE)["registration"]
    ring = io.read(io.ROOT,*study.w.route.prior.previous.returning.ARC)
    state = ring["cases"]["145.462_mm"]["start"]
    if changed=="state":
        state["qd_rad_s"][0] += 1e-4
    if changed=="status":
        static["rows"][0]["status"]="static_failed"
    if changed=="direction":
        ring["plan"]["sweep_rad"] *= -1
    if changed:
        with pytest.raises(ValueError):
            study.admit(reg,static,ring["plan"],state)
    else:
        target,goal = study.admit(reg,static,ring["plan"],state)
        assert target == static["rows"][0]["ik"]["retarget_q_rad"] and goal == reg["xyz_boundaries_m"][1]


def test_first_handoff_and_measured_duty():
    case = study.w.io.read(study.w.io.ROOT, "embodiment-annular-opposite-first-v1.json",
                           "a426324649d1fde5cbb0253a4aedaf07eb94f373b2be3f4c0749f2af2a9eb707")
    run = case["run"]
    study.w.arc.arms.loaded.enc.comparison.verify_trace(run, case["start"])
    assert case["passed"] and all(case["checks"].values())
    assert case["eligible_handoff"] == {k: run["trace"][-1][k] for k in case["start"]}
    torque = [r["command"]["applied_nm"][1] for r in run["trace"] if r["command"]]
    assert len(torque) == 16
    assert math.sqrt(sum(t*t for t in torque)/16) == pytest.approx(case["phase_rms_nm"][1])
    assert case["six_second_rms_nm"] is None

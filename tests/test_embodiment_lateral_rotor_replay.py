import numpy as np
import pytest

from projects.manipulator import embodiment_lateral_rotor_replay as study


@pytest.fixture(scope="module")
def report():
    return study.audit()


def test_augmented_mass_equation():
    arm = study.source.radial.bc.build_arm()
    shoulder, = [i for i,j in enumerate(arm.actuated_joints()) if j.name == "j2_shoulder"]
    q, v, a = (np.linspace(lo, hi, 6) for lo,hi in ((-.1,.2),(.01,-.02),(-.5,.4)))
    torque = study.loaded.payload.torque(arm,q,v,a,.125)
    inertia = .2312192
    torque[shoulder] += inertia * a[shoulder]
    np.testing.assert_allclose(study.plant(shoulder,inertia)(arm,q,v,torque,2700.),a,atol=1e-10)
    with pytest.raises(ValueError):
        study.plant(shoulder,-1)


def test_matched_start_and_controller(report):
    base = report["runs"]["zero"]["trace"]
    assert len(report["runs"]) == 3
    for key, r in report["runs"].items():
        trace = r["trace"]
        assert trace[0] == base[0]
        assert [x["reference_q_rad"] for x in trace] == [x["reference_q_rad"] for x in base]
        assert r["trace_sha256"] == study.source.digest(trace)
        if key != "zero":
            assert trace[1]["qd_rad_s"] != base[1]["qd_rad_s"]
        assert all(abs(x) <= 4 for t in trace if t["command"] for x in t["command"]["applied_nm"])
        assert r["clipped_commands"] == sum(bool(t["command"]["clipped_joints"]) for t in trace if t["command"])


def test_gates_recomputed(report):
    for run in report["runs"].values():
        limits = report["limits"]
        assert len(run["beam"]) == 32
        assert max(abs(b["projection_error_nm"]) for b in run["beam"]) < 1e-8
        assert run["checks"]["stress_pa"] == (max(b["stress_pa"] for b in run["beam"]) <= limits["stress_limit_pa"])
        assert run["checks"]["displacement_m"] == (max(b["displacement_m"] for b in run["beam"]) <= limits["displacement_limit_m"])
        assert run["checks"]["tracking"] == (run["terminal_error_m"] <= limits["goal_limit_m"])
        assert run["passed"] == all(run["checks"].values())

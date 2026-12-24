import hashlib
import json
import math
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_joint_demo_sequential_ik as sim


def test_reproduction_and_case_pairing():
    d = sim.study()
    assert hashlib.sha256((json.dumps(d, sort_keys=True, indent=2) + "\n").encode()).hexdigest() == (
        "33a837b2c3c6273c41d77453adb82dee947a1311d62d6f8964896516bdfed8d1")
    assert [(c["copied_passes"], c["ik_passes"]) for c in d["cases"]] == [(0,0), (4,4), (0,4)]
    nominal = d["cases"][1]["rows"]
    for c in d["cases"]:
        for s, ref in zip(c["rows"], nominal, strict=True):
            assert (s["pair_id"], s["goal_id"], s["goal_m"]) == (ref["pair_id"], ref["goal_id"], ref["goal_m"])
            assert s["row_id"] == sim.source._digest([s["pair_id"], c["design_sha256"]])
        assert c["rows"][-1]["ik"] is None and c["rows"][-1]["copied"] is None
        assert c["rows"][-1]["rejected_joints"] == ["j3_elbow"]


def test_achieved_seeds_and_direct_fk():
    for c, delta in zip(sim.study()["cases"], [-.02, 0., .02], strict=True):
        arm = sim.source._changed_forearm_length(sim.source.build_arm(), delta)
        seed = c["rows"][0]["command_q_rad"]
        for r in c["rows"]:
            assert r["seed_q_rad"] == seed
            if r["status"] == "outside_reach_bound":
                assert r["outer_reach_excess_m"] > .017 and r["ik"] is None
            if r["ik"]:
                seed = r["ik"]["q_rad"]
                assert arm.within_limits(seed, tol=0.)
                error = math.dist(forward_kinematics(arm, seed).tool_position(), r["goal_m"])
                assert error == pytest.approx(r["ik"]["error_m"], abs=1e-14)


def test_changed_goal_refused_before_solving(monkeypatch):
    monkeypatch.setitem(sim.TASK, "goals", [[0.,0.,0.]] + sim.TASK["goals"][1:])
    monkeypatch.setattr(sim, "inverse_kinematics", lambda *a, **kw: pytest.fail("Unverified target solved"))
    with pytest.raises(ValueError, match="Cartesian goals"):
        sim.study()

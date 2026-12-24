import hashlib
import json
import numpy as np
import pytest
from projects.manipulator import embodiment_detour_nominal_combined as study

ARCHIVE=study.SLOW_PATH.with_name("embodiment-detour-nominal-combined-v1.json")


def test_hash_pinned_cross_and_matched_clock():
    raw=ARCHIVE.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=="ad57d6e15c68c74031e80e74926454294d41a35e9ec5859175d01f2fe05dd770"
    r=json.loads(raw)
    pin=study.source.earlier.parent.replay.DYNAMICS.paired.bundle.pinned
    thick,slow=pin(study.THICK_PATH,study.THICK_SHA),pin(study.SLOW_PATH,study.SLOW_SHA)
    assert r["variant"]==thick["variant"] and r["design_sha256"]!=slow["design_sha256"]
    assert r["reference_sha256"]==thick["reference_sha256"]==slow["reference_sha256"]
    assert not thick["route_eligible"] and not slow["route_eligible"]
    assert [c["eligible"] for c in r["controls"]]==[False,False]
    for stage in r["stages"]:
        control=next(s for s in slow["stages"] if s["stage"]==stage["stage"])
        for a,b in zip(stage["run"]["trace"],control["run"]["trace"],strict=True):
            assert a["reference_q_rad"]==b["reference_q_rad"] and a["time_s"]==b["time_s"]
    assert r["old_first_clock_error_m"]==r["stages"][0]["run"]["trace"][80]["task_error_m"]


def test_physics_witness_and_eligibility():
    r=json.loads(ARCHIVE.read_bytes())
    replay=study.source.earlier.parent.replay
    arm=replay.ticks.parent.stock.build_arm()
    arm.link("base_column").genome.section.outer_height_m=.15
    arm.link("forearm").genome.section.wall_thickness_m=.0045
    s=r["stages"][0]
    trace=s["run"]["trace"]
    b=replay.SCHEDULE.parent.beam
    witness=s["metrics"]["peaks"]["stress_pa"]
    q,v=map(np.array,(trace[witness["tick"]]["q_rad"],trace[witness["tick"]]["qd_rad_s"]))
    tau=np.array(trace[witness["torque_tick"]]["command"]["applied_nm"])
    acc=b.forward_dynamics(arm,q,v,tau,2700.)
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    actual=b.beam.response(arm,b.beam.section(arm),(q,v,acc),0.,tau,elbow)
    assert actual["peak_stress_pa"]==pytest.approx(witness["stress_pa"],abs=1e-8)
    for s in r["stages"]:
        assert all(len(pose["pairs"])==10 for pose in s["stock"])
    eligible=(len(r["stages"])==3 and r["stages"][-1]["run"]["goal_pass"] and
              all(r["release_checks"].values()) and all(s["run"]["completed"] and not s["run"]["clipped_commands"]
              and all(s["metrics"]["checks"][k] for k in ("stress_pa","displacement_m"))
              and all(p["status"]=="positive_gap" for t in s["stock"] for p in t["pairs"]) for s in r["stages"]))
    assert r["route_eligible"]==eligible

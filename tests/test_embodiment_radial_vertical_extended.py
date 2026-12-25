import json
import math
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_radial_vertical_extended as study


def read():
    return json.loads(study.ARCHIVE.read_bytes())


def test_reused_controls_and_shortest():
    d=read()
    p=study.prior.baseline.paths.radial.previous.pinned(study.prior.ARCHIVE,study.PARENT)
    assert [r["case_sha256"] for r in d["controls"]]==[study.prior.digest(c) for c in p["cases"]]
    assert [c["ticks"] for c in d["new_cases"]]==[32,40]
    options=p["cases"]+d["new_cases"]
    feasible=[c["ticks"] for c in options if all(c["run"]["checks"].values())]
    assert d["selected_ticks"]==min(feasible,default=None)


def test_actual_error_and_original_clock():
    d=read()
    p=study.prior.baseline.paths
    arm=p.transfer.wall.section_arm(p.radial.bc._changed_forearm_length(p.radial.bc.build_arm(),-.02),(40,80,3.5))
    for c in d["new_cases"]:
        trace=c["run"]["trace"]
        assert trace[0]["q_rad"]==d["prescribed_reset"]["q_rad"] and trace[0]["qd_rad_s"]==[0.]*6
        for row,err in [(trace[8],c["error_at_original_deadline_m"]),(trace[-1],c["run"]["metrics"]["error_m"])]:
            assert err==pytest.approx(math.dist(forward_kinematics(arm,row["q_rad"]).tool_position(),d["goal_m"]))
        assert trace[-1]["time_s"]==c["ticks"]/32
        assert c["run"]["trace_sha256"]==study.prior.digest(trace)


def test_exact_regeneration():
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()

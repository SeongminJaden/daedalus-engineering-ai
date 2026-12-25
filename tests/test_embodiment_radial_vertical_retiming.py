import copy
import json
import math

import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_radial_vertical_retiming as study


def read():
    return json.loads(study.ARCHIVE.read_bytes())


def test_control_and_gates():
    d=read()
    src=study.baseline.paths.radial.previous.pinned(study.baseline.ARCHIVE,study.SHA)
    assert d["cases"][0]["run"]==src["run"] and d["cases"][0]["reused"] is True
    assert [c["ticks"] for c in d["cases"]]==[8,16,24]
    cases=copy.deepcopy(d["cases"])
    for c in cases:
        c["run"]["checks"]={k:True for k in c["run"]["checks"]}
    assert study.shortest(cases)==8
    del cases[0]["run"]["checks"]["stock"]
    assert study.shortest(cases)==16
    for c in cases:
        c["run"]["checks"]["tracking"]=False
    assert study.shortest(cases) is None


def test_independent_fk_and_clips():
    d=read()
    p=study.baseline.paths
    arm=p.transfer.wall.section_arm(p.radial.bc._changed_forearm_length(p.radial.bc.build_arm(),-.02),(40,80,3.5))
    for c in d["cases"]:
        r=c["run"]
        trace=r["trace"]
        assert trace[0]["q_rad"]==d["prescribed_reset"]["q_rad"]
        assert trace[0]["qd_rad_s"]==[0.]*6
        for s in (trace[8],trace[-1]):
            assert s["task_error_m"]==pytest.approx(math.dist(forward_kinematics(arm,s["q_rad"]).tool_position(),d["goal_m"]))
        assert c["error_at_original_deadline_m"]==trace[8]["task_error_m"]
        assert trace[-1]["time_s"]==c["deadline_s"]
        assert [t["command"] for t in trace[:-1]].count(None)==0
        assert sum(max(map(abs,t["command"]["requested_nm"]))>4 for t in trace[:-1])==r["metrics"]["clips"]
        assert r["trace_sha256"]==study.digest(trace)


def test_regeneration():
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()

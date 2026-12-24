import hashlib
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_arch_settled_origin_transfer as study


def test_registered_distinct_origin_and_control_lineage():
    report=json.loads(study.ARCHIVE.read_bytes())
    src=json.loads(study.settled.ARCHIVE.read_bytes())
    for name,digest in report["sources"].items():
        assert hashlib.sha256((study.ARCHIVE.parent/name).read_bytes()).hexdigest()==digest
    task=report["task"]
    assert task["task_id"]!=src["task"]["task_id"] and task["split"]==src["task"]["split"]=="held_out"
    assert task["xyz_m"][0]==[.475,.2,.04]
    np.testing.assert_allclose(np.diff(task["xyz_m"],axis=0),np.diff(src["task"]["xyz_m"],axis=0),atol=1e-15)
    for name,c in src["cases"].items():
        assert report["original_control"][name]["case_sha256"]==study.prior.source.bc._digest(c)
        assert report["cases"][name]["properties"]["design_sha256"]==c["design_sha256"]


def test_start_screen_and_execution_gates():
    report=json.loads(study.ARCHIVE.read_bytes())
    for name,c in report["cases"].items():
        arm=study.wall.section_arm(study.prior.source.bc._changed_forearm_length(study.prior.source.bc.build_arm(),
            -.02 if name=="short" else 0.),(40,80,3.5))
        selected=study.wall.parent.seq.roster.seeds.select(c["starts"])
        assert selected==c["selected"] and len(c["starts"])==4
        if selected:
            row=next(r for r in c["starts"] if r["name"]==selected)
            assert math.dist(forward_kinematics(arm,row["ik"]["retarget_q_rad"]).tool_position(),report["task"]["xyz_m"][0])<=row["ik"]["position_tolerance_m"]
            assert c["static_path"]["rows"][-1]["load"]==row["static"]
        if c["motion"]:
            assert c["static_path"]["summary"]["sampled_pass"] and c["motion"]["ticks"]==64
        if c["hold"]:
            for key in ("q_rad","qd_rad_s","reference_q_rad"):
                assert c["hold"]["start"][key]==c["motion"]["terminal"][key]
        if c["released"]:
            assert c["hold"] and all(c["hold"]["checks"].values())
        active=c["released"]
        state=c["hold"]["terminal"] if active else None
        for i,site in enumerate(c["sites"]):
            assert site["goal_m"]==report["task"]["xyz_m"][i+1] and site["deadline_s"]==3.+.5*i
            if active:
                np.testing.assert_array_equal(site["request"]["tool_xyz"],forward_kinematics(arm,state["q_rad"]).tool_position())
                if site["run"]:
                    for key in ("q_rad","qd_rad_s","reference_q_rad"):
                        assert site["run"]["start"][key]==state[key]
                    state=site["run"]["terminal"]
            else:
                assert site["status"]=="blocked" and site["request"] is None and site["run"] is None
            active=site["status"]=="passed"


def test_no_static_start_prevents_dynamics_and_requests(monkeypatch):
    result=json.loads(study.ARCHIVE.read_bytes())
    original=study.prior.source.bc._changed_forearm_length(study.prior.source.bc.build_arm(),0.)
    arm=study.wall.section_arm(original,(40,80,3.5))
    monkeypatch.setattr(study.wall.parent,"screen",lambda *args:[{"passes":False}])
    def forbidden(*args):
        raise AssertionError("Rejected initialization attempted motion or inference")
    monkeypatch.setattr(study.settled.prep,"run",forbidden)
    monkeypatch.setattr(study.prior,"dispatch",forbidden)
    out=study.evaluate(arm,result["task"],[],[0.]*6,None,result)
    assert out["block_reason"]=="no_qualifying_start" and out["motion"] is None and out["hold"] is None
    assert [r["status"] for r in out["sites"]]==["blocked"]*3

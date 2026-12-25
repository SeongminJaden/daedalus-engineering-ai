import json
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_radial_vertical_placement_two as study


def read():
    return json.loads(study.ARCHIVE.read_bytes())


def test_identity_and_frozen_starts():
    d=read()
    src=study.paths.radial.previous.pinned(study.sixth.ARCHIVE,study.PARENT)
    roster=study.paths.radial.previous.pinned(study.commission.ARCHIVE,study.paths.PARENT)
    assert d["model_sha256"]==src["model_sha256"] and d["design_sha256"]==src["design_sha256"]
    assert d["task"]["demo_id"]=="vertical_approach-02" and d["task"]["lineage"]==src["task"]["lineage"]
    assert d["reference_start_m"]==[.45,.26,.05] and d["goal_m"]==pytest.approx([.45,.26-.05/3,.05])
    assert [(r["name"],r["seed_rad"]) for r in d["starts"]]==[(r["name"],r["seed_rad"]) for r in roster["seed_rows"]]
    assert d["duration_ticks"]==40 and d["achieved_commissioning"] is None and len(d["successors"])==5


def test_gates_and_conditional_fk():
    d=read()
    selected=study.paths.transfer.wall.parent.seq.roster.seeds.select(d["starts"])
    assert selected==d["selected_start"]
    r=d["result"]
    if selected is None or not d["preparation"]["summary"]["sampled_pass"]:
        assert d["request"] is None and d["decision"] is None and r["run"] is None
    else:
        arm=study.paths.transfer.wall.section_arm(study.paths.radial.bc._changed_forearm_length(study.paths.radial.bc.build_arm(),-.02),(40,80,3.5))
        assert d["request"]["tool_xyz"]==forward_kinematics(arm,d["prescribed_start"]["q_rad"]).tool_position().tolist()
        if r["run"] is not None:
            assert all(r["run"]["trace"][0][k]==v for k,v in d["prescribed_start"].items())
            assert r["run"]["trace_sha256"]==study.third.prior.digest(r["run"]["trace"])
            assert (r["status"]=="passed")==all(r["run"]["checks"].values())
    assert all(s["status"]==("unassessed_outside_scope" if r["status"]=="passed" else "blocked_by_predecessor") for s in d["successors"])


def test_exact_regeneration():
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()

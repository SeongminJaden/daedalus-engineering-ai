import copy
import json
import math

import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_radial_arch_wall_transfer as study


@pytest.fixture(scope="module")
def report():
    return study.audit()


def test_pair_design_and_freeze(report):
    raw = (study.source.ARCHIVE.parent / "embodiment-radial-arch-wall-transfer-v1.json").read_bytes()
    assert raw == (json.dumps(report,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
    src=json.loads(study.source.ARCHIVE.read_bytes())
    assert report["task"]==src["task"] and report["task"]["split"]=="held_out"
    assert report["handoff"]==src["handoff"] and report["candidate_commissioning"] is None
    assert report["baseline_rows_sha256"]==study.source.digest(src["radial"])
    assert report["candidate"][0]["request"]==src["radial"][0]["request"]
    assert report["candidate"][0]["decision"]==src["radial"][0]["decision"]
    assert report["candidate_properties"]["beam"]["mass_kg"]>report["baseline_properties"]["beam"]["mass_kg"]
    assert report["candidate_static_start"]["pair_count"]==10
    assert all(report["candidate_static_start"]["checks"].values())


def test_independent_achieved_fk_and_handoffs(report):
    model=study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    arm=study.source.transfer.wall.section_arm(model,(40,80,4))
    state=report["handoff"]
    for i,row in enumerate(report["candidate"]):
        assert row["deadline_s"]==3+i*.5
        if row["request"]:
            assert row["request"]["tool_xyz"]==forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        if row["run"]:
            run=row["run"]
            assert all(run["start"][k]==state[k] for k in study.STATE)
            state=run["terminal"]
            assert math.dist(forward_kinematics(arm,state["q_rad"]).tool_position(),row["goal_m"])==pytest.approx(run["metrics"]["error_m"],abs=1e-13)
    assert report["all_task_gates_passed"]==all(r["status"]=="passed" for r in report["candidate"])


def test_rejects_reset_and_execution_after_abstention(report):
    rows=copy.deepcopy(report["candidate"])
    goals=report["task"]["xyz_m"][1:]
    rows[0]["run"]["start"]["qd_rad_s"][0]+=1e-10
    with pytest.raises(ValueError,match="handoff"):
        study.validate_chain(rows,report["handoff"],goals)
    rows=copy.deepcopy(report["candidate"])
    rows[0].update(status="abstained",run=None)
    with pytest.raises(ValueError,match="predecessor"):
        study.validate_chain(rows,report["handoff"],goals)

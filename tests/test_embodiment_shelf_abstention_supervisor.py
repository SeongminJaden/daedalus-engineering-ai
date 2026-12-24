import hashlib
import json
import math
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_shelf_abstention_supervisor as study


def test_gate_integrity_and_teacher_only_after_abstention():
    goal=[.48,.22,-.04]
    learned=[.47,.21,-.03]
    assert study.choose(dict(status="issued", command_m=learned),goal)==("frozen_policy",learned)
    assert study.choose(dict(status="abstained_outside_hull",command_m=None),goal)==("deterministic_gain_one_teacher",goal)
    for decision in (dict(status="issued",command_m=None),dict(status="abstained_outside_hull",command_m=learned)):
        with pytest.raises(ValueError):
            study.choose(decision,goal)


def test_pinned_control_and_achieved_feedback():
    r=json.loads(study.ARCHIVE.read_bytes())
    base=json.loads(study.shelf.ARCHIVE.read_bytes())
    for f,sha in r["sources"].items():
        assert hashlib.sha256((study.ARCHIVE.parent/f).read_bytes()).hexdigest()==sha
    assert r["baseline_sites"]==base["result"]["sites"]
    assert r["sites"][0]["decision"]==r["baseline_sites"][0]["decision"]
    assert r["initial_state"]==base["result"]["hold"]["terminal"]
    wall=study.shelf.transfer.wall
    arm=wall.section_arm(study.prior.source.bc._changed_forearm_length(study.prior.source.bc.build_arm(),-.02),(40,80,3.5))
    assert wall.properties(arm)["design_sha256"]==r["design_sha256"]
    active=True
    state=r["initial_state"]
    for site in r["sites"]:
        if not active:
            assert site["status"]=="blocked" and site["request"] is None and site["run"] is None
            continue
        assert site["request"]["tool_xyz"]==forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        if site["decision"]["command_m"] is None:
            assert site["command_source"]=="deterministic_gain_one_teacher" and site["command_m"]==site["goal_m"]
        active=site["status"]=="passed"
        if site["run"]:
            run=site["run"]
            for key in ("q_rad","qd_rad_s","reference_q_rad"):
                assert run["start"][key]==state[key]
            state=run["terminal"]
            assert run["metrics"]["error_m"]==pytest.approx(math.dist(forward_kinematics(arm,state["q_rad"]).tool_position(),site["goal_m"]))
            assert active==all(run["checks"].values())

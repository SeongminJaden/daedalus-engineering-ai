import pytest
import numpy as np


@pytest.fixture(scope="module")
def evidence():
    from projects.manipulator import embodiment_reed_switch_transfer as study
    return study,study.audit()


def test_sealed_task_and_model(evidence):
    study,data=evidence
    source=study.source.radial.previous.pinned
    model=source(study.ARCHIVE.with_name("embodiment-shim-equivariant-sequence-v1.json"),study.MODEL_SOURCE_SHA)["model"]
    body=data["receipt"]["body"]
    assert body["goals_mm"]==[[443,175,31],[452,184,34]]
    assert body["task"]["ticks"]==[16,16] and body["task"]["payload_kg"]==.2
    assert study.source.digest(body)==data["receipt"]["sha256"]
    assert body["policy_sha256"]==study.source.digest(model["body"])==model["sha256"]
    assert data["mass_kg"]<=body["mass_limit_kg"] and min(data["minimum_historical_goal_distances_m"])>0
    donor=source(study.shim.ARCHIVE,study.policy.old.DONOR_SHA)
    assert data["release"]==donor["release"]
    assert body["selection_caps"]==donor["receipt"]["body"]["selection_caps"]


def test_authorized_feedback_or_blocked(evidence):
    study,data=evidence
    from core.assembly import forward_kinematics
    bc=study.source.radial.bc
    arm=study.source.transfer.wall.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),(40,80,4.1))
    state=data["release"]
    caps=data["receipt"]["body"]["selection_caps"]
    assert len(data["legs"])==data["required_marks"]==2
    for xyz,leg in zip(study.authored_goals(),data["legs"],strict=True):
        assert leg["start"]==state and leg["goal_m"]==[v/1000 for v in xyz]
        if state is None:
            assert leg["status"]=="blocked" and leg["policy"] is leg["run"] is None
        else:
            np.testing.assert_array_equal(leg["request"]["tool_xyz"],forward_kinematics(arm,state["q_rad"]).tool_position())
        if leg["policy"] is not None:
            assert leg["reason"] is None and min(min(v.values()) for v in leg["training_separation"].values())>=.004
        run=leg["run"]
        row,state=study.design.prior.phase(run,state,16,study.design.prior.MARK)
        if run:
            assert row["status"]==leg["status"]
            assert max(s["stress_pa"] for s in run["beam"])==row["metrics"]["stress_pa"]
            if run["stress_pa"]>caps["stress_pa"] or run["peak_requested_nm"]>caps["requested_nm"]:
                state=None


def test_frozen_predictions_or_exclusion(evidence):
    study,data=evidence
    model=study.source.radial.previous.pinned(study.ARCHIVE.with_name("embodiment-shim-equivariant-sequence-v1.json"),
                                             study.MODEL_SOURCE_SHA)["model"]
    for leg in data["legs"]:
        if leg["status"]=="blocked":
            continue
        if leg["reason"] is not None:
            assert leg["status"]=="excluded" and leg["policy"] is leg["run"] is None
        else:
            assert study.policy.infer(model,leg["request"]["tool_xyz"],leg["goal_m"])==leg["policy"]
    assert data["passed_marks"]==sum(l["status"]=="passed" for l in data["legs"])

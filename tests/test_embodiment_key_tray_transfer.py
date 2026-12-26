from copy import deepcopy

import numpy as np
import pytest


@pytest.fixture(scope="module")
def study_result():
    from projects.manipulator import embodiment_key_tray_transfer as study
    return study,study.audit()


def test_prespecified_fixture_and_selection_horizon(study_result):
    study,d=study_result
    b=d["receipt"]["body"]
    assert study.source.digest(b)==d["receipt"]["sha256"]
    assert b["goals_mm"]==[[459,174,29],[454,186,25]]
    assert min(d["minimum_historical_goal_distances_m"])>1e-12
    prior=study.source.radial.previous.pinned(study.ARCHIVE.with_name(study.CHOICE_FILE),study.DESIGN_CHOICE_SHA)
    assert b["prefix_selection"]==study.verify_selection(prior)
    assert b["prefix_selection"]["full_choice"] is None and d["primary_endpoint"]=="first_mark"
    assert b["release_sha256"]==prior["design_lineage"]["4.1"]["release_sha256"]
    changed=deepcopy(prior)
    changed["scenarios"]["prefix"]["registered"]["choice"]="4.0"
    with pytest.raises(ValueError,match="decision"):
        study.verify_selection(changed)


def test_frozen_query_actual_state_and_exclusions(study_result):
    study,d=study_result
    bc=study.source.radial.bc
    arm=study.source.transfer.wall.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),(40,80,4.1))
    model=study.source.radial.previous.pinned(study.ARCHIVE.with_name("embodiment-shim-equivariant-sequence-v1.json"),
                                         study.MODEL_SOURCE_SHA)["model"]
    state=d["release"]
    for xyz,leg in zip(study.authored_goals(),d["legs"],strict=True):
        assert leg["start"]==state and leg["goal_m"]==[v/1000 for v in xyz]
        if state is None:
            assert leg["status"]=="blocked" and leg["run"] is leg["policy"] is None
            continue
        tool=study.forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        np.testing.assert_array_equal(tool,leg["request"]["tool_xyz"])
        if leg["reason"] is None:
            assert min(min(x.values()) for x in leg["training_separation"].values())>=.004
            assert leg["policy"]==study.policy.infer(model,tool,leg["goal_m"])
        else:
            assert leg["status"]=="excluded" and leg["policy"] is leg["run"] is None
        phase,state=study.design.prior.phase(leg["run"],state,16,study.design.prior.MARK)
        if phase["metrics"] and (phase["metrics"]["stress_pa"]>95000 or phase["metrics"]["requested_nm"]>4):
            state=None


def test_separate_prefix_and_route_evidence(study_result):
    study,d=study_result
    r=dict(phases=d["phases"],mass_kg=d["mass_kg"])
    assert d["first_mark_result"]==study.horizon.score(r,1,d["receipt"]["body"]["prefix_selection"]["caps"])
    assert d["required_marks"]==len(d["legs"])==2
    assert d["passed_marks"]==sum(l["status"]=="passed" for l in d["legs"])
    for i,l in enumerate(d["legs"]):
        metrics=d["phases"][f"mark_{i+1}"]["metrics"]
        if l["run"]:
            assert metrics["stress_pa"]==max(b["stress_pa"] for b in l["run"]["beam"])
        else:
            assert metrics is None

import pytest
import numpy as np


@pytest.fixture(scope="module")
def result():
    from projects.manipulator import embodiment_reed_switch_nominal as study
    return study,study.audit()


def test_same_fixture_but_independent_loaded_release(result):
    study,data=result
    pin=study.source.radial.previous.pinned
    baseline=pin(study.reed_control.ARCHIVE,study.CONTROL_SHA)
    heavy=pin(study.payload_trial.ARCHIVE,study.HEAVY_SHA)
    nominal=heavy["outcomes"]["4.0"]
    assert data["receipt"]["body"]["design_sha256"]==nominal["design_sha256"]==heavy["controller_model_sha256"]
    assert data["release"]==nominal["release"]!=baseline["release"]
    assert study.source.digest(nominal["hold"]["trace"])==data["phases"]["hold"]["trace_sha256"]
    for key in ("task","goals_mm","exclusions_sha256","limits","policy_sha256","selection_caps"):
        assert baseline["receipt"]["body"][key]==data["receipt"]["body"][key]


def test_actual_state_policy_and_exclusion(result):
    study,data=result
    bc=study.source.radial.bc
    arm=study.source.transfer.wall.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),(40,80,4.))
    model=study.source.radial.previous.pinned(study.ARCHIVE.with_name("embodiment-shim-equivariant-sequence-v1.json"),
                                            study.MODEL_SOURCE_SHA)["model"]
    state=data["release"]
    for xyz,leg in zip(study.authored_goals(),data["legs"],strict=True):
        goal=[v/1000 for v in xyz]
        assert state==leg["start"] and leg["goal_m"]==goal
        if state is None:
            assert leg["status"]=="blocked" and leg["run"] is None
            continue
        tool=study.forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        np.testing.assert_array_equal(tool,leg["request"]["tool_xyz"])
        if leg["reason"] is not None:
            assert leg["status"]=="excluded" and leg["policy"] is leg["run"] is None
        else:
            assert study.policy.infer(model,tool,goal)==leg["policy"]
        row,state=study.design.prior.phase(leg["run"],state,16,study.design.prior.MARK)
        if row["metrics"] and (row["metrics"]["stress_pa"]>95000 or row["metrics"]["requested_nm"]>4):
            state=None


def test_observed_horizon_and_independent_demand_witnesses(result):
    study,data=result
    assert data["required_marks"]==len(data["legs"])==2
    assert data["passed_marks"]==sum(l["status"]=="passed" for l in data["legs"])
    for i,leg in enumerate(data["legs"]):
        run=leg["run"]
        phase=data["phases"][f"mark_{i+1}"]
        if run is None:
            assert phase["metrics"] is None
        else:
            assert phase["trace_sha256"]==study.source.digest(run["trace"])
            assert phase["metrics"]["stress_pa"]==max(s["stress_pa"] for s in run["beam"])
            assert phase["metrics"]["requested_nm"]==max(abs(t) for r in run["trace"] if r["command"]
                                                       for t in r["command"]["requested_nm"])

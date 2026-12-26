import numpy as np
import pytest


@pytest.fixture(scope="module")
def result():
    from projects.manipulator import embodiment_key_tray_nominal as study
    return study,study.audit()


def test_comparator_lineage_and_protocol(result):
    study,data=result
    pin=study.source.radial.previous.pinned
    paired=pin(study.keyed.ARCHIVE,study.CONTROL_SHA)
    origin=pin(study.payload_trial.ARCHIVE,study.HEAVY_SHA)["outcomes"]["4.0"]
    body=data["receipt"]["body"]
    assert body["design_sha256"]==origin["design_sha256"]!=paired["receipt"]["body"]["design_sha256"]
    assert data["release"]==origin["release"]!=paired["release"]
    assert data["phases"]["hold"]["trace_sha256"]==study.source.digest(origin["hold"]["trace"])
    assert body["prefix_selection"]["choice"]=="4.1" and body["prefix_selection"]["full_choice"] is None
    for key in ("task","goals_mm","selection_caps","limits","policy_sha256","exclusions_sha256"):
        assert body[key]==paired["receipt"]["body"][key]


def test_observed_states_and_reserve_block(result):
    study,data=result
    bc=study.source.radial.bc
    arm=study.source.transfer.wall.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),(40,80,4.))
    state=data["release"]
    for xyz,leg in zip(study.authored_goals(),data["legs"],strict=True):
        assert state==leg["start"] and leg["goal_m"]==[v/1000 for v in xyz]
        if state is None:
            assert leg["status"]=="blocked" and leg["run"] is leg["policy"] is None
            continue
        np.testing.assert_array_equal(leg["request"]["tool_xyz"],study.forward_kinematics(arm,state["q_rad"]).tool_position())
        if leg["policy"] is not None:
            assert leg["reason"] is None and min(min(x.values()) for x in leg["training_separation"].values())>=.004
        summary,state=study.design.prior.phase(leg["run"],state,16,study.design.prior.MARK)
        if summary["metrics"] and (summary["metrics"]["stress_pa"]>95000 or summary["metrics"]["requested_nm"]>4):
            state=None


def test_independent_sample_witnesses_and_primary_horizon(result):
    study,data=result
    phase=data["phases"]["mark_1"]
    run=data["legs"][0]["run"]
    assert phase["metrics"]["stress_pa"]==max(b["stress_pa"] for b in run["beam"])
    assert phase["metrics"]["requested_nm"]==max(abs(t) for r in run["trace"] if r["command"] for t in r["command"]["requested_nm"])
    assert data["primary_endpoint"]=="first_mark" and data["required_marks"]==len(data["legs"])==2
    assert data["first_mark_result"]==study.horizon.score(dict(mass_kg=data["mass_kg"],phases=data["phases"]),1,
        data["receipt"]["body"]["prefix_selection"]["caps"])

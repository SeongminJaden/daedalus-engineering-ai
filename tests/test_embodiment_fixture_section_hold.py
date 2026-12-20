import json
import pytest
from projects.manipulator import embodiment_fixture_section_hold as s


def test_bias_and_missing_fit_failure():
    run=dict(fit=dict(mass_kg=.60),hold_fit=dict(mass_kg=.57,late_fit=dict(mass_kg=.54)),
             status="completed",at_4s={},criterion=dict(ever_qualified=True),clip_counts=[0]*6)
    result=s.assess(run,.55)
    assert result["early_mass_error_kg"]==pytest.approx(.05)
    assert result["hold_model_mass_error_kg"]==pytest.approx(.02)
    assert result["late_fit_error_kg"]==pytest.approx(-.01)
    run.update(fit=None,hold_fit=None,status="sampled_joint_travel_violation",at_4s=None)
    failed=s.assess(run,.55)
    assert not failed["completed"] and failed["early_mass_error_kg"] is None


def test_archived_geometry_assignment_and_qualification():
    report=json.loads((s.ref.ROOT/"embodiment-fixture-section-hold-v1.json").read_bytes())
    source=s.ref.frozen("embodiment-fixture-section-models-v1.json",s.PREFIX_SHA)
    assert report["estimator_section_mm"]==source["command_and_estimator_section_mm"]
    assert report["plant_predictor_and_torque_section_mm"]==source["plant_section_mm"]
    assert report["assessment"]==s.assess(report["run"],source["plant_payload_kg"])
    if report["assessment"]["completed"]:
        assert report["run"]["updates"]==384
        assert report["run"]["at_4s"]["time_s"]==4.

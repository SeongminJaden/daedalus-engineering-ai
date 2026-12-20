import json
import pytest

from projects.manipulator import embodiment_riser_bracket_wall_mass as model


def test_selector_changes_only_adopted_mass_after_verification():
    row = dict(mass_kg=.553,raw_history_sha256="original",intervals=48,last_sample_s=.5,update_index=49,update_s=49/96)
    reference = dict(rigid=dict(fitted_mass_kg=.551))
    assert model.select_mass(row,dict(row),reference)==.551
    assert row["mass_kg"]==.553
    for edit in (dict(raw_history_sha256="changed"),dict(mass_kg=.552),dict(update_index=50)):
        with pytest.raises(ValueError):
            model.select_mass(dict(row,**edit),row,reference)


def test_archive_preserves_measured_mass_rigid_and_structural_verdict():
    fixture = model.prior.estimator.previous.structure.tracking.adapter.prior.gravity.attachment.sampled.feedback.runner.fixture
    d=json.loads((fixture.ROOT/"embodiment-riser-bracket-wall-mass-v1.json").read_text())
    ref=fixture.load(model.PARENT,d["parent_sha256"])
    assert d["reference_594"]==ref["baseline"]["outcome"]
    assert d["control_596"]==ref["contrast"]["outcome"]
    assert d["update_evidence"]==ref["early_fit"]
    live=d["intervention_596"]
    assert live["rigid"]["applied_update_mass_kg"]==d["reference_594"]["rigid"]["fitted_mass_kg"]
    assert live["rigid"]["measured_fit_kg"]==d["update_evidence"]["mass_kg"]
    assert live["rigid"]["measured_fit_kg"]!=live["rigid"]["applied_update_mass_kg"]
    assert live["pose_sha256"]!=d["control_596"]["pose_sha256"]
    assert d["tracked_samples"]==768
    assert live["max_joint_wrench_residual_nm"]<1e-11
    assert ("tracking" in live["failure_reasons"])==(live["rigid"]["transfer_rms_m"]>d["limits"]["tracking_cap_m"])
    assert ("dwell" in live["failure_reasons"])==(not live["rigid"]["dwell_pass"])

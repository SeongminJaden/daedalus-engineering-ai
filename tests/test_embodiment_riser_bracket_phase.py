import json

import pytest

from projects.manipulator import embodiment_riser_bracket_phase as model


def test_changed_cutoff_or_raw_history_rejected_even_with_same_mass():
    control=dict(mass_kg=.55,raw_history_sha256="same",first_sample_s=0.,last_sample_s=.5,
                 intervals=48,update_index=49,update_s=49/96)
    model.verify_fit(control,dict(control),dict(control,mass_kg=.54))
    for change in ({"raw_history_sha256":"changed"},{"last_sample_s":49/96},{"intervals":47}):
        with pytest.raises(ValueError):
            model.verify_fit(control,dict(control),dict(control,**change))
    with pytest.raises(ValueError):
        model.verify_fit(control,dict(control,mass_kg=.55001),dict(control))


def test_archive_checks_the_two_distinct_grids_on_identical_raw_evidence():
    fixture=model.prior.previous.structure.tracking.adapter.prior.gravity.attachment.sampled.feedback.runner.fixture
    d=json.loads((fixture.ROOT/"embodiment-riser-bracket-phase-v1.json").read_text())
    parent=fixture.load(model.PARENT,d["parent_sha256"])
    assert d["half"]["outcome"] == parent["torque_and_estimator"]
    assert d["zero"]["condition"] == dict(d["half"]["condition"],velocity_phase=0.)
    assert d["half"]["condition"]["velocity_phase"] == .5
    model.verify_fit(d["fit"]["half"],parent["fit"]["bracket_aware"],d["fit"]["zero"])
    assert len(set(d["fit"]["quantized_evidence_sha256"].values())) == 2
    assert d["torque_updates"] == 384 and d["plant_bracket_calls"] == 4*d["structural_samples"]
    for k in ("half","zero"):
        outcome=d[k]["outcome"]
        assert d["fit"][k]["mass_kg"] == outcome["rigid"]["fitted_mass_kg"]
        assert outcome["status"] == ("fail" if outcome["failure_reasons"] else "pass")
        assert outcome["rigid_checks"]["tracking"] == (outcome["rigid"]["transfer_rms_m"]<=d["limits"]["tracking_cap_m"])
        assert outcome["max_joint_wrench_residual_nm"] < 1e-11

import json

import pytest

from projects.manipulator import embodiment_riser_bracket_wall_phase as model


def test_raw_history_and_fit_timing_are_verified_separately_from_phase():
    ref=dict(raw_history_sha256="raw",first_sample_s=0.,last_sample_s=.5,intervals=48,
             update_index=49,update_s=49/96,mass_kg=.55)
    model.verify_fit(ref,dict(ref),dict(ref,mass_kg=.551))
    for change in (dict(raw_history_sha256="different"),dict(update_s=.5)):
        with pytest.raises(ValueError):
            model.verify_fit(ref,dict(ref),dict(ref,**change))


def test_archive_pins_half_phase_and_preserves_all_checks():
    fixture=model.previous.fixed.prior.estimator.previous.structure.tracking.adapter.prior.gravity.attachment.sampled.feedback.runner.fixture
    row=json.loads((fixture.ROOT/"embodiment-riser-bracket-wall-phase-v1.json").read_text())
    parent=fixture.load(model.PARENT,row["parent_sha256"])
    assert row["half"]["outcome"]==parent["cases"]["physical_geometry_fit"]
    assert row["half"]["fit"]==parent["fit"]
    model.verify_fit(row["half"]["fit"],parent["fit"],row["zero"]["fit"])
    assert row["model_walls_mm"]==parent["model_walls_mm"]
    assert row["structural_samples"]==768 and len(set(row["quantized_history_sha256"].values()))==2
    for key in ("half","zero"):
        c=row[key]
        assert c["fit"]["mass_kg"]==c["outcome"]["rigid"]["fitted_mass_kg"]
        assert c["signed_terminal_y_base_m"]==c["outcome"]["rigid"]["endpoint"]["position_base_m"][1]
        assert c["passes_all_including_mass"]==(not c["outcome"]["failure_reasons"] and row["forearm_mass_kg"]<=row["limits"]["mass_cap_kg"])
        assert c["outcome"]["max_joint_wrench_residual_nm"]<1e-11

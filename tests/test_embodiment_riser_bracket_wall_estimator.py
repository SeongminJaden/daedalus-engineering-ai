import json
import pytest

from projects.manipulator import embodiment_riser_bracket_wall_estimator as model


def test_changed_fit_is_allowed_only_on_identical_observations():
    ref=dict(raw_history_sha256="same",first_sample_s=0.,last_sample_s=.5,
             intervals=48,update_index=49,update_s=49/96,mass_kg=.55)
    model.check_history(dict(ref,mass_kg=.552),ref)
    for change in (dict(raw_history_sha256="other"),dict(last_sample_s=.51),dict(update_index=48)):
        with pytest.raises(ValueError):
            model.check_history(dict(ref,**change),ref)


def test_archive_preserves_signed_residual_and_both_comparators():
    fixture=model.fixed.prior.estimator.previous.structure.tracking.adapter.prior.gravity.attachment.sampled.feedback.runner.fixture
    d=json.loads((fixture.ROOT/"embodiment-riser-bracket-wall-estimator-v1.json").read_text())
    parent=fixture.load(model.PARENT,d["parent_sha256"])
    assert d["cases"]["original_fit"] == parent["control_596"]
    assert d["cases"]["fixed_reference_mass"] == parent["intervention_596"]
    assert d["model_walls_mm"] == dict(plant=5.96,structure=5.96,torque=5.94,predictor=5.92,estimator=5.96)
    for key,row in d["cases"].items():
        assert d["signed_terminal_y_base_m"][key] == row["rigid"]["endpoint"]["position_base_m"][1]
    fit=d["fit"]
    model.check_history(fit,parent["update_evidence"])
    actual=d["cases"]["physical_geometry_fit"]
    assert actual["rigid"]["fitted_mass_kg"]==fit["mass_kg"]
    assert actual["max_joint_wrench_residual_nm"] < 1e-11
    assert d["passes_all_including_mass"]==(not actual["failure_reasons"] and d["forearm_mass_kg"]<=d["limits"]["mass_cap_kg"])

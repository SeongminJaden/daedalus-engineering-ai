import json
import pytest

from projects.manipulator import embodiment_riser_bracket_fixed_geometry as model


def test_rejects_changed_control_mass_on_matching_raw_evidence():
    fit=dict(mass_kg=.55,raw_history_sha256="raw",first_sample_s=0.,last_sample_s=.5,intervals=48,
             update_index=49,update_s=49/96)
    with pytest.raises(ValueError):
        model.verify_fit(dict(fit,mass_kg=.5499),fit,fit)


def test_frozen_sources_and_recomputed_worst_observed_values():
    fixture=model.wall.estimator.previous.structure.tracking.adapter.prior.gravity.attachment.sampled.feedback.runner.fixture
    row=json.loads((fixture.ROOT/"embodiment-riser-bracket-fixed-geometry-v1.json").read_text())
    prior=fixture.load(model.PARENT,row["parent_sha256"])
    thin,thick=row["designs"]
    assert thin["worst_observed"]==prior["designs"][0]["worst_observed"]
    assert row["thick_zero"]["condition"]["velocity_phase"]==0.
    assert thin["model_walls_mm"]["estimator"]==thick["model_walls_mm"]["estimator"]==5.92
    assert thick["model_walls_mm"]["plant"]==5.96
    model.verify_fit(row["thick_half_fit"],row["thick_half_fit"],row["thick_zero_fit"])
    assert len(set(row["quantized_history_sha256"].values()))==2
    archive=fixture.load(model.THICK,row["source_sha256"][model.THICK])
    assert row["thick_half_fit"]==archive["early_fit"]
    for k in model.designs.OBJECTIVES:
        assert thick["worst_observed"][k]["value"]==max(c[k] for c in thick["phase_cases"])
    reasons=row["thick_zero"]["outcome"]["failure_reasons"]
    assert all("zero:"+r in thick["failure_reasons"] for r in reasons)
    assert model.designs.rank(row["designs"])==row["frontier"]

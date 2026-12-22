import json
from pathlib import Path
import numpy as np
import pytest
from projects.manipulator import embodiment_behavior_clone_detour_first_fit as model


def test_synthetic_mass_fit_and_unobservable_or_outside_bounds():
    model_q=lambda m: np.arange(1.,7.)*m
    assert model.fit(model_q,model_q(.2537))["estimate_kg"]==pytest.approx(.2537,abs=1e-8)
    out=model.fit(model_q,model_q(.42))
    assert out["status"]=="boundary" and out["estimate_kg"]==.4
    assert model.fit(lambda _:np.zeros(6),np.zeros(6))["estimate_kg"] is None
    with pytest.raises(ValueError):
        model.fit(model_q,np.array([np.nan]))


def test_causal_observations_and_forward_replay_of_estimates():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-first-fit-v1.json"
    doc=json.loads(path.read_text())
    out=model.history.prior.matrix.reset.matched.timing.timing.prior.outbound
    fb,access=out.leg.hold.fb,out.leg.hold.access
    source=fb.dynamics.load(*model.history.SOURCE)["run"]
    geo=next(g for g in fb.dynamics.load(*out.plant.SOURCE)["candidates"] if g["section_design_sha256"]==source["section_sha256"])
    arm=access.tare.beam.section_arm(access.loaded.model.source.matched.inputs()[-2],geo["dimensions_mm"])
    assert abs(doc["rows"][0]["signed_error_g"])<.001
    for r in doc["rows"]:
        obs=r["observations"]
        assert fb.bc._digest(obs)==r["observations_sha256"]
        quant=lambda x:np.rint(np.asarray(x)/r["bin_rad"])*r["bin_rad"] if r["bin_rad"] else x
        np.testing.assert_array_equal(obs["q1_rad"],quant(source["motion"]["control_tick_q_rad"][1]))
        np.testing.assert_array_equal(obs["q0_rad"],quant(source["initial_state"]["q_rad"]))
        assert obs["v0_rad_s"]==source["initial_state"]["v_rad_s"] and obs["applied_nm"]==source["commands"][0]["applied_nm"]
        predicted=model.predict_pose(arm,geo["cases"]["nominal"],obs["q0_rad"],obs["v0_rad_s"],np.array(obs["applied_nm"]),r["fit"]["estimate_kg"])
        np.testing.assert_allclose(predicted-obs["q1_rad"],r["fit"]["residual_rad"],atol=1e-13)

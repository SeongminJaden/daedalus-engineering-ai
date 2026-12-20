"""Velocity quantizer origin sensitivity with the frozen bracket-aware torque model and fit."""
import json

from . import embodiment_riser_bracket_estimator as prior
from .embodiment_fixture_early import history_digest, quantized_history

PARENT = "embodiment-riser-bracket-estimator-v1.json"
PARENT_SHA = "7d9141fd3d5299083ecac12bb20a460b98ab983c6826655f3fbae86d3ed00464"


def verify_fit(control, reference, zero):
    if control != reference:
        raise ValueError("Frozen half-phase estimate and pre-update evidence must replay")
    keys = ("raw_history_sha256", "first_sample_s", "last_sample_s", "intervals", "update_index", "update_s")
    if any(zero[k] != control[k] for k in keys) or (zero["last_sample_s"],zero["intervals"],zero["update_index"],
                                                     zero["update_s"]) != (.5,48,49,49/96):
        raise ValueError("Causal fit timing, count or raw observations changed")


def study():
    dyn = prior.previous.structure.tracking.adapter.prior
    fixture = dyn.gravity.attachment.sampled.feedback.runner.fixture
    parent = fixture.load(PARENT,PARENT_SHA)
    nominal = fixture.load(dyn.gravity.PARENT,dyn.gravity.PARENT_SHA)["cases"]["nominal"]
    evidence = {}
    def infer(arm,history,source_phase):
        if evidence or source_phase != .5:
            raise ValueError("Expected one shifted-origin estimator update")
        def known(model,q,v,a):
            return dyn.increment(model,q,v,a,nominal).sum(axis=0)
        fits = [prior.fit_first(arm,history,intervals=prior.INTERVALS,velocity_phase=phase,known_torque=known)
                for phase in (.5,0.)]
        control,zero = fits
        verify_fit(control,parent["fit"]["bracket_aware"],zero)
        evidence.update(half=control,zero=zero,quantized_evidence_sha256={
            str(phase):history_digest(quantized_history(history,0.,phase)) for phase in (.5,0.)})
        return zero
    # The custom estimator owns the only quantizer use: its first fit is retained through hold.
    live = prior.previous.study(early_payload_fit=infer)
    if any(live[k] != parent[k] for k in ("condition","command_sha256","limits","physical_payload_kg","bracket_kg")):
        raise ValueError("Reference, geometry, load or policy limits changed")
    return dict(schema="daedalus.riser_bracket_phase.v1",use="exploratory_reuse",parent_sha256=PARENT_SHA,
                command_sha256=live["command_sha256"],limits=live["limits"],
                half=dict(condition=parent["condition"],outcome=parent["torque_and_estimator"]),
                zero=dict(condition=dict(live["condition"],velocity_phase=0.),outcome=live["compensated"]),
                physical_payload_kg=live["physical_payload_kg"],bracket_kg=live["bracket_kg"],fit=evidence,
                velocity_step_rad_s=.01,position_phase=0.,control_hz=96,torque_updates=live["torque_model_updates"],
                plant_bracket_calls=live["plant_bracket_calls"],structural_samples=live["structural_samples"],
                scope="Half-phase control reproduced on the same delayed evidence before applying zero-phase fit. "
                      "Only the estimator velocity grid origin changes. Bracket terms in plant, torque and estimator; "
                      "predictor omits bracket. Same raw command and direct-wrench structural model. One simulated case.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))

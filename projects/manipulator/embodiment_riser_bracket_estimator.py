"""Isolate known bracket torque in the causal payload fit of the compensated riser arm."""
import json
from . import embodiment_riser_bracket_compensation as previous
from .embodiment_fixture_early import fit_first
from .embodiment_fixture_live_mass import INTERVALS

PARENT = "embodiment-riser-bracket-compensation-v1.json"
PARENT_SHA = "f859eac531fca017de74c52c87d9020850afe8f32b5e1c9a19b8e6d15d8c79bf"


def study():
    dyn = previous.structure.tracking.adapter.prior
    fixture = dyn.gravity.attachment.sampled.feedback.runner.fixture
    parent = fixture.load(PARENT,PARENT_SHA)
    bracket = fixture.load(dyn.gravity.PARENT,dyn.gravity.PARENT_SHA)["cases"]["nominal"]
    diagnostics = {}
    def infer(arm,history,phase):
        if diagnostics:
            raise ValueError("Expected one early fit, retained through the hold")
        def known(model,q,v,a):
            return dyn.increment(model,q,v,a,bracket).sum(axis=0)
        kwargs = dict(intervals=INTERVALS,velocity_phase=phase)
        control = fit_first(arm,history,**kwargs)
        adjusted = fit_first(arm,history,known_torque=known,**kwargs)
        if (control["mass_kg"] != parent["compensated"]["rigid"]["fitted_mass_kg"]
            or adjusted["raw_history_sha256"] != control["raw_history_sha256"]):
            raise ValueError("Uncorrected mass replay or paired early evidence mismatch")
        diagnostics.update(uncorrected=control, bracket_aware=adjusted)
        return adjusted
    live = previous.study(early_payload_fit=infer)
    for field in ("condition","limits","command_sha256","physical_payload_kg","bracket_kg"):
        if live[field] != parent[field]:
            raise ValueError("Frozen condition changed: "+field)
    return dict(schema="daedalus.riser_bracket_estimator.v1",parent_sha256=PARENT_SHA,
                condition=live["condition"],limits=live["limits"],command_sha256=live["command_sha256"],
                physical_payload_kg=live["physical_payload_kg"],bracket_kg=live["bracket_kg"],fit=diagnostics,
                uncompensated=parent["uncompensated"],torque_only=parent["compensated"],
                torque_and_estimator=live["compensated"],torque_updates=live["torque_model_updates"],
                plant_bracket_calls=live["plant_bracket_calls"],structural_samples=live["structural_samples"],
                scope="Bracket inverse dynamics subtracted at quantized midpoint q,v and finite-difference acceleration "
                      "for 48 delayed intervals. Uses prior applied torques. Same-window uncorrected estimate verifies "
                      "archived scalar fit; original archive has no raw pre-fit history digest. One early update, "
                      "retained through hold. Predictor still omits bracket. Single exploratory synthetic condition.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))

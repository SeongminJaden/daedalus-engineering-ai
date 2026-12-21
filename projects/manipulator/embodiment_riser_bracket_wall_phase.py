"""Half-step and zero-origin velocity quantization on the same physical-wall estimator."""
import json

from . import embodiment_riser_bracket_wall_estimator as previous
from .embodiment_riser_bracket_phase import history_digest, quantized_history, verify_fit

PARENT = "embodiment-riser-bracket-wall-estimator-v1.json"
PARENT_SHA = "6363c67b6c9a593d69359ba36f5d59d1dc8bb997cbf4e7f2b7dd9d38018d578f"


def study():
    fixture = previous.fixed.prior.estimator.previous.structure.tracking.adapter.prior.gravity.attachment.sampled.feedback.runner.fixture
    parent = fixture.load(PARENT, PARENT_SHA)
    grids = {}
    def select(fit_at, history, source_phase):
        if grids or source_phase != .5:
            raise ValueError("Expected a single half-step reference update")
        half, zero = fit_at(.5), fit_at(0.)
        verify_fit(half, parent["fit"], zero)
        for phase in (.5, 0.):
            grids[str(phase)] = history_digest(quantized_history(history, 0., phase))
        if grids["0.0"] == grids["0.5"]:
            raise ValueError("Expected distinct quantized evidence")
        return zero
    current = previous.study(select_fit=select)
    for k in ("command_sha256","limits","model_walls_mm","bracket_kg","physical_payload_kg","forearm_mass_kg"):
        if current[k] != parent[k]:
            raise ValueError("Reference or model changed: "+k)
    def case(row):
        return dict(outcome=row["cases"]["physical_geometry_fit"],fit=row["fit"],
                    signed_terminal_y_base_m=row["signed_terminal_y_base_m"]["physical_geometry_fit"],
                    passes_all_including_mass=row["passes_all_including_mass"])
    return dict(schema="daedalus.riser_bracket_wall_phase.v1",parent_sha256=PARENT_SHA,command_sha256=current["command_sha256"],
                limits=current["limits"],model_walls_mm=current["model_walls_mm"],forearm_mass_kg=current["forearm_mass_kg"],
                physical_payload_kg=current["physical_payload_kg"],structural_samples=current["structural_samples"],
                half=case(parent),zero=case(current),quantized_history_sha256=grids,position_phase=0.,velocity_step_rad_s=.01,
                half_phase_reference_angles_rad={k:r["rigid"]["endpoint"]["angle_rad"] for k,r in parent["cases"].items()},
                scope="One exploratory condition. The registered half-step fit is replayed exactly on the pre-update "
                      "history before applying the zero-origin fit. Earlier fixed-mass and original-estimator angle "
                      "references were measured at half phase. Direct bracket wrench included.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))

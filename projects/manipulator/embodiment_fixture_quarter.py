"""Prespecified 12-interval estimator comparison on both second-station development arms."""
from concurrent.futures import ProcessPoolExecutor
import json

from .embodiment_fixture_delayed_oracle import EARLY_SHA256, source
from .embodiment_fixture_early import HZ, TASK, run_transfer

WINDOW = 12


def compare(previous, current):
    if any(previous[k] != current[k] for k in ("role","task_sha256","design_sha256")):
        raise ValueError("Expected matched station and arm identity")
    scores = previous["early"], current["early"]
    same_transfer = all(r["status"]=="completed" for r in (previous,current)) and all(
        s["transfer_samples"] == 97 and s["at_2s"] is not None for s in scores)
    reductions = None
    if same_transfer:
        long, short = scores
        reductions = {k:long[k]-short[k] for k in ("transfer_position_rms_m","transfer_orientation_rms_rad")}
        for key in ("position_norm_m","angle_rad"):
            reductions["terminal_"+key] = long["at_2s"][key]-short["at_2s"][key]
    return dict(**current,previous_48_interval_fit=previous["fit"],previous_48_interval_scores=previous["early"],
                reductions_vs_48_intervals=reductions)


def study():
    archive = source()
    if archive["task_id"]!=TASK or archive["estimator_intervals"]!=48 or archive["velocity_phase"]!=0.:
        raise ValueError("Expected frozen zero-phase 48-interval comparison")
    roles = ("candidate","baseline")
    with ProcessPoolExecutor(max_workers=2) as pool:
        current = list(pool.map(run_transfer,roles,(WINDOW,WINDOW)))
    old = {r["role"]:r for r in archive["cases"]}
    return dict(schema="daedalus.fixture_quarter.v1",split="development",task_id=TASK,causal_48_sha256=EARLY_SHA256,
                estimator_intervals=WINDOW,latest_permitted_observation_s=WINDOW/HZ,scheduled_update_tick=WINDOW+1,
                scheduled_update_s=(WINDOW+1)/HZ,position_phase=0.,velocity_phase=0.,controller_hz=HZ,plant_hz=192,
                score_hz=48,observation_delay_updates=1,initial_model_kg=.5,evaluator_physical_payload_kg=.55,
                scope="One causal update, with the same delayed encoders and applied torque guards as the 48-interval trial. "
                      "Unavailable fits keep the prior model. Transfer scores cover the 2 s motion.",
                cases=[compare(old[r["role"]],r) for r in current])


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))

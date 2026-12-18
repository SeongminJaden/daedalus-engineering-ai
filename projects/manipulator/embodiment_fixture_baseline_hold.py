"""Matched row-01 baseline hold continuation and candidate comparison."""
from concurrent.futures import ProcessPoolExecutor
import json

from .embodiment_fixture_live_mass import INTERVALS, estimate_delayed
from .embodiment_fixture_live_phase import fit_shifted
from .embodiment_fixture_phase_hold import verify_transfer
from .embodiment_fixture_second_phase import FIRST_SHA
from .embodiment_fixture_slope_tracking import TASK, case
from .embodiment_fixture_wrench import frozen

CANDIDATE_HOLD_SHA = "13ebac1f9f849caea9a6855a738cbd620b20902af8e9344f0008471e3f4f6070"


def trial(phase):
    if phase not in (0.,.5):
        raise ValueError("Expected zero or half-step origin")
    return case("task_jacobian",role="baseline",early_fit=(INTERVALS,estimate_delayed if phase==0. else fit_shifted),
                include_hold=True)


def contrast(base,candidate):
    if (base["task_sha256"]!=candidate["task_sha256"] or base["design_sha256"]==candidate["design_sha256"]
            or base["velocity_phase"]!=candidate["velocity_phase"]):
        raise ValueError("Expected a common task and phase on two designs")
    def difference(a,b):
        return None if a is None or b is None else a-b
    confirmed=[r["criterion"]["first_confirmed_s"] for r in (base,candidate)]
    final=None
    if all(r["at_4s"] is not None and r["status"]=="completed" for r in (base,candidate)):
        final={k:base["at_4s"][k]-candidate["at_4s"][k] for k in ("position_norm_m","angle_rad","speed_m_s")}
    return dict(velocity_phase=base["velocity_phase"],baseline_confirmed_s=confirmed[0],
                candidate_confirmed_s=confirmed[1],confirmation_difference_s=difference(*confirmed),
                final_baseline_minus_candidate=final)


def study():
    transfer=frozen("embodiment-fixture-paired-phase-v1.json",FIRST_SHA)
    cand=frozen("embodiment-fixture-phase-hold-v1.json",CANDIDATE_HOLD_SHA)
    if any(r["split"]!="development" or r["task_id"]!=TASK for r in (transfer,cand)) or cand["role"]!="candidate":
        raise ValueError("Unexpected frozen development controls")
    phases=(0.,.5)
    results=[]
    comparisons=[]
    with ProcessPoolExecutor(max_workers=2) as pool:
        for phase,key,row in zip(phases,("zero","half"),pool.map(trial,phases),strict=True):
            verify_transfer(transfer["arms"]["baseline"][key],row)
            base=dict(velocity_phase=phase,**row)
            control=next(r for r in cand["cases"] if r["velocity_phase"]==phase)
            verify_transfer(transfer["arms"]["candidate"][key],control)
            comparisons.append(contrast(base,control))
            results.append(base)
    return dict(schema="daedalus.fixture_baseline_hold.v1",split="development",task_id=TASK,role="baseline",
                transfer_sha256=FIRST_SHA,candidate_hold_sha256=CANDIDATE_HOLD_SHA,cases=results,comparisons=comparisons,
                scope="Exploratory row-01 rigid hold. Each arm retains its own tick-49 payload estimate, "
                      "corrected final joint command and feedback history. Pose and speed are sampled at 48 Hz "
                      "against the original endpoint. No second update, physical or reserved evaluation.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))

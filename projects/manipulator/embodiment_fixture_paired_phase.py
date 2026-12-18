"""Compare two encoder origins on the baseline and candidate compensated row-01 commands."""
from concurrent.futures import ProcessPoolExecutor
import json

from .embodiment_fixture_live_mass import INTERVALS, estimate_delayed
from .embodiment_fixture_live_phase import assess, fit_shifted
from .embodiment_fixture_slope_tracking import TASK, case
from .embodiment_fixture_wrench import frozen

CANDIDATE_SHA = "b0c9ca92db7144585970863ab4ad623d74fbfff3109fa835e1a7225daf6abe7b"


def baseline(phase):
    if phase not in (0.,.5):
        raise ValueError("Expected a frozen velocity origin")
    estimator=estimate_delayed if phase==0. else fit_shifted
    return case("task_jacobian",role="baseline",early_fit=(INTERVALS,estimator))


def design_difference(base,candidate):
    if (base["task_sha256"]!=candidate["task_sha256"] or base["mode"]!=candidate["mode"]
            or base["design_sha256"]==candidate["design_sha256"]):
        raise ValueError("Expected matched task and distinct arm identities")
    if any(r["status"]!="completed" or r["transfer_samples"]!=97 or r["at_2s"] is None for r in (base,candidate)):
        return None
    return dict(terminal_position_m=base["at_2s"]["position_norm_m"]-candidate["at_2s"]["position_norm_m"],
                terminal_angle_rad=base["at_2s"]["angle_rad"]-candidate["at_2s"]["angle_rad"],
                position_rms_m=base["transfer_position_rms_m"]-candidate["transfer_position_rms_m"],
                orientation_rms_rad=base["transfer_orientation_rms_rad"]-candidate["transfer_orientation_rms_rad"])


def study():
    prior=frozen("embodiment-fixture-live-phase-v1.json",CANDIDATE_SHA)
    if (prior["role"],prior["split"],prior["task_id"],prior["velocity_phases"])!=("candidate","development",TASK,[0.,.5]):
        raise ValueError("Unexpected frozen candidate control")
    with ProcessPoolExecutor(max_workers=2) as pool:
        zero,half=pool.map(baseline,(0.,.5))
    arms={}
    for role,r0,r1 in (("baseline",zero,half),("candidate",prior["zero"],prior["half"])):
        arms[role]=dict(zero=r0,half=r1,**assess(r0,r1))
    return dict(schema="daedalus.fixture_paired_phase.v1",task_id=TASK,split="development",
                candidate_sha256=CANDIDATE_SHA,arms=arms,
                baseline_minus_candidate={k:design_difference(arms["baseline"][k],arms["candidate"][k])
                                          for k in ("zero","half")},
                command_payload_kg=.50,plant_payload_kg=.55,estimator_intervals=INTERVALS,scheduled_update_tick=49,
                scope="Each design follows its own nominal compensated Jacobian reference. Within an arm, "
                      "the two estimator origins share the same delayed pre-update history. Two-second rigid "
                      "development transfer only. No hold, physical validation or reserved evaluation.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))

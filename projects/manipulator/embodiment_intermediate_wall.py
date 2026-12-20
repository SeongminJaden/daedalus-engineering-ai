"""Pilot a matched 6.00 mm forearm at one fixed development condition."""
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
import json

from .embodiment_design_query import benchmark, BENCHMARK_SHA
from .embodiment_fixture_section_ramp_wall import measure
from .embodiment_fixture_section_support_tolerance import rounded
from .embodiment_fixture_section_design_selector import rigid

TASK="panel_rows-01"
TASK_SHA="66a4f509c3d2b8cd3cbeac7d0c3e017bd559db4376a621fb8c429a53fad916ec"
NOMINAL=2030000
FLOOR=36500
CONDITION="panel_rows-01/wall-error-+0um/phase-0"


def screen(lo,hi,upper_is_witness=False):
    minimum=rounded((Fraction(lo)+FLOOR)*10/9,True)
    margin=rounded(Fraction(NOMINAL)*9/10-Fraction(lo),False)
    status="verified"
    if margin<FLOOR:
        status="insufficient_lower_margin"
    elif hi is not None and NOMINAL>hi:
        status="unassessed_above_witness" if upper_is_witness else "exceeds_upper"
    return dict(lower_nm_rad=lo,upper_or_witness_nm_rad=hi,upper_is_witness=upper_is_witness,
                minimum_verified_nominal_nm_rad=minimum if hi is None or minimum<=hi else None,
                effective_margin_nm_rad=margin,status_at_common_rating=status)


def simulate(n, *, wall_mm=6., adoption_fractions=None, task_id=TASK, task_sha256=TASK_SHA, indicated_mm=None, estimator_matches_physical=False, torque_matches_physical=False, predictor_matches_physical=False, velocity_phase=0., command_input=None, observe=None):
    case=measure(wall_mm, **({"observe":observe} if observe is not None else {}), **({"command_input":command_input} if command_input is not None else {}),matched_controller=indicated_mm is None,
                 **({"predictor_matches_physical":True} if predictor_matches_physical else {}),
                **({"torque_matches_physical":True} if torque_matches_physical else {}),
                **({"estimator_matches_physical":True} if estimator_matches_physical else {}),
                 **({"controller_wall_mm":indicated_mm} if indicated_mm is not None else {}),velocity_phase=velocity_phase,support=NOMINAL*.9,task_id=task_id,adoption_updates=n,
                 **({"adoption_fractions":adoption_fractions} if adoption_fractions is not None else {}))
    out=case["outcome"]
    if tuple(case["plant_section_mm"])!=(80,100,wall_mm) or out["task_sha256"]!=task_sha256 or n!=out["updates_to_adopt"]:
        raise ValueError("Mismatched physical section, station or schedule")
    run,struct=out["run"],out["structure"]
    complete=run["status"]=="completed" and out["sample_count"]==768
    support=None
    if complete and struct and struct["finite_solution"]:
        support=screen(struct["minimum_nm_rad"],struct["maximum_nm_rad"])
    metrics=rigid(run)
    return dict(updates=n,run=run,rigid=metrics,sample_count=out["sample_count"],prefix_sha256=out["prefix_sha256"],
                prefix_count=out["prefix_count"],forearm_mass_kg=struct["mass_kg"] if struct else None,
                principal_inertias_at_com_kg_m2=struct["principal_inertias_at_com_kg_m2"] if struct else None,
                support=support,common_support_peaks=case["peaks"],joint_pass=bool(complete and support and
                support["status_at_common_rating"]=="verified" and metrics["dwell_pass"] and metrics["clip_count"]==0))


def study():
    frozen=benchmark()
    with ProcessPoolExecutor(max_workers=2) as pool:
        a,b=pool.map(simulate,(3,4))
    prefix=a["prefix_count"]==b["prefix_count"]==98
    if prefix and (a["prefix_sha256"]!=b["prefix_sha256"] or a["run"]["fit"]!=b["run"]["fit"]):
        raise ValueError("Intermediate schedules differ before adoption")
    comparisons=[]
    for trial in (a,b):
        for design in frozen["designs"]:
            if design["updates"]!=trial["updates"]:
                continue
            cell,=(r for r in frozen["records"] if (r["design_id"],r["condition_id"])==(design["design_id"],CONDITION))
            comparisons.append(dict(control_design_id=design["design_id"],control_record_id=cell["record_id"],
                control_mass_kg=design["forearm_mass_kg"],control_transfer_rms_m=cell["transfer_rms_m"],
                control_support=screen(cell["lower_nm_rad"],cell["upper_or_verified_witness_nm_rad"],cell["upper_is_witness"]),
                intermediate_minus_control_rms_m=trial["rigid"]["transfer_rms_m"]-cell["transfer_rms_m"] if trial["rigid"]["completed"] else None))
    return dict(schema="daedalus.intermediate_wall_pilot.v1",split="development",benchmark_control_sha256=BENCHMARK_SHA,
                condition_id=CONDITION,task_sha256=TASK_SHA,physical_section_mm=[80,100,6.],indicated_mm=6.,velocity_phase=0.,
                loss_fraction=.1,common_nominal_nm_rad=NOMINAL,peak_evaluation_support_nm_rad=NOMINAL*.9,
                required_margin_nm_rad=FLOOR,displacement_limit_m=1e-6,common_prefix_and_fit_verified=prefix,
                cases=[a,b],matched_controls=comparisons,
                scope="One matched station, reading and velocity origin. Data come from rigid simulations and "
                      "one-way structural checks over their sampled states. Per-cell ratings do not qualify other "
                      "readings, origins or stations. The frozen four-design benchmark remains the control.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))

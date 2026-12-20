"""Replay both frozen passing lower-wall profiles at the matched upper manufacturing endpoint."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json

from .embodiment_wall_profile_screen import prior
from .embodiment_wall_lower_endpoint import MASS_SHA

LOWER_SHA="5b458d5e265410dc76fab8b03fed6f626ae0ea0c254b82c4a48dc55b49544041"


def run(fractions,*,wall):
    return prior.pilot.simulate(len(fractions),wall_mm=wall,adoption_fractions=fractions)


def compare(lower,upper,control):
    base=lower["trial"]
    check=prior.verdict(upper,control)
    delta={}
    if base["rigid"]["completed"] and upper["rigid"]["completed"]:
        delta["transfer_rms_m"]=upper["rigid"]["transfer_rms_m"]-base["rigid"]["transfer_rms_m"]
        delta["peak_displacement_m"]=(upper["common_support_peaks"]["displacement_m"]["displacement_m"]
                                      -base["common_support_peaks"]["displacement_m"]["displacement_m"])
        delta["effective_margin_nm_rad"]=(upper["support"]["effective_margin_nm_rad"]-base["support"]["effective_margin_nm_rad"]
                                         if upper["support"] and base["support"] else None)
    return dict(fractions=lower["profile"]["fractions"],advance=lower["profile"]["advance"],deferral=lower["profile"]["deferral"],
                trial=upper,verdict=check,lower_verdict=lower["verdict"],upper_minus_lower=delta,
                both_sampled_endpoints_pass=lower["verdict"]["all_pass"] and check["all_pass"])


def study():
    lower=prior.ref.frozen("embodiment-wall-profile-screen-v1.json",LOWER_SHA)
    control=prior.ref.frozen("embodiment-wall-lower-endpoint-v1.json",prior.CONTROL_SHA)
    mass=prior.ref.frozen("embodiment-wall-mass-v1.json",MASS_SHA)
    selected=mass["toleranced_grid"]["selected"]
    if (not all(r["verdict"]["all_pass"] for r in lower["cases"]) or len(lower["cases"])!=2 or
        lower["task_sha256"]!=prior.pilot.TASK_SHA or prior.CONTROL_SHA not in lower["sources"] or
        (lower["nominal_nm_rad"],lower["required_margin_nm_rad"],lower["tracking_cap_m"],lower["velocity_phase"])!=
        (prior.pilot.NOMINAL,prior.pilot.FLOOR,prior.TRACKING_CAP,0.) or control["mass_selection_sha256"]!=MASS_SHA):
        raise ValueError("Unexpected frozen profiles, station, caps or mass selection")
    wall=selected["actual_upper_mm"]
    vectors=[r["profile"]["fractions"] for r in lower["cases"]]
    with ProcessPoolExecutor(max_workers=2) as pool:
        trials=list(pool.map(partial(run,wall=wall),vectors))
    a,b=trials
    prefix=a["prefix_count"]==b["prefix_count"]==98
    if prefix and (a["prefix_sha256"]!=b["prefix_sha256"] or a["run"]["fit"]!=b["run"]["fit"]):
        raise ValueError("Upper endpoint histories or causal estimates differ before adoption")
    if any(r["forearm_mass_kg"] is not None and r["forearm_mass_kg"]!=selected["maximum_mass_kg"] for r in trials):
        raise ValueError("Upper endpoint mass differs from manufacturing screen")
    return dict(schema="daedalus.wall_profile_upper.v1",split="development",source_sha256=[LOWER_SHA,prior.CONTROL_SHA,MASS_SHA],
                task_sha256=lower["task_sha256"],condition_id=lower["condition_id"],actual_wall_mm=wall,indicated_mm=wall,
                velocity_phase=0.,common_nominal_nm_rad=prior.pilot.NOMINAL,loss_fraction=lower["loss_fraction"],
                mass_cap_kg=lower["mass_cap_kg"],tracking_cap_m=lower["tracking_cap_m"],required_margin_nm_rad=lower["required_margin_nm_rad"],
                displacement_limit_m=lower["displacement_limit_m"],upper_common_prefix_and_fit_verified=prefix,
                cases=[compare(l,r,control) for l,r in zip(lower["cases"],trials,strict=True)],
                scope="Exact frozen cumulative fractions from the lower-endpoint archive. Two discrete matched wall endpoints "
                      "at station 01 and zero encoder origin. Structural estimates are sampled and one-way.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))

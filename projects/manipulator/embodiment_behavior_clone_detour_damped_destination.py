"""Test the original destination deadline with higher shared hold damping."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_behavior_clone_detour_destination as destination
from . import embodiment_behavior_clone_detour_damped_return as revised
from . import embodiment_behavior_clone_detour_structure as structural

SOURCE=("embodiment-behavior-clone-detour-damped-return-v1.json",
        "5c7d9087700c064bd3904a2cf8433e60d1d7901d5b77d3c60af20e4fc8478d0a")
fb=destination.hold.fb


def study():
    previous=fb.dynamics.load(*SOURCE)
    first=fb.dynamics.load(*revised.SOURCE)
    baseline=fb.dynamics.load(*structural.SOURCES["destination"])
    extended=fb.dynamics.load(*structural.SOURCE)
    protocol=fb.dynamics.load(*destination.leg.outbound.extension.SOURCE)
    if previous["source_sha256"]!=revised.SOURCE[1] or first["trial_damping_s1"]!=13.2 or protocol["ki_s3"]!=48.:
        raise ValueError("Changed first-hold or integral protocol")
    names=("2mm","3mm")
    statuses=[]
    for name in names:
        release=first["cases"][name]
        leg=previous["cases"][name]
        if leg["initial_state"]!=release["release_state"] or leg["release_tick"]!=release["first_end_ticks"]["combined"]:
            raise ValueError("Unmatched first hold")
        statuses.append(release["status"])
    with ProcessPoolExecutor(max_workers=2) as pool:
        trials=dict(zip(names,pool.map(destination.from_arrival,(2,3),(previous,previous),statuses,(13.2,13.2)),strict=True))
    comparisons={}
    for name,r in trials.items():
        base=baseline["cases"][name]
        end=extended["reused_2mm" if name=="2mm" else "extended_3mm"]
        comparisons[name]=dict(baseline_first_status=base["first_hold_original_status"],
            baseline_destination_status=base["status"],baseline_completed_time_s=end["elapsed_detour_s"],
            revised_first_status=r["first_hold_original_status"],revised_destination_status=r["status"],
            revised_both_strict=r["first_hold_original_status"]=="released" and r["release_eligible"],
            revised_observed_time_s=r["elapsed_detour_s"],
            revised_completed_time_s=r["elapsed_detour_s"] if r["release_eligible"] else None)
    return fb.bc.seal(dict(schema="daedalus.bc_detour_damped_destination.v1",source_sha256=SOURCE[1],
        baseline_source_sha256=structural.SOURCES["destination"][1],extended_baseline_sha256=structural.SOURCE[1],
        trials=trials,comparisons=comparisons,integral_gain_s3=48.,damping_s1=13.2,deadline=72,
        scope="Both holds use the revised damping. Matched return retains original moving gains. "
              "Modeled command residuals and rigid motion determine the dwell decision. Sampled clearance; "
              "stress and deflection on these revised trajectories remain unassessed."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))

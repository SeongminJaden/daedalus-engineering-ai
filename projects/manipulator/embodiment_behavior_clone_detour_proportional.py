"""A shared destination-only proportional gain change on the revised return states."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json

from . import embodiment_behavior_clone_detour_damped_destination as prior
from .embodiment_behavior_clone_detour_damping import last_window

SOURCE=("embodiment-behavior-clone-detour-damped-destination-v1.json",
        "7dd3e0885b8b3faace12258e01f3c42739969a8c5521ac3833118c6cb183f316")
GAIN=39.6


def study():
    baseline=prior.fb.dynamics.load(*SOURCE)
    arrivals=prior.fb.dynamics.load(*prior.SOURCE)
    protocol=prior.fb.dynamics.load(*prior.destination.leg.outbound.extension.SOURCE)
    if (baseline["source_sha256"]!=prior.SOURCE[1] or prior.fb.KP!=36. or
        baseline["damping_s1"]!=13.2 or baseline["integral_gain_s3"]!=protocol["ki_s3"] or protocol["ki_s3"]!=48.):
        raise ValueError("Changed control protocol")
    names=("2mm","3mm")
    statuses=[baseline["trials"][n]["first_hold_original_status"] for n in names]
    with ProcessPoolExecutor(max_workers=2) as pool:
        trial=partial(prior.destination.from_arrival,proportional=GAIN)
        rows=dict(zip(names,pool.map(trial,(2,3),(arrivals,arrivals),statuses,(13.2,13.2)),strict=True))
    comparisons={}
    for name,new in rows.items():
        base=baseline["trials"][name]
        if any(base[k]!=new[k] for k in ("initial_state","carried_integral_rad_s2","first_hold_original_status")):
            raise ValueError("Different destination handoff")
        comparisons[name]={}
        for key,r in (("baseline",base),("revised",new)):
            comparisons[name][key]=dict(status=r["status"],strict_both=r["release_eligible"] and
                r["first_hold_original_status"]=="released",end_ticks=r["first_end_ticks"],last_window=last_window(r),
                observed_time_s=r["elapsed_detour_s"],completed_time_s=r["elapsed_detour_s"] if r["release_eligible"] else None)
    return prior.fb.bc.seal(dict(schema="daedalus.bc_detour_proportional.v1",source_sha256=SOURCE[1],
        arrival_source_sha256=prior.SOURCE[1],baseline_gain_s2=36.,trial_gain_s2=GAIN,
        damping_s1=13.2,integral_gain_s3=48.,deadline=72,trials=rows,comparisons=comparisons,
        scope="Only destination proportional feedback changes. Strict combined 250 ms motion and command residual gate "
              "compared within 72 updates. Clearance sampled at control ticks; stress and deflection unassessed."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))

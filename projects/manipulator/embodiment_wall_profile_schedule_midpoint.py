"""Compare simulated midpoint responses to two archived retimed wall endpoints."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json

from . import embodiment_wall_profile_schedule_upper as upper

UPPER_SHA="16f58f0c6effb85f4b1330eaaf9096d1232ee0e1752148d4415c06006dba75a0"


def replay(cell,*,fractions):
    if cell not in upper.CELLS:
        raise ValueError("Unexpected midpoint condition")
    name,origin=cell
    geometry=dict(indicated_mm=5.94,torque_matches_physical=True) if name=="torque_only" else {}
    return upper.bias.prior.pilot.simulate(len(fractions),wall_mm=5.96,velocity_phase=origin,
                                           adoption_fractions=fractions,**geometry)


def compare(low,mid,high):
    result=dict(at_5_94=low,at_5_96=mid,at_5_98=high)
    if None in (low,mid,high):
        return dict(**result,linear_midpoint=None,actual_minus_linear=None,inside_endpoint_range=None)
    predicted=(low+high)/2
    return dict(**result,linear_midpoint=predicted,actual_minus_linear=mid-predicted,
                inside_endpoint_range=min(low,high)<=mid<=max(low,high))


def metrics(trial):
    complete=trial["sample_count"]==768 and trial["rigid"]["completed"]
    peak=trial["common_support_peaks"].get("displacement_m")
    return dict(forearm_mass_kg=trial["forearm_mass_kg"],transfer_rms_m=trial["rigid"]["transfer_rms_m"] if complete else None,
                effective_margin_nm_rad=trial["support"]["effective_margin_nm_rad"] if complete and trial["support"] else None,
                peak_displacement_m=peak["displacement_m"] if complete and peak else None)


def study():
    ref=upper.bias.prior.ref
    endpoints=ref.frozen("embodiment-wall-profile-schedule-upper-v1.json",UPPER_SHA)
    lo_sha=upper.matrix.SCHEDULE_SHA
    lower=ref.frozen("embodiment-wall-profile-schedule-v1.json",lo_sha)
    limits=ref.frozen("embodiment-wall-lower-endpoint-v1.json",endpoints["source_sha256"]["limits"])
    if (endpoints["fractions"]!=lower["selected"]["fractions"] or lower["actual_wall_mm"]!=5.94 or endpoints["physical_wall_mm"]!=5.98
        or any(lower[k]!=endpoints[k] for k in ("task_sha256","split","nominal_nm_rad","loss_fraction","mass_cap_kg","required_margin_nm_rad","displacement_limit_m","tracking_cap_m"))):
        raise ValueError("Incompatible endpoint designs or requirements")
    with ProcessPoolExecutor(max_workers=2) as pool:
        trials=list(pool.map(partial(replay,fractions=endpoints["fractions"]),upper.CELLS))
    rows=[]
    for (name,origin),trial in zip(upper.CELLS,trials,strict=True):
        lo,=(r["trial"] for r in lower["cases"] if (r["assignment"],r["velocity_phase"])==(name,origin))
        hi,=(r["trial"] for r in endpoints["cases"] if (r["assignment"],r["velocity_phase"])==(name,origin))
        a,b,c=map(metrics,(lo,trial,hi))
        rows.append(dict(assignment=name,velocity_phase=origin,predictor_and_estimator_wall_mm=5.94 if name=="torque_only" else 5.96,
                         torque_wall_mm=5.96,trial=trial,verdict=upper.bias.prior.verdict(trial,limits),
                         comparisons={k:compare(a[k],b[k],c[k]) for k in a}))
    return dict(schema="daedalus.wall_profile_schedule_midpoint.v1",source_sha256=dict(upper=UPPER_SHA,lower=lo_sha,limits=endpoints["source_sha256"]["limits"]),
                task_id=endpoints["task_id"],task_sha256=endpoints["task_sha256"],split=endpoints["split"],
                physical_wall_mm=5.96,fractions=endpoints["fractions"],nominal_nm_rad=endpoints["nominal_nm_rad"],
                loss_fraction=endpoints["loss_fraction"],required_margin_nm_rad=endpoints["required_margin_nm_rad"],
                tracking_cap_m=endpoints["tracking_cap_m"],displacement_limit_m=endpoints["displacement_limit_m"],
                mass_cap_kg=endpoints["mass_cap_kg"],worst_manufactured_mass_kg=limits["worst_manufactured_mass_kg"],
                both_pass=all(r["verdict"]["all_pass"] for r in rows),cases=rows,
                scope="Comparisons use linear interpolation between two sampled endpoint values. "
                      "A single midpoint test probes departures from the endpoint range without certifying intervening walls.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))

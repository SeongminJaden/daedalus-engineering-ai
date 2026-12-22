"""Fixed-first-interval payload lookup on a predetermined grid of forward predictions."""
import json
from statistics import median
from time import perf_counter_ns
import numpy as np
from . import embodiment_behavior_clone_detour_fit_timing as timing

SOURCE=("embodiment-behavior-clone-detour-fit-timing-v1.json",
        "876a0c73e5f017e67288f72194323b34fa1a2fb907c822ddb4a135870fe7ce2e")
GRID_KG=tuple(g/1000 for g in range(100,401,10))


def setup_key(setup):
    return json.dumps(setup,sort_keys=True,separators=(",",":"),allow_nan=False)


def build(setup,predict):
    """Only the fixed setup and candidate mass feed these forward predictions."""
    positions=[np.asarray(predict(m),dtype=float).tolist() for m in GRID_KG]
    if np.shape(positions)!=(len(GRID_KG),6) or not np.isfinite(positions).all():
        raise ValueError("Invalid predicted positions")
    return dict(setup=json.loads(setup_key(setup)),masses_kg=list(GRID_KG),next_positions_rad=positions)


def lookup(table,setup,observed):
    if setup_key(table["setup"])!=setup_key(setup):
        raise ValueError("Incompatible table setup")
    masses=np.asarray(table["masses_kg"])
    positions=np.asarray(table["next_positions_rad"])
    y=np.asarray(observed)
    if tuple(masses)!=GRID_KG or positions.shape!=(len(masses),6) or y.shape!=(6,) or not np.isfinite(positions).all() or not np.isfinite(y).all():
        raise ValueError("Invalid table or position observation")
    delta=np.diff(positions,axis=0)
    square=np.einsum("ij,ij->i",delta,delta)
    if np.any(square<=1e-24):
        raise ValueError("Unobservable mass segment")
    u=np.clip(np.einsum("ij,ij->i",y-positions[:-1],delta)/square,0.,1.)
    errors=positions[:-1]+u[:,None]*delta-y
    i=int(np.argmin(np.einsum("ij,ij->i",errors,errors)))
    return dict(estimate_kg=float(masses[i]+u[i]*(masses[i+1]-masses[i])),
                segment_kg=masses[i:i+2].tolist(),fraction=float(u[i]),residual_norm_rad=float(np.linalg.norm(errors[i])))


def study():
    model=timing.delayed.immediate.estimator
    out=model.history.prior.matrix.reset.matched.timing.timing.prior.outbound
    fb,access=out.leg.hold.fb,out.leg.hold.access
    prev=fb.dynamics.load(*SOURCE)
    fit_archive=fb.dynamics.load(*timing.delayed.immediate.SOURCE)
    (row,)=[r for r in fit_archive["rows"] if r["bin_rad"]==.0001]
    obs=row["observations"]
    if fb.bc._digest(obs)!=prev["deterministic_evidence"]["observations_sha256"] or prev["deterministic_evidence"]["reproduced_fit"]!=row["fit"]:
        raise ValueError("Reference fit mismatch")
    (geo,)=[g for g in fb.dynamics.load(*out.plant.SOURCE)["candidates"]
            if fb.bc._digest(g["cases"]["nominal"])==fit_archive["rigid_properties_sha256"]]
    arm=access.tare.beam.section_arm(access.loaded.model.source.matched.inputs()[-2],geo["dimensions_mm"])
    setup=dict(section_sha256=geo["section_design_sha256"],rigid_properties_sha256=fit_archive["rigid_properties_sha256"],
               point_payload_tool_m=[0.,0.,0.],density_kg_m3=2700.,integrator="explicit-midpoint",plant_hz=192,
               substeps=4,bin_rad=.0001,grid_origin_rad=0.,**{k:obs[k] for k in ("q0_rad","v0_rad_s","applied_nm")})
    q,v,tau=[np.array(setup[k]) for k in ("q0_rad","v0_rad_s","applied_nm")]
    def predict(m):
        return model.predict_pose(arm,geo["cases"]["nominal"],q,v,tau,m)
    start=perf_counter_ns()
    table=build(setup,predict)
    preparation=perf_counter_ns()-start
    y=np.array(obs["q1_rad"])
    result=lookup(table,setup,y)
    timings=[]
    for _ in range(1000):
        start=perf_counter_ns()
        repeat=lookup(table,setup,y)
        timings.append(perf_counter_ns()-start)
        if repeat!=result:
            raise ValueError("Nonrepeatable lookup")
    # Independent forward evaluations at every predeclared segment midpoint, outside timed lookup.
    midpoints=[]
    for a,b in zip(GRID_KG[:-1],GRID_KG[1:],strict=True):
        truth=(a+b)/2
        position=predict(truth)
        midpoint=lookup(table,setup,position)
        midpoints.append(dict(test_mass_kg=truth,signed_mass_error_g=(midpoint["estimate_kg"]-truth)*1000,
                              residual_norm_rad=midpoint["residual_norm_rad"]))
    prediction=predict(result["estimate_kg"])
    full=row["fit"]
    evidence=dict(table=table,table_sha256=fb.bc._digest(table),observations_sha256=row["observations_sha256"],
        lookup=result,full_fit_kg=full["estimate_kg"],lookup_minus_full_fit_g=1000*(result["estimate_kg"]-full["estimate_kg"]),
        lookup_minus_truth_g=1000*(result["estimate_kg"]-fit_archive["scoring_truth_kg"]),
        forward_residual_at_lookup_rad=float(np.linalg.norm(prediction-y)),full_fit_residual_rad=full["residual_norm_rad"],
        midpoint_checks=midpoints)
    return dict(schema="daedalus.bc_detour_pose_table.v1",source_sha256=SOURCE[1],
        deterministic_evidence=evidence,measured_timing=dict(offline_table_build_ns=preparation,
        online_lookup_count=len(timings),warmups_excluded=1,online_min_ns=min(timings),online_median_ns=median(timings),
        online_max_ns=max(timings),within_one_period=sum(t*48<=10**9 for t in timings),period_ms=1000/48),
        scope="Mass grid fixed before using next measured position. Online time includes exact setup check and nearest "
        "point over all 30 segments, excludes file reads, table construction and validation-time forward calls. "
        "Table preparation requires the actual initial measured state and first torque to be known. No observed "
        "lookup deadline establishes end-to-end timing, unseen-motion compatibility or worst-case error.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))

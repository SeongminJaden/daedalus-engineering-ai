"""One-command forward fit for a rigid TCP point payload; no post-tick-one input."""
import json
import numpy as np
from scipy.optimize import minimize_scalar
from . import embodiment_behavior_clone_detour_reset_recovery as history

SOURCE=("embodiment-behavior-clone-detour-reset-recovery-v1.json",
        "59c8d3c26fa4164d1203bd9ee553edd07765a68ffe2c08b17e82069d021fc56c")
BOUNDS=(.1,.4)
BINS=(0.,.0001,.001)


def fit(predict, observed, bounds=BOUNDS):
    """Coarse bounded scan, then refine the best neighboring bracket and retain endpoints."""
    lo,hi=bounds
    y=np.asarray(observed)
    if not 0<=lo<hi or not np.isfinite([lo,hi]).all() or y.shape!=(6,) or not np.isfinite(y).all():
        raise ValueError("Invalid mass bounds or observation")
    cache={}
    def residual(m):
        if m not in cache:
            r=np.asarray(predict(float(m)))-y
            if r.shape!=(6,) or not np.isfinite(r).all():
                raise ValueError("Invalid forward prediction")
            cache[m]=r
        return cache[m]
    def cost(m):
        r=residual(m)
        return r@r
    grid=np.linspace(lo,hi,16)
    values=[cost(m) for m in grid]
    span=float(np.max(np.ptp([residual(m) for m in grid],axis=0)))
    if span<1e-12:
        return dict(status="unobservable",estimate_kg=None,grid_response_span_rad=span)
    i=int(np.argmin(values))
    bracket=grid[max(0,i-1)],grid[min(len(grid)-1,i+1)]
    opt=minimize_scalar(cost,method="bounded",bounds=bracket,options=dict(xatol=1e-10,maxiter=40))
    if not opt.success:
        raise ValueError("Bounded refinement did not converge")
    m=float(min(cache,key=cost))
    return dict(status="boundary" if m in bounds else "interior",estimate_kg=m,
                residual_rad=residual(m).tolist(),residual_norm_rad=float(np.linalg.norm(residual(m))),
                grid_response_span_rad=span, evaluations=len(cache),refinement_bracket_kg=list(bracket))


def predict_pose(arm,props,q0,v0,tau,mass):
    hold=history.prior.matrix.reset.matched.timing.timing.prior
    q,v=np.array(q0),np.array(v0)
    def solve(arm,q,v,tau,density):
        m,g,c=hold.outbound.plant.plant_terms(arm,q,v,props,mass,density=density)
        return np.linalg.solve(m,tau-g-c)
    for _ in range(4):
        q,v=hold.outbound.leg.hold.fb.midpoint_step(arm,q,v,tau,1/192,plant_acceleration=solve)
    return q


def study():
    hold=history.prior.matrix.reset.matched.timing.timing.prior
    out=hold.outbound
    fb,access=out.leg.hold.fb,out.leg.hold.access
    parent=fb.dynamics.load(*SOURCE)
    upstream=fb.dynamics.load(*history.SOURCE)
    if parent["source_sha256"]!=history.SOURCE[1]:
        raise ValueError("Unexpected outbound provenance")
    run=upstream["run"]
    geometry=next(g for g in fb.dynamics.load(*out.plant.SOURCE)["candidates"] if g["section_design_sha256"]==run["section_sha256"])
    arm=access.tare.beam.section_arm(access.loaded.model.source.matched.inputs()[-2],geometry["dimensions_mm"])
    props=geometry["cases"]["nominal"]
    if fb.bc._digest(props)!=run["rigid_properties_sha256"]:
        raise ValueError("Unexpected composite inertial properties")
    q0,v0=(np.asarray(run["initial_state"][k]) for k in ("q_rad","v_rad_s"))
    y=np.array(run["motion"]["control_tick_q_rad"][1])
    tau=np.array(run["commands"][0]["applied_nm"])
    if not np.array_equal(q0,run["motion"]["control_tick_q_rad"][0]):
        raise ValueError("First state differs")
    rows=[]
    for step in BINS:
        measure=lambda v: np.rint(v/step)*step if step else v
        old,next_q=measure(q0),measure(y)
        inputs=dict(q0_rad=old.tolist(),v0_rad_s=v0.tolist(),applied_nm=tau.tolist(),q1_rad=next_q.tolist())
        result=fit(lambda m:predict_pose(arm,props,old,v0,tau,m),next_q)
        rows.append(dict(bin_rad=step,observations=inputs,observations_sha256=fb.bc._digest(inputs),fit=result))
    # Score only after completing all fits. The forward model sees trial mass alone.
    truth=upstream["physical_payload_kg"]
    for row in rows:
        m=row["fit"]["estimate_kg"]
        row["signed_error_g"]=None if m is None else 1000*(m-truth)
    return fb.bc.seal(dict(schema="daedalus.bc_detour_first_fit.v1",source_sha256=SOURCE[1],
        outbound_source_sha256=history.SOURCE[1],rigid_properties_sha256=run["rigid_properties_sha256"],
        first_command=0,observation_tick=1,controller_hz=48,plant_hz=192,bounds_kg=BOUNDS,scoring_truth_kg=truth,rows=rows,
        scope="Hold the observed applied torque constant for four midpoint substeps, no controller or future state "
        "access. Zero-origin nearest-bin rounding on both position readings, exact initial velocity and torque. "
        "Rounded q0 treated as point initial condition. This point-fit sensitivity is not an encoder error bound. "
        "One synthetic motion, same simulator as plant, no empirical noise, actuator or geometry uncertainty; no closed loop."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))

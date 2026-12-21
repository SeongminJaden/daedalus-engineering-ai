"""Fit an unknown TCP point mass to fixed-controller outbound position/torque traces."""
import json

import numpy as np
from . import embodiment_behavior_clone_detour_known_payload as known

SOURCE=known.SOURCE
fb=known.baseline.fb
access=known.hold.hold.access


def estimate(arm, positions_rad, applied_nm, dt):
    """Centered inverse dynamics; average the two commands bounding each interior sample."""
    q=np.asarray(positions_rad,dtype=float)
    tau=np.asarray(applied_nm,dtype=float)
    if (not np.isfinite(dt) or dt<=0 or q.ndim!=2 or q.shape[1]!=arm.dof or len(q)<3 or
        tau.shape!=(len(q)-1,arm.dof) or not np.isfinite(q).all() or not np.isfinite(tau).all()):
        raise ValueError("Invalid sampled position, torque or clock")
    v=(q[2:]-q[:-2])/(2*dt)
    a=(q[2:]-2*q[1:-1]+q[:-2])/dt**2
    delta=access.loaded.model.yaw_delta(arm.link("base_column"),2700.)
    residual=[]
    sensitivity=[]
    for pos,speed,accel,t in zip(q[1:-1],v,a,(tau[:-1]+tau[1:])/2,strict=True):
        empty=access.loaded.model.torque(arm,pos,speed,accel,None,delta=delta)
        inertia,gravity,bias=access.loaded.payload.terms(arm,pos,speed,1.)
        sensitivity.extend(inertia@accel+gravity+bias)
        residual.extend(t-empty)
    x,y=np.asarray(sensitivity),np.asarray(residual)
    norm=float(x@x)
    if not np.isfinite(norm) or norm<1e-16:
        return dict(status="unobservable",estimate_kg=None)
    mass=float(x@y/norm)
    if not np.isfinite(mass) or mass<0:
        return dict(status="invalid_inferred_mass",estimate_kg=None)
    return dict(status="estimated",estimate_kg=mass,interior_samples=len(v),
                sensitivity_norm_nm_per_kg=float(np.sqrt(norm)),torque_fit_rms_nm=float(np.linalg.norm(y-mass*x)/np.sqrt(len(y))))


def study():
    source=fb.dynamics.load(*SOURCE)
    if source["controller_payload_kg"]!=.25:
        raise ValueError("Expected fixed-compensation traces")
    original=access.loaded.model.source.matched.inputs()[-2]
    identities=fb.dynamics.load(*known.hold.hold.SOURCE)
    rows=[]
    for wall in (2,3):
        arm=access.tare.beam.section_arm(original,(50,70,wall))
        name=f"{wall}mm"
        digest=fb.bc._digest(arm.model_dump(mode="json"))
        if digest!=identities["cases"][name]["plant_sha256"]:
            raise ValueError("Incorrect arm geometry")
        for label in ("225","275"):
            trial=source["cases"][name][label]
            m=trial["motion"]
            if m["status"]!="complete" or len(m["applied_commands_nm"])!=25:
                raise ValueError("Missing complete outbound trace")
            q=m["motion"]["control_tick_q_rad"]
            tau=m["applied_commands_nm"]
            fit=estimate(arm,q,tau,1/48)
            truth=trial["plant_payload_kg"]
            rows.append(dict(wall_mm=wall,design_sha256=digest,observations_sha256=fb.bc._digest([q,tau]),
                        label_kg=truth,signed_error_g=None if fit["estimate_kg"] is None else 1000*(fit["estimate_kg"]-truth),**fit))
    return fb.bc.seal(dict(schema="daedalus.bc_detour_mass_fit.v1",source_sha256=SOURCE[1],cases=rows,
        controller_payload_kg=.25,observation_hz=48,scope="Fixed unweighted single-parameter least squares over six "
          "joints and all 24 interior ticks. Known arm geometry and TCP payload location. No mass labels, hold data, "
          "solver accelerations, controller torque requests or true velocities enter the fit. Centered differences and "
          "adjacent-command averaging approximate continuous dynamics. Noise-free simulation, no closed-loop trial."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))

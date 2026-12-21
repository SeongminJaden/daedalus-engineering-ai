"""Pose-local projected torque bounds for the nominal +5 degree wrist detour."""
from itertools import product
import json
import math

import numpy as np
from scipy.optimize import linprog
from core.assembly import forward_kinematics, gravity_vector, joint_torques
from . import embodiment_behavior_clone_detour_refit as parent

SOURCE=("embodiment-behavior-clone-detour-refit-v1.json",
        "b7d23eb1fc34b32306533ed6730c09b79077755a43c292685dac44e7687ae7f8")
VERTICES=[(m,c) for m in (.2,.3) for c in product((-.1,.1),repeat=3)]


def at_pose(arm,rho,q):
    """Sixteen mass/center vertex evaluations sharing one FK."""
    fk=forward_kinematics(arm,q)
    g=gravity_vector()
    tare=joint_torques(arm,q,rho)[1:3]
    names=("j2_shoulder","j3_elbow")
    points=fk.tool_position()+np.array([c for _,c in VERTICES])@fk.tool[:3,:3].T
    masses=np.array([m for m,_ in VERTICES])
    return tare-np.column_stack([np.cross(points-fk.joint_origins[n],masses[:,None]*g)@fk.joint_axes[n] for n in names])


def prepare(arm,rho,qmat):
    n=len(arm.actuated_joints())
    nominal=np.array([at_pose(arm,rho,q) for q in qmat]).transpose(1,0,2)
    # Each coordinate appears through one revolute rotation in the potential.
    # Its angle derivative (including holding torque) has at most one harmonic.
    # Quarter-turn probes recover the exact first derivative of that harmonic.
    jac=np.array([[(at_pose(arm,rho,q+e)-at_pose(arm,rho,q-e))/2 for e in np.eye(n)*(math.pi/2)]
                  for q in qmat]).transpose(2,0,3,1)
    return nominal,jac


def adverse(data,w,radius,fixed):
    nominal,jac=data
    grad=np.einsum("vcij,ci->vcj",jac,w)
    direction=-np.sign(grad.sum(axis=1,keepdims=True) if fixed else grad)
    shifts=np.broadcast_to(radius*direction,grad.shape)
    affine=nominal+np.einsum("vcij,vcj->vci",jac,shifts)
    values=np.einsum("vci,ci->v",affine,w)
    i=int(np.argmin(values))
    return affine[i],float(values[i]),i,shifts[i]


def optimize_weights(data,seed,radius,fixed):
    """Optimize a projection by adding worst affine wall-pair cuts; always reevaluate its bound."""
    w=seed.copy()
    cuts=[]
    best=(float("-inf"),w)
    for _ in range(192):
        a,lo,_,_=adverse(data[0],w,radius,fixed)
        b,neg_hi,_,_=adverse(data[1],-w,radius,fixed)
        lower=lo+neg_hi
        if lower>best[0]:
            best=(lower,w.copy())
        delta=(a-b).ravel()
        cuts.append(np.r_[-delta,delta,1.])
        size=delta.size
        sol=linprog(np.r_[np.zeros(2*size),-1.],A_ub=[*cuts,np.r_[np.ones(2*size),0.]],
                    b_ub=[0.]*len(cuts)+[1.],bounds=[(0,None)]*(2*size)+[(None,None)])
        if not sol.success or sol.x[-1]-best[0]<1e-9:
            break
        w=(sol.x[:size]-sol.x[size:2*size]).reshape(seed.shape)
        w/=max(1.,abs(w).sum())
    return best[1],len(cuts)


def study():
    box=parent.detour.previous.box
    env=box.shared.uncertainty.angles.PAIR.envelope
    archive=env.fb.dynamics.load(*SOURCE)
    original=env.access.loaded.model.source.matched.inputs()[-2]
    arms=[env.access.tare.beam.section_arm(original,(50,70,w)) for w in (2,3)]
    rho=env.access.loaded.model.source.DENSITY
    channels=["j2_shoulder","j3_elbow"]
    n=len(original.actuated_joints())
    remainder_rates=sum(box.derivative_bounds(a,rho,channels,.3,.1) for a in arms)*n/2
    results=[]
    for r in archive["cases"]:
        if r["offset_deg"]!=5:
            continue
        q=np.array(r["q_rad"])
        data=[prepare(a,rho,q) for a in arms]
        seed=np.array(r["exact"]["projection_weights"]).reshape(4,2)
        seed/=max(1.,abs(seed).sum())
        for mode,c in r["bounded"].items():
            fixed=mode=="fixed"
            radius=math.radians(c["prior_radius_deg"])
            w,steps=optimize_weights(data,seed,radius,fixed)
            def bound(rad):
                affine=sum(adverse(d,sign*w,rad,fixed)[1] for sign,d in zip((1,-1),data))
                # Third derivatives of gravitational potential replace one more
                # rotation by a derivative (norm <=1). Summing its ancestors
                # costs at most n relative to the global row sum for the Jacobian.
                remainder=float(np.sum(abs(w)*remainder_rates))*rad**2
                return affine,remainder,affine-remainder-1e-10-archive["overlap_threshold_nm"]
            linear,rem,margin=bound(radius)
            # The nominal projection may be stronger for smaller budgets.
            def best_bound(rad):
                return max(sum(adverse(d,s*v,rad,fixed)[1] for d,s in zip(data,(1,-1)))
                           -np.sum(abs(v)*remainder_rates)*rad**2-1e-10-archive["overlap_threshold_nm"]
                           for v in (w,seed))
            lo,hi=0.,radius
            for _ in range(35):
                mid=(lo+hi)/2
                if best_bound(mid)>0:
                    lo=mid
                else:
                    hi=mid
            safe=min(c["prior_radius_deg"],math.floor(math.degrees(lo)*1e6)/1e6)
            checks=[]
            for sign,d,a in zip((1,-1),data,arms):
                _,value,i,shift=adverse(d,sign*w,radius,fixed)
                joints=a.actuated_joints()
                low=np.array([j.lower_limit for j in joints])-q
                high=np.array([j.upper_limit for j in joints])-q
                clipped=np.clip(shift,low.max(axis=0) if fixed else low,
                                high.min(axis=0) if fixed else high)
                actual=np.array([at_pose(a,rho,pose)[i] for pose in q+clipped])
                pred=d[0][i]+np.einsum("cij,cj->ci",d[1][i],clipped)
                err=float(abs(np.sum(w*(actual-pred))))
                allowance=float(np.sum(abs(w)*box.derivative_bounds(a,rho,channels,.3,.1)) * n/2*radius**2)
                if err>allowance+1e-10:
                    raise ValueError("Nonlinear replay exceeds remainder")
                checks.append(dict(wall_mm=2 if sign==1 else 3,mass_kg=VERTICES[i][0],center_tool_m=list(VERTICES[i][1]),
                    replayed_bias_rad=clipped.tolist(),projected_taylor_error_nm=err,remainder_allowance_nm=allowance))
            certified=best_bound(radius)
            results.append(dict(trajectory=r["trajectory"],mode=mode,budget_deg=c["prior_radius_deg"],
                prior_global_margin_nm=c["conservative_margin_nm"],optimized_linear_gap_nm=linear,
                optimized_remainder_nm=rem,optimized_margin_nm=margin,certified_margin_nm=certified,
                status="separated" if certified>0 else c["verdict"],sufficient_radius_deg=c["prior_radius_deg"] if certified>0 else safe,
                projection_weights=w.tolist(),cuts=steps,nonlinear_checks=checks))
    return env.fb.bc.seal(dict(schema="daedalus.bc_detour_local.v1",source_sha256=SOURCE[1],offset_deg=5,
        cases=results,scope="Angle-linearized scalar projections over 16 mass/first-moment vertices per wall. "
        "Fixed offsets sum pose gradients before bounding their effect; independent offsets take per-pose "
        "worst directions. Uniform second-order remainder and numerical padding cover all permitted angles "
        "and interpolated loads. Ignoring joint limits in the proof enlarges the error box. Replays are "
        "checks on feasible states; unsuccessful certification leaves the prior ambiguity search unresolved."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))

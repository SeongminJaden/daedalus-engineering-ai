"""Screen archived fourth stops against the four achieved-triple load witnesses."""
import json
import math

import numpy as np
from scipy.optimize import linprog
from core.assembly import forward_kinematics, gravity_vector, joint_torques
from . import embodiment_behavior_clone_matched_bias as matched
from . import embodiment_behavior_clone_pose_pairs as planning

SOURCE=("embodiment-behavior-clone-matched-bias-v1.json",
        "778a967c844e8680d17141bc0aa3c9d31bb43a713e73cf124b6787d649d779c3")
box=matched.bias.independent


def evaluate(arms,rho,channels,q,trial,mode,threshold):
    radius=math.radians(trial["minimum_tested_witness_radius_deg"])
    joints=arms[0].actuated_joints()
    n=len(joints)
    indices=[next(i for i,j in enumerate(joints) if j.name==name) for name in channels]
    lo=np.maximum(-radius,np.array([j.lower_limit for j in joints])-q)
    hi=np.minimum(radius,np.array([j.upper_limit for j in joints])-q)
    def torques(w,offset):
        a,m=arms[w],trial["models"][w]
        fk=forward_kinematics(a,q+offset)
        p=fk.tool_position()+fk.tool[:3,:3]@m["center_tool_m"]
        return joint_torques(a,q+offset,rho)[indices]-[
            fk.joint_axes[c]@np.cross(p-fk.joint_origins[c],m["mass_kg"]*gravity_vector()) for c in channels]
    if mode=="fixed":
        offsets=[np.array(m["true_minus_reported_rad"]) for m in trial["models"]]
        if any(np.any(v<lo) or np.any(v>hi) for v in offsets):
            return dict(status="excluded_joint_travel",lower_nm=None,upper_nm=None)
        difference=torques(0,offsets[0])-torques(1,offsets[1])
        ub=float(np.max(abs(difference)))
        lb=max(0.,ub-1e-12)
    else:
        zero=np.zeros(n)
        d=torques(0,zero)-torques(1,zero)
        # Static generalized gravity (a potential derivative) is a constant plus
        # a single harmonic in each revolute joint separately. Quarter turns
        # give its exact first derivative, including constants and other joints.
        jac=np.column_stack([(1-2*w)*(torques(w,s)-torques(w,-s))/2
                              for w in (0,1) for s in np.eye(n)*(math.pi/2)])
        bounds=list(zip(lo,hi))*2
        rows=np.column_stack((np.vstack((jac,-jac)),-np.ones(2*len(d))))
        result=linprog([0]*(2*n)+[1],A_ub=rows,b_ub=np.r_[-d,d],bounds=bounds+[(0,None)])
        if not result.success:
            raise ValueError(result.message)
        weights=result.ineqlin.marginals[len(d):]-result.ineqlin.marginals[:len(d)]
        weights/=max(1.,sum(abs(weights)))
        projected=weights@jac
        linear_lower=weights@d+np.minimum(projected*np.tile(lo,2),projected*np.tile(hi,2)).sum()
        # A second angle derivative of holding torque differentiates gravity
        # potential three times. Each differentiated rotation has norm <=1.
        # One extra sum over ancestors costs at most n times the first-derivative bound.
        rem=np.zeros(len(channels))
        for a,m in zip(arms,trial["models"],strict=True):
            rem+=.5*n*radius**2*box.derivative_bounds(a,rho,channels,m["mass_kg"],max(abs(np.array(m["center_tool_m"]))))
        lb=max(0.,float(linear_lower-abs(weights)@rem)-1e-11)
        offsets=np.clip(result.x[:-1].reshape(2,n),lo,hi)
        difference=torques(0,offsets[0])-torques(1,offsets[1])
        ub=float(max(abs(difference)))
    if lb>ub+1e-10:
        raise ValueError("Inconsistent torque bounds")
    return dict(status="rejected" if lb>threshold else "overlap" if ub<=threshold else "unresolved",
                lower_nm=lb,upper_nm=ub,signed_replay_difference_nm=difference.tolist(),
                replay_offsets_rad=[x.tolist() for x in offsets],radius_deg=math.degrees(radius))


def study():
    env=box.shared.uncertainty.angles.PAIR.envelope
    cfg=env.fb.dynamics.load(*SOURCE)
    pose_source=box.shared.uncertainty.angles.PAIR.SOURCES["poses"]
    poses=env.fb.dynamics.load(*pose_source)["poses"]
    used=(0,36,72)
    base=sum(planning.stop_cost(used)["segment_ticks"])
    a=env.access.loaded.model.source.matched.inputs()[-2]
    arms=[env.access.tare.beam.section_arm(a,(50,70,w)) for w in (2,3)]
    threshold=2*cfg["per_channel_error_nm"]
    candidates=[]
    for t in sorted(set(map(int,poses))-set(used)):
        q=np.array(poses[str(t)]["q_rad"])
        cells={}
        for name,r in cfg["cases"].items():
            for mode in ("fixed","pose_dependent"):
                trial=r[mode]
                if trial["status"]!="overlap":
                    raise ValueError("Expected four archived overlap witnesses")
                cells[f"{name}_{mode}"]=evaluate(arms,env.access.loaded.model.source.DENSITY,
                                                  ["j2_shoulder","j3_elbow"],q,trial,mode,threshold)
        possible={k:v["lower_nm"] for k,v in cells.items() if v["lower_nm"] is not None}
        limiting=min(possible,key=possible.get)
        added=sum(planning.stop_cost([*used,t])["segment_ticks"])-base
        candidates.append(dict(tick=t,cases=cells,limiting_case=limiting,lower_margin_nm=possible[limiting]-threshold,
            added_motion_updates=added,added_motion_s=added/48,
            rejects_all=all(c["status"] in ("rejected","excluded_joint_travel") for c in cells.values())))
    candidates.sort(key=lambda c:(-c["lower_margin_nm"],c["added_motion_updates"],c["tick"]))
    for c in candidates:
        c["pareto"]=not any(o["lower_margin_nm"]>=c["lower_margin_nm"] and o["added_motion_updates"]<=c["added_motion_updates"]
            and (o["lower_margin_nm"]>c["lower_margin_nm"] or o["added_motion_updates"]<c["added_motion_updates"])
            for o in candidates)
    return env.fb.bc.seal(dict(schema="daedalus.bc_extra_pose.v1",matched_source_sha256=SOURCE[1],
        pose_source_sha256=pose_source[1],threshold_nm=threshold,existing_ticks=list(used),base_motion_updates=base,
        candidates=candidates,scope="Each candidate retains a witness's fitted loads; fixed offsets must repeat "
        "unchanged, while new pose-dependent offsets may range independently over that witness's encoder box. "
        "Ranking uses the minimum certified torque margin over four witnesses, and extra rest-to-rest "
        "motion ticks relative to the ordered route through tick 96. Endpoint 96 already belongs to the route. "
        "No added hold time, sensor acquisition, simulation, or separation claim over other loads."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))

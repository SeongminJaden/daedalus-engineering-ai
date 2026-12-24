"""Sampled unloaded inverse dynamics for two fixed kinematic handoff sequences.

Fit a separate three-knot quadratic at each sample. Use centered stencils
inside the interval and one-sided stencils at its endpoints. Each branch uses
only its own 0.30–1.35 s window, including its common boundary pose; even the
boundary derivatives can therefore differ by branch. At 50 ms these estimates
cannot resolve sub-tick motion or establish actual servo torque, peaks, clipping
or tracking. RMS is the unweighted root mean square over all 22 sampled knots.
"""
import json

import numpy as np
from physics.dynamics.equations import inverse_dynamics
from . import embodiment_demo_handoff_replay_contract as contract

SOURCE = ("embodiment-demo-handoff-replay-contract-v1.json",
          "1bcf2b138f05c998cab25456fb9d74adaaa93f9e332971dee571469ccffd33f6")
DT = .05


def derivatives(q,times):
    q = np.asarray(q,dtype=float)
    if (q.ndim!=2 or len(q)<3 or len(times)!=len(q) or not np.isfinite(q).all()
            or not np.allclose(np.diff(times),DT,rtol=0,atol=1e-12)):
        raise ValueError("Expected finite joint vectors on the uniform 50 ms clock")
    v = np.empty_like(q)
    a = np.empty_like(q)
    v[1:-1] = (q[2:]-q[:-2])/(2*DT)
    v[0] = (-3*q[0]+4*q[1]-q[2])/(2*DT)
    v[-1] = (3*q[-1]-4*q[-2]+q[-3])/(2*DT)
    a[1:-1] = (q[2:]-2*q[1:-1]+q[:-2])/(DT**2)
    a[0],a[-1] = a[1],a[-2]
    return v,a


def study():
    prior = contract.grid.repair.source.choice.prior
    ref = prior.load(*SOURCE)
    design = prior.load(*contract.SOURCE)
    models = []
    for height,identity in zip((90.,150.),ref["design_sha256"],strict=True):
        arm = prior.sim._changed_forearm_length(prior.sim.build_arm(),-.02)
        arm.link("base_column").genome.section.outer_height_m = height/1000
        if prior.sim._digest(arm.model_dump(mode="json"))!=identity:
            raise ValueError("Rigid model identity mismatch")
        models.append(arm)
    branches = {}
    for name, source in ref["branches"].items():
        observations = source["rows"]
        q = np.array([design["configs"][r["pose_id"]] for r in observations])
        times = [r["time_s"] for r in observations]
        v,a = derivatives(q,times)
        rows = []
        for i,r in enumerate(observations):
            if prior.sim._digest([ref["design_sha256"][0],q[i].tolist()])!=r["pose_id"]:
                raise ValueError("Pose identity mismatch")
            torque = np.array([inverse_dynamics(arm,q[i],v[i],a[i],ref["density_kg_m3"]) for arm in models])
            delta = torque[1]-torque[0]
            predicted = ref["inertia"][r["pose_id"]]["delta_kg_m2"]*a[i,0]
            if not np.allclose(delta,[predicted,0,0,0,0,0],rtol=0,atol=1e-8):
                raise ValueError("Difference exceeds the independently expected yaw inertia effect")
            rows.append(dict(tick=r["tick"],time_s=r["time_s"],pose_id=r["pose_id"],source_row_sha256=r["source_row_sha256"],
                             q_rad=q[i].tolist(),qd_rad_s=v[i].tolist(),qdd_rad_s2=a[i].tolist(),
                             stencil="forward" if i==0 else "backward" if i==len(q)-1 else "central",
                             torque_nm=torque.tolist(),delta_nm=delta.tolist(),predicted_yaw_delta_nm=predicted))
        tau = np.array([r["torque_nm"] for r in rows])
        branches[name] = dict(rows=rows,peak_abs_by_joint_nm=np.max(abs(tau),axis=0).tolist(),
                              sample_rms_by_joint_nm=np.sqrt(np.mean(tau**2,axis=0)).tolist(),
                              peak_abs_yaw_delta_nm=max(abs(r["delta_nm"][0]) for r in rows))
    return dict(schema="daedalus.demo_handoff_difference_demand.v1",scope=__doc__,sources={SOURCE[0]:SOURCE[1],**ref["sources"]},
                branches=branches,step_s=DT,model_order_height_mm=[90,150],joint_names=[j.name for j in models[0].actuated_joints()],
                payload_kg=0.,external_force_n=None,actual_applied_torque_nm=None,actual_clipping=None,
                **{k:ref[k] for k in ("design_sha256","density_kg_m3","split","trajectory_group_id","clone_outside_hull_updates")})


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))

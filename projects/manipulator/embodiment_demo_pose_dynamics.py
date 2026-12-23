"""Sample unloaded rigid-body inverse dynamics on the synthetic timed pose IK schedules.

Gravity is inverse dynamics at the same configuration with zero rates and accelerations.
The difference combines inertial and Coriolis demand. RMS uses trapezoidal time weights
on the prescribed intervals. Signed mechanical power is torque times joint speed; net
power sums joints before taking the peak. No motor rating, friction, feedback or payload.
"""
import hashlib
import json
import numpy as np
from physics.dynamics.equations import inverse_dynamics
from . import embodiment_demo_pose_tracking as tracking

DENSITY = 2700.
GRIDS = tracking.GRIDS


def state(q0,q1,u,dt):
    direction = q1-q0
    s = u**3*(10+u*(-15+6*u))
    return ((1-s)*q0+s*q1, 30*u**2*(1-u)**2/dt*direction,
            60*u*(1-u)*(1-2*u)/dt**2*direction)


def sample(arm,records,knots):
    q0,q1=[np.array(r["solution"]["q_rad"]) for r in records]
    t0,t1=[k["t_s"] for k in knots]
    zeros=np.zeros(arm.dof)
    trace=[]
    for u in np.linspace(0.,1.,GRIDS[-1]):
        q,v,a=state(q0,q1,u,t1-t0)
        gravity=inverse_dynamics(arm,q,zeros,zeros,DENSITY)
        torque=inverse_dynamics(arm,q,v,a,DENSITY) if 0<u<1 else gravity.copy()
        power=torque*v
        trace.append(dict(time_s=float((1-u)*t0+u*t1),interval=records[0]["knot"],fraction=float(u),
                          torque_nm=torque.tolist(),gravity_nm=gravity.tolist(),motion_nm=(torque-gravity).tolist(),
                          joint_power_w=power.tolist(),net_power_w=[float(sum(power))]))
    return trace


def summarize(traces,grid,joints):
    stride=(GRIDS[-1]-1)//(grid-1)
    sampled=[[r for r in trace[::stride]] for trace in traces]
    rows=[r for trace in sampled for r in trace]
    duration=sum(t[-1]["time_s"]-t[0]["time_s"] for t in sampled)
    metrics={}
    for field in ("torque_nm","gravity_nm","motion_nm","joint_power_w","net_power_w"):
        vectors=np.array([r[field] for r in rows])
        ix,j=np.unravel_index(np.argmax(abs(vectors)),vectors.shape)
        integral=np.zeros(vectors.shape[1])
        for segment in sampled:
            values=np.square([r[field] for r in segment])
            dt=np.diff([r["time_s"] for r in segment])
            integral+=np.sum((values[:-1]+values[1:])*dt[:,None]/2,axis=0)
        witness={k:rows[ix][k] for k in ("time_s","interval","fraction")}
        metrics[field]=dict(peak_abs=np.max(abs(vectors),axis=0).tolist(),rms=np.sqrt(integral/duration).tolist(),
                            witness=dict(**witness,joint=joints[j] if field!="net_power_w" else None,
                                         signed_value=float(vectors[ix,j])))
    return metrics


def study():
    srcdir=tracking.parent.source.DATA
    raw=(srcdir/tracking.PARENT).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=tracking.SHA:
        raise ValueError("Unverified pose schedule")
    src=json.loads(raw)
    demo=tracking.parent.source.demo
    cases=[]
    for case in src["cases"]:
        arm=demo._changed_forearm_length(demo.build_arm(),case["change_m"])
        if demo._digest(arm.model_dump(mode="json"))!=case["design_sha256"]:
            raise ValueError("Design mismatch")
        traces,intervals=[],[]
        joints=[joint.name for joint in arm.actuated_joints()]
        for i in range(len(src["knots"])-1):
            records=case["records"][i:i+2]
            statuses=[r["status"] for r in records]
            record=dict(interval=i,knot_status=statuses,trace_sha256=None)
            if statuses==["accepted","accepted"]:
                trace=sample(arm,records,src["knots"][i:i+2])
                record["trace_sha256"]=demo._digest(trace)
                traces.append(trace)
            intervals.append(record)
        cases.append(dict(change_m=case["change_m"],design_sha256=case["design_sha256"],joint_names=joints,
                          joint_records_sha256=demo._digest(case["records"]),intervals=intervals,
                          grids={str(g):summarize(traces,g,joints) for g in GRIDS} if traces else None))
    return dict(schema="daedalus.demo_pose_dynamics.v1",scope=__doc__,sources={tracking.PARENT:tracking.SHA,
                tracking.parent.source.SOURCE:src["source_sha256"]},split=src["split"],demo_id=src["demo_id"],
                knots_sha256=src["knots_sha256"],density_kg_m3=DENSITY,cases=cases)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))

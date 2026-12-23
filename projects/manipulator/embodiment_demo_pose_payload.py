"""Paired rigid-body demand at three assumed TCP point masses on fixed development schedules.

All three payloads use each design's archived joint quintics and timestamps. A rigid
TCP point mass contributes translational inertia, gravity and velocity bias, with zero
intrinsic rotational inertia. Finite-grid mechanical output demands do not establish
closed-loop tracking, electrical power, payload capacity or actuator qualification.
"""
import hashlib
import json
import numpy as np
from core.assembly import gravity_vector
from . import embodiment_demo_pose_dynamics as base
from .embodiment_forward import point_terms

PARENT = "embodiment-demo-pose-dynamics-v1.json"
SHA = "3eb108af74c7cfe02878938148534e95406dd73703e2592220bd2c9d3cddce84"
MASSES = (0.,.125,.250)
TCP = (0.,0.,0.)


def load(name,digest):
    raw=(base.tracking.parent.source.DATA/name).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=digest:
        raise ValueError("Unexpected source: "+name)
    return json.loads(raw)


def payload_samples(arm,records,knots,unloaded):
    q0,q1=[np.asarray(r["solution"]["q_rad"]) for r in records]
    dt=knots[1]["t_s"]-knots[0]["t_s"]
    result={mass:[] for mass in MASSES}
    result[0.]=unloaded
    for row in unloaded:
        q,v,a=base.state(q0,q1,row["fraction"],dt)
        matrix,holding,bias=point_terms(arm,q,v,1.,TCP)
        for mass in MASSES[1:]:
            tau=row["torque_nm"]+mass*(matrix@a+holding+bias)
            gravity=row["gravity_nm"]+mass*holding
            power=tau*v
            result[mass].append(dict(time_s=row["time_s"],fraction=row["fraction"],interval=row["interval"],
                                     torque_nm=tau.tolist(),gravity_nm=gravity.tolist(),motion_nm=(tau-gravity).tolist(),
                                     joint_power_w=power.tolist(),net_power_w=[float(sum(power))]))
    return result


def study():
    prior=load(PARENT,SHA)
    src=load(base.tracking.PARENT,base.tracking.SHA)
    demo=base.tracking.parent.source.demo
    cases=[]
    for archived,case in zip(prior["cases"],src["cases"],strict=True):
        arm=demo._changed_forearm_length(demo.build_arm(),case["change_m"])
        if (demo._digest(arm.model_dump(mode="json"))!=archived["design_sha256"]
                or demo._digest(case["records"])!=archived["joint_records_sha256"]):
            raise ValueError("Geometry or joint schedule mismatch")
        traces={m:[] for m in MASSES}
        intervals=[]
        for interval in archived["intervals"]:
            i=interval["interval"]
            records=case["records"][i:i+2]
            knots=src["knots"][i:i+2]
            if interval["knot_status"]!=[r["status"] for r in records]:
                raise ValueError("Knot status mismatch")
            hashes={}
            if interval["trace_sha256"] is not None:
                unloaded=base.sample(arm,records,knots)
                if demo._digest(unloaded)!=interval["trace_sha256"]:
                    raise ValueError("Unloaded trace mismatch")
                for m,trace in payload_samples(arm,records,knots,unloaded).items():
                    traces[m].append(trace)
                    hashes[str(m)]=demo._digest(trace)
            intervals.append(dict(interval=i,knot_status=interval["knot_status"],trace_hashes_by_kg=hashes))
        metrics={str(m):base.summarize(t,257,archived["joint_names"]) if t else None for m,t in traces.items()}
        if metrics["0.0"]!=(archived["grids"] or {}).get("257"):
            raise ValueError("Unloaded summary mismatch")
        cases.append(dict(change_m=case["change_m"],design_sha256=archived["design_sha256"],
                          joint_records_sha256=archived["joint_records_sha256"],joint_names=archived["joint_names"],
                          intervals=intervals,metrics_by_kg=metrics))
    return dict(schema="daedalus.demo_pose_payload.v1",scope=__doc__,sources={PARENT:SHA,**prior["sources"]},
                demo_id=src["demo_id"],split=src["split"],knots_sha256=src["knots_sha256"],
                masses_kg=MASSES,tcp_local_center_m=TCP,grid_points_per_interval=257,density_kg_m3=base.DENSITY,
                gravity_base_m_s2=gravity_vector().tolist(),cases=cases)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))

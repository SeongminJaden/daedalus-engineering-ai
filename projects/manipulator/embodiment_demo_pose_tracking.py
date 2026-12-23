"""Compare archived joint quintics with synchronous Cartesian and SO(3) references.

The reference position and shortest-arc rotation advance linearly in elapsed time.
The joints follow the parent rest-to-rest quintic. These task-space errors therefore
include timing mismatch. Nested-grid increments describe finite sampling only.
"""
import hashlib
import json

import numpy as np
from scipy.spatial.transform import Rotation, Slerp
from core.assembly import forward_kinematics
from . import embodiment_demo_pose_schedule as parent

PARENT = "embodiment-demo-pose-schedule-v1.json"
SHA = "383b8bba5b582a3873c3178e8384198a7fbdd71dbbc3b033ebd517c4b04caff0"
GRIDS = (17,65,257)


def interval(arm, knots, records):
    left,right=knots
    a,b=records
    out=dict(knot_indices=[a["knot"],b["knot"]],status=[a["status"],b["status"]],
             targets_sha256=[a["target_sha256"],b["target_sha256"]],grids=None)
    if any(r["status"]!="accepted" for r in records):
        return out
    q0,q1=[np.asarray(r["solution"]["q_rad"]) for r in records]
    u=np.linspace(0,1,GRIDS[-1])
    s=u**3*(10+u*(-15+6*u))
    ref_rot=Slerp([0.,1.],Rotation.from_rotvec([k["rotation_vector_rad"] for k in knots]))(u)
    transforms=np.array([forward_kinematics(arm,(1-x)*q0+x*q1).tool for x in s])
    ref_xyz=(1-u[:,None])*np.asarray(left["xyz_m"])+u[:,None]*np.asarray(right["xyz_m"])
    errors=dict(position_m=np.linalg.norm(transforms[:,:3,3]-ref_xyz,axis=1),
                orientation_rad=(ref_rot.inv()*Rotation.from_matrix(transforms[:,:3,:3])).magnitude())
    for name,values in errors.items():
        field="position_error_m" if name=="position_m" else "orientation_error_rad"
        if any(abs(values[index]-row["solution"][field])>1e-12 for index,row in zip((0,-1),records)):
            raise ValueError("Endpoint FK disagrees with archived IK")
    grids=[]
    for n in GRIDS:
        stride=(len(u)-1)//(n-1)
        peaks={}
        for name,values in errors.items():
            ix=int(np.argmax(values[::stride]))*stride
            value=float(values[ix])
            peaks[name]=dict(value=value,fraction=float(u[ix]),time_s=float(left["t_s"]+u[ix]*(right["t_s"]-left["t_s"])),
                             increase_from_previous=value-grids[-1]["peaks"][name]["value"] if grids else None)
        grids.append(dict(points=n,peaks=peaks))
    out.update(grids=grids,sample_errors_sha256=parent.source.demo._digest({k:v.tolist() for k,v in errors.items()}))
    return out


def study():
    raw=(parent.source.DATA/PARENT).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA:
        raise ValueError("Unverified pose schedule")
    src=json.loads(raw)
    cases=[]
    for case in src["cases"]:
        arm=parent.source.demo._changed_forearm_length(parent.source.demo.build_arm(),case["change_m"])
        if parent.source.demo._digest(arm.model_dump(mode="json"))!=case["design_sha256"]:
            raise ValueError("Design mismatch")
        records=case["records"]
        intervals=[interval(arm,src["knots"][i:i+2],records[i:i+2]) for i in range(len(records)-1)]
        cases.append(dict(change_m=case["change_m"],design_sha256=case["design_sha256"],
                          joint_records_sha256=parent.source.demo._digest(records),intervals=intervals))
    return dict(schema="daedalus.demo_pose_tracking.v1",scope=__doc__,sources={PARENT:SHA,parent.source.SOURCE:src["source_sha256"]},
                demo_id=src["demo_id"],split=src["split"],knots_sha256=src["knots_sha256"],cases=cases)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))

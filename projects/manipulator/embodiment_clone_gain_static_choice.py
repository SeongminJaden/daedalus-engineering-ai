"""Screen paired policy endpoints using exact-pose gravity loads and explicit scenario limits."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from core.assembly import forward_kinematics, gravity_vector, joint_torques
from . import embodiment_clone_output_gain as source
from . import embodiment_demo_pose_beam as beam

SOURCE_SHA = "34ee654a8a37cce0aa83796c89d39f9879fc96c27154a167a8ceb5de8faa1880"
METHODS = ("frozen","adapted","teacher")
METRICS = ("peak_abs_holding_nm","peak_root_stress_pa","peak_tip_displacement_m")


def load(path):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SOURCE_SHA:
        raise ValueError("Scalar calibration report hash mismatch")
    return json.loads(raw)


def response(arm, section, state, goal):
    if state is None or state["q_rad"] is None:
        return None
    q=np.asarray(state["q_rad"])
    error=math.dist(forward_kinematics(arm,q).tool_position(),goal)
    if not arm.within_limits(q,tol=0.) or not math.isclose(error,state["goal_error_m"],abs_tol=1e-13,rel_tol=0.):
        raise ValueError("Archived FK or travel mismatch")
    z=np.zeros_like(q)
    tau=joint_torques(arm,q,2700.)
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    b=beam.response(arm,section,(q,z,z),0.,tau,elbow)
    return dict(q_rad=q.tolist(),q_sha256=source.panel.prior._digest(q.tolist()),goal_error_m=error,
                signed_holding_nm=tau.tolist(),peak_abs_holding_nm=float(max(abs(tau))),
                peak_root_stress_pa=b["peak_stress_pa"],peak_tip_displacement_m=b["tip_displacement_m"],
                elbow_projection_error_nm=b["elbow_projection_error_nm"])


def classify(rows, min_passes, tol, caps):
    assessed=[r["mechanics"] for r in rows if r["mechanics"] is not None]
    passes=sum(r["goal_error_m"]<=tol for r in assessed)
    maxima={k:max((r[k] for r in assessed),default=None) for k in METRICS}
    checks={k:None if cap is None or maxima[k] is None else maxima[k]<=cap for k,cap in zip(METRICS,caps,strict=True)}
    checks["minimum_goal_passes"]=passes>=min_passes
    status="fail" if False in checks.values() else "unassessed" if None in checks.values() else "pass"
    return dict(opportunities=len(rows),assessed=len(assessed),goal_passes=passes,checks=checks,status=status,
                max_goal_error_m=max((r["goal_error_m"] for r in assessed),default=None),**maxima)


def study(path,min_passes=2,max_error_m=.001,max_torque_nm=None,max_stress_pa=None,max_tip_m=None):
    caps=(max_torque_nm,max_stress_pa,max_tip_m)
    if type(min_passes)!=int or not 1<=min_passes<=3:
        raise ValueError("Expected one to three required goals for the smallest task group")
    if type(max_error_m) not in (int,float) or not math.isfinite(max_error_m) or max_error_m<0:
        raise ValueError("Invalid goal error ceiling")
    if any(v is not None and (type(v) not in (int,float) or not math.isfinite(v) or v<0) for v in caps):
        raise ValueError("Invalid mechanical ceiling")
    parent=load(path)
    options=[]
    for name,delta in source.stations.DESIGNS:
        arm=source.panel.prior._changed_forearm_length(source.panel.prior.build_arm(),delta)
        design=source.panel.prior._digest(arm.model_dump(mode="json"))
        props=beam.section(arm)
        for group,anchor in (("support_informed","short"),("support_informed","nominal"),
                             ("support_informed","long"),("independent_panel","prepared")):
            paired=[r for r in parent["rows"] if (r["design"],r["group"],r["anchor"])==(name,group,anchor)]
            if not paired or any(r["design_sha256"]!=design for r in paired):
                raise ValueError("Mismatched design/task pairing")
            for method in METHODS:
                rows=[]
                for r in paired:
                    state=r[method]
                    rows.append(dict(source_row_id=r["source_row_id"],request_sha256=r["request"]["request_sha256"],
                        goal_m=r["request"]["goal_xyz"],gate_status=r["gate"]["status"],
                        source_status=state["status"] if state else "abstained",
                        mechanics=response(arm,props,state,r["request"]["goal_xyz"])))
                options.append(dict(group=group,anchor=anchor,design=name,design_sha256=design,method=method,
                    section=props,rows=rows,**classify(rows,min_passes,max_error_m,caps)))
    groups=[]
    for group,anchor in sorted({(o["group"],o["anchor"]) for o in options}):
        cohort=[o for o in options if (o["group"],o["anchor"])==(group,anchor)]
        if any([r["goal_m"] for r in o["rows"]]!=[r["goal_m"] for r in cohort[0]["rows"]] for o in cohort):
            raise ValueError("Different absolute goals within comparison")
        groups.append(dict(group=group,anchor=anchor,eligible=[dict(design=o["design"],method=o["method"])
                      for o in cohort if o["status"]=="pass"]))
    return dict(schema="daedalus.clone_gain_static_choice.v1",source_sha256=SOURCE_SHA,
                adapter_sha256=parent["adapter_sha256"],checkpoint_sha256=parent["adapter"]["checkpoint"]["checkpoint_sha256"],
                split=parent["split"],sources=parent["sources"],density_kg_m3=2700.,payload_kg=0.,
                gravity_base_m_s2=gravity_vector().tolist(),limits=dict(min_goal_passes=min_passes,max_error_m=max_error_m,
                **dict(zip(METRICS,caps,strict=True))),options=options,groups=groups,hardware_feasibility="unassessed")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path")
    parser.add_argument("--min-passes",type=int,default=2)
    parser.add_argument("--max-error-m",type=float,default=.001)
    for flag in ("max-torque-nm","max-stress-pa","max-tip-m"):
        parser.add_argument("--"+flag,type=float)
    print(json.dumps(study(**vars(parser.parse_args())),sort_keys=True,indent=2,allow_nan=False))

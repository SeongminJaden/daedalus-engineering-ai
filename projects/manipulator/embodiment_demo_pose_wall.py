"""Paired 3/4 mm forearm wall study on the synthetic timed inspection pose knots.

Each tube supplies its own mass, inertia, section area and stiffness. Archived joint
quintics and tool-frame point loads are fixed. Inverse dynamics and instantaneous
clamped-beam deflection are prescribed-motion demands. Elastic feedback, material
allowables, actuator limits and continuous extrema remain unassessed.
"""
import json
import math
import numpy as np
from scipy.spatial.transform import Rotation
from core.assembly import forward_kinematics
from . import embodiment_demo_pose_beam as beam
from .embodiment_fixture_section_screen import section_arm

payload=beam.payload
base=payload.base
demo=base.tracking.parent.source.demo
PARENT="embodiment-demo-pose-beam-v1.json"
SHA="f78f3f5137ebd3ea900805ef81b64f53b126076fd19d56adb138141714ae58d0"
MASSES=(0.,.25)
N=65


def design(change,wall):
    if wall not in (3,4):
        raise ValueError("Expected registered 4 mm control or 3 mm candidate")
    stock=demo._changed_forearm_length(demo.build_arm(),change)
    section=stock.link("forearm").genome.section
    if (section.outer_width_m,section.outer_height_m,section.wall_thickness_m)!=(.05,.07,.004):
        raise ValueError("Unexpected original forearm")
    return section_arm(stock,(50,70,wall))


def knot_check(arm,k,r):
    if r["status"]!="accepted":
        return dict(status=r["status"],q_rad=None)
    q=r["solution"]["q_rad"]
    tf=forward_kinematics(arm,q).tool
    pos=math.dist(tf[:3,3],k["xyz_m"])
    ang=(Rotation.from_rotvec(k["rotation_vector_rad"]).inv()*Rotation.from_matrix(tf[:3,:3])).magnitude()
    ok=arm.within_limits(q,tol=0.) and pos<=base.tracking.parent.POS_TOL and ang<=base.tracking.parent.ANG_TOL
    return dict(status="accepted" if ok else "failed_pose_or_limits",q_rad=q,position_error_m=pos,
                rotation_error_rad=ang,within_limits=bool(arm.within_limits(q,tol=0.)))


def evaluate(arm,case,knots):
    props=beam.section(arm)
    checks=[knot_check(arm,k,r) for k,r in zip(knots,case["records"],strict=True)]
    shoulder,elbow=[next(i for i,j in enumerate(arm.actuated_joints()) if j.name==name)
                    for name in ("j2_shoulder","j3_elbow")]
    traces={m:[] for m in MASSES}
    for i,(left,right) in enumerate(zip(checks,checks[1:])):
        if left["status"]!="accepted" or right["status"]!="accepted":
            continue
        q0,q1=np.asarray(left["q_rad"]),np.asarray(right["q_rad"])
        t0,t1=knots[i]["t_s"],knots[i+1]["t_s"]
        for u in np.linspace(0.,1.,N):
            q,v,a=base.state(q0,q1,u,t1-t0)
            if not arm.within_limits(q,tol=0.):
                raise ValueError("Interpolated state exceeds joint limits")
            unloaded=base.inverse_dynamics(arm,q,v,a,base.DENSITY)
            M,g,c=payload.point_terms(arm,q,v,.25,payload.TCP)
            for mass,tau in ((0.,unloaded),(.25,unloaded+M@a+g+c)):
                result=beam.response(arm,props,(q,v,a),mass,tau,elbow)
                traces[mass].append(dict(interval=i,fraction=float(u),time_s=float((1-u)*t0+u*t1),
                    shoulder_abs_nm=float(abs(tau[shoulder])),shoulder_signed_nm=float(tau[shoulder]),**result))
    return dict(section=props,knot_checks=checks,design_sha256=demo._digest(arm.model_dump(mode="json")),
                by_mass_kg={str(m):dict(count=len(rows),trace_sha256=demo._digest(rows),
                   peaks={k:max(rows,key=lambda r:r[k]) for k in ("shoulder_abs_nm","peak_stress_pa","tip_displacement_m")}
                   if rows else None) for m,rows in traces.items()})


def study():
    prior=payload.load(PARENT,SHA)
    src=payload.load(base.tracking.PARENT,base.tracking.SHA)
    dynamics=payload.load(payload.PARENT,payload.SHA)
    cases=[]
    for case,stock,control in zip(src["cases"],prior["cases"],dynamics["cases"],strict=True):
        for wall in (4,3):
            arm=design(case["change_m"],wall)
            result=evaluate(arm,case,src["knots"])
            if wall==4 and (result["design_sha256"]!=stock["design_sha256"] or result["section"]!=stock["section"]
                    or not math.isclose(result["by_mass_kg"]["0.0"]["peaks"]["shoulder_abs_nm"]["shoulder_abs_nm"],
                                        control["grids"]["65"]["torque_nm"]["peak_abs"][1],abs_tol=1e-12,rel_tol=0)):
                raise ValueError("Unmatched registered geometry or unloaded 65-point control")
            cases.append(dict(wall_mm=wall,change_m=case["change_m"],stock_sha256=stock["design_sha256"],
                              source_joint_records_sha256=demo._digest(case["records"]),**result))
    return dict(schema="daedalus.demo_pose_wall.v1",scope=__doc__,sources={PARENT:SHA,**prior["sources"]},
                demo_id=src["demo_id"],split=src["split"],knots_sha256=src["knots_sha256"],grid_points_per_interval=N,
                density_kg_m3=base.DENSITY,tcp_local_center_m=payload.TCP,cases=cases)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))

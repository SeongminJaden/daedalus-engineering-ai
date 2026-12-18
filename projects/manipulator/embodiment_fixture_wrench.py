"""Gravity and rigid inertial loading at the forearm root on prescribed development trajectories."""
import json
import numpy as np

from core.assembly import forward_kinematics, gravity_vector, transform_point
from physics.dynamics.equations import inverse_dynamics, link_world_inertia
from .drive_mount_gravity import _payload_point_acceleration
from .embodiment_fixture_gravity import DENSITY, DEVELOPMENT_IDS, IK_SHA256, ROOT, frozen_arms, load_paths
from .embodiment_fixture_tcp import GRAVITY_SHA256, frozen
from .embodiment_forward import point_terms
from .embodiment_path_load import segment_samples

TOL_NM=1e-8


def wrench(arm,q,v,a,payload,com):
    fk=forward_kinematics(arm,q)
    joints=arm.ordered_joints()
    names=[j.name for j in joints]
    index=next(i for i,j in enumerate(joints) if j.child=="forearm")
    frame=fk.link_transforms["forearm"]
    root,rot=frame[:3,3],frame[:3,:3]
    forces=np.zeros((2,3))
    moments=np.zeros((2,3))
    def add(point,mass,accel):
        applied=np.array([mass*gravity_vector(),-mass*accel])
        forces[:]+=applied
        moments[:]+=np.cross(point-root,applied)
    omega,alpha=np.zeros(3),np.zeros(3)
    for i,j in enumerate(joints):
        axis=fk.joint_axes[j.name]
        alpha+=axis*a[i]+np.cross(omega,axis)*v[i]
        omega+=axis*v[i]
        if i<index:
            continue
        link=arm.link(j.child)
        point=transform_point(fk.link_transforms[j.child],link.com_local())
        accel=_payload_point_acceleration(fk,names[:i+1],point,v,a)
        add(point,link.mass_kg(DENSITY),accel)
        inertia=link_world_inertia(arm,fk,link,DENSITY)
        moments[1]-=inertia@alpha+np.cross(omega,inertia@omega)
    point=transform_point(fk.tool,com)
    add(point,payload,_payload_point_acceleration(fk,names,point,v,a))
    elbow=joints[index].name
    projected=-float(fk.joint_axes[elbow]@moments.sum(axis=0))
    forces,moments=forces@rot,moments@rot
    return dict(gravity_force_n=forces[0].tolist(),inertial_force_n=forces[1].tolist(),
                gravity_moment_nm=moments[0].tolist(),inertial_moment_nm=moments[1].tolist(),
                effective_force_n=forces.sum(axis=0).tolist(),effective_moment_nm=moments.sum(axis=0).tolist(),
                bending_nm=float(np.linalg.norm(moments.sum(axis=0)[1:])),
                inertial_bending_nm=float(np.linalg.norm(moments[1,1:])),projected_elbow_output_nm=projected)


def evaluate(arm,design,gravity,com):
    q=np.array([p["q_rad"] for p in design["waypoints"]])
    if not all(r["solved"] for r in design["waypoints"]):
        return dict(status="unassessed_ik",sites=0)
    payload=gravity["payload_kg"]
    if len(q)!=len(gravity["knots"]):
        raise ValueError("Frozen gravity and IK knot counts differ")
    max_force_error=max_moment_error=0.
    for i,(p,row) in enumerate(zip(q,gravity["knots"])):
        if row["index"]!=i or not row["solved"]:
            raise ValueError("Unmatched gravity reference knot")
        still=wrench(arm,p,np.zeros(arm.dof),np.zeros(arm.dof),payload,com)
        max_force_error=max(max_force_error,float(np.max(np.abs(np.subtract(still["effective_force_n"],row["root_force_local_n"])))))
        max_moment_error=max(max_moment_error,float(np.max(np.abs(np.subtract(still["effective_moment_nm"],row["root_moment_local_nm"])))))
    if max_force_error>1e-10 or max_moment_error>1e-10:
        raise ValueError("Static wrench differs from archived gravity load")
    peaks={}
    sites=0
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    for i,j,p,v,a in segment_samples(q,np.linspace(0.,2.,len(q)),8):
        row=wrench(arm,p,v,a,payload,com)
        pm,g,c=point_terms(arm,p,v,payload,com)
        tau=(inverse_dynamics(arm,p,v,a,DENSITY)+pm@a+g+c)[elbow]
        diff=abs(row["projected_elbow_output_nm"]-tau)
        if not np.isfinite(diff) or diff>TOL_NM:
            raise ValueError("Forearm root moment disagrees with independent loaded inverse dynamics")
        row.update(inverse_dynamics_elbow_nm=float(tau),projection_error_nm=float(diff),segment=i,subdivision=j,
                   side="right" if j==0 else "left" if j==8 else "interior",time_s=2*(i+j/8)/(len(q)-1))
        for key in ("bending_nm","inertial_bending_nm","projection_error_nm"):
            if key not in peaks or row[key]>peaks[key][key]:
                peaks[key]=row
        sites+=1
    return dict(status="verified",sites=sites,static_knots=len(q),max_static_force_error_n=max_force_error,
                max_static_moment_error_nm=max_moment_error,peaks=peaks)


def study():
    paths=load_paths((ROOT/"embodiment-fixture-ik-v1.json").read_bytes())
    gravity=frozen("embodiment-fixture-gravity-v1.json",GRAVITY_SHA256)
    if paths["split"]!="development" or gravity["split"]!="development" or gravity["ik_sha256"]!=IK_SHA256:
        raise ValueError("Expected matched development archives")
    arms={r:(c["design_sha256"],arm) for r,c,arm in frozen_arms()}
    cases=[]
    for cell in gravity["cases"]:
        if cell["task_id"] not in DEVELOPMENT_IDS:
            raise ValueError("Unexpected trajectory")
        path=next(t for t in paths["tasks"] if t["task_id"]==cell["task_id"])
        design=next(d for d in path["designs"] if d["role"]==cell["role"])
        sha,arm=arms[cell["role"]]
        if not cell["design_sha256"]==sha==design["design_sha256"] or cell["task_sha256"]!=path["task_sha256"]:
            raise ValueError("Mismatched source identity")
        cases.append(dict(**{k:v for k,v in cell.items() if k!="knots"},
                          **evaluate(arm,design,cell,gravity["payload_center_tool_m"])))
    return dict(schema="daedalus.fixture_wrench.v1",split="development",gravity_sha256=GRAVITY_SHA256,
                ik_sha256=IK_SHA256,density_kg_m3=DENSITY,payload_center_tool_m=gravity["payload_center_tool_m"],
                projection_atol_nm=TOL_NM,subdivisions_per_segment=8,cases=cases,
                scope="Effective gravity minus translational and angular inertia of the forearm and all distal bodies, "
                      "including point payload, in forearm root axes. Local X is torsional; Y/Z are bending. "
                      "Prescribed rigid Hermite motion; both internal knot accelerations sampled. No dynamic stress or deflection.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))

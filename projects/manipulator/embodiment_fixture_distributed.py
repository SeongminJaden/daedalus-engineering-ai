"""Prescribed-motion distributed body forces and rotary couples for a uniform hollow forearm."""
import json
import numpy as np

from core.assembly import forward_kinematics, gravity_vector, transform_point
from .drive_mount_gravity import _payload_point_acceleration
from .embodiment_fixture_stress import WRENCH_SHA256
from .embodiment_fixture_wrench import (DENSITY, DEVELOPMENT_IDS, IK_SHA256, ROOT, frozen, frozen_arms,
                                        load_paths, segment_samples, wrench)


def line_load(link,effective_at_root,omega,alpha):
    """Local affine body force f(x) and constant intrinsic rotary couple c per unit length."""
    properties=link.genome.section_properties()
    ex=np.array([1.,0.,0.])
    mass_per_m=DENSITY*properties.area_m2
    f0=mass_per_m*effective_at_root
    slope=-mass_per_m*(np.cross(alpha,ex)+np.cross(omega,np.cross(omega,ex)))
    # Inertia per axial metre of a hollow cross-sectional lamina, axes X (tube), Y, Z.
    inertia=DENSITY*np.array([properties.i_x_m4+properties.i_y_m4,properties.i_y_m4,properties.i_x_m4])
    couple=-(inertia*alpha+np.cross(omega,inertia*omega))
    length=link.length_m
    force=length*f0+length**2*slope/2
    moment=np.cross(ex,length**2*f0/2+length**3*slope/3)+length*couple
    return f0,slope,couple,force,moment


def loads(arm,q,v,a,payload,com):
    fk=forward_kinematics(arm,q)
    joints=arm.ordered_joints()
    names=[j.name for j in joints]
    forearm=arm.link("forearm")
    root_frame=fk.link_transforms[forearm.name]
    tip=transform_point(root_frame,[forearm.length_m,0.,0.])
    rot=root_frame[:3,:3]
    distal_force=np.zeros(3)
    distal_moment=np.zeros(3)
    omega,alpha=np.zeros(3),np.zeros(3)
    first=next(i for i,j in enumerate(joints) if j.child==forearm.name)
    for i,joint in enumerate(joints):
        axis=fk.joint_axes[joint.name]
        alpha+=a[i]*axis+v[i]*np.cross(omega,axis)
        omega+=v[i]*axis
        if i<first:
            continue
        link=arm.link(joint.child)
        frame=fk.link_transforms[link.name]
        axes=frame[:3,:3]
        origin=frame[:3,3]
        accel=_payload_point_acceleration(fk,names[:i+1],origin,v,a)
        f0,slope,couple,f,m=line_load(link,axes.T@(gravity_vector()-accel),axes.T@omega,axes.T@alpha)
        if i==first:
            own_f,own_m=f,m
            distribution=dict(force_at_root_n_m=f0.tolist(),force_gradient_n_m2=slope.tolist(),
                              intrinsic_couple_nm_per_m=couple.tolist(),integrated_rotary_couple_nm=(link.length_m*couple).tolist(),
                              own_force_n=f.tolist(),own_root_moment_nm=m.tolist())
        else:
            distal_force+=axes@f
            distal_moment+=axes@m+np.cross(origin-tip,axes@f)
    point=transform_point(fk.tool,com)
    payload_force=payload*(gravity_vector()-_payload_point_acceleration(fk,names,point,v,a))
    distal_force+=payload_force
    distal_moment+=np.cross(point-tip,payload_force)
    distal_f=rot.T@distal_force
    distal_m=rot.T@distal_moment
    force=own_f+distal_f
    moment=own_m+distal_m+np.cross([forearm.length_m,0.,0.],distal_f)
    return dict(**distribution,distal_force_n=distal_f.tolist(),distal_tip_moment_nm=distal_m.tolist(),
                total_root_force_n=force.tolist(),total_root_moment_nm=moment.tolist())


def case(arm,design,control,com):
    if control["status"]!="verified":
        return dict(status="unassessed",sites=0)
    q=np.array([r["q_rad"] for r in design["waypoints"]])
    max_f=max_m=0.
    peaks={}
    sites=0
    for i,j,p,v,a in segment_samples(q,np.linspace(0.,2.,len(q)),8):
        row=loads(arm,p,v,a,control["payload_kg"],com)
        previous=wrench(arm,p,v,a,control["payload_kg"],com)
        for witness in control["peaks"].values():
            if (witness["segment"],witness["subdivision"])==(i,j):
                if not all(np.allclose(previous[k],witness[k],atol=1e-12,rtol=0.)
                           for k in ("effective_force_n","effective_moment_nm")):
                    raise ValueError("Frozen wrench witness differs")
        df=np.max(np.abs(np.subtract(row["total_root_force_n"],previous["effective_force_n"])))
        dm=np.max(np.abs(np.subtract(row["total_root_moment_nm"],previous["effective_moment_nm"])))
        if not np.isfinite([df,dm]).all() or max(df,dm)>1e-10:
            raise ValueError("Distributed result differs from rigid-body wrench")
        max_f,max_m=max(df,max_f),max(dm,max_m)
        for k,x in (("rotary_couple_nm",row["integrated_rotary_couple_nm"]),
                    ("line_force_gradient_n_m2",row["force_gradient_n_m2"])):
            value=float(np.linalg.norm(x))
            if k not in peaks or value>peaks[k]["value"]:
                peaks[k]=dict(value=value,segment=i,subdivision=j,time_s=2*(i+j/8)/(len(q)-1),**row)
        sites+=1
    return dict(status="verified",sites=sites,max_force_difference_n=float(max_f),
                max_moment_difference_nm=float(max_m),peaks=peaks)


def study():
    control=frozen("embodiment-fixture-wrench-v1.json",WRENCH_SHA256)
    paths=load_paths((ROOT/"embodiment-fixture-ik-v1.json").read_bytes())
    if control["split"]!="development" or control["ik_sha256"]!=IK_SHA256:
        raise ValueError("Mismatched development wrench")
    arms={r:(c["design_sha256"],arm) for r,c,arm in frozen_arms()}
    cells=[]
    for r in control["cases"]:
        if r["task_id"] not in DEVELOPMENT_IDS:
            raise ValueError("Unexpected task")
        path=next(t for t in paths["tasks"] if t["task_sha256"]==r["task_sha256"] and t["task_id"]==r["task_id"])
        design=next(d for d in path["designs"] if d["role"]==r["role"])
        sha,arm=arms[r["role"]]
        if not sha==r["design_sha256"]==design["design_sha256"]:
            raise ValueError("Unmatched design")
        cells.append(dict(**{k:r[k] for k in ("task_id","task_sha256","design_sha256","role","payload_kg")},
                          **case(arm,design,r,control["payload_center_tool_m"])))
    return dict(schema="daedalus.fixture_distributed.v1",split="development",ik_sha256=IK_SHA256,
                wrench_sha256=WRENCH_SHA256,density_kg_m3=DENSITY,cases=cells,
                scope="Rigid acceleration field in each uniform hollow tube, local axis X along the span. "
                      "Effective gravity minus inertia. Affine centreline force and constant rotary couple "
                      "integrated analytically. Distal members and eccentric payload act at the forearm tip "
                      "as an equivalent wrench. No elastic deflection or vibration solved.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))

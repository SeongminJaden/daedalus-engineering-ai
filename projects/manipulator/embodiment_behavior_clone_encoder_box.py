"""Separate true configurations per wall inside common reported encoder boxes."""
import json
import math

import numpy as np
from scipy.optimize import linprog
from core.assembly import forward_kinematics, gravity_vector, joint_torques
from . import embodiment_behavior_clone_release_guarantee as shared

SOURCE=("embodiment-behavior-clone-release-guarantee-v1.json",
        "1b0cea2e3ec497b6b5ed34fd3c51c3d9b7322db7178329fe0968726c33010d77")


def derivative_bounds(arm,density,channels,max_mass,radius):
    """Absolute single-wall potential-Hessian row sums. No inter-wall cancellation."""
    paths={}
    out=np.zeros(len(channels))
    moving={joint.name for joint in arm.actuated_joints()}
    def add(path,local_length,mass):
        for ancestors,length in path[:-1]:
            accumulate(ancestors,length*mass)
        accumulate(path[-1][0],local_length*mass)
    def accumulate(ancestors,weighted_length):
        for axis,channel in enumerate(channels):
            if channel in ancestors:
                out[axis]+=np.linalg.norm(gravity_vector())*weighted_length*len(ancestors)
    for j in arm.ordered_joints():
        if j.name in moving and j.type.value!="revolute":
            raise ValueError("Only revolute arms supported")
        parent=paths.get(j.parent,[((),0.)])
        ancestors=parent[-1][0]
        paths[j.child]=parent[:-1]+[(ancestors,np.linalg.norm(j.origin_transform()[:3,3])),
                                    (ancestors+((j.name,) if j.name in moving else ()),0.)]
        link=arm.link(j.child)
        add(paths[j.child],np.linalg.norm(link.com_local()),link.mass_kg(density))
    tip=arm.tip_link()
    add(paths[tip.name],abs(tip.length_m+arm.tool_offset_m)+math.sqrt(3)*radius,max_mass)
    return out*(1+1e-12)+1e-12


def witness(arms,density,names,control,threshold):
    reported=np.array(control["q_rad"])
    joints=arms[0].actuated_joints()
    indices=[next(i for i,j in enumerate(joints) if j.name==n) for n in names]
    low=np.array([j.lower_limit for j in joints])
    high=np.array([j.upper_limit for j in joints])
    models=[]
    nominal=[]
    slopes=[]
    # Freeze the closest physical load from the exact-pose calculation.
    for arm,load in zip(arms,control["witnesses"],strict=True):
        mass=float(np.clip(load["mass_kg"],.2,.3))
        center=np.clip(load["center_tool_m"],-.1,.1)
        models.append(dict(mass_kg=mass,center_tool_m=center.tolist(),wall_mm=load["wall_mm"]))
        def predict(q):
            fk=forward_kinematics(arm,q)
            point=fk.tool_position()+fk.tool[:3,:3]@center
            return joint_torques(arm,q,density)[indices]-[
                fk.joint_axes[n]@np.cross(point-fk.joint_origins[n],mass*gravity_vector()) for n in names]
        nominal.append(np.array([predict(q) for q in reported]))
        slopes.append(np.array([np.column_stack([(predict(q+e*1e-5)-predict(q-e*1e-5))/2e-5
                                                for e in np.eye(len(q))]) for q in reported]))
    diff=(nominal[0]-nominal[1]).ravel()
    variables=2*reported.size
    coeff=np.zeros((len(diff),variables+1))
    for w in range(2):
        for k,q in enumerate(reported):
            col=w*reported.size+k*len(q)
            coeff[2*k:2*k+2,col:col+len(q)]=(1-2*w)*slopes[w][k]
    box=np.column_stack((np.eye(variables),-np.ones(variables)))
    neg=box.copy()
    neg[:,:-1]*=-1
    physical=list(zip((low-reported).ravel(),(high-reported).ravel()))*2
    # Use 95% of threshold in the local proposal. Accept only nonlinear replay.
    lp=linprog([0]*variables+[1],A_ub=np.vstack((coeff,-coeff,box,neg)),
               b_ub=np.r_[.95*threshold-diff,.95*threshold+diff,np.zeros(2*variables)],
               bounds=physical+[(0,None)])
    if not lp.success:
        raise ValueError(lp.message)
    predictions=[]
    for w,(arm,m) in enumerate(zip(arms,models,strict=True)):
        qmat=np.clip(reported+lp.x[:-1].reshape((2,*reported.shape))[w],low,high)
        m["true_angles_rad"]=qmat.tolist()
        pred=[]
        for q in qmat:
            fk=forward_kinematics(arm,q)
            p=fk.tool_position()+fk.tool[:3,:3]@m["center_tool_m"]
            pred.extend(joint_torques(arm,q,density)[indices]-[
                fk.joint_axes[n]@np.cross(p-fk.joint_origins[n],m["mass_kg"]*gravity_vector()) for n in names])
        m["torque_nm"]=pred
        predictions.append(pred)
    common=np.mean(predictions,axis=0)
    noise=float(np.max(abs(predictions-common)))
    if noise>threshold/2:
        raise ValueError("No independently replayed ambiguity")
    angle=max(np.max(abs(np.asarray(m["true_angles_rad"])-reported)) for m in models)
    return dict(models=models,reported_angles_rad=reported.tolist(),common_corrected_nm=common.tolist(),
                max_noise_nm=noise,witness_radius_deg=math.ceil(np.rad2deg(angle)*1e6)/1e6)


def study():
    fb=shared.uncertainty.angles.PAIR.envelope.fb
    controls=fb.dynamics.load(*SOURCE)
    exact=fb.dynamics.load(*shared.uncertainty.SOURCE)
    if controls["exact_release_sha256"]!=shared.uncertainty.SOURCE[1]:
        raise ValueError("Different release triples")
    access=shared.uncertainty.angles.PAIR.envelope.access
    arm=access.loaded.model.source.matched.inputs()[-2]
    arms=[access.tare.beam.section_arm(arm,(50,70,w)) for w in (2,3)]
    rho=access.loaded.model.source.DENSITY
    names=exact["channels"]
    rates=[derivative_bounds(a,rho,names,max(exact["mass_limits_kg"]),exact["per_axis_center_radius_m"]) for a in arms]
    cases={}
    for name,row in exact["actual"].items():
        weights=np.abs(np.array(row["projection_weights"]).reshape(-1,2))
        lip=float(np.sum(weights*(rates[0]+rates[1])))*(1+1e-12)+1e-12
        margin=row["margin_nm"]-1e-12
        safe=math.floor(math.degrees(margin/lip)*1e6)/1e6
        residual=margin-lip*math.radians(safe)
        if residual<=0 or safe<=0:
            raise ValueError("No positive guarantee")
        cases[name]=dict(exact_margin_nm=row["margin_nm"],shared_angle_control=controls["cases"][name],
            certified_radius_deg=safe,projected_rate_nm_per_rad=lip,remaining_margin_nm=residual,
            overlap=witness(arms,rho,names,row,2*exact["per_channel_error_nm"]))
    return fb.bc.seal(dict(schema="daedalus.bc_encoder_box.v1",shared_source_sha256=SOURCE[1],
        exact_release_sha256=shared.uncertainty.SOURCE[1],channels=names,mass_limits_kg=exact["mass_limits_kg"],
        per_axis_center_radius_m=exact["per_axis_center_radius_m"],reading_error_nm=exact["per_channel_error_nm"],
        rates_nm_per_rad_by_wall={n:r.tolist() for n,r in zip(("2mm","3mm"),rates)},cases=cases,
        scope="Each wall may posit its own true joint angles within a common reported encoder box at each pose. "
              "The guarantee sums independent arm derivative bounds from rotation-ancestor counts, gravity "
              "and all link and payload masses. No cancellation of common limb gravity is assumed. "
              "Witness proposals use local linearization; acceptance uses nonlinear torque replay. "
              "Mass and tool-frame center remain fixed per hypothesis. No measured encoder accuracy or global optimum."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))

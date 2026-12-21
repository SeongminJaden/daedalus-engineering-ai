"""First shared-start wall ambiguity with bounded payload mass and tool-frame CoM."""
import json
import numpy as np
from scipy.optimize import linprog
from core.assembly import forward_kinematics, gravity_vector, joint_torques, position_jacobian
from . import embodiment_behavior_clone_payload_uncertainty as previous

fb,access=previous.fb,previous.single.access
SOURCE="embodiment-behavior-clone-payload-uncertainty-v1.json"
SOURCE_SHA="dec456660bcd0136ac0721bb226c5dbe0e0a05b2dde60e3156869da74679f323"


MAX_RADIUS_M=.10


def solve(tare_difference,sensitivity,gradient,error,low,high):
    if not 0<low<=high or not np.isfinite([low,high,error]).all() or error<0:
        raise ValueError("Expected positive bounded masses and a nonnegative reading error")
    # t=1/(m2+m3), z=(m2-m3)*t, u=(m2*c2-m3*c3)*t.
    # Any |u_i|<=r is physically realized with c2=u and c3=-u.
    rows=[]; bounds=[]
    for b,s,g in zip(tare_difference,sensitivity,gradient,strict=True):
        for sign in (-1,1):
            rows.append([sign*b-2*error,sign*s,*(sign*g),0])
            bounds.append(0)
    for sign in (-1,1):
        rows.extend([[2*low,-sign,0,0,0,0],[-2*high,sign,0,0,0,0]])
        bounds.extend([1,-1])
    for axis in range(3):
        for sign in (-1,1):
            r=[0.,0.,0.,0.,0.,-1.]
            r[2+axis]=sign
            rows.append(r); bounds.append(0)
    result=linprog([0,0,0,0,0,1],A_ub=rows,b_ub=bounds,
                   bounds=[(1/(2*high),1/(2*low)),(None,None),*[(None,None)]*3,(0,MAX_RADIUS_M)],
                   options={"primal_feasibility_tolerance":1e-10,"dual_feasibility_tolerance":1e-10})
    if result.status==2:
        return None
    if not result.success:
        raise ValueError("No verified numerical solution: "+result.message)
    t,z=result.x[:2]
    return float(result.fun),[(1+z)/(2*t),(1-z)/(2*t)],result.x[2:5]


def study():
    src=fb.dynamics.load(SOURCE,SOURCE_SHA)
    parent=fb.dynamics.load(previous.SOURCE,src["source_sha256"])
    q=np.array(parent["q_rad"])
    err=parent["error_nm"]
    offset=np.array(parent["calibrated_offsets_nm"])
    arm=access.loaded.model.source.matched.inputs()[-2]
    arms=[access.tare.beam.section_arm(arm,(50,70,w)) for w in (2,3)]
    axes=[next(i for i,j in enumerate(arm.actuated_joints()) if j.name==n) for n in parent["channels"]]
    gravity=gravity_vector()
    density=access.loaded.model.source.DENSITY
    tares=[joint_torques(a,q,density)[axes] for a in arms]
    fk=forward_kinematics(arm,q)
    center=fk.tool_position()
    rotation=fk.tool[:3,:3]
    def sensitivity(local):
        p=center+rotation@local
        return -(position_jacobian(arm,q,point_world=p).T@gravity)[axes]
    s=sensitivity(np.zeros(3))
    gradient=np.column_stack([sensitivity(direction)-s for direction in np.eye(3)])
    if not np.allclose(s,src["sensitivity_nm_per_kg"],atol=1e-13,rtol=0):
        raise ValueError("Changed starting posture")
    cases=[]
    for low,high in ((.25,.25),(.225,.275),(.20,.30)):
        diff=tares[0]-tares[1]
        solution=solve(diff,s,gradient,err,low,high)
        if solution is None:
            # Shoulder minus elbow cancels the common distal-load moment for parallel axes.
            # Keep finite-precision row differences explicitly in the conservative bound.
            margin=(abs(diff[0]-diff[1])-abs(s[0]-s[1])*(high-low)
                    -2*high*MAX_RADIUS_M*np.sum(abs(gradient[0]-gradient[1]))-4*err)
            if margin<=1e-12:
                raise ValueError("Infeasible LP without independent separation certificate")
            cases.append(dict(mass_limits_kg=[low,high],first_ambiguous_box_half_width_m=None,
                certified_half_width_m=MAX_RADIUS_M,differential_torque_separation_margin_nm=float(margin),
                decision="separated"))
            continue
        radius,masses,u=solution
        torques=[]
        witnesses=[]
        for a,t,m,c in zip(arms,tares,masses,(u,-u),strict=True):
            # Independent direct moment of the actual weight about each joint axis.
            physical=forward_kinematics(a,q)
            point=physical.tool_position()+physical.tool[:3,:3]@c
            moment=[-physical.joint_axes[j.name]@np.cross(point-physical.joint_origins[j.name],m*gravity)
                    for j in a.actuated_joints()]
            torque=t+np.array(moment)[axes]
            if not np.allclose(torque,t+m*sensitivity(c),atol=1e-12,rtol=0):
                raise ValueError("Inconsistent witness gravity")
            torques.append(torque)
            witnesses.append(dict(mass_kg=float(m),load_center_tool_m=c.tolist(),physical_torque_nm=torque.tolist()))
        raw=(torques[0]+torques[1])/2+offset
        for w,t in zip(witnesses,torques):
            noise=raw-offset-t
            if max(abs(noise))>err+1e-12:
                raise ValueError("Witness exceeds channel error")
            w["sensor_error_nm"]=noise.tolist()
        cases.append(dict(mass_limits_kg=[low,high],first_ambiguous_box_half_width_m=radius,
                          witness_by_wall=dict(zip(("2mm","3mm"),witnesses)),common_raw_nm=raw.tolist(),
                          decision="ambiguous"))
    return fb.bc.seal(dict(schema="daedalus.bc_load_envelope.v1",source_sha256=SOURCE_SHA,
        q_rad=q.tolist(),channels=parent["channels"],per_reading_error_nm=err,cases=cases,
        unknown_offsets_decision="abstain",scope="Tool-frame center lies in a closed axis-aligned cube about TCP. "
        "Competing wall models may posit different masses and centers; one physical mass and center per wall "
        "must explain both channels. The normalized LP minimizes cube half-width using calibrated offsets. "
        "Known 250 g, 225 to 275 g and 200 to 300 g bands. Search capped at 100 mm per axis. Direct gravity-moment replay checks each boundary "
        "witness; numerical optimization accuracy only. No hardware fit, contact, strength or sensor validation."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))

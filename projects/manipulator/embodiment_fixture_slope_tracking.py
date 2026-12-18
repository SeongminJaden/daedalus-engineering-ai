"""Paired rigid-plant transfer on the first development panel and the frozen candidate."""
import json
from collections import deque
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.interpolate import CubicHermiteSpline

from core.assembly import forward_kinematics, geometric_jacobian
from physics.dynamics.equations import inverse_dynamics, mass_matrix
from .embodiment_fixture_load import load_spec
from .embodiment_fixture_oracle import score_transfer
from .embodiment_fixture_replay import inputs, score as score_with_hold
from .embodiment_fixture_slopes import FEEDFORWARD_SHA, task_twist
from .embodiment_fixture_wrench import DENSITY, ROOT, frozen
from .embodiment_forward import point_terms
from .embodiment_path import waypoints
from .embodiment_path_replay import rk4_step
from .embodiment_predictor import predict

TORQUE_SHA = "dd39e45549e606a0a384bd16943ff75ed35ac3c5beeeac5677360668a202a2a8"
TASK = "panel_rows-01"
ROLE = "candidate"


def nominal_cell(cells, mass, *, role=ROLE,task_id=TASK):
    selected=[c for c in cells if (c["task_id"],c["role"],c["payload_kg"])==(task_id,role,mass)]
    if len(selected)!=1 or selected[0]["status"]!="evaluated":
        raise ValueError("Expected one assessed nominal command case")
    return selected[0]


def simulate(arm,spline,spec,*,plant_payload_kg=None,early_fit=None,include_hold=False,hold_fit=None,plant_sample=None):
    mass=spec["evaluator_only"]["physical_payload_kg"] if plant_payload_kg is None else plant_payload_kg
    if not np.isfinite(mass) or mass<0:
        raise ValueError("Expected a finite nonnegative plant payload")
    ctrl=spec["controller"]
    dt=1/ctrl["hz"]
    substeps=ctrl["plant_rk4_hz"]//ctrl["hz"]
    limits=np.array(spec["qualification"]["output_limits_nm"])
    com=ctrl["known_payload_center_tool_m"]
    def terms(q,v,mass):
        inertia,gravity,bias=point_terms(arm,q,v,mass,com)
        return (mass_matrix(arm,q,DENSITY)+inertia,
                inverse_dynamics(arm,q,v,np.zeros(arm.dof),DENSITY)+gravity+bias)
    model_mass=ctrl["nominal_payload_kg"]
    def nominal(q,v):
        return terms(q,v,model_mass)

    q=spline(0.)
    v=np.zeros_like(q)
    fit=None
    if early_fit is not None:
        intervals,estimator=early_fit
        if type(intervals) is not int or intervals<1 or not callable(estimator):
            raise ValueError("An early fit requires positive completed intervals and an estimator")
        evidence=[dict(start_s=0.,end_s=0.,q_rad=q.tolist(),qd_rad_s=v.tolist(),applied_nm=None)]
        fit=dict(status="update_not_reached",mass_kg=None)
    sensed=(q.copy(),v.copy())
    last=None
    trace=[]
    peak=np.zeros_like(q)
    clips=np.zeros(arm.dof,dtype=int)
    tracking=[]
    status="completed"
    duration=spec["reference"]["transfer_s"]
    transfer_updates=round(duration/dt)
    hold_updates=round(spec["reference"]["hold_s"]/dt) if include_hold else 0
    if hold_fit is not None:
        if not include_hold or not callable(hold_fit) or transfer_updates<50:
            raise ValueError("A hold fit requires a hold and a completed delayed observation window")
        delayed_window=deque(maxlen=49)
        second_fit=dict(status="hold_not_reached",mass_kg=None)
    for i in range(transfer_updates+hold_updates):
        if hold_fit is not None and i==transfer_updates:
            second_fit=hold_fit(arm,list(delayed_window))
            if second_fit["mass_kg"] is not None:
                if not np.isfinite(second_fit["mass_kg"]) or second_fit["mass_kg"]<0:
                    raise ValueError("Invalid hold-onset fitted payload")
                model_mass=second_fit["mass_kg"]
        if early_fit is not None and i==intervals+1:
            fit=estimator(arm,evidence)
            if fit["mass_kg"] is not None:
                if not np.isfinite(fit["mass_kg"]) or fit["mass_kg"]<0:
                    raise ValueError("Invalid fitted payload mass")
                model_mass=fit["mass_kg"]
        if i<transfer_updates:
            goal,goal_v,goal_a=(spline(i*dt,nu=order) for order in range(3))
        else:
            goal,goal_v,goal_a=spline(duration),np.zeros_like(q),np.zeros_like(q)
        sq,sv=sensed if last is None else predict(*sensed,last,dt,nominal)
        sensed=q.copy(),v.copy()
        inertia,bias=nominal(sq,sv)
        request=inertia@(goal_a+ctrl["gain_kp"]*(goal-sq)+ctrl["gain_kd"]*(goal_v-sv))+bias
        last=np.clip(request,-limits,limits)
        clips+=last!=request
        peak=np.maximum(peak,np.abs(request))
        def acceleration(p,velocity):
            m,b=terms(p,velocity,mass)
            return np.linalg.solve(m,last-b)
        for sub in range(substeps):
            initial_acceleration=acceleration(q,v)
            if plant_sample is not None:
                plant_sample(i,sub,q.copy(),v.copy(),initial_acceleration.copy(),last.copy())
            q,v=rk4_step(q,v,dt/substeps,initial_acceleration,acceleration)
            if not arm.within_limits(q,tol=0.):
                status="sampled_joint_travel_violation"
                break
        trace.append(dict(update=i,plant_steps=sub+1,q_rad=q.tolist()))
        if include_hold:
            trace[-1]["qd_rad_s"]=v.tolist()
        if status!="completed":
            break
        if hold_fit is not None and i<transfer_updates-1:
            delayed_window.append(dict(start_s=i*dt,end_s=(i+1)*dt,q_rad=q.tolist(),qd_rad_s=v.tolist(),applied_nm=last.tolist()))
        if early_fit is not None and i<intervals:
            evidence.append(dict(start_s=i*dt,end_s=(i+1)*dt,q_rad=q.tolist(),qd_rad_s=v.tolist(),applied_nm=last.tolist()))
        if (i+1)%2==0 and i<transfer_updates:
            ref=spline((i+1)*dt)
            tracking.append(float(np.linalg.norm(forward_kinematics(arm,q).tool_position()-
                                                 forward_kinematics(arm,ref).tool_position())))
    return dict(**({"hold_fit":second_fit} if hold_fit is not None else {}),**({"fit":fit} if early_fit is not None else {}),status=status,control_trace=trace,clip_counts=clips.tolist(),peak_requested_nm=peak.tolist(),
                rigid_command_tracking_rms_m=float(np.sqrt(np.mean(np.square([0.,*tracking])))))


def case(mode,*,plant_payload_kg=None,early_fit=None,role=ROLE,task_id=TASK,include_hold=False,hold_fit=None,plant_sample=None):
    spec=load_spec((ROOT/"embodiment-task-family-v1.json").read_bytes())
    arm,task,design=inputs(role,task_id)
    nominal=spec["controller"]["nominal_payload_kg"]
    feed=nominal_cell(frozen("embodiment-fixture-feedforward-v1.json",FEEDFORWARD_SHA)["cases"],nominal,role=role,task_id=task_id)
    torque=nominal_cell(frozen("embodiment-fixture-slope-load-v1.json",TORQUE_SHA)["cases"],nominal,role=role,task_id=task_id)
    for cell in (feed,torque):
        if (cell["task_sha256"],cell["design_sha256"])!=(task["task_sha256"],design["design_sha256"]):
            raise ValueError("Unexpected task or design")
    q=np.array([r["q_rad"] for r in feed["command_ik"]])
    duration=spec["reference"]["transfer_s"]
    times=np.linspace(0.,duration,len(q))
    ends=waypoints(*[(k,task[k]["position_m"],task[k]["extrinsic_xyz_deg"]) for k in ("start","finish")],1)
    if mode=="finite_difference":
        rates=np.gradient(q,times,axis=0)
        rates[[0,-1]]=0.
    elif mode=="task_jacobian":
        rates=[np.linalg.solve(geometric_jacobian(arm,p),task_twist(*ends,t/duration,duration)) for p,t in zip(q,times)]
    else:
        raise ValueError("Unknown slope choice")
    spline=CubicHermiteSpline(times,q,rates)
    for witness in torque[mode]["internal_knots"]:
        k=witness["knot"]
        left=6*spline.c[0,k-1]*(times[k]-times[k-1])+2*spline.c[1,k-1]
        if not np.allclose(spline(times[k],nu=2)-left,witness["acceleration_jump_rad_s2"],atol=1e-12,rtol=0):
            raise ValueError("Frozen acceleration jump mismatch")
    run=simulate(arm,spline,spec,plant_payload_kg=plant_payload_kg,early_fit=early_fit,include_hold=include_hold,hold_fit=hold_fit,plant_sample=plant_sample)
    scorer=score_with_hold if include_hold else score_transfer
    score=scorer(arm,task,dict(waypoints=feed["command_ik"]),run)
    trace=run.pop("control_trace")
    return dict(mode=mode,task_sha256=task["task_sha256"],design_sha256=design["design_sha256"],
                updates=len(trace),**run,**score)


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=list(pool.map(case,("finite_difference","task_jacobian")))
    return dict(schema="daedalus.fixture_slope_tracking.v1",split="development",task_id=TASK,role=ROLE,
                feedforward_sha256=FEEDFORWARD_SHA,torque_sha256=TORQUE_SHA,command_model_payload_kg=.5,
                controller_predictor_payload_kg=.5,physical_plant_payload_kg=.55,control_hz=96,plant_rk4_hz=192,
                predictor_rk4_hz=96,delay_updates=1,score_hz=48,cases=cases,
                scope="One preselected matched transfer lasting two seconds. Original Cartesian targets scored on "
                      "rigid FK. Static bending enters only the frozen known-nominal-mass commands. Actual plant "
                      "is rigid. No hold, estimator update, contact or elastic tracking measurement.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))

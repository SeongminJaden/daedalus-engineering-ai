"""Frozen-geometry adaptive controller on alternate rigid plant forearm sections."""
from collections import deque
from concurrent.futures import ProcessPoolExecutor
import json
import numpy as np

from . import embodiment_fixture_slope_tracking as ref
from .embodiment_fixture_refit_blend import INTERVALS, estimate_delayed, blend, hold_fit
from .embodiment_fixture_live_phase import fit_shifted
from .embodiment_fixture_selection_audit import MATRIX_SHA
from .embodiment_fixture_section_screen import section_arm, SECTIONS
from .embodiment_fixture_tracked_load import CELL

DRIVE_SHA="6ce0de5e6cd129f24a03a43e6918ecb18a01759b062fcae1626daa1f2ba1a4c2"


def terms(arm,q,v,mass,com):
    inertia,gravity,bias=ref.point_terms(arm,q,v,mass,com)
    return (ref.mass_matrix(arm,q,ref.DENSITY)+inertia,
            ref.inverse_dynamics(arm,q,v,np.zeros(arm.dof),ref.DENSITY)+gravity+bias)


def ramp_mass(prior_mass, target_mass, tick, duration, fractions=None):
    """Adopt the first estimate over completed fractions of the scheduled controller updates."""
    if tick == duration:
        return target_mass
    if fractions is not None:
        return prior_mass + (target_mass-prior_mass)*fractions[tick-1]
    return prior_mass + (target_mass-prior_mass)*tick/duration


def trial(dims, *, prefix_updates=None, predictor_uses_plant=False, torque_uses_plant=False, estimator_uses_plant=False, plant_sample=None, task_id=CELL[0], hold_mass_override_kg=None, retain_early_mass=False, velocity_phase=0., three_quarter_early=False, early_ramp_updates=1, controller_dims=None, adoption_fractions=None, estimator_matches_physical=False, torque_matches_physical=False, predictor_matches_physical=False, command_input=None):
    if hold_mass_override_kg is not None and not (np.isfinite(hold_mass_override_kg) and hold_mass_override_kg>=0):
        raise ValueError("Invalid hold mass override")
    if three_quarter_early and (retain_early_mass or hold_mass_override_kg is not None):
        raise ValueError("Incompatible hold rules")
    if velocity_phase not in (0.,.5):
        raise ValueError('Unsupported velocity origin')
    if type(early_ramp_updates) is not int or not 1 <= early_ramp_updates <= 96:
        raise ValueError("Early ramp must span 1 to 96 updates")
    if adoption_fractions is not None:
        if (len(adoption_fractions)!=early_ramp_updates or adoption_fractions[-1]!=1. or
                not all(np.isfinite(b) and a<b<=1. for a,b in zip((0.,*adoption_fractions[:-1]),adoption_fractions))):
            raise ValueError("Expected strictly increasing cumulative adoption fractions ending at one")
    role=CELL[1]
    spec=ref.load_spec((ref.ROOT/"embodiment-task-family-v1.json").read_bytes())
    if command_input is None:
        model,task,design=ref.inputs(role,task_id)
    else:
        model,task,design=command_input["model"],command_input["task"],command_input["design"]
        if task["task_id"] != task_id:
            raise ValueError("Command task mismatch")
    plant=section_arm(model,dims)
    control_section=plant if controller_dims is None else section_arm(model,controller_dims)
    predictor_model=control_section if predictor_uses_plant else model
    if predictor_matches_physical:
        predictor_model=plant
    torque_model=control_section if torque_uses_plant else model
    if torque_matches_physical:
        torque_model=plant
    estimator_model=control_section if estimator_uses_plant else model
    if estimator_matches_physical:
        estimator_model=plant
    if command_input is not None and "fixed_torque_wall_mm" in command_input:
        torque_model=section_arm(model,(*dims[:2],command_input["fixed_torque_wall_mm"]))
        expected=command_input["expected_model_walls_m"]
        actual=[m.link("forearm").genome.section.wall_thickness_m for m in
                (plant,torque_model,predictor_model,estimator_model)]
        if actual != expected:
            raise ValueError("Plant, torque, predictor or estimator wall differs from registered contrast")
    ctrl=spec["controller"]
    com=ctrl["known_payload_center_tool_m"]
    nominal_mass=ctrl["nominal_payload_kg"]
    physical_mass=spec["evaluator_only"]["physical_payload_kg"]
    if command_input is None:
        feed=ref.nominal_cell(ref.frozen("embodiment-fixture-feedforward-v1.json",ref.FEEDFORWARD_SHA)["cases"],
                              nominal_mass,role=role,task_id=task_id)
    else:
        feed=command_input["feed"]
    if (feed["design_sha256"],feed["task_sha256"])!=(design["design_sha256"],task["task_sha256"]):
        raise ValueError("Frozen command identity mismatch")
    duration=spec["reference"]["transfer_s"]
    if command_input is not None:
        duration=command_input.get("transfer_s",duration)
    knots=np.array([r["q_rad"] for r in feed["command_ik"]])
    times=np.linspace(0.,duration,len(knots))
    ends=ref.waypoints(*[(k,task[k]["position_m"],task[k]["extrinsic_xyz_deg"]) for k in ("start","finish")],1)
    rates=[np.linalg.solve(ref.geometric_jacobian(model,p),ref.task_twist(*ends,t/duration,duration)) for p,t in zip(knots,times)]
    if command_input is not None:
        locked=command_input["command"]
        if not np.array_equal(locked["times_s"],times) or not np.allclose(locked["rates_rad_s"],rates,rtol=0.,atol=1e-13):
            raise ValueError("Frozen command timing or slopes differ from runner")
        rates=locked["rates_rad_s"]
    spline=ref.CubicHermiteSpline(times,knots,rates)
    q=spline(0.)
    v=np.zeros_like(q)
    dt=1/ctrl["hz"]
    substeps=ctrl["plant_rk4_hz"]//ctrl["hz"]
    transfer=round(duration/dt)
    limits=np.array(spec["qualification"]["output_limits_nm"])
    window=deque(maxlen=49)
    early=[dict(start_s=0.,end_s=0.,q_rad=q.tolist(),qd_rad_s=v.tolist(),applied_nm=None)]
    sensed=(q.copy(),v.copy())
    last=None
    trace=[]
    clips=np.zeros(model.dof,dtype=int)
    peak=np.zeros(model.dof)
    tracking=[]
    first=second=None
    status="completed"
    steps=transfer+round(spec["reference"]["hold_s"]/dt)
    if prefix_updates is not None and not (type(prefix_updates) is int and 0<prefix_updates<steps):
        raise ValueError("Invalid prefix length")
    violation=None
    torque_addition = command_input.get("torque_addition") if command_input is not None else None
    plant_addition = command_input.get("plant_addition") if command_input is not None else None
    for i in range(steps if prefix_updates is None else prefix_updates):
        if i==INTERVALS+1:
            custom_fit = command_input.get("early_payload_fit") if command_input is not None else None
            first=custom_fit(estimator_model,early,velocity_phase) if custom_fit is not None else (estimate_delayed if velocity_phase==0. else fit_shifted)(estimator_model,early)
        ramp_tick=i-INTERVALS
        if 1 <= ramp_tick <= early_ramp_updates and first["mass_kg"] is not None:
            target_mass=first["mass_kg"]
            prior_mass=ctrl["nominal_payload_kg"]
            nominal_mass=ramp_mass(prior_mass,target_mass,ramp_tick,early_ramp_updates,adoption_fractions)
        if i==transfer:
            second=(dict(status="retained_early",mass_kg=first["mass_kg"]) if retain_early_mass
                    else blend(first,hold_fit(estimator_model,list(window),velocity_phase=velocity_phase)))
            if three_quarter_early and second["mass_kg"] is not None:
                second=dict(status="three_quarter_early",mass_kg=.75*first["mass_kg"]+.25*second["late_fit"]["mass_kg"],
                            late_fit=second["late_fit"])
            if second["mass_kg"] is not None:
                nominal_mass=second["mass_kg"]
            if hold_mass_override_kg is not None:
                nominal_mass=hold_mass_override_kg
        goal,gv,ga=((spline(i*dt,nu=o) for o in range(3)) if i<transfer else
                    (spline(duration),np.zeros_like(q),np.zeros_like(q)))
        def nominal(p,vel):
            return terms(predictor_model,p,vel,nominal_mass,com)
        sq,sv=sensed if last is None else ref.predict(*sensed,last,dt,nominal)
        sensed=q.copy(),v.copy()
        m,b=terms(torque_model,sq,sv,nominal_mass,com)
        if torque_addition is not None:
            extra_m, extra_b = torque_addition(torque_model,sq,sv)
            m,b = m+extra_m,b+extra_b
        request=m@(ga+ctrl["gain_kp"]*(goal-sq)+ctrl["gain_kd"]*(gv-sv))+b
        last=np.clip(request,-limits,limits)
        peak=np.maximum(peak,np.abs(request))
        clips+=last!=request
        def acceleration(p,vel):
            m,b=terms(plant,p,vel,physical_mass,com)
            if plant_addition is not None:
                extra_m, extra_b = plant_addition(plant, p, vel)
                m, b = m + extra_m, b + extra_b
            return np.linalg.solve(m,last-b)
        for sub in range(substeps):
            previous=q
            initial_acceleration=acceleration(q,v)
            if plant_sample is not None:
                plant_sample(i,sub,q.copy(),v.copy(),initial_acceleration.copy(),last.copy())
            q,v=ref.rk4_step(q,v,dt/substeps,initial_acceleration,acceleration)
            if not plant.within_limits(q,tol=0.):
                if prefix_updates is not None:
                    tick=i*substeps+sub+1
                    violation=dict(plant_tick=tick,time_s=tick*dt/substeps,previous_time_s=(tick-1)*dt/substeps,
                                   previous_q_rad=previous.tolist(),q_rad=q.tolist(),joints=[])
                    for item in plant.limit_violations(q,tol=0.):
                        lower=item.lower_limit is not None and item.value<item.lower_limit
                        limit=item.lower_limit if lower else item.upper_limit
                        violation["joints"].append(dict(name=item.joint,side="lower" if lower else "upper",
                                                        value_rad=item.value,limit_rad=limit,signed_excess_rad=item.value-limit))
                status="sampled_joint_travel_violation"
                break
        trace.append(dict(update=i,plant_steps=sub+1,q_rad=q.tolist(),qd_rad_s=v.tolist()))
        if status!="completed":
            break
        row=dict(start_s=i*dt,end_s=(i+1)*dt,q_rad=q.tolist(),qd_rad_s=v.tolist(),applied_nm=last.tolist())
        if i<transfer-1:
            window.append(row)
        if i<INTERVALS:
            early.append(row)
        if (i+1)%2==0 and i<transfer:
            tracking.append(float(np.linalg.norm(ref.forward_kinematics(plant,q).tool_position()-
                                                 ref.forward_kinematics(model,spline((i+1)*dt)).tool_position())))
    if command_input is not None and command_input.get("observe_final_pose") is not None:
        command_input["observe_final_pose"](sum(r["plant_steps"] for r in trace), q.tolist())
    run=dict(status=status,control_trace=trace)
    score=ref.score_with_hold(plant,task,dict(waypoints=feed["command_ik"]),run,**({"transfer_s":duration} if duration!=2 else {}))
    extra={} if prefix_updates is None else dict(first_violation=violation,observations=score["transfer_samples"],
                   last_scored_time_s=(score["transfer_samples"]-1)/48,joint_names=[j.name for j in plant.actuated_joints()])
    return dict(**extra,width_height_wall_mm=list(dims),fit=first,hold_fit=second,status=status,updates=len(trace),
                clip_counts=clips.tolist(),peak_requested_nm=peak.tolist(),
                rigid_command_tracking_rms_m=float(np.sqrt(np.mean(np.square([0.,*tracking])))),
                **{k:score[k] for k in ["criterion","transfer_position_rms_m","transfer_orientation_rms_rad",
                                        *(("at_2s","at_4s") if duration==2 else ("transfer_end","hold_end"))]})


def study():
    archive=ref.frozen("embodiment-fixture-blend-matrix-v1.json",MATRIX_SHA)
    baseline,=(r["blended"] for r in archive["cases"] if (r["task_id"],r["role"],r["velocity_phase"])==CELL)
    drives=ref.frozen("embodiment-fixture-section-drive-v1.json",DRIVE_SHA)
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=list(pool.map(trial,(SECTIONS[0],SECTIONS[-1])))
    if any(v!=baseline[k] for k,v in cases[0].items() if k!="width_height_wall_mm"):
        raise ValueError("Reference replay differs from archive")
    return dict(schema="daedalus.fixture_section_tracking.v1",source_sha256=MATRIX_SHA,drive_source_sha256=DRIVE_SHA,
                controller_section_mm=SECTIONS[0],controller_design_sha256=baseline["design_sha256"],
                task_sha256=baseline["task_sha256"],task_id=CELL[0],payload_kg=drives["payload_kg"],
                reference_metrics_verified=True,cases=cases,scope="Reference and heaviest section only. "
                "Same feedforward, reference geometry, delayed predictor, mass estimator, feedback, torque limits "
                "and clock rates. Only physical rigid plant section changes. Payload adaptation remains active. "
                "No structural flexibility, physical hardware qualification or reserved task.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))

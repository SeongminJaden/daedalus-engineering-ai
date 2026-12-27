"""Fixed-clock TCP feedback experiment for a scaled relative-position sensor."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from core.assembly.kinematics import position_jacobian
from . import embodiment_drive_calibrated_encoder as prior

enc=prior.enc
io=enc.io
plant=enc.route.drain.loaded.timed.prior.mass_plant
DAMPING=.01  # m/rad, same for every case; finite response near singular postures.
MODES=("clean","uncorrected","corrected")


def sensor_tcp(origin,true_tcp,sensor,mode,*,noise_local_m=None):
    if mode not in MODES:
        raise ValueError("Unknown observation mode")
    rot=sensor["rotation"]
    local=rot.T@(true_tcp-origin)
    if mode!="clean":
        local=sensor["scale"]*local
    if noise_local_m is not None:
        noise=np.asarray(noise_local_m,dtype=float)
        if noise.shape!=(3,) or not np.isfinite(noise).all():
            raise ValueError("Expected a finite local XYZ noise vector in meters")
        local=local+noise
    if mode=="corrected":
        local=sensor["coeff"]*local
    return origin+rot@local


def feedback_error(posture_error,tcp_error,jac):
    # e = J# e_tcp + (I-J#J) e_joint, with damped translational pseudoinverse.
    residual=tcp_error-jac@posture_error
    return posture_error+jac.T@np.linalg.solve(jac@jac.T+DAMPING**2*np.eye(3),residual)


def movement(arm, measure, state, target, goal, inertia, protocol, sensor, mode, *, noise_local_m=None, mean_two_tcp_errors=False):
    ticks,mass=64,.100
    if noise_local_m is not None:
        noise_local_m=np.asarray(noise_local_m,dtype=float)
        if noise_local_m.shape!=(ticks,3) or not np.isfinite(noise_local_m).all():
            raise ValueError("Expected one finite local XYZ noise vector per controller tick")
    origin=forward_kinematics(arm,state["q_rad"]).tool_position()
    limits = protocol["limits"]
    shoulder, = [i for i,j in enumerate(arm.actuated_joints()) if j.name == "j2_shoulder"]
    elbow, = [i for i,j in enumerate(arm.actuated_joints()) if j.child == "forearm"]
    solve = plant.payload.plant(shoulder,inertia,mass)
    beam = plant.loaded.replay.SCHEDULE.parent.beam.beam
    section = beam.section(arm)
    knots = [state["reference_q_rad"],target]
    q,v = map(np.array,(state["q_rad"],state["qd_rad_s"]))
    rows, samples, stocks = [], [], []
    previous = stop = None
    previous_tcp_error = None
    for tick in range(ticks+1):
        ref, speed, acc = plant.loaded.reference(knots,[ticks],tick)
        row = dict(tick=tick,time_s=tick/32,q_rad=q.tolist(),qd_rad_s=v.tolist(),
                   reference_q_rad=ref.tolist(),error_m=math.dist(forward_kinematics(arm,q).tool_position(),goal),command=None)
        rows.append(row)
        stocks.append(measure(row))
        applied = None
        if tick < ticks:
            tcp=forward_kinematics(arm,q).tool_position()
            measured=sensor_tcp(origin,tcp,sensor,mode,noise_local_m=None if noise_local_m is None else noise_local_m[tick])
            tcp_ref=forward_kinematics(arm,ref).tool_position()
            jac=position_jacobian(arm,q)
            tcp_error=tcp_ref-measured
            raw_error=tcp_error
            if mean_two_tcp_errors and previous_tcp_error is not None:
                tcp_error=(tcp_error+previous_tcp_error)/2
            if mean_two_tcp_errors:
                previous_tcp_error=raw_error
            e=feedback_error(ref-q,tcp_error,jac)
            accel = acc + 36*e + 12*(speed-v)
            rigid = plant.loaded.payload.torque(arm,q,v,accel,mass)
            request = plant.payload.controller.compensate(rigid,accel,shoulder,inertia)
            row["observation"]=dict(measured_tcp_m=measured.tolist(),true_tcp_m=tcp.tolist(),reference_tcp_m=tcp_ref.tolist(),
                position_feedback_rad=e.tolist(),sensor_error_m=float(np.linalg.norm(measured-tcp)))
            if mean_two_tcp_errors:
                row["observation"]["filtered_tcp_error_m"]=tcp_error.tolist()
            cap = limits["torque_cap_nm"]
            applied = np.clip(request,-cap,cap)
            row["command"] = dict(requested_nm=request.tolist(),applied_nm=applied.tolist(),
                                  clipped_joints=np.flatnonzero(request!=applied).tolist())
        for side,tau in (("incoming",previous),("outgoing",applied)):
            if tau is not None:
                b = beam.response(arm,section,(q,v,solve(arm,q,v,tau,2700.)),mass,tau,elbow)
                samples.append(dict(tick=tick,side=side,stress_pa=b["peak_stress_pa"],displacement_m=b["tip_displacement_m"]))
        if applied is None:
            break
        for sub in range(8):
            q,v = plant.loaded.replay.SCHEDULE.servo.midpoint_step(arm,q,v,applied,1/256,plant_acceleration=solve)
            if not np.isfinite([q,v]).all() or not arm.within_limits(q,tol=0.):
                stop = dict(tick=tick,substep=sub+1,reason="nonfinite_or_travel",q_rad=q.tolist(),qd_rad_s=v.tolist())
                break
        if stop:
            break
        previous = applied
    complete = stop is None and rows[-1]["tick"] == ticks
    joint_error = max(abs(q-np.array(target))) if complete else None
    terminal_speed = max(abs(v)) if complete else None
    commands = [r["command"] for r in rows if r["command"]]
    clips = sum(bool(c["clipped_joints"]) for c in commands)
    peaks = {k:max(s[k] for s in samples) for k in ("stress_pa","displacement_m")}
    checks = dict(completed=complete,unclipped=clips==0,
                  stock=all(len(s["pairs"])==10 and all(p["status"]=="positive_gap" for p in s["pairs"]) for s in stocks),
                  stress_pa=peaks["stress_pa"]<=limits["stress_limit_pa"],displacement_m=peaks["displacement_m"]<=limits["displacement_limit_m"],
                  tracking=complete and rows[-1]["error_m"]<=limits["goal_limit_m"],
                  terminal_joint=bool(complete and joint_error<=protocol["joint_endpoint_limit_rad"]),
                  terminal_speed=bool(complete and terminal_speed<=protocol["terminal_speed_limit_rad_s"]))
    return dict(ticks=ticks,source_reference_sha256=io.digest([dict(time_s=r["time_s"],reference_q_rad=r["reference_q_rad"]) for r in rows]),
                checks=checks,stop=stop,clipped_commands=clips,peak_requested_nm=max(max(map(abs,c["requested_nm"])) for c in commands),
                **peaks,min_gap_mm=min(p["distance_mm"] for s in stocks for p in s["pairs"]),joint_error_rad=joint_error,
                terminal_speed_rad_s=terminal_speed,trace=rows,trace_sha256=io.digest(rows),stock_sha256=io.digest(stocks),beam=samples)


def report():
    src,dowel=enc.cam.seq.prior.replay.source,enc.cam.seq.prior.static.dowel
    refs=(prior.transfer.AK70,prior.CAL,src.NOMINAL,src.parent.PREP)
    control,calibration,donor,prep=map(io.pinned,refs)
    state=prior.transfer.release(control)
    p=control["plan"]
    frozen=calibration["models"]["sensor_scale_xyz"]
    if (io.digest(frozen["body"])!=frozen["sha256"] or frozen["body"]["plan_sha256"]!=io.digest(prior.adapter.PLAN)
            or frozen["body"]["parents"][0]!=p["policy_sha256"] or p["limits"]!=prep["limits"]
            or not control["target_static"]["eligible"] or not control["start_static"]["eligible"] or not control["admission"]["admitted"]):
        raise ValueError("Changed adapter, gates or source protocol")
    rotation,_=prior.adapter.demo.frame(prior.adapter.PLAN["evaluation_frame"])
    sensor=dict(rotation=rotation,scale=np.array(prior.adapter.PLAN["sensor_scale_xyz"]),
                coeff=np.array(frozen["body"]["coefficients"]))
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),p["section_mm"])
    if geo.properties(arm)!=control["properties"]:
        raise ValueError("Changed physical plant")
    stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    plan=dict(sources=dict(refs),modes=MODES,goal_m=p["goal_m"],release_sha256=io.digest(state),policy_sha256=p["policy_sha256"],
              adapter_sha256=frozen["sha256"],ticks=64,rates_hz=p["rates_hz"],payload_kg=p["payload_kg"],design=p["design"],
              caps=p["caps"],limits=p["limits"],reference_sha256=control["run"]["source_reference_sha256"],damping_m_per_rad=DAMPING,
              feedback="32 Hz TCP displacement relative to known release origin, scaled in sensor frame after FK. "
                       "Use damped Jacobian inverse on observed Cartesian tracking error, complementary posture error, "
                       "and ideal joint velocities. Same inverse dynamics feedforward, gains and 256 Hz rigid plant in every mode.")
    seal=io.digest(plan)
    cases={}
    for mode in MODES:
        run=movement(arm,stock,state,control["ik"]["retarget_q_rad"],p["goal_m"],p["design"]["inertia_kg_m2"],prep,sensor,mode)
        enc.comparison.verify_trace(run,state)
        if run["checks"]["completed"] and run["source_reference_sha256"]!=plan["reference_sha256"]:
            raise ValueError("Unmatched reference")
        checks={k:v for k,v in run["checks"].items() if k not in ("terminal_joint","terminal_speed")}
        checks.update(mass=p["design"]["mass_kg"]<=p["caps"]["mass_kg"],torque_budget=run["peak_requested_nm"]<=p["caps"]["requested_torque_nm"],
                      stress_budget=run["stress_pa"]<=p["caps"]["stress_pa"])
        if set(checks)!=set(control["checks"]):
            raise ValueError("Different physical gates")
        summary=prior.drive.controls.summarize(run,checks)
        summary.update(measured_ticks=sum("observation" in r for r in run["trace"]),
                       max_sensor_error_m=max(r["observation"]["sensor_error_m"] for r in run["trace"] if "observation" in r))
        cases[mode]=dict(summary=summary,run=run)
    return dict(schema="daedalus.tcp_scale_feedback.v1",plan=plan,plan_sha256=seal,cases=cases,
                scope="Matched simulation with synthetic noiseless per-axis scaling of every TCP displacement observation. "
                      "Radial policy supplied a single unchanged entry target. Ideal proprioception and release origin, "
                      "no image processing, delay, hardware or general stability validation.")


def validate(record):
    plan=record["plan"]
    if io.digest(plan)!=record["plan_sha256"] or tuple(plan["modes"])!=MODES or set(record["cases"])!=set(MODES):
        raise ValueError("Changed experiment plan or roster")
    calibration=io.pinned(prior.CAL)
    coeff=calibration["models"]["sensor_scale_xyz"]["body"]["coefficients"]
    rot,_=prior.adapter.demo.frame(prior.adapter.PLAN["evaluation_frame"])
    sensor=dict(rotation=rot,scale=np.asarray(prior.adapter.PLAN["sensor_scale_xyz"]),coeff=np.asarray(coeff))
    for mode,case in record["cases"].items():
        run=case["run"]
        trace=run["trace"]
        if (io.digest(trace)!=run["trace_sha256"] or run["trace_sha256"]!=case["summary"]["trace_sha256"] or
                io.digest({k:trace[0][k] for k in ("q_rad","qd_rad_s","reference_q_rad")})!=plan["release_sha256"]):
            raise ValueError("Changed achieved trace or release")
        origin=np.asarray(trace[0]["observation"]["true_tcp_m"])
        samples=[row for row in trace if row["command"] is not None]
        if len(samples)!=case["summary"]["measured_ticks"] or (run["checks"]["completed"] and len(samples)!=64):
            raise ValueError("Missing tick observations")
        for row in samples:
            obs=row["observation"]
            expected=sensor_tcp(origin,np.asarray(obs["true_tcp_m"]),sensor,mode)
            if not np.allclose(expected,obs["measured_tcp_m"],rtol=0,atol=1e-14):
                raise ValueError("Changed observation at tick")


if __name__=="__main__":
    record=report()
    validate(record)
    print(json.dumps(record,sort_keys=True,indent=2,allow_nan=False))

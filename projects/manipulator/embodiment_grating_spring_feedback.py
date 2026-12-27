"""Conditional closed-loop grating transfer with the sealed 24-turn ideal shoulder spring."""
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_cap_plunger_transfer as cap
from . import embodiment_grating_spring_motion as motion
from . import embodiment_grating_spring_mount as mount

io = motion.io
BRACKET = ("embodiment-grating-rectangular-anchor-v1.json","6663fa991882798cf6faa98976faa6bb23497fc60fed8053bf5da13241beb54e")


def with_assist(tau,i,assist):
    net = np.array(tau,dtype=float,copy=True)
    net[i] += assist
    return net


def replay(arm,state,end,goal,spec,ident,p,prep):
    loaded = cap.loaded
    limits = p["limits"]
    shoulder, = (i for i,j in enumerate(arm.actuated_joints()) if j.name=="j2_shoulder")
    elbow, = (i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    inertia,mass = ident["inertia_kg_m2"],p["payload_kg"]
    rigid_plant = loaded.payload.plant(shoulder,inertia,mass)
    beam = loaded.loaded.replay.SCHEDULE.parent.beam.beam
    section = beam.section(arm)
    stock = motion.deep.prior.gravity.source.stock_evaluator(arm)
    def assist(q):
        return motion.spring.at_angle(q[shoulder],spec)["assist_nm"]
    def plant(model,q,v,motor,density):
        return rigid_plant(model,q,v,with_assist(motor,shoulder,assist(q)),density)
    q,v = map(np.asarray,(state["q_rad"],state["qd_rad_s"]))
    previous = stop = None
    rows,loads = [],[]
    for tick in range(65):
        ref,speed,acc = loaded.loaded.reference([state["reference_q_rad"],end],[64],tick)
        tau_s = assist(q)
        row = dict(tick=tick,time_s=tick/32,q_rad=q.tolist(),qd_rad_s=v.tolist(),reference_q_rad=ref.tolist(),
                   error_m=math.dist(forward_kinematics(arm,q).tool_position(),goal),assist_nm=tau_s,command=None)
        pairs = stock(row)["pairs"]
        if len(pairs)!=10:
            raise ValueError("Incomplete stock screen")
        row.update(stock_clear=all(pair["status"]=="positive_gap" for pair in pairs),
                   min_gap_mm=min(pair["distance_mm"] for pair in pairs),pairs_sha256=io.digest(pairs))
        rows.append(row)
        motor = None
        if tick<64:
            a = acc+36*(ref-q)+12*(speed-v)
            rigid = loaded.loaded.payload.torque(arm,q,v,a,mass)
            total_request = loaded.payload.controller.compensate(rigid,a,shoulder,inertia)
            request = with_assist(total_request,shoulder,-tau_s)
            motor = np.clip(request,-limits["torque_cap_nm"],limits["torque_cap_nm"])
            row["command"] = dict(requested_nm=request.tolist(),applied_nm=motor.tolist(),
                                  clipped=bool(np.any(motor!=request)))
        for side,t in (("incoming",previous),("outgoing",motor)):
            if t is not None:
                net = with_assist(t,shoulder,tau_s)
                b = beam.response(arm,section,(q,v,rigid_plant(arm,q,v,net,2700.)),mass,net,elbow)
                loads.append(dict(tick=tick,side=side,stress_pa=b["peak_stress_pa"],displacement_m=b["tip_displacement_m"]))
        if motor is None:
            break
        for sub in range(8):
            q,v = loaded.loaded.replay.SCHEDULE.servo.midpoint_step(arm,q,v,motor,1/256,plant_acceleration=plant)
            if not np.isfinite([q,v]).all() or not arm.within_limits(q,tol=0.):
                stop = dict(tick=tick,substep=sub+1,reason="nonfinite_or_travel")
                break
        if stop:
            break
        previous = motor
    complete = stop is None and rows[-1]["tick"]==64
    commands = [r for r in rows if r["command"]]
    peak = max(max(map(abs,r["command"]["requested_nm"])) for r in commands)
    clips = sum(r["command"]["clipped"] for r in commands)
    stress = max(l["stress_pa"] for l in loads)
    displacement = max(l["displacement_m"] for l in loads)
    checks = dict(completed=complete,unclipped=clips==0,requested=peak<=p["caps"]["requested_torque_nm"],
                  mass=ident["mass_kg"]<=p["caps"]["mass_kg"],stress=stress<=min(limits["stress_limit_pa"],p["caps"]["stress_pa"]),
                  displacement=displacement<=limits["displacement_limit_m"],stock=all(r["stock_clear"] for r in rows),
                  tracking=complete and rows[-1]["error_m"]<=limits["goal_limit_m"],
                  terminal_joint=bool(complete and max(abs(q-end))<=prep["joint_endpoint_limit_rad"]),
                  terminal_speed=bool(complete and max(abs(v))<=prep["terminal_speed_limit_rad_s"]))
    return dict(trace=rows,trace_sha256=io.digest(rows),beam=loads,stop=stop,checks=checks,passed=all(checks.values()),
                clipped_commands=clips,peak_requested_nm=peak,peak_stress_pa=stress,peak_displacement_m=displacement,
                min_gap_mm=min(r["min_gap_mm"] for r in rows),terminal_error_m=rows[-1]["error_m"] if complete else None)


def audit():
    rate,fore,bracket = map(io.pinned,(mount.RATE,mount.choice.MOTION,BRACKET))
    _,p,starts,_,_ = motion.source.prepare()
    _,_,_,_,_,_,prep = motion.source.relay.socket.previous.registry()
    if (not all(bracket["checks"].values()) or not rate["selected"]["all_torque_samples_pass"]
            or rate["sources"].get(mount.choice.MOTION[0])!=mount.choice.MOTION[1] or p["selected_goal_m"]!=fore["task_goal_m"]
            or p["rates_hz"]!=[32,256] or p["ticks"]!=64 or p["payload_kg"]!=fore["payload_kg"]):
        raise ValueError("Changed reference or source registration")
    cases = []
    for i,(start,old) in enumerate(zip(starts,fore["cases"],strict=True)):
        donor,_,state,ident = start
        geo = cap.sim.source.transfer.wall
        arm = geo.section_arm(donor,motion.deep.SECTION_MM)
        if (geo.properties(arm)["design_sha256"]!=fore["candidate"]["arm_sha256"]
                or old["donor"]!=dict(identity=ident,release_sha256=io.digest(state)) or state["reference_q_rad"]!=old["reference_start"]):
            raise ValueError("Changed conditional initial state")
        run = replay(arm,state,np.asarray(old["reference_end"]),p["selected_goal_m"],rate["selected"]["spec"],fore["candidate"],p,prep)
        if any(r["reference_q_rad"]!=old["samples"][r["tick"]]["q_rad"] for r in run["trace"]):
            raise ValueError("Changed reference knots")
        cases.append(dict(donor=old["donor"],run=run,
                          reference_peak_nm=max(a["peak_actuator_nm"] for a in rate["selected"]["audits"] if a["id"][:2]==[i,"motion"])))
    return dict(schema="daedalus.grating_spring_feedback.v1",sources=dict((mount.RATE,mount.choice.MOTION,BRACKET)),
                candidate=fore["candidate"],spring=rate["selected"]["spec"],caps=p["caps"],limits=p["limits"],goal_m=p["selected_goal_m"],
                cases=cases,scope="Two prescribed donor starts on one redesigned 150 g plant. State feedback 32 Hz; midpoint rigid plant "
                "256 Hz with position-dependent passive torque. Computed motor feedforward subtracts modeled spring torque. "
                "Spring, mounts and brackets ideal/massless; no independent commissioning, installed fit, fatigue or hardware qualification.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")

"""An 80-tick quintic on the two archived 23-turn weak-spring donor starts."""
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_cap_plunger_transfer as cap
from . import embodiment_grating_robust_feedback as control

motion = control.previous.motion
with_assist = control.previous.with_assist
io = control.io
TICKS = 80
SOURCE = ("embodiment-grating-robust-feedback-v1.json",
          "85fda39daabc58dbb915d4aedb5e53c810bbfbd51a698120ea5fbfb5b5824748")


def replay(arm,state,end,goal,spec,ident,p,prep,factor):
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
        return rigid_plant(model,q,v,with_assist(motor,shoulder,factor*assist(q)),density)
    q,v = map(np.asarray,(state["q_rad"],state["qd_rad_s"]))
    previous = stop = None
    rows,loads = [],[]
    for tick in range(TICKS+1):
        ref,speed,acc = loaded.loaded.reference([state["reference_q_rad"],end],[TICKS],tick)
        tau_s = assist(q)
        row = dict(tick=tick,time_s=tick/32,q_rad=q.tolist(),qd_rad_s=v.tolist(),reference_q_rad=ref.tolist(),
                   error_m=math.dist(forward_kinematics(arm,q).tool_position(),goal),controller_assist_nm=tau_s,plant_assist_nm=factor*tau_s,command=None)
        pairs = stock(row)["pairs"]
        if len(pairs)!=10:
            raise ValueError("Incomplete stock screen")
        row.update(stock_clear=all(pair["status"]=="positive_gap" for pair in pairs),
                   min_gap_mm=min(pair["distance_mm"] for pair in pairs),pairs_sha256=io.digest(pairs))
        rows.append(row)
        motor = None
        if tick<TICKS:
            a = acc+36*(ref-q)+12*(speed-v)
            rigid = loaded.loaded.payload.torque(arm,q,v,a,mass)
            total_request = loaded.payload.controller.compensate(rigid,a,shoulder,inertia)
            request = with_assist(total_request,shoulder,-tau_s)
            motor = np.clip(request,-limits["torque_cap_nm"],limits["torque_cap_nm"])
            row["command"] = dict(requested_nm=request.tolist(),applied_nm=motor.tolist(),
                                  clipped=bool(np.any(motor!=request)))
        for side,t in (("incoming",previous),("outgoing",motor)):
            if t is not None:
                net = with_assist(t,shoulder,factor*tau_s)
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
    complete = stop is None and rows[-1]["tick"]==TICKS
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
    prior = io.pinned(SOURCE)
    path_source = control.previous.mount.choice.MOTION
    fore = io.pinned(path_source)
    _, p, starts, _, _ = motion.source.prepare()
    *_, prep = motion.source.relay.socket.previous.registry()
    if (prior["sources"].get(path_source[0]) != path_source[1] or prior["candidate"] != fore["candidate"]
            or prior["goal_m"] != p["selected_goal_m"] or prior["limits"] != p["limits"] or prior["caps"] != p["caps"]
            or p["payload_kg"] != fore["payload_kg"] or p["rates_hz"] != [32,256] or p["ticks"] != 64
            or prior["spring"]["active_turns"] != 23 or prior["plant_factor"] != .95):
        raise ValueError("Changed task or plant")
    cases = []
    for start, path, baseline in zip(starts, fore["cases"], prior["cases"], strict=True):
        donor, _, state, ident = start
        wall = cap.sim.source.transfer.wall
        arm = wall.section_arm(donor,motion.deep.SECTION_MM)
        old = baseline["run"]
        if (wall.properties(arm)["design_sha256"] != fore["candidate"]["arm_sha256"]
                or path["donor"] != baseline["donor"] or path["donor"] != dict(identity=ident,release_sha256=io.digest(state))
                or io.digest(old["trace"]) != old["trace_sha256"] or any(old["trace"][0][k] != v for k,v in state.items())
                or old["trace"][-1]["reference_q_rad"] != path["reference_end"]):
            raise ValueError("Changed donor, endpoint or baseline")
        run = replay(arm,state,np.asarray(path["reference_end"]),prior["goal_m"],prior["spring"],prior["candidate"],p,prep,prior["plant_factor"])
        trace = run["trace"]
        if any(trace[0][k] != v for k,v in state.items()) or trace[0]["command"] != old["trace"][0]["command"]:
            raise ValueError("Initial state or controller mismatch")
        cases.append(dict(donor=path["donor"], baseline_trace_sha256=old["trace_sha256"],
                          baseline={k:old[k] for k in ("peak_requested_nm","terminal_error_m","peak_stress_pa","checks")},
                          old_deadline_error_m=trace[64]["error_m"] if len(trace)>64 else None,run=run))
    return dict(schema="daedalus.grating_spring_retime.v1",sources=dict((SOURCE,path_source)),
                old_ticks=64,new_ticks=TICKS,rates_hz=p["rates_hz"],goal_m=prior["goal_m"],caps=p["caps"],
                limits=p["limits"],payload_kg=p["payload_kg"],candidate=prior["candidate"],spring=prior["spring"],
                plant_factor=prior["plant_factor"],cases=cases,
                scope="Exploratory 2.5-second schedule, 0.5 seconds past the original deadline. "
                "Matched donor releases, ideal massless installation, sampled stock and beam. Hardware unassessed.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")

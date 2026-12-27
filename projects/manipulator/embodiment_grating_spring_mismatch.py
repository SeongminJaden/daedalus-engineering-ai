"""One analytically chosen ±5% rate mismatch with the nominal controller unchanged."""
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_cap_plunger_transfer as cap
from . import embodiment_grating_spring_feedback as nominal

io,mount,motion,with_assist = nominal.io,nominal.mount,nominal.motion,nominal.with_assist
CONTROL = ("embodiment-grating-spring-feedback-v1.json","1059a1aad6ab6f9a5e0bd6d67c4a2b169f55fc5b013499a87931b3151e736617")


def adverse_factor(rows,rate):
    samples = [r for r in rows if r["id"][1]=="motion"]
    if not samples or not math.isfinite(rate) or rate<=0:
        raise ValueError("Missing motion evidence or invalid nominal rate")
    choices = []
    for factor in (.95,1.05):
        peak,witness = max((max(r["other_nm"],abs(r["shoulder_nm"]-factor*rate*r["coefficient_m2"])),r["id"])
                           for r in samples)
        choices.append(dict(factor=factor,reference_peak_nm=peak,witness=witness))
    return choices,max(choices,key=lambda r:r["reference_peak_nm"])["factor"]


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
    for tick in range(65):
        ref,speed,acc = loaded.loaded.reference([state["reference_q_rad"],end],[64],tick)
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
    rate,fore,original = map(io.pinned,(mount.RATE,mount.choice.MOTION,CONTROL))
    spec = rate["selected"]["spec"]
    estimates,factor = adverse_factor(rate["inputs"],rate["selected"]["properties"]["rate_n_m"])
    _,p,starts,_,_ = motion.source.prepare()
    _,_,_,_,_,_,prep = motion.source.relay.socket.previous.registry()
    if (original["spring"] != spec or original["candidate"]!=fore["candidate"] or original["goal_m"]!=p["selected_goal_m"]
            or original["sources"].get(mount.RATE[0])!=mount.RATE[1] or original["sources"].get(mount.choice.MOTION[0])!=mount.choice.MOTION[1]
            or original["caps"]!=p["caps"] or original["limits"]!=p["limits"]
            or p["payload_kg"]!=fore["payload_kg"] or (p["ticks"],p["rates_hz"])!=(64,[32,256])):
        raise ValueError("Changed task or reference")
    cases = []
    for start,old,baseline in zip(starts,fore["cases"],original["cases"],strict=True):
        donor,_,state,ident = start
        arm = cap.sim.source.transfer.wall.section_arm(donor,motion.deep.SECTION_MM)
        control = baseline["run"]
        if (cap.sim.source.transfer.wall.properties(arm)["design_sha256"]!=fore["candidate"]["arm_sha256"]
                or baseline["donor"]!=old["donor"] or old["donor"]!=dict(identity=ident,release_sha256=io.digest(state))
                or io.digest(control["trace"])!=control["trace_sha256"] or not control["passed"]):
            raise ValueError("Changed start or nominal control")
        run = replay(arm,state,np.asarray(old["reference_end"]),p["selected_goal_m"],spec,fore["candidate"],p,prep,factor)
        trace = run["trace"]
        if (any(r["reference_q_rad"]!=control["trace"][r["tick"]]["reference_q_rad"] for r in trace)
                or trace[0]["command"]!=control["trace"][0]["command"] or any(trace[0][k]!=v for k,v in state.items())):
            raise ValueError("Controller, initial state or schedule differs")
        cases.append(dict(donor=old["donor"],nominal_trace_sha256=control["trace_sha256"],
                          nominal_metrics={k:control[k] for k in ("terminal_error_m","peak_requested_nm","peak_stress_pa","passed")},
                          run=run))
    return dict(schema="daedalus.grating_spring_mismatch.v1",sources=dict((CONTROL,mount.RATE,mount.choice.MOTION)),
                reference_screen=estimates,plant_rate_factor=factor,nominal_rate_n_m=rate["selected"]["properties"]["rate_n_m"],
                candidate=fore["candidate"],goal_m=p["selected_goal_m"],caps=p["caps"],cases=cases,
                scope="Only the reference-worst of two illustrative rate perturbations was rolled out. Reference ordering "
                      "does not prove closed-loop worst case. Fixed nominal compensation, changed passive plant force at "
                      "each integration stage, two transferred initial states and a massless ideal installation.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")

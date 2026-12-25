"""Fixed pole-placement feedback comparison on a new two-mark latch inspection."""
import math
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_off_axis_handoff as ancestor
from .embodiment_lateral_rotor_transfer import controller, loaded

axis,source,rail = ancestor.axis,ancestor.source,ancestor.rail
SHA = "a3ed8225c585c0e762f74d6e94113a5310a5db9ae43038f34424e2448640b01b"
GOALS = ([.4403,.1901,.0258],[.4598,.1709,.0270])
ARCHIVE = ancestor.ARCHIVE.with_name("embodiment-latch-gain-transfer-v1.json")


def replay(arm, measure, state, end, goal, limits, plant_inertia, controller_inertia):
    knots = [state["reference_q_rad"], end]
    q,v = map(np.array,(state["q_rad"],state["qd_rad_s"]))
    shoulder, = [i for i,j in enumerate(arm.actuated_joints()) if j.name == "j2_shoulder"]
    elbow, = [i for i,j in enumerate(arm.actuated_joints()) if j.child == "forearm"]
    solve = controller.prior.plant(shoulder,plant_inertia)
    beam = loaded.replay.SCHEDULE.parent.beam.beam
    section = beam.section(arm)
    previous = stop = None
    rows, demands, stocks = [], [], []
    for tick in range(17):
        ref,speed,acc = loaded.reference(knots,[16],tick)
        error = math.dist(forward_kinematics(arm,q).tool_position(),goal)
        row = dict(tick=tick,q_rad=q.tolist(),qd_rad_s=v.tolist(),reference_q_rad=ref.tolist(),error_m=error,command=None)
        rows.append(row)
        stocks.append(measure(row))
        applied = None
        if tick < 16:
            acceleration = acc + 64*(ref-q) + 16*(speed-v)
            request = controller.compensate(loaded.payload.torque(arm,q,v,acceleration,loaded.MASS),
                                            acceleration,shoulder,controller_inertia)
            applied = np.clip(request,-limits["torque_cap_nm"],limits["torque_cap_nm"])
            row["command"] = dict(requested_nm=request.tolist(),applied_nm=applied.tolist(),
                                  clipped_joints=np.flatnonzero(request!=applied).tolist())
        for side,tau in (("incoming",previous),("outgoing",applied)):
            if tau is not None:
                b = beam.response(arm,section,(q,v,solve(arm,q,v,tau,2700.)),loaded.MASS,tau,elbow)
                demands.append(dict(tick=tick,side=side,stress_pa=b["peak_stress_pa"],displacement_m=b["tip_displacement_m"]))
        if applied is None:
            break
        for sub in range(8):
            q,v = loaded.replay.SCHEDULE.servo.midpoint_step(arm,q,v,applied,1/256,plant_acceleration=solve)
            if not np.isfinite([q,v]).all() or not arm.within_limits(q,tol=0.):
                stop = dict(tick=tick,substep=sub+1,reason="nonfinite_or_travel")
                break
        if stop:
            break
        previous = applied
    commands = [r["command"] for r in rows if r["command"]]
    clips = sum(bool(c["clipped_joints"]) for c in commands)
    peaks = {k:max(s[k] for s in demands) for k in ("stress_pa","displacement_m")}
    checks = dict(completed=stop is None and rows[-1]["tick"]==16,unclipped=clips==0,
                  stock=all(len(s["pairs"])==10 and all(p["status"]=="positive_gap" for p in s["pairs"]) for s in stocks),
                  tracking=error<=limits["goal_limit_m"] if not stop else None,
                  stress_pa=peaks["stress_pa"]<=limits["stress_limit_pa"], displacement_m=peaks["displacement_m"]<=limits["displacement_limit_m"])
    return dict(plant_inertia_kg_m2=plant_inertia,controller_inertia_kg_m2=controller_inertia,
                checks=checks,passed=all(v is True for v in checks.values()),stop=stop,terminal_error_m=error if not stop else None,
                clipped_commands=clips,peak_requested_nm=max(max(map(abs,c["requested_nm"])) for c in commands),
                min_gap_mm=min(p["distance_mm"] for s in stocks for p in s["pairs"]),**peaks,beam=demands,
                stock_sha256=source.digest(stocks),trace_sha256=source.digest(rows),trace=rows)


def audit():
    pin = source.radial.previous.pinned
    sealed = pin(ancestor.ARCHIVE,SHA)
    previous = ancestor.previous
    composition = pin(previous.ARCHIVE,sealed["parent_sha256"])
    order = pin(previous.prior.ARCHIVE,composition["source_sha256"])
    shim = pin(previous.prior.parent.ARCHIVE,order["parent_sha256"])
    docs = {n:pin(ARCHIVE.with_name(n),h) for n,h in shim["sources"].items()}
    bank = axis.edge.exclusions([sealed,composition,order,shim,*docs.values()])
    off = sealed["model"]
    old = docs[axis.ARCHIVE.name]["model"]
    if source.digest(off)!=sealed["model_sha256"] or source.digest(old)!=off["parent_sha256"]:
        raise ValueError("Invalid frozen weights")
    octant = docs[axis.learned.ARCHIVE.name]["model"]
    radial = docs[source.radial.ARCHIVE.name]["model"]
    earlier = docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"]
    pair = docs[previous.prior.parent.prior.prior.wall.ARCHIVE.name]
    inertia = pair["rotor_inertia_kg_m2"]
    limits = sealed["limits"]
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    cases = {}
    for wall,c in shim["cases"].items():
        arm = source.transfer.wall.section_arm(donor,(40,80,float(wall)))
        ep = shim["episodes"][c["own_commissioned"]["episodes"][0]]
        release = ep["start"]
        if source.digest(release)!=c["own_commissioned"]["start_sha256"] or source.transfer.wall.properties(arm)["design_sha256"]!=ep["design_sha256"]:
            raise ValueError("Invalid release or arm")
        measure = rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        def decide(state,goal):
            tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
            axis.edge.reject_overlap(goal,tool,bank)
            d = axis.learned.adapter.infer(radial,earlier,tool,goal)
            for m,branch in ((octant,"octant_linear"),(old,"axis_augmented_linear"),(off,"off_axis_teacher_fit")):
                if d["command_m"] is None:
                    d = axis.learned.infer(d,m,tool,goal)
                    if d["command_m"] is not None:
                        d = dict(d,branch=branch)
            return d
        first = rail.edge.execute(arm,release,GOALS[0],decide(release,GOALS[0]),measure,inertia,limits)
        boundary = previous.prior.handoff(dict(first,start=release))
        rows = {}
        decision = ik = None
        if boundary is not None:
            decision = decide(boundary,GOALS[1])
            baseline = rail.edge.execute(arm,boundary,GOALS[1],decision,measure,inertia,limits)
            ik = baseline["ik"]
            rows["baseline"] = dict(status=baseline["status"],run=baseline["run"])
            if baseline["run"] is not None:
                run = replay(arm,measure,boundary,ik["retarget_q_rad"],GOALS[1],limits,inertia,inertia)
                rows["fixed_gain"] = dict(status="passed" if run["passed"] else "failed",run=run)
            else:
                rows["fixed_gain"] = dict(rows["baseline"])
        else:
            rows = {name:dict(status="blocked",run=None) for name in ("baseline","fixed_gain")}
        cases[wall] = dict(release_sha256=source.digest(release),design_sha256=ep["design_sha256"],first=first,
                           second_start=boundary,second_policy_decision=decision,second_ik=ik,second=rows)
    return dict(schema="daedalus.latch_gain_transfer.v1",parent_sha256=SHA,policy_sha256=sealed["model_sha256"],
                split="predeclared_authored_evaluation",family="ordered_latch_inspection",goals=GOALS,task_sha256=source.digest(GOALS),
                deadlines_s=[.5,1.],kp_kd=dict(baseline=[36,12],fixed_gain=[64,16]),limits=limits,payload_kg=sealed["payload_kg"],
                drive=sealed["drive"],cases=cases)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))

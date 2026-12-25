"""Known TCP payload perturbation on the fixed ring-design selection and thin control."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_rail_sequence as rail
from . import embodiment_rail_axis_adapter as axis
from . import embodiment_connector_payload as physical
from . import embodiment_ring_codesign as ring

br,prior,parent,ancestor,source = ring.br,ring.prior,ring.parent,ring.ancestor,rail.source
SHA="2a824e3964e7e11c8591a46c5671260ecd472f5667564cde1d793d154078f380"
ARCHIVE=ring.ARCHIVE.with_name("embodiment-rivet-payload-transfer-v1.json")
GOALS=([.4417,.1898,.0244],[.4608,.1701,.0261])
LOADS=(.125,.150)


def replay(arm, measure, state, end, goal, limits, plant_inertia, controller_inertia, payload_kg, gains):
    knots = [state["reference_q_rad"], end]
    q,v = map(np.array,(state["q_rad"],state["qd_rad_s"]))
    shoulder, = [i for i,j in enumerate(arm.actuated_joints()) if j.name == "j2_shoulder"]
    elbow, = [i for i,j in enumerate(arm.actuated_joints()) if j.child == "forearm"]
    solve = physical.plant(shoulder,plant_inertia,payload_kg)
    beam = physical.loaded.replay.SCHEDULE.parent.beam.beam
    section = beam.section(arm)
    previous = stop = None
    rows, demands, stocks = [], [], []
    for tick in range(17):
        ref,speed,acc = physical.loaded.reference(knots,[16],tick)
        error = math.dist(forward_kinematics(arm,q).tool_position(),goal)
        row = dict(tick=tick,q_rad=q.tolist(),qd_rad_s=v.tolist(),reference_q_rad=ref.tolist(),error_m=error,command=None)
        rows.append(row)
        stocks.append(measure(row))
        applied = None
        if tick < 16:
            acceleration = acc + gains[0]*(ref-q) + gains[1]*(speed-v)
            request = physical.controller.compensate(physical.loaded.payload.torque(arm,q,v,acceleration,payload_kg),
                                            acceleration,shoulder,controller_inertia)
            applied = np.clip(request,-limits["torque_cap_nm"],limits["torque_cap_nm"])
            row["command"] = dict(requested_nm=request.tolist(),applied_nm=applied.tolist(),
                                  clipped_joints=np.flatnonzero(request!=applied).tolist())
        for side,tau in (("incoming",previous),("outgoing",applied)):
            if tau is not None:
                b = beam.response(arm,section,(q,v,solve(arm,q,v,tau,2700.)),payload_kg,tau,elbow)
                demands.append(dict(tick=tick,side=side,stress_pa=b["peak_stress_pa"],displacement_m=b["tip_displacement_m"]))
        if applied is None:
            break
        for sub in range(8):
            q,v = physical.loaded.replay.SCHEDULE.servo.midpoint_step(arm,q,v,applied,1/256,plant_acceleration=solve)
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


def worst_observed(loads):
    metrics = {}
    for key in ("stress_pa","displacement_m","peak_requested_nm","terminal_error_m","min_gap_mm"):
        witnesses = [(leg["run"][key],load,index+1) for load,case in loads.items()
                     for index,leg in enumerate(case["legs"]) if leg["run"] and leg["run"][key] is not None]
        value = (min if key=="min_gap_mm" else max)(witnesses,default=None)
        metrics[key] = dict(value=value[0],payload_g=int(value[1]),leg=value[2]) if value else None
    return metrics


def audit():
    pin = source.radial.previous.pinned
    selected_report = pin(ring.ARCHIVE,SHA)
    if selected_report["development"]["choices"]["joint"]!="4.0/fixed_gain" or source.digest(selected_report["development"])!=selected_report["development_sha256"]:
        raise ValueError("Changed development decision")
    bracket = pin(br.ARCHIVE, selected_report["parent_sha256"])
    clip = pin(prior.ARCHIVE,bracket["parent_sha256"])
    latch = pin(parent.ARCHIVE,clip["parent_sha256"])
    sealed = pin(ancestor.ARCHIVE,latch["parent_sha256"])
    previous = ancestor.previous
    composition = pin(previous.ARCHIVE,sealed["parent_sha256"])
    order = pin(previous.prior.ARCHIVE,composition["source_sha256"])
    shim = pin(previous.prior.parent.ARCHIVE,order["parent_sha256"])
    docs = {n:pin(ARCHIVE.with_name(n),h) for n,h in shim["sources"].items()}
    corpus = [selected_report,bracket,clip,latch,sealed,composition,order,shim,*docs.values()]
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
        prior_case = latch["cases"][wall]
        if (latch["kp_kd"]!={"baseline":[36,12],"fixed_gain":[64,16]} or latch["limits"]!=limits
                or latch["policy_sha256"]!=sealed["model_sha256"] or prior_case["release_sha256"]!=source.digest(release)):
            raise ValueError("Different controller, policy or release")
        previous_requests = []
        for task in (latch,clip):
            for w,episode in task["cases"].items():
                source_arm = source.transfer.wall.section_arm(donor,(40,80,float(w)))
                for q,goal in ((episode["first"]["run"]["trace"][0]["q_rad"],task["goals"][0]),
                               (episode["second_start"]["q_rad"],task["goals"][1])):
                    previous_requests.append(dict(goal_xyz=goal,tool_xyz=forward_kinematics(source_arm,q).tool_position().tolist()))
        for w,r in bracket["cases"].items():
            arm_w = source.transfer.wall.section_arm(donor,(40,80,float(w)))
            for goal,leg in zip(bracket["goals"],r["legs"],strict=True):
                if leg["run"]:
                    previous_requests.append(dict(goal_xyz=goal,tool_xyz=forward_kinematics(arm_w,leg["run"]["trace"][0]["q_rad"]).tool_position().tolist()))
        for w,episode in selected_report["cases"].items():
            prior_arm = source.transfer.wall.section_arm(donor,(40,80,float(w)))
            for q,goal in ((episode["first"]["run"]["trace"][0]["q_rad"],selected_report["goals"][0]),
                           (episode["handoff"]["q_rad"],selected_report["goals"][1])):
                previous_requests.append(dict(goal_xyz=goal,tool_xyz=forward_kinematics(prior_arm,q).tool_position().tolist()))
        bank = axis.edge.exclusions([*corpus,previous_requests])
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
        by_load = {}
        for load in LOADS:
            state = release
            legs = []
            for index,goal in enumerate(GOALS):
                leg = dict(start=state,goal_m=goal,status="blocked",decision=None,ik=None,run=None)
                legs.append(leg)
                if state is None:
                    continue
                decision = decide(state,goal)
                leg.update(status="abstained",decision=decision)
                if decision["command_m"] is not None:
                    ik = source.radial.bc.solve_position(arm,decision["command_m"],state["q_rad"],.0001,[4.]*6,70,2700.)
                    leg.update(status="ik_failed",ik=ik)
                    if ik["position_status"]=="reached" and ik["within_joint_limits"]:
                        run = replay(arm,measure,state,ik["retarget_q_rad"],goal,limits,inertia,inertia,load,
                                     (36,12) if index==0 else (64,16))
                        leg.update(status="passed" if run["passed"] else "failed",run=run)
                state = previous.prior.handoff(leg)
            mass = source.transfer.wall.properties(arm)["beam"]["mass_kg"]
            evidence = ring.evidence(*legs,mass)
            by_load[str(int(load*1000))] = dict(legs=legs,evidence=evidence)
        cases[wall] = dict(design_sha256=ep["design_sha256"],release_sha256=source.digest(release),loads=by_load,worst_observed=worst_observed(by_load))
    robust = [w for w,c in cases.items() if all(v["evidence"]["eligible"] for v in c["loads"].values())]
    return dict(schema="daedalus.rivet_payload_transfer.v1",parent_sha256=SHA,development_sha256=selected_report["development_sha256"],
                selected_design="4.0/fixed_gain",goals=GOALS,task_sha256=source.digest(GOALS),family="ordered_rivet_land",
                release_payload_kg=.125,test_payloads_kg=LOADS,loaded_commissioning_assessed=False,
                controller_gains_by_leg=[[36,12],[64,16]],policy_sha256=sealed["model_sha256"],deadlines_s=[.5,1.],
                original_limits=limits,stress_budget_pa=87000.,mass_budget_kg=.36,cases=cases,
                both_loads_eligible=robust,selected_design_passes_both_loads="4.0" in robust)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))

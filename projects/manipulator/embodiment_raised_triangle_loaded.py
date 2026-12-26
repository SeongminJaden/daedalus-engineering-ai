"""Carry each 150 g commissioning release through two keyed marks and the 16-tick triangular route."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_raised_triangle_16 as control16
from . import embodiment_rivet_loaded_commission as rivet

old,trial,gauge,parent=control16.old,control16.trial,control16.gauge,control16.parent
source,panel,prep=control16.source,control16.panel,control16.prep
coverage,previous,recessed,previous_panel=control16.coverage,control16.previous,control16.recessed,control16.previous_panel
plate,timing,SHA,SPEC=control16.plate,control16.timing,control16.SHA,control16.SPEC
RESULT_SHA,ORDER=control16.RESULT_SHA,control16.ORDER
BASE_SHA="3bee890b0a7e9971a482d9ab019e7a13f9e3e1b5593e81456aef5f81d472c810"
LOAD_SHA="bcf0c8f6252d7bb415bfefca7333e676997febe7b5e7c3501c6cd9daab2813c2"
ARCHIVE=old.ARCHIVE.with_name("embodiment-raised-triangle-loaded-v1.json")
payload=rivet.physical
loaded=payload.loaded


def release(case,init):
    move,hold=case["movement"],case["hold"]
    if prep.baseline.parity.state(move["trace"][0])!=init:
        raise ValueError("Folded rest mismatch")
    boundary=rivet.terminal(move,rivet.commission.commission.MOTION_GATES)
    if boundary is None:
        return None
    if hold is None or prep.baseline.parity.state(hold["trace"][0])!=boundary:
        raise ValueError("Broken loaded hold")
    state=rivet.terminal(hold,hold["checks"])
    if state!=case["release"] or (state and source.digest(state)!=case["release_sha256"]):
        raise ValueError("Loaded release mismatch")
    return state


def movement(arm, measure, state, target, goal, ticks, inertia, protocol):
    limits = protocol["limits"]
    shoulder, = [i for i,j in enumerate(arm.actuated_joints()) if j.name == "j2_shoulder"]
    elbow, = [i for i,j in enumerate(arm.actuated_joints()) if j.child == "forearm"]
    solve = payload.plant(shoulder,inertia,payload.MASS)
    beam = loaded.replay.SCHEDULE.parent.beam.beam
    section = beam.section(arm)
    knots = [state["reference_q_rad"],target]
    q,v = map(np.array,(state["q_rad"],state["qd_rad_s"]))
    rows, samples, stocks = [], [], []
    previous = stop = None
    for tick in range(ticks+1):
        ref, speed, acc = loaded.reference(knots,[ticks],tick)
        row = dict(tick=tick,time_s=tick/32,q_rad=q.tolist(),qd_rad_s=v.tolist(),
                   reference_q_rad=ref.tolist(),error_m=math.dist(forward_kinematics(arm,q).tool_position(),goal),command=None)
        rows.append(row)
        stocks.append(measure(row))
        applied = None
        if tick < ticks:
            accel = acc + 36*(ref-q) + 12*(speed-v)
            rigid = loaded.payload.torque(arm,q,v,accel,payload.MASS)
            request = payload.controller.compensate(rigid,accel,shoulder,inertia)
            cap = limits["torque_cap_nm"]
            applied = np.clip(request,-cap,cap)
            row["command"] = dict(requested_nm=request.tolist(),applied_nm=applied.tolist(),
                                  clipped_joints=np.flatnonzero(request!=applied).tolist())
        for side,tau in (("incoming",previous),("outgoing",applied)):
            if tau is not None:
                b = beam.response(arm,section,(q,v,solve(arm,q,v,tau,2700.)),payload.MASS,tau,elbow)
                samples.append(dict(tick=tick,side=side,stress_pa=b["peak_stress_pa"],displacement_m=b["tip_displacement_m"]))
        if applied is None:
            break
        for sub in range(8):
            q,v = loaded.replay.SCHEDULE.servo.midpoint_step(arm,q,v,applied,1/256,plant_acceleration=solve)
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
    return dict(ticks=ticks,source_reference_sha256=source.digest([dict(time_s=r["time_s"],reference_q_rad=r["reference_q_rad"]) for r in rows]),
                checks=checks,stop=stop,clipped_commands=clips,peak_requested_nm=max(max(map(abs,c["requested_nm"])) for c in commands),
                **peaks,min_gap_mm=min(p["distance_mm"] for s in stocks for p in s["pairs"]),joint_error_rad=joint_error,
                terminal_speed_rad_s=terminal_speed,trace=rows,trace_sha256=source.digest(rows),stock_sha256=source.digest(stocks),beam=samples)


def audit():
    pin=source.radial.previous.pinned
    baseline=pin(control16.ARCHIVE,BASE_SHA)
    commissioning=pin(rivet.ARCHIVE,LOAD_SHA)
    independent=pin(old.ARCHIVE,RESULT_SHA)
    donor=pin(trial.ARCHIVE,gauge.SHA)
    thick=pin(parent.ARCHIVE,SHA)
    prior=pin(recessed.ARCHIVE,previous_panel.SHA)
    past=pin(previous_panel.ARCHIVE,plate.SHA)
    diagnostic=pin(coverage.ARCHIVE,recessed.SHA)
    adaptation=pin(coverage.study.ARCHIVE,coverage.ADAPTER_SHA)
    original=pin(panel.cube.ARCHIVE,panel.focus.gasket.replay.SHA)
    model=adaptation["model"]
    if (diagnostic["counts"]["added"]!=8 or diagnostic["source_sha256"]!=coverage.ADAPTER_SHA
            or source.digest(model)!=diagnostic["model_sha256"] or model["parent_sha256"]!=original["model_sha256"]
            or source.digest(adaptation["training"])!=model["training_sha256"]):
        raise ValueError("Incompatible frozen models or support diagnostic")
    selection=pin(timing.ARCHIVE,trial.SHA)
    plate_record=pin(plate.ARCHIVE,timing.SHA)
    chosen=selection["development_ticks"]
    if chosen!={"adapted":24,"frozen":None} or selection["model_sha256"]!=source.digest(model):
        raise ValueError("Changed development decision or policy")

    before=pin(previous.ARCHIVE,coverage.study.SHA)
    dev=pin(panel.ARCHIVE,previous.SHA)
    _,_,matched,trained,face=panel.focus.gasket.sealed_inputs()
    if original["model_sha256"]!=dev["policy_sha256"] or original["model_sha256"]!=trained["model_sha256"]:
        raise ValueError("Different parent policy")
    docs={n:pin(ARCHIVE.with_name(n),sha) for n,sha in face["sources"].items()}
    known=[{"goal_m":g} for d in docs.values() for g in d.get("goals",[]) if panel.axis.edge.coordinates(g)]
    history=[pin(panel.development.collar.experiment.ARCHIVE,panel.development.collar.RESULT_SHA),
             pin(panel.focus.ARCHIVE,panel.history.FOCUS_SHA),pin(panel.focus.gasket.ARCHIVE,panel.focus.pooled.gasket.RESULT_SHA),
             pin(panel.parent.ARCHIVE,panel.cable.mark.TASK_SHA),pin(panel.cable.parent.ARCHIVE,panel.cable.SHA),
             pin(panel.cable.ARCHIVE,"1e56a4ac03c7466853be2dc0eaadb5f91a41abeae4fdd6ab22eb1d0886ddf61c")]
    bank=panel.axis.edge.exclusions([*docs.values(),known,matched,trained,face,*history,dev,before,adaptation,diagnostic,prior,past,plate_record,selection])
    lateral=docs["embodiment-radial-lateral-adaptation-v1.json"]
    name="embodiment-behavior-clone-train-v1.json"
    train=pin(ARCHIVE.with_name(name),lateral["sources"][name])
    groups=dict(terrace_dogleg=[s for e in train["episodes"] for s in e["samples"]],
                lateral=lateral["training"]["rows"],octant=docs[panel.axis.learned.ARCHIVE.name]["training_records"],
                axial=docs[panel.axis.ARCHIVE.name]["derived_training_records"],cube=adaptation["training"])
    if prior["model_sha256"]!=source.digest(model) or prior["training_hashes"]!={k:source.digest(v) for k,v in groups.items()}:
        raise ValueError("Frozen fallback or training groups changed")
    if source.digest(bank)!=donor["exclusion_sha256"] or thick["policy_sha256"]!=source.digest(model):
        raise ValueError("Task bank or sealed policy mismatch")
    extra=panel.axis.edge.exclusions([donor,thick,pin(gauge.ARCHIVE,parent.SHA)])
    bank=[sorted(set(a).union(b)) for a,b in zip(bank,extra)]
    if independent["seal_sha256"]!=source.digest([SPEC,SHA,gauge.SHA,model,bank]) or independent["model_sha256"]!=source.digest(model):
        raise ValueError("Independent experiment seal mismatch")
    name="embodiment-arch-commissioning-dynamics-v1.json"
    protocol=pin(ARCHIVE.with_name(name),prep.commission.PINS[name])
    if protocol["limits"]!=thick["limits"] or thick["limits"]!=donor["limits"]:
        raise ValueError("Limits changed")
    expected=next(iter(thick["cases"].values()))["revised"]["gates"]
    inertia=before["identities"][trial.SPEC["drive"]]["inertia_kg_m2"]
    def decide(tool,goal,rotate):
        base=panel.axis.learned.adapter.infer(docs[source.radial.ARCHIVE.name]["model"],
            docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"],tool,goal)
        base=panel.axis.learned.infer(base,docs[panel.axis.learned.ARCHIVE.name]["model"],tool,goal)
        axial=panel.axis.learned.infer(base,docs[panel.axis.ARCHIVE.name]["model"],tool,goal)
        if axial is not base and axial["command_m"] is not None:
            axial=dict(axial,branch="axis_augmented_linear")
        frozen=panel.cube.extend(axial,original["model"],tool,goal)
        if not rotate:
            return frozen
        adapted=panel.cube.extend(frozen,model,tool,goal)
        if adapted is not frozen and adapted["command_m"] is not None:
            adapted=dict(adapted,branch="rotated_cube_fit")
        return adapted

    keyedbank=panel.axis.edge.exclusions([*docs.values(),known,matched,trained,face,*history,dev])
    if source.digest(keyedbank)!=before["evaluation_bank_sha256"]:
        raise ValueError("Approach bank mismatch")
    def execute(state,goal,control,rotate):
        row=dict(goal_m=goal,start=state,status="blocked",policy=None,ik=None,run=None,gates=None)
        if state is None:
            return row
        tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        delta=np.subtract(goal,tool)
        try:
            panel.axis.edge.reject_overlap(goal,tool,bank if rotate else keyedbank)
            if rotate:
                distances={k:recessed.distances(v,goal,delta) for k,v in groups.items()}
                nearest=min(np.linalg.norm(delta-np.asarray(r["delta_mm"])/1000) for r in diagnostic["rows"])
                row.update(training_separation=distances,nearest_grid_m=float(nearest))
                if nearest<=1e-12 or min(min(d.values()) for d in distances.values())<trial.SPEC["training_minimum_m"]:
                    raise ValueError("Training or grid exclusion")
            else:
                row["training_separation"]=panel.cube.separation(trained["train_rows"],goal,delta)
        except ValueError as exc:
            return dict(row,status="excluded",reason=str(exc))
        action=decide(tool,goal,rotate)
        row.update(policy=action,request=dict(tool_xyz=tool,goal_xyz=goal))
        if action["command_m"] is None:
            return dict(row,status="abstained")
        ik=source.radial.bc.solve_position(arm,action["command_m"],state["q_rad"],.0001,[4.]*6,70,2700.)
        if ik["position_status"]!="reached" or not ik["within_joint_limits"]:
            return dict(row,status="ik_failed",ik=ik)
        run=movement(arm,measure,state,ik["retarget_q_rad"],goal,16 if rotate else 24,inertia,protocol)
        if set(run["checks"])!=set(control)|timing.COMMISSIONING_DIAGNOSTICS:
            raise ValueError("Gate set mismatch")
        gates={k:run["checks"][k] for k in control}
        return dict(row,ik=ik,run=run,gates=gates,status="passed" if all(gates.values()) else "failed")

    routes={}
    for wall in SPEC["wall_mm"]:
        control=independent["cases"][str(wall)]
        state=old.approach_end(before if wall==3.5 else thick,wall==3.5)
        arm=source.transfer.wall.section_arm(source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02),(40,80,wall))
        design=source.transfer.wall.properties(arm)["design_sha256"]
        if design!=control["design_sha256"] or source.digest(state)!=control["start_sha256"]:
            raise ValueError("Design or commissioned release mismatch")
        measure=prep.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        legs=[]
        ref=baseline["routes"][str(wall)]
        case=commissioning["cases"][str(wall)]
        if (baseline["model_sha256"]!=source.digest(model) or baseline["limits"]!=protocol["limits"]
                or case["design_sha256"]!=design or ref["design_sha256"]!=design or
                commissioning["payload_kg"]!=payload.MASS or payload.MASS!=.150 or
                commissioning["limits"]!=protocol["limits"] or commissioning["prep_sha256"]!=prep.commission.PINS[name]
                or baseline["zero_based_order"]!=list(ORDER)):
            raise ValueError("Changed loading protocol, controller or identity")
        folded=protocol["cases"]["short"]["start_q_rad"]
        init=dict(q_rad=folded,qd_rad_s=[0.]*6,reference_q_rad=folded)
        state=release(case,init)
        # At reference rest acceleration is zero. Check the actual command witness against the loaded model.
        t0=case["movement"]["trace"][0]
        q,v=np.asarray(t0["q_rad"]),np.asarray(t0["qd_rad_s"])
        tau=loaded.payload.torque(arm,q,v,np.zeros(6),payload.MASS)
        if not np.allclose(tau,t0["command"]["requested_nm"],rtol=0,atol=1e-10):
            raise ValueError("Loaded commissioning torque mismatch")
        approach=[]
        for anchor in before["evaluation"][trial.SPEC["approach"]]["legs"]:
            leg=execute(state,anchor["goal_m"],anchor["gates"],False)
            state=control16.terminal(leg,state,24)
            approach.append(leg)
        start=state
        for i,site in enumerate(ORDER):
            old_leg=ref["replayed_legs"][i]
            if old_leg["site"]!=site or old_leg["goal_m"]!=control["marks"][site]["goal_m"]:
                raise ValueError("Changed control order")
            leg=execute(state,old_leg["goal_m"],expected,True)
            state=control16.terminal(leg,state,16)
            legs.append(dict(leg,site=site,deadline_s=(i+1)*.5))
        routes[str(wall)]=dict(design_sha256=design,commissioning_release_sha256=case["release_sha256"],
            commissioning_trace_sha256=[case[n]["trace_sha256"] for n in ("movement","hold")],
            approach=approach,own_task_start=start,control_task_start_sha256=ref["start_sha256"],legs=legs,
            baseline_125g=ref["schedules"]["16"],loaded_150g=control16.summarize(legs,16))
    return dict(schema="daedalus.raised_triangle_loaded.v1",split="reused development",
                source_sha256=BASE_SHA,commissioning_source_sha256=LOAD_SHA,model_sha256=source.digest(model),
                limits=protocol["limits"],payload_kg=payload.MASS,control_payload_kg=.125,zero_based_order=ORDER,
                plant_hz=256,controller_hz=32,exclusion_sha256=source.digest(bank),routes=routes)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))

"""Evaluate a single accelerated 20-tick schedule against the pinned 24-tick raised fixture route."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_raised_triangle_reorder as reorder

old,trial,gauge,parent=reorder.old,reorder.trial,reorder.gauge,reorder.parent
source,panel,prep=reorder.source,reorder.panel,reorder.prep
coverage,previous,recessed,previous_panel=reorder.coverage,reorder.previous,reorder.recessed,reorder.previous_panel
plate,timing,SHA,SPEC=reorder.plate,reorder.timing,reorder.SHA,reorder.SPEC
RESULT_SHA,ORDER=reorder.RESULT_SHA,reorder.ORDER
BASE_SHA="189e6617d4013b0aed57dea6dad84d5f58b02876fcaf6bd28a6c3ce984900fe1"
ARCHIVE=old.ARCHIVE.with_name("embodiment-raised-triangle-schedule-v1.json")


def terminal(leg,state,ticks):
    if leg["start"]!=state:
        raise ValueError("Discontinuous trajectory")
    run=leg["run"]
    if run and (run["ticks"]!=ticks or source.digest(run["trace"])!=run["trace_sha256"] or
                prep.baseline.parity.state(run["trace"][0])!=state):
        raise ValueError("Invalid trace or schedule")
    if leg["status"]!="passed":
        return None
    if not run or not all(leg["gates"].values()) or run["trace"][-1]["tick"]!=ticks:
        raise ValueError("Invalid passed leg")
    return prep.baseline.parity.state(run["trace"][-1])


def summarize(legs,ticks):
    return dict(reorder.cost(legs),planned_s=len(legs)*ticks/32,
        statuses=[l["status"] for l in legs],
        trace_sha256=[l["run"]["trace_sha256"] if l["run"] else None for l in legs])


def shortest(schedules):
    return next((t for t in (20,24) if schedules[str(t)]["statuses"]==["passed"]*3),None)


def audit():
    pin=source.radial.previous.pinned
    baseline=pin(reorder.ARCHIVE,BASE_SHA)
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

    def execute(state,goal,control,rotate):
        row=dict(goal_m=goal,start=state,status="blocked",policy=None,ik=None,run=None,gates=None)
        if state is None:
            return row
        tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        delta=np.subtract(goal,tool)
        try:
            panel.axis.edge.reject_overlap(goal,tool,bank)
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
        run=prep.movement(arm,measure,state,ik["retarget_q_rad"],goal,20,inertia,protocol)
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
        ref_state=state
        if (baseline["zero_based_order"]!=list(ORDER) or baseline["limits"]!=protocol["limits"] or
                baseline["model_sha256"]!=source.digest(model) or baseline["exclusion_sha256"]!=source.digest(bank) or
                ref["start_sha256"]!=source.digest(state) or ref["design_sha256"]!=design or
                baseline["fixture_seal_sha256"]!=independent["seal_sha256"] or baseline["ticks_per_leg"]!=24):
            raise ValueError("Incompatible baseline identity")
        for site,leg in zip(ORDER,ref["legs"],strict=True):
            if site!=leg["site"] or leg["goal_m"]!=control["marks"][site]["goal_m"]:
                raise ValueError("Invalid baseline goal")
            ref_state=terminal(leg,ref_state,24)
        for i,site in enumerate(ORDER):
            goal=ref["legs"][i]["goal_m"]
            leg=execute(state,goal,expected,True)
            if i==0 and any(leg.get(k)!=ref["legs"][0].get(k) for k in ("start","request","policy","ik")):
                raise ValueError("Unmatched first request or IK endpoint")
            state=terminal(leg,state,20)
            legs.append(dict(leg,site=site,deadline_s=(i+1)*20/32))
        schedules={"20":summarize(legs,20),"24":summarize(ref["legs"],24)}
        routes[str(wall)]=dict(design_sha256=design,start_sha256=ref["start_sha256"],replayed_legs=legs,
                               schedules=schedules,shortest_ticks=shortest(schedules))
    common=next((t for t in (20,24) if all(r["schedules"][str(t)]["passed"]==3 for r in routes.values())),None)
    return dict(schema="daedalus.raised_triangle_schedule.v1",split="reused development fixture and route",
                source_sha256=BASE_SHA,zero_based_order=ORDER,model_sha256=source.digest(model),
                fixture_seal_sha256=independent["seal_sha256"],limits=protocol["limits"],plant_hz=256,controller_hz=32,
                exclusion_sha256=source.digest(bank),shortest_common_ticks=common,routes=routes)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))

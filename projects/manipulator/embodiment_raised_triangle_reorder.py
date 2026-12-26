"""Replay the raised fixture in the predeclared alternate order, stopping at the first failed mark."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_raised_triangle_transfer as old

trial,gauge,parent=old.trial,old.gauge,old.parent
source,panel,prep=old.source,old.panel,old.prep
coverage,previous,recessed,previous_panel=old.coverage,old.previous,old.recessed,old.previous_panel
plate,timing,SHA,SPEC=old.plate,old.timing,old.SHA,old.SPEC
RESULT_SHA="9bc2881fa9eeca2af1e33a7df2c2ef252e7188ed82da6cef4d09beccae65fc54"
ARCHIVE=old.ARCHIVE.with_name("embodiment-raised-triangle-route-v1.json")


from . import embodiment_raised_triangle_route as original_route

handoff=original_route.handoff
BASE_SHA="29267a0a257f62a78c13f9cdb53289676e7eae028134f8d28920149feeff0c96"
ORDER=(0,2,1)
ARCHIVE=old.ARCHIVE.with_name("embodiment-raised-triangle-reorder-v1.json")


def cost(legs):
    runs=[leg["run"] for leg in legs if leg["run"]]
    return dict(passed=sum(l["status"]=="passed" for l in legs),executed=len(runs),
                planned_s=.75*len(legs),executed_s=sum(r["trace"][-1]["time_s"] for r in runs),
                clipped_commands=sum(r["clipped_commands"] for r in runs),
                peak_requested_nm=max((r["peak_requested_nm"] for r in runs),default=None),
                peak_stress_pa=max((r["stress_pa"] for r in runs),default=None))


def audit():
    pin=source.radial.previous.pinned
    baseline=pin(original_route.ARCHIVE,BASE_SHA)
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
        run=prep.movement(arm,measure,state,ik["retarget_q_rad"],goal,24,inertia,protocol)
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
        old_legs=baseline["routes"][str(wall)]["legs"]
        if (baseline["model_sha256"]!=source.digest(model) or baseline["exclusion_sha256"]!=source.digest(bank)
                or baseline["source_sha256"]!=RESULT_SHA or control["start_sha256"]!=baseline["routes"][str(wall)]["start_sha256"]):
            raise ValueError("Original route mismatch")
        for index,site in enumerate(ORDER):
            xyz=SPEC["datums_mm"][site]
            mark=control["marks"][site]
            goal=[v/1000 for v in xyz]
            if goal!=mark["goal_m"]:
                raise ValueError("Source goal order changed")
            if index==0 and (mark["goal_m"]!=old_legs[0]["goal_m"] or mark["run"]!=old_legs[0]["run"]
                    or state!=old_legs[0]["start"] or state!=mark["start"]):
                raise ValueError("Initial execution mismatch")
            leg=mark if index==0 else execute(state,goal,expected,True)
            state=handoff(leg,state)
            run=mark["run"]
            legs.append(dict(leg,index=index,site=site,scheduled_deadline_s=(index+1)*.75,
                reused_first_execution=(index==0),independent_status=mark["status"],
                independent_error_m=run["trace"][-1]["error_m"] if run else None,
                independent_trace_sha256=run["trace_sha256"] if run else None))
        routes[str(wall)]=dict(design_sha256=design,start_sha256=control["start_sha256"],
                               legs=legs,original_statuses=[l["status"] for l in old_legs],original_cost=cost(old_legs),alternate_cost=cost(legs),completed=all(l["status"]=="passed" for l in legs))
    return dict(schema="daedalus.raised_triangle_reorder.v1",original_route_sha256=BASE_SHA,zero_based_order=ORDER,split="ordered reuse for development",
                source_sha256=RESULT_SHA,model_sha256=source.digest(model),fixture_seal_sha256=independent["seal_sha256"],
                limits=independent["limits"],training_hashes=independent["training_hashes"],
                exclusion_sha256=source.digest(bank),ticks_per_leg=24,route_datums_mm=[SPEC["datums_mm"][i] for i in ORDER],routes=routes)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))

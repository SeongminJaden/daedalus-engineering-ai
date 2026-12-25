"""Fit a fixed set of off-axis teacher jogs and evaluate one new ordered inspection."""
import itertools
import json
import numpy as np
from scipy.spatial import ConvexHull
from core.assembly import forward_kinematics
from . import embodiment_handoff_composition as previous

axis,source,rail = previous.axis,previous.source,previous.rail
SHA = "5154fb5788e8262060e983145c620c0991391db42706fa61a0d39f5b7393fe04"
GOALS = ([.4391,.1906,.0247],[.4596,.1713,.0264])
ARCHIVE = previous.ARCHIVE.with_name("embodiment-off-axis-handoff-v1.json")


def fit(train):
    old,base,_ = axis.fit(train)
    origin = np.array(train["rows"][0]["tool_xyz"])
    teacher = source.radial.bc.teacher()
    added = []
    for a,b in itertools.combinations(range(3),2):
        for signs in itertools.product((-24,24),repeat=2):
            mm = np.zeros(3,dtype=int)
            mm[[a,b]] = signs
            delta = mm/1000
            old_decision = axis.learned.infer(dict(command_m=None),old,origin,origin+delta)
            if old_decision["command_m"] is not None:
                raise ValueError("Training example already inside the parent axis hull")
            added.append(dict(delta_mm=mm.tolist(),goal_m=(origin+delta).tolist(),tool_xyz=origin.tolist(),
                              label_m=(teacher["gain"]*delta).tolist(),parent_margin_m=old_decision["margin_m"]))
    records = base+added
    x = np.array([r["delta_mm"] for r in records])/1000
    y = np.array([r["label_m"] for r in records])
    matrix,_,rank,_ = np.linalg.lstsq(x,y,rcond=None)
    if rank!=3 or not np.allclose(x@matrix,y,rtol=0,atol=1e-14):
        raise ValueError("Incompatible teacher labels")
    hull = ConvexHull(np.unique(abs(x),axis=0))
    model = dict(schema="daedalus.off_axis_teacher.v1",matrix=matrix.tolist(),absolute_octant_facets=hull.equations.tolist(),
                 boundary_guard_m=old["boundary_guard_m"],parent_sha256=source.digest(old),train_sha256=source.digest(records),
                 teacher_sha256=teacher["content_sha256"],training_family="signed_face_diagonal_jogs",split="train")
    return model,added,records


def audit():
    model,added,records = fit(axis.learned.adapter.training())
    pin = source.radial.previous.pinned
    last = pin(previous.ARCHIVE,SHA)
    order = pin(previous.prior.ARCHIVE,last["source_sha256"])
    shim = pin(previous.prior.parent.ARCHIVE,order["parent_sha256"])
    docs = {n:pin(ARCHIVE.with_name(n),h) for n,h in shim["sources"].items()}
    bank = axis.edge.exclusions([last,order,shim,records,*docs.values()])
    old = docs[axis.ARCHIVE.name]["model"]
    octant = docs[axis.learned.ARCHIVE.name]["model"]
    radial = docs[source.radial.ARCHIVE.name]["model"]
    earlier = docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"]
    pair = docs[previous.prior.parent.prior.prior.wall.ARCHIVE.name]
    if (source.digest(old)!=model["parent_sha256"] or model["parent_sha256"]!=order["policy_sha256"]
            or source.digest(octant)!=old["source_octant_sha256"] or source.digest(radial)!=earlier["base_sha256"]):
        raise ValueError("Inconsistent frozen policy chain")
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    cases = {}
    for wall,c in shim["cases"].items():
        arm = source.transfer.wall.section_arm(donor,(40,80,float(wall)))
        start_ep = shim["episodes"][c["own_commissioned"]["episodes"][0]]
        release = start_ep["start"]
        if (source.transfer.wall.properties(arm)["design_sha256"]!=start_ep["design_sha256"] or
                source.digest(release)!=c["own_commissioned"]["start_sha256"]):
            raise ValueError("Wrong commissioned start")
        measure = rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        runs = {}
        policies = {}
        for name in ("frozen","off_axis"):
            state = release
            rows = []
            for goal in GOALS:
                row = dict(start=state,goal_m=goal,status="blocked",outcome=None)
                rows.append(row)
                if state is None:
                    continue
                tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
                axis.edge.reject_overlap(goal,tool,bank)
                original = axis.learned.adapter.infer(radial,earlier,tool,goal)
                original = axis.learned.infer(original,octant,tool,goal)
                baseline = axis.learned.infer(original,old,tool,goal)
                if baseline is not original and baseline["command_m"] is not None:
                    baseline = dict(baseline,branch="axis_augmented_linear")
                decision = baseline
                if name=="off_axis" and baseline["command_m"] is None:
                    decision = axis.learned.infer(baseline,model,tool,goal)
                    if decision["command_m"] is not None:
                        decision = dict(decision,branch="off_axis_teacher_fit")
                key = source.digest([state,goal,decision["command_m"]])
                if key not in runs:
                    runs[key] = rail.edge.execute(arm,state,goal,decision,measure,pair["rotor_inertia_kg_m2"],shim["limits"])
                outcome = dict(runs[key],decision=decision,baseline_decision=baseline,request=dict(tool_xyz=tool,goal_xyz=goal))
                row.update(status=outcome["status"],outcome=outcome)
                state = previous.prior.handoff(dict(outcome,start=state))
            policies[name] = rows
        cases[wall] = dict(design_sha256=start_ep["design_sha256"],release_sha256=source.digest(release),policies=policies)
    return dict(schema="daedalus.off_axis_handoff.v1",parent_sha256=SHA,model=model,model_sha256=source.digest(model),
                added=added,fit_count=len(records),family="ordered_keyway_witnesses",goals=GOALS,task_sha256=source.digest(GOALS),
                split="predeclared_authored_evaluation",payload_kg=shim["payload_kg"],drive=shim["drive"],
                limits=shim["limits"],deadlines_s=[.5,1.],cases=cases)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))

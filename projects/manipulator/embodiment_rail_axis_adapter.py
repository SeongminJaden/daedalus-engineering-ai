"""Train-only reflected teacher averages for an octant policy on a reused ordered route."""
import json

import numpy as np
from scipy.spatial import ConvexHull
from core.assembly import forward_kinematics
from . import embodiment_rail_sequence as rail

edge = rail.edge
source = rail.source
learned = edge.learned
SHA = "bf60ca9b3dcf40aa71d899d2dbd93fe69288eeec49207703b937a2e446e1e253"
ARCHIVE = rail.ARCHIVE.with_name("embodiment-rail-axis-adapter-v1.json")


def fit(train):
    parent,rows = learned.fit(train)
    groups = {}
    for row in rows:
        delta = row["delta_mm"]
        axis = int(np.argmax(np.abs(delta)))
        groups.setdefault((axis,delta[axis]),[]).append(row)
    derived = []
    for (axis,level),group in sorted(groups.items()):
        points = np.array([r["delta_mm"] for r in group])
        mean = points.mean(axis=0)
        expected = np.zeros(3)
        expected[axis] = level
        if len(group)!=4 or not np.array_equal(mean,expected):
            raise ValueError("Incomplete transverse reflection group")
        label = np.mean([r["label_m"] for r in group],axis=0)
        origin = train["rows"][0]["tool_xyz"]
        derived.append(dict(delta_mm=mean.astype(int).tolist(),goal_m=(origin+mean/1000).tolist(),
                            label_m=label.tolist(),parents_sha256=sorted(source.digest(r) for r in group)))
    records = rows + derived
    x = np.array([r["delta_mm"] for r in records])/1000
    y = np.array([r["label_m"] for r in records])
    matrix,_,rank,_ = np.linalg.lstsq(x,y,rcond=None)
    if rank!=3 or not np.allclose(x@matrix,y,rtol=0,atol=1e-14):
        raise ValueError("Invalid transformed linear teacher")
    vertices = np.unique(abs(x),axis=0)
    model = dict(schema="daedalus.rail_axis_linear.v1",matrix=matrix.tolist(),source_octant_sha256=source.digest(parent),
                 train_sha256=parent["train_sha256"],records_sha256=source.digest(records),
                 absolute_octant_facets=ConvexHull(vertices).equations.tolist(),boundary_guard_m=parent["boundary_guard_m"])
    return model,records,derived


def audit():
    model,records,added = fit(learned.adapter.training())
    sealed_sha = source.digest(model)
    pin = source.radial.previous.pinned
    old_route = pin(rail.ARCHIVE,SHA)
    def read(name):
        return pin(source.ARCHIVE.with_name(name),old_route["sources"][name])
    adapted = read("embodiment-radial-lateral-adaptation-v1.json")
    radial = read(source.radial.ARCHIVE.name)
    octant = read(learned.ARCHIVE.name)["model"]
    training = read("embodiment-behavior-clone-train-v1.json")
    bank = edge.exclusions([training,adapted["training"],records])
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,3.5))
    if (source.digest(octant)!=model["source_octant_sha256"] or model["source_octant_sha256"]!=old_route["policy_sha256"]
            or source.transfer.wall.properties(arm)["design_sha256"]!=old_route["design_sha256"]
            or source.digest(rail.SITES)!=old_route["task_sha256"]):
        raise ValueError("Incompatible original model, design or task")
    measure = edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    parts = edge.prior.transfer.prior.sizing.references()
    cases = {}
    for part,case in old_route["cases"].items():
        start = case["legs"][0]["start"]
        if source.digest(start)!=case["start_sha256"]:
            raise ValueError("Incorrect commissioning release")
        def step(state,goal):
            tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
            edge.reject_overlap(goal,tool,bank)
            base = learned.adapter.infer(radial["model"],adapted["adapted_model"],tool,goal)
            original = learned.infer(base,octant,tool,goal)
            decision = learned.infer(original,model,tool,goal)
            if decision is not original and decision["command_m"] is not None:
                decision = dict(decision,branch="axis_augmented_linear")
            previous = next(r for r in case["legs"] if r["goal_m"]==goal)
            control = previous["outcome"]
            if control is not None and state==previous["start"] and original!=control["octant_decision"]:
                raise ValueError("Original policy parity failed")
            if (control and state==previous["start"] and decision["command_m"] is not None
                    and decision["command_m"]==control["decision"]["command_m"] and control["run"]):
                run = control["run"]
                if source.digest(run["trace"])!=run["trace_sha256"]:
                    raise ValueError("Invalid same-command control")
                outcome = dict(status=control["status"],decision=decision,ik=control["ik"],run=run)
                reused = True
            else:
                inertia = parts[part]["ideal_output_rotor_inertia_kg_m2"]
                outcome = edge.execute(arm,state,goal,decision,measure,inertia,old_route["limits"])
                reused = False
            return dict(outcome,original=original,request=dict(tool_xyz=tool,goal_xyz=goal),reused_physics=reused)
        legs = rail.sequence(start,step)
        if case["legs"][0]["outcome"]["octant_decision"]["command_m"] is not None:
            raise ValueError("Original policy-only entry was issued")
        cases[part] = dict(original_policy_only_statuses=["abstained","blocked"],
                           original_policy_only_passes=0,start_sha256=case["start_sha256"],original_entry=case["legs"][0]["outcome"]["octant_decision"],
                           supervised_source_passes=case["passes"],required=2,legs=legs,adapted_passes=sum(r["status"]=="passed" for r in legs))
    return dict(schema="daedalus.rail_axis_adapter.v1",evaluation_use="reused_development",training_split="train",
                model=model,model_sha256=sealed_sha,derived_training_records=added,fit_records=len(records),
                source_rail_sha256=SHA,source_hashes=old_route["sources"],design_sha256=old_route["design_sha256"],
                task_sha256=old_route["task_sha256"],limits=old_route["limits"],payload_kg=.125,cases=cases,independent_evaluation=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))

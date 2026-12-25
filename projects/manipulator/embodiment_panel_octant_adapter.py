"""Train-only axis-permutation extension of the signed lateral teacher and reused panel evaluation."""
from itertools import permutations, product
import json

import numpy as np
from scipy.spatial import ConvexHull

from . import embodiment_commissioned_drive_panel as panel

prior = panel.prior
source = panel.source
adapter = prior.transfer.adapter
PARENT_SHA = "a98cb7e7ebbe427cab6ef7c96940549c410df079e1a140ef98b09286a02b6461"
ARCHIVE = source.ARCHIVE.with_name("embodiment-panel-octant-adapter-v1.json")


def fit(train):
    if train!=adapter.training() or train["split"]!="train":
        raise ValueError("Expected exact authorized training fixture")
    rows = {}
    for i,s in enumerate(train["rows"]):
        delta = np.subtract(s["goal_xyz"],s["tool_xyz"])
        for axes in permutations(range(3)):
            order = list(axes)
            # Original displacements and teacher outputs are integral millimetres.
            displacement = delta[order]
            key = tuple(int(round(v*1000)) for v in displacement)
            if not np.allclose(displacement,np.array(key)/1000,rtol=0,atol=1e-14):
                raise ValueError("Non-grid teacher example")
            label = np.array(s["action_m"])[order]
            if key not in rows:
                rows[key] = dict(delta_mm=list(key),goal_m=(np.array(s["tool_xyz"])+np.array(key)/1000).tolist(),
                                 label_m=label.tolist(),source_index=i,axes=list(axes))
            elif not np.allclose(label,rows[key]["label_m"],rtol=0,atol=1e-14):
                raise ValueError("Conflicting transformed labels")
    records = [rows[k] for k in sorted(rows)]
    x = np.array([r["delta_mm"] for r in records])/1000
    y = np.array([r["label_m"] for r in records])
    matrix,_,rank,_ = np.linalg.lstsq(x,y,rcond=None)
    if rank!=3 or not np.allclose(x@matrix,y,rtol=0,atol=1e-14):
        raise ValueError("Transformed labels inconsistent with Cartesian linear action")
    # Each reflected octant has the same vertices. Verify before folding coordinates.
    vertices = sorted({tuple(abs(v) for v in k) for k in rows})
    if any(tuple(a*b for a,b in zip(v,sign)) not in rows for v in vertices for sign in product((-1,1),repeat=3)):
        raise ValueError("Asymmetric training support")
    model = dict(schema="daedalus.panel_octant_linear.v1",matrix=matrix.tolist(),train_sha256=source.digest(train),
                 augmented_sha256=source.digest(records),teacher_sha256=train["teacher_sha256"],
                 absolute_octant_facets=ConvexHull(np.array(vertices)/1000).equations.tolist(),boundary_guard_m=1e-12)
    return model,records


def infer(old,model,tool,goal):
    if old["command_m"] is not None:
        return old
    x = np.subtract(goal,tool)
    facets = np.array(model["absolute_octant_facets"])
    margin = float(max(facets[:,:3]@abs(x)+facets[:,3]))
    if margin>model["boundary_guard_m"]:
        return dict(status="abstained",command_m=None,branch=None,margin_m=margin)
    return dict(status="issued",branch="octant_linear",margin_m=margin,command_m=(tool+x@model["matrix"]).tolist())


def verify_disjoint(records,goal,tool):
    d = np.subtract(goal,tool)
    if any(np.allclose(r["goal_m"],goal,rtol=0,atol=1e-12) or
           np.allclose(np.array(r["delta_mm"])/1000,d,rtol=0,atol=1e-12) for r in records):
        raise ValueError("Training/evaluation goal or displacement overlap")


def audit():
    model,records = fit(adapter.training())
    model_hash = source.digest(model)
    pin = source.radial.previous.pinned
    frozen = pin(panel.ARCHIVE,PARENT_SHA)
    if frozen["sites"]!=panel.SITES or frozen["task_sha256"]!=source.digest(panel.SITES):
        raise ValueError("Changed development panel")
    def read(name):
        return pin(source.ARCHIVE.with_name(name),frozen["sources"][name])
    parents,ak80 = read(prior.PARENT),read(panel.choice.PARENT)
    previous = read("embodiment-radial-lateral-adaptation-v1.json")["adapted_model"]
    base = read(source.radial.ARCHIVE.name)["model"]
    if source.digest(previous)!=frozen["policy_sha256"] or previous["train_sha256"]!=model["train_sha256"]:
        raise ValueError("Frozen policy or lateral teacher fixture mismatch")
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,3.5))
    props = source.transfer.wall.properties(arm)
    if props["design_sha256"]!=frozen["design_sha256"]:
        raise ValueError("Different design")
    parts = prior.transfer.prior.sizing.references()
    measure = prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    shoulder, = [i for i,j in enumerate(arm.actuated_joints()) if j.name=="j2_shoulder"]
    cases = {}
    for part,ep in ((panel.choice.AK10,parents["candidate"]),(panel.choice.AK80,ak80)):
        src = frozen["cases"][part]
        state = prior.release_state(ep,parents["rows"][part]["phase_trace_sha256"])
        if state!=src["start"]:
            raise ValueError("Mismatched release")
        results,summaries = {},{}
        for name,goal in panel.SITES.items():
            old = src["sites"][name]
            tool = old["request"]["tool_xyz"]
            verify_disjoint(records,goal,tool)
            if old["request"]["goal_xyz"]!=goal or old["decision"]!=adapter.infer(base,previous,tool,goal):
                raise ValueError("Archived decision parity failed")
            decision = infer(old["decision"],model,tool,goal)
            if decision==old["decision"]:
                results[name] = dict(status=old["status"],decision=decision,reused=True,
                                     source_site_sha256=source.digest(old),new_run=None)
                summaries[name] = src["site_summaries"][name]
                continue
            task = dict(request=old["request"],decision=decision,ik=None,run=None,status="abstained")
            if decision["command_m"] is not None:
                ik = source.radial.bc.solve_position(arm,decision["command_m"],state["q_rad"],.0001,[4.]*6,70,2700.)
                task.update(ik=ik,status="ik_failed")
                if ik["position_status"]=="reached" and ik["within_joint_limits"]:
                    inertia = parts[part]["ideal_output_rotor_inertia_kg_m2"]
                    run = prior.transfer.replay(arm,measure,state,ik["retarget_q_rad"],goal,frozen["limits"],inertia,inertia)
                    task.update(run=run,status="passed" if run["passed"] else "failed")
            summaries[name] = panel.choice.summarize(dict(ep,task=task),parts[part],props["beam"]["mass_kg"],shoulder,frozen["mass_cap_kg"])
            results[name] = dict(status=task["status"],decision=decision,reused=False,source_site_sha256=source.digest(old),new_run=task)
        cases[part] = dict(start_sha256=src["start_sha256"],sites=results,site_summaries=summaries)
    decisions = {}
    for group,sites in panel.GROUPS.items():
        rows = {p:panel.grouped(case["site_summaries"],sites) for p,case in cases.items()}
        decisions[group] = dict(rows=rows,frontier=panel.choice.frontier(rows))
    return dict(schema="daedalus.panel_octant_adapter.v1",evaluation_use="reused_development",parent_sha256=PARENT_SHA,
                design_sha256=frozen["design_sha256"],task_sha256=frozen["task_sha256"],old_policy_sha256=frozen["policy_sha256"],
                model=model,model_sha256=model_hash,training_records=records,training_split="train",cases=cases,
                original=frozen["decisions"],adapted=decisions,independent_evaluation=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))

"""Train a lateral-only residual support branch and test two predeclared Cartesian targets."""
from itertools import product
import json

import numpy as np
from scipy.spatial import ConvexHull
from core.assembly import forward_kinematics
from . import embodiment_radial_seam_gauge as seam

source=seam.source
SEAM_SHA="8d2ada5ba8786e284ef868ec75576f7194cb1cc6cb81c09a7194608546bcbda3"
TRAIN_TOOL_MM=(380,110,90)
HELDOUT=dict(family="offset_datum_readout",split="authored_held_out",frame="world_coincident_with_arm_base",
             independent_sites_m=[[.451,.202,.021],[.470,.180,.032]],ticks_per_site=16,
             provenance="Two fixed independent single-point metrology requests, each from its own wall's commissioned state")


def training():
    teacher=source.radial.bc.teacher()
    rows=[]
    for dx,dy,dz in product((-2,2),(-32,-16,16,32),(-2,2)):
        delta=np.array([dx,dy,dz])/1000
        tool=np.array(TRAIN_TOOL_MM)/1000
        rows.append(dict(tool_xyz=tool.tolist(),goal_xyz=(tool+delta).tolist(),action_m=(teacher["gain"]*delta).tolist()))
    return dict(family="lateral_jog_prism",split="train",permitted_use=["synthetic_training","reproducibility"],
                teacher_sha256=teacher["content_sha256"],rows=rows,
                provenance="Original signed lateral jog prism; synthetic proportional-teacher labels in metres")


def fit(dataset, baseline_sha):
    if dataset!=training():
        raise ValueError("Only the exact authored training fixture is permitted")
    x=np.array([np.subtract(r["goal_xyz"],r["tool_xyz"]) for r in dataset["rows"]])
    y=np.array([r["action_m"] for r in dataset["rows"]])
    # Keep opposite signs in separate hulls; do not add support between them.
    facets={sign:ConvexHull(x[mask]).equations.tolist() for sign,mask in (("plus",x[:,1]>0),("minus",x[:,1]<0))}
    return dict(schema="daedalus.lateral_gain_adapter.v1",base_sha256=baseline_sha,train_sha256=source.digest(dataset),
                teacher_sha256=dataset["teacher_sha256"],gain=float((x*y).sum()/(x*x).sum()),facets=facets,
                numeric_boundary_guard_m=1e-12)


def infer(base,adapter,tool,goal):
    original=source.radial.predict(base,tool,goal)
    if adapter["base_sha256"]!=source.digest(base):
        raise ValueError("Frozen base mismatch")
    if original["command_m"] is not None:
        return dict(original,branch="frozen_radial")
    delta=np.subtract(goal,tool)
    equations=np.array(adapter["facets"]["plus" if delta[1]>=0 else "minus"])
    margin=float(np.max(equations[:,:3]@delta+equations[:,3]))
    accepted=margin<=adapter["numeric_boundary_guard_m"]
    return dict(status="issued" if accepted else "abstained_outside_both_supports",
                command_m=(tool+adapter["gain"]*delta).tolist() if accepted else None,
                branch="lateral_fit" if accepted else None,signed_lateral_facet_m=margin,
                signed_radial_distance_m=original["signed_radial_distance_m"])


def audit():
    pin=source.radial.previous.pinned
    frozen=pin(source.radial.ARCHIVE,source.RADIAL_SHA)
    base=frozen["model"]
    if source.digest(base)!=frozen["model_sha256"]:
        raise ValueError("Invalid base policy")
    train=training()
    model=fit(train,frozen["model_sha256"])
    # Seal the adapted model before reading requests or achieved starts.
    sha=source.digest(model)
    path=source.ARCHIVE.with_name("embodiment-radial-seam-gauge-v1.json")
    dev=pin(path,SEAM_SHA)
    if dev["model_sha256"]!=model["base_sha256"] or dev["task"]!=seam.SPEC:
        raise ValueError("Unpaired development report")
    original_train=pin(source.ARCHIVE.with_name("embodiment-behavior-clone-train-v1.json"),seam.PINS["behavior-clone-train"])
    points={tuple(s["goal_xyz"]) for e in original_train["episodes"] for s in e["samples"]} | {tuple(r["goal_xyz"]) for r in train["rows"]}
    eval_points={tuple(g) for g in HELDOUT["independent_sites_m"]}
    if len(eval_points)!=2 or eval_points & (points|{tuple(g) for g in seam.SPEC["goals_m"]}) or points & {tuple(g) for g in seam.SPEC["goals_m"]}:
        raise ValueError("Training and evaluation targets overlap")
    donor=source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    development={}
    evaluated={}
    for w,c in dev["cases"].items():
        arm=source.transfer.wall.section_arm(donor,(40,80,float(w)))
        if source.transfer.wall.properties(arm)["design_sha256"]!=c["design_sha256"]:
            raise ValueError("Changed wall design")
        saved=c["sites"][1]
        req=saved["request"]
        old=source.radial.predict(base,req["tool_xyz"],req["goal_xyz"])
        if old!=saved["decision"] or old["command_m"] is not None:
            raise ValueError("Changed reused development request")
        development[w]=dict(request=req,baseline=old,adapted=infer(base,model,req["tool_xyz"],req["goal_xyz"]),execution=None)
        measure=source.settled.physics.schedule.stock_evaluator(arm)
        state=c["start"]
        sites=[]
        for goal in HELDOUT["independent_sites_m"]:
            policies={}
            for label,policy_sha,decide in (("baseline",frozen["model_sha256"],lambda t,g:source.radial.predict(base,t,g)),
                                            ("adapted",sha,lambda t,g:infer(base,model,t,g))):
                row,=source.execute(arm,measure,[goal],state,dev["limits"],decide,policy_sha)
                if row["request"]["tool_xyz"]!=forward_kinematics(arm,state["q_rad"]).tool_position().tolist():
                    raise ValueError("Changed independent evaluation start")
                policies[label]=row
            sites.append(policies)
        evaluated[w]=dict(start_sha256=source.digest(state),hold_trace_sha256=c["hold_trace_sha256"],design_sha256=c["design_sha256"],sites=sites)
    return dict(schema="daedalus.lateral_training_evaluation.v1",sources={path.name:SEAM_SHA,source.radial.ARCHIVE.name:source.RADIAL_SHA,
                "embodiment-behavior-clone-train-v1.json":seam.PINS["behavior-clone-train"]},training=train,
                adapted_model=model,adapted_model_sha256=sha,development=development,development_split="reused_development",
                heldout_task=HELDOUT,heldout_task_sha256=source.digest(HELDOUT),evaluation=evaluated,
                **{k:dev[k] for k in ("control_hz","plant_hz","kp","kd","limits","payload_kg")},
                scope="Two independent authored one-site tests on two reused commissioned starts; no teacher at inference")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))

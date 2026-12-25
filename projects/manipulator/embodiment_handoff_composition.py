"""Training-only composition of orthogonal synthetic Cartesian teacher commands."""
import itertools
import json
import numpy as np
from scipy.spatial import ConvexHull
from core.assembly import forward_kinematics
from . import embodiment_shim_tab_order as prior

axis,source,rail = prior.axis,prior.source,prior.rail
SHA = "f2622055183488016827bbfb1843fcf24334fd093ed655c93a611a60c760c8da"
GOALS = ([.4428,.1904,.0257],[.4589,.1752,.0248])
ARCHIVE = prior.ARCHIVE.with_name("embodiment-handoff-composition-v1.json")


def fit(training):
    old,records,axial = axis.fit(training)
    short = [r for r in axial if max(map(abs,r["delta_mm"]))==16]
    added = []
    for a,b in itertools.combinations(short,2):
        x,y = map(np.asarray,(a["delta_mm"],b["delta_mm"]))
        if x@y!=0:
            continue
        total = x+y
        vertices = [next(r for r in axial if np.array_equal(r["delta_mm"],2*v)) for v in (x,y)]
        added.append(dict(delta_mm=total.tolist(),goal_m=(np.array(training["rows"][0]["tool_xyz"])+total/1000).tolist(),
                          label_m=(np.array(a["label_m"])+b["label_m"]).tolist(),
                          source_record_sha256=[source.digest(a),source.digest(b)],
                          midpoint_vertex_sha256=[source.digest(r) for r in vertices]))
    all_rows = records+added
    x = np.array([r["delta_mm"] for r in all_rows])/1000
    y = np.array([r["label_m"] for r in all_rows])
    matrix,_,rank,_=np.linalg.lstsq(x,y,rcond=None)
    if rank!=3 or len(added)!=12 or not np.allclose(x@matrix,y,atol=1e-14,rtol=0):
        raise ValueError("Derived teacher labels incompatible with linear Cartesian model")
    model=dict(matrix=matrix.tolist(),absolute_octant_facets=ConvexHull(np.unique(abs(x),axis=0)).equations.tolist(),
               boundary_guard_m=old["boundary_guard_m"],train_sha256=source.digest(all_rows),parent_sha256=source.digest(old))
    return model,added,all_rows


def audit():
    model,added,training=fit(axis.learned.adapter.training())
    pin=source.radial.previous.pinned
    last=pin(prior.ARCHIVE,SHA)
    shim=pin(prior.parent.ARCHIVE,last["parent_sha256"])
    docs={n:pin(ARCHIVE.with_name(n),h) for n,h in shim["sources"].items()}
    bank=axis.edge.exclusions([training,last,shim,*docs.values()])
    old=docs[axis.ARCHIVE.name]["model"]
    radial=docs[source.radial.ARCHIVE.name]["model"]
    earlier=docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"]
    octant=docs[axis.learned.ARCHIVE.name]["model"]
    wall=docs[prior.parent.prior.prior.wall.ARCHIVE.name]
    if source.digest(old)!=model["parent_sha256"] or source.digest(old)!=last["policy_sha256"] or source.digest(octant)!=old["source_octant_sha256"] or earlier["base_sha256"]!=source.digest(radial):
        raise ValueError("Frozen parent lineage mismatch")
    donor=source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    cases={}
    for gauge,c in shim["cases"].items():
        arm=source.transfer.wall.section_arm(donor,(40,80,float(gauge)))
        episode=shim["episodes"][c["own_commissioned"]["episodes"][0]]
        release=episode["start"]
        if source.digest(release)!=c["own_commissioned"]["start_sha256"] or source.transfer.wall.properties(arm)["design_sha256"]!=episode["design_sha256"]:
            raise ValueError("Invalid commissioning start or design")
        measure=rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        cache={}
        policies={}
        for policy in ("frozen","composed"):
            start=release
            rows=[]
            for goal in GOALS:
                row=dict(start=start,goal_m=goal,status="blocked",outcome=None)
                rows.append(row)
                if start is None:
                    continue
                tool=forward_kinematics(arm,start["q_rad"]).tool_position().tolist()
                axis.edge.reject_overlap(goal,tool,bank)
                base=axis.learned.adapter.infer(radial,earlier,tool,goal)
                inherited=axis.learned.infer(base,octant,tool,goal)
                baseline=axis.learned.infer(inherited,old,tool,goal)
                if baseline is not inherited and baseline["command_m"] is not None:
                    baseline=dict(baseline,branch="axis_augmented_linear")
                decision=baseline
                if policy=="composed" and baseline["command_m"] is None:
                    decision=axis.learned.infer(baseline,model,tool,goal)
                    if decision["command_m"] is not None:
                        decision=dict(decision,branch="composed_linear")
                key=source.digest([start,goal,decision["command_m"]])
                if key not in cache:
                    cache[key]=rail.edge.execute(arm,start,goal,decision,measure,wall["rotor_inertia_kg_m2"],shim["limits"])
                result=dict(cache[key],decision=decision,request=dict(tool_xyz=tool,goal_xyz=goal))
                row.update(status=result["status"],outcome=result)
                start=prior.handoff(dict(result,start=start))
            policies[policy]=rows
        cases[gauge]=dict(design_sha256=episode["design_sha256"],release_sha256=source.digest(release),policies=policies)
    return dict(schema="daedalus.handoff_composition.v1",model=model,model_sha256=source.digest(model),
                added=added,fit_count=len(training),training_split="train",evaluation_split="predeclared_authored_evaluation",
                family="ordered_guide_plate_marks",goals=GOALS,task_sha256=source.digest(GOALS),
                deadlines_s=[.5,1.],source_sha256=SHA,limits=shim["limits"],cases=cases)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))

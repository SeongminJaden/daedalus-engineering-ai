"""Replay the frozen 2 mm reversal witnesses and same-offset controls."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_cartesian_shelf_shape_tolerance as tolerance

wall = tolerance.wall
SOURCE = ("embodiment-cartesian-shelf-shape-tolerance-v1.json",
          "e017e0d49b48ccc6f6c8e6061b82b07f318ac38fe487320cd297439d83fad95d")


def selections(src):
    selected = {k:src["comparisons"]["2"][k]["independent"]["maximum"] for k in tolerance.METRICS}
    pairs = {(tuple(w["short_offset_mm"]),tuple(w["tall_offset_mm"])) for w in selected.values()}
    if len(pairs)!=1:
        raise ValueError("Frozen extremal pairs no longer coincide")
    short,tall = pairs.pop()
    return selected,dict(reversal=(short,tall),matched_short_offset=(short,short),matched_tall_offset=(tall,tall))


def evaluate(c, corner, source, route):
    bc = wall.base.retime.policy.learned.bc
    ref = bc._changed_forearm_length(bc.build_arm(),.02)
    dims = corner["section"]["dims_mm"]
    arm, props = tolerance.properties(ref,dims)
    if props != corner["section"] or source["reference_sha256"]!=c["reference_sha256"]:
        raise ValueError("Changed corner geometry or reference")
    trial = route["policies"][c["policy"]]
    if wall.digest(trial)!=c["reference_sha256"]:
        raise ValueError("Changed policy knots")
    parent, = (r for r in c["runs"] if r["plant_hz"]==800)
    if source["feedback_sha256"]!=parent["feedback_sha256"] or source["structural_sha256"]!=parent["structural_sha256"]:
        raise ValueError("Changed nominal witness source")
    fb = wall.base.replay(arm,trial,c["segment_s"],800,hold_acceleration=wall.structure.slowing.shelf.position.position_acceleration)
    beam = wall.structure.replay(arm,trial,c["segment_s"],fb,props["beam"])
    wall.refinement.verify_peaks(beam)
    if fb["sites"][0]!=parent["sites"][0] or [r["time_s"] for r in fb["sites"]]!=[r["time_s"] for r in parent["sites"]]:
        raise ValueError("Changed start or deadlines")
    return dict(nominal_shape=c["shape_id"],offset_mm=corner["offset_mm"],dims_mm=dims,mass_kg=props["mass_kg"],
                design_sha256=props["design_sha256"],nominal_design_sha256=c["design_sha256"],
                inertia_centroid_kg_m2=props["inertia_centroid_kg_m2"],policy=c["policy"],segment_s=c["segment_s"],
                record_id=c["record_id"],reference_sha256=c["reference_sha256"],nominal_feedback_sha256=source["feedback_sha256"],
                nominal_structural_sha256=source["structural_sha256"],feedback_sha256=wall.digest(fb),sites=fb["sites"],
                passes_all=fb["passes_all"],failure=fb["failure"],clipped_commands=fb["clipped_commands"],
                peak_requested_nm=max(abs(x) for cmd in fb["commands"] for x in cmd["requested_nm"]),
                structural_sha256=wall.digest(beam),peaks=beam["peaks"],samples=beam["samples"],
                max_elbow_residual_nm=beam["max_elbow_residual_nm"],max_deadline_discrepancy_m=beam["max_deadline_discrepancy_m"])


def compare(runs, pairs):
    rows = {}
    for name,(short,tall) in pairs.items():
        groups=[[r for r in runs if r["nominal_shape"]==shape and tuple(r["offset_mm"])==offset]
                for shape,offset in (("50x70x2",short),("40x80x2",tall))]
        if any(len(group)!=2 or {r["policy"] for r in group}!={"teacher","clone"} for group in groups):
            raise ValueError("Missing policy or duplicate replay")
        rows[name] = {}
        for key in wall.refinement.METRICS:
            if any(r["failure"] or key not in r["peaks"] for g in groups for r in g):
                rows[name][key]=None
                continue
            winners = [max(g,key=lambda r:r["peaks"][key][key]) for g in groups]
            a,b = (w["peaks"][key][key] for w in winners)
            rows[name][key]=dict(short_value=a,tall_value=b,tall_minus_short=b-a,governing_policies=[w["policy"] for w in winners])
    return rows


def study():
    load=wall.base.retime.policy.segments.load
    src=load(*SOURCE)
    shapes=load(*tolerance.SOURCE)
    frozen=load(*wall.base.retime.SOURCE)
    if any(src["sources"][k]!=v for k,v in (tolerance.SOURCE,wall.base.retime.SOURCE)):
        raise ValueError("Changed source lineage")
    selected,pairs=selections(src)
    routes={r["record_id"]:r for r in frozen["records"] if r["task_id"]==src["task_id"] and r["split"]=="held_out"}
    jobs=[]
    for c in shapes["cells"]:
        shape=c["shape_id"]
        if shape not in ("50x70x2","40x80x2"):
            continue
        group=src["groups"][shape]
        ix,source=next((i,r) for i,r in enumerate(group["sources"]) if r["plant_hz"]==800 and r["policy"]==c["policy"])
        side_index = 0 if shape=="50x70x2" else 1
        for off in sorted({pair[side_index] for pair in pairs.values()}):
            corner, = (x for x in group["corners"] if tuple(x["offset_mm"])==off)
            jobs.append((c,corner,source,routes[c["record_id"]],corner["responses"][ix]))
    with ProcessPoolExecutor(max_workers=4) as pool:
        futures=[pool.submit(evaluate,*j[:4]) for j in jobs]
        runs=[dict(**f.result(),frozen_800hz=j[-1]) for f,j in zip(futures,jobs,strict=True)]
    return dict(schema="daedalus.cartesian_shelf_corner_replay.v1",sources={**src["sources"],SOURCE[0]:SOURCE[1]},
                task_id=src["task_id"],split=src["split"],selected=selected,controller=shapes["controller"],plant_hz=800,
                runs=runs,comparisons=compare(runs,pairs),
                scope="Preselected synthetic corner replay; worst across two frozen policies at 800 Hz. The parent frozen-load screen also included 400 Hz. "
                      "New mass and inertia in matched feedback and plant, new distributed loads at sampled states. No population, continuous bound, fit or allowable.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,allow_nan=False,separators=(",",":")))

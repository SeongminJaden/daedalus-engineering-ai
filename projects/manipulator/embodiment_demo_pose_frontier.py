"""Global discrete length/gauge Pareto fronts for each fixed TCP payload.

All designs address the same four development pose knots at the same times, with
length-specific IK schedules. All four objectives are minimized without weights.
3.4 and 3.6 mm are modeled scenarios. The comparisons establish neither continuous
optimality, fabrication tolerances, actuator capability nor allowable stress.
"""
import json
import math
from . import embodiment_demo_pose_wall_tolerance as tol

mid=tol.midwall
wall=tol.wall
TOL_SOURCE="embodiment-demo-pose-wall-tolerance-v1.json"
TOL_SHA="8376b550610990726adfc877b66fc6e0aae9581cb24d8c6ea1ee64abf35ddc52"
OBJECTIVES=("forearm_mass_kg",*mid.OBJECTIVES)


def summarize(case,mass):
    result=case["by_mass_kg"].get(str(mass))
    reasons=[]
    if len(case["knot_checks"])!=4 or any(k["status"]!="accepted" for k in case["knot_checks"]):
        reasons.append("incomplete_accepted_pose_knots")
    if not result or result["count"]!=3*wall.N:
        reasons.append("incomplete_interval_samples")
    peaks=(result or {}).get("peaks") or {}
    values=[case["section"]["mass_kg"],*[peaks.get(k,{}).get(k) for k in mid.OBJECTIVES]]
    if not all(isinstance(v,(float,int)) and math.isfinite(v) and v>=0 for v in values):
        reasons.append("missing_or_invalid_objectives")
    return dict(design_sha256=case["design_sha256"],trace_sha256=(result or {}).get("trace_sha256"),
                source_joint_records_sha256=case["source_joint_records_sha256"],
                objective_values=None if reasons else values,exclusions=reasons)


def rank(rows):
    for row in rows:
        v=row["objective_values"]
        row["dominated_by"]=None if v is None else [
            c["design_sha256"] for c in rows if (w:=c["objective_values"]) is not None
            and all(a<=b for a,b in zip(w,v,strict=True)) and any(a<b for a,b in zip(w,v,strict=True))]
    return [r["design_sha256"] for r in rows if r["dominated_by"]==[]]


def study():
    hashes={mid.SOURCE:mid.SHA,tol.PARENT:tol.SHA,TOL_SOURCE:TOL_SHA}
    base,middle,edges=[wall.payload.load(k,v) for k,v in hashes.items()]
    route=wall.payload.load(wall.base.tracking.PARENT,wall.base.tracking.SHA)
    demo,_=wall.demo.load_demo(wall.base.tracking.parent.source.DATA/wall.base.tracking.parent.source.SOURCE,"development")
    if any(a["knots_sha256"]!=route["knots_sha256"] or a["split"]!=demo["split"]
           or a["demo_id"]!=demo["demo_id"] or a["grid_points_per_interval"]!=wall.N for a in (base,middle,edges)):
        raise ValueError("Incompatible task or grid")
    cases={(c["change_m"],c["wall_mm"]):(c,[mid.SOURCE]) for c in base["cases"]}
    cases.update({(c["change_m"],3.5):(c,[tol.PARENT]) for c in middle["new_designs"]})
    for group in edges["designs"]:
        for c in group["cases"]:
            key=(group["change_m"],c["wall_mm"])
            if key in cases:
                prior,sources=cases[key]
                if any(prior[f]!=c[f] for f in ("design_sha256","source_joint_records_sha256","by_mass_kg","section","knot_checks")):
                    raise ValueError("Shared middle-wall control disagrees")
                sources.append(TOL_SOURCE)
            else:
                cases[key]=(c,[TOL_SOURCE])
    expected={(d,w) for d in (-.02,0.) for w in (3.,3.4,3.5,3.6,4.)}
    if set(cases)!=expected or len({c["design_sha256"] for c,_ in cases.values()})!=len(expected):
        raise ValueError("Incomplete or duplicate design roster")
    schedules={r["change_m"]:wall.demo._digest(r["records"]) for r in route["cases"]}
    groups=[]
    for mass in wall.MASSES:
        rows=[]
        for (change,gauge),(c,sources) in sorted(cases.items()):
            if c["source_joint_records_sha256"]!=schedules[change]:
                raise ValueError("Joint schedule does not match forearm length")
            rows.append(dict(change_m=change,wall_mm=gauge,length_m=c["section"]["length_m"],source_files=sources,
                             stock_sha256=cases[change,4][0]["design_sha256"],**summarize(c,mass)))
        groups.append(dict(payload_kg=mass,nondominated_designs=rank(rows),candidates=rows))
    return dict(schema="daedalus.demo_pose_frontier.v1",scope=__doc__,sources={**edges["sources"],**hashes},
                demo_id=demo["demo_id"],split=demo["split"],knots_sha256=route["knots_sha256"],
                trajectory_group_id=wall.demo._digest([demo["frame"],demo["units"],demo["samples"]]),
                grid_points_per_interval=wall.N,minimize=OBJECTIVES,groups=groups)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))

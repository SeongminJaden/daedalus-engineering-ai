"""Route-wide 257-point-per-leg CAD check on the previously tightest local detour.

Reuse archived 65-grid observations and matching local refinement rows. Each
new midpoint/subdivision uses the same joint-linear route and all 15 hollow-stock
pairs. Report nonadjacent and adjacent outcomes separately; no inter-sample or
physical clearance bound follows from these discrete measurements.
"""
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import json

from . import embodiment_arch_waypoint_gap_roster as local

SOURCE = "embodiment-arch-waypoint-gap-roster-v1.json"
SHA = "165dac3834ff5b1aaabe6e480ba11c63d6d355e1987b285c71eb4bd70fc023b1"
DEN = 256


def fresh(job):
    change,height,extension,design_sha,left,right,indices = job
    grid=local.grid
    arm=grid.fixed.bc._changed_forearm_length(grid.fixed.bc.build_arm(),change)
    arm.tool_offset_m+=extension
    arm.link("base_column").genome.section.outer_height_m=height/1000
    if grid.fixed.bc._digest(arm.model_dump(mode="json"))!=design_sha:
        raise ValueError("Different CAD model")
    kernel=grid.base.stock.cad.require_kernel()
    result=[]
    for i in indices:
        u=i/DEN
        q=[(1-u)*a+u*b for a,b in zip(left,right,strict=True)]
        pairs=grid.approach.contacts(arm,q,kernel)
        result.append(dict(index=i,fraction=u,q_sha256=grid.fixed.bc._digest(q),pairs=pairs,source="fresh"))
    return result


def summary(legs, adjacent):
    observed=[(leg,r["index"],p) for leg,rows in enumerate(legs) for r in rows for p in r["pairs"] if p["adjacent"]==adjacent]
    gap=min(p["distance_mm"] for _,_,p in observed)
    return dict(status_counts=dict(Counter(p["status"] for _,_,p in observed)),minimum_mm=gap,
                witnesses=[dict(leg_index=l,index=i,pair=p["pair"]) for l,i,p in observed if p["distance_mm"]==gap])


def study():
    grid=local.grid
    refined=grid.fixed.load(SOURCE,SHA)
    parent=grid.fixed.load(local.local.SOURCE,local.local.SHA)
    case,=[c for c in refined["cases"] if c["local_minimum_mm"]==min(r["local_minimum_mm"] for r in refined["cases"])]
    if (case["name"],case["forearm_change_m"],case["changed_joint"],case["offset_rad"])!=("x-6_z+0",0.,"j3_elbow",-.25):
        raise ValueError("Worst control changed")
    registered,=[c for c in parent["cases"] if c["target_sha256"]==case["target_sha256"] and c["design_sha256"]==case["design_sha256"]]
    detour,=[t for t in registered["candidates"] if t["via_sha256"]==case["via_sha256"]]
    if (refined["sources"][local.local.SOURCE]!=local.local.SHA or parent["task"]!=refined["task"]
            or detour["status"]!="sampled_positive_gaps"):
        raise ValueError("Source linkage mismatch")
    extension=grid.fixed.load(*grid.base.stock.SOURCE)["extension_local_x_m"]
    vertices=[registered["start_q_rad"],detour["via_rad"],registered["end_q_rad"]]
    jobs,which,storage=[],[],[]
    for leg,original in enumerate(detour["legs"]):
        existing={}
        for r in original:
            i=4*r["index"]
            existing[i]=dict(index=i,fraction=r["fraction"],q_sha256=r["q_sha256"],pairs=r["pairs"],source="coarse")
        for span in case["spans"]:
            if span["leg_index"]!=leg:
                continue
            if span["parent_leg_sha256"]!=grid.fixed.bc._digest(original):
                raise ValueError("Local refinement leg differs")
            for r in span["rows"]:
                j=r["global_index_512"]
                if j%2:
                    continue
                i=j//2
                if i in existing:
                    if any(existing[i][k]!=r[k] for k in ("fraction","q_sha256","pairs")):
                        raise ValueError("Coarse and local records disagree")
                else:
                    existing[i]=dict(index=i,fraction=r["fraction"],q_sha256=r["q_sha256"],pairs=r["pairs"],source="local")
        missing=[i for i in range(DEN+1) if i not in existing]
        for chunk in range(3):
            jobs.append((case["forearm_change_m"],parent["candidate_height_mm"],extension,case["design_sha256"],
                         vertices[leg],vertices[leg+1],missing[chunk::3]))
            which.append(leg)
        storage.append(existing)
    with ProcessPoolExecutor(max_workers=3) as pool:
        for leg,new in zip(which,pool.map(fresh,jobs),strict=True):
            storage[leg].update({r["index"]:r for r in new})
    legs=[[records[i] for i in range(DEN+1)] for records in storage]
    for leg,rows in enumerate(legs):
        for r in rows:
            u=r["fraction"]
            q=[(1-u)*a+u*b for a,b in zip(vertices[leg],vertices[leg+1],strict=True)]
            if (grid.fixed.bc._digest(q)!=r["q_sha256"] or len(r["pairs"])!=15 or
                    sum(not p["adjacent"] for p in r["pairs"])!=10):
                raise ValueError("Pose or body pair mismatch")
    return dict(schema="daedalus.arch_waypoint_global_gap.v1",scope=__doc__,sources={SOURCE:SHA,**refined["sources"]},
                task=refined["task"],checkpoint_file_sha256=refined["checkpoint_file_sha256"],contract_sha256=refined["contract_sha256"],
                **{k:case[k] for k in ("target_sha256","name","design_sha256","forearm_change_m","via_sha256","offset_rad","changed_joint","seed_sha256","gate")},
                q_vertices=vertices,height_mm=parent["candidate_height_mm"],legs=legs,legs_sha256=grid.fixed.bc._digest(legs),
                original_minimum_mm=case["coarse_witnesses"][0]["distance_mm"],prior_local_minimum_mm=case["local_minimum_mm"],
                source_counts=dict(Counter(r["source"] for leg in legs for r in leg)),adjacent=summary(legs,True),nonadjacent=summary(legs,False))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,separators=(",",":"),allow_nan=False))

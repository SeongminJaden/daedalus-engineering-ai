"""Refine neighborhoods of every tied coarse global-minimum pose on passing detours.

Each witness on either leg contributes ±1/64 of that leg, clipped to its endpoints.
Within these neighborhoods evaluate all stock pairs at 1/512 spacing, retaining the
original samples verbatim. Other regions keep only the original coarse measurements.
Previously failed detours are retained as controls. No continuous path or hardware bound.
"""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_arch_waypoint_local_gap as local

CONTROL = "embodiment-arch-waypoint-local-gap-v1.json"
CONTROL_SHA = "ad384932601df49ca74547f9594b0b42fd04e0c40fab6b2d5d6a5c4508ecbccc"
grid = local.roster.single.mapping.grid


def witnesses(legs):
    minimum = min(p["distance_mm"] for leg in legs for s in leg for p in s["pairs"] if not p["adjacent"])
    return [dict(leg=i,index=s["index"],pair=p["pair"],distance_mm=minimum)
            for i,leg in enumerate(legs) for s in leg for p in s["pairs"]
            if not p["adjacent"] and p["distance_mm"]==minimum]


def neighborhoods(found):
    indices = {}
    for w in found:
        center = 8*w["index"]
        indices.setdefault(w["leg"],set()).update(range(max(0,center-8),min(512,center+8)+1))
    return {leg:sorted(ix) for leg,ix in indices.items()}


def analyze(job):
    c,t,extension,control = job
    fixed = grid.fixed
    arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(),c["forearm_change_m"])
    arm.tool_offset_m+=extension
    arm.link("base_column").genome.section.outer_height_m=local.roster.single.resized.HEIGHT/1000
    if fixed.bc._digest(arm.model_dump(mode="json"))!=c["design_sha256"]:
        raise ValueError("Geometry differs")
    found = witnesses(t["legs"])
    groups = neighborhoods(found)
    spans = []
    kernel = None
    for leg,indices in groups.items():
        original = t["legs"][leg]
        left,right = (c["start_q_rad"],t["via_rad"]) if leg==0 else (t["via_rad"],c["end_q_rad"])
        if control:
            if (set(groups)!={control["leg_index"]} or control["parent_leg_sha256"]!=fixed.bc._digest(original)
                    or indices!=[r["global_index_512"] for r in control["rows"]]):
                raise ValueError("Control neighborhood differs")
            rows = control["rows"]
        else:
            kernel = kernel or grid.base.stock.cad.require_kernel()
            rows = []
            for j in indices:
                u = j/512
                q = left if j==0 else right if j==512 else [(1-u)*a+u*b for a,b in zip(left,right,strict=True)]
                identity = fixed.bc._digest(q)
                if j%8==0:
                    old = original[j//8]
                    if identity!=old["q_sha256"]:
                        raise ValueError("Unmatched source pose")
                    pairs = old["pairs"]
                else:
                    pairs = grid.approach.contacts(arm,q,kernel)
                rows.append(dict(global_index_512=j,fraction=u,q_sha256=identity,pairs=pairs))
        levels = []
        for den in (64,128,256,512):
            selected = [r for r in rows if r["global_index_512"]%(512//den)==0]
            stats = local.summarize(selected)
            min_pair = min((s for s in stats if not s["adjacent"]),key=lambda s:s["minimum_mm"])
            levels.append(dict(whole_leg_denominator=den,local_sample_count=len(selected),minimum_nonadjacent=min_pair,pairs=stats))
        if control and levels != control["levels"]:
            raise ValueError("Control results differ")
        spans.append(dict(leg_index=leg,parent_leg_sha256=fixed.bc._digest(original),rows=rows,levels=levels))
    min_gap = min(s["levels"][-1]["minimum_nonadjacent"]["minimum_mm"] for s in spans)
    ok = all(p["status"]=="positive_gap" for s in spans for r in s["rows"] for p in r["pairs"] if not p["adjacent"])
    return dict(**{k:c[k] for k in ("name","target_sha256","design_sha256","forearm_change_m","seed_sha256","gate")},
                changed_joint=t["changed_joint"],offset_rad=t["offset_rad"],via_sha256=t["via_sha256"],
                coarse_witnesses=found,spans=spans,reused_control=control is not None,
                local_minimum_mm=min_gap,local_nonadjacent_positive=ok)


def study():
    src = grid.fixed.load(local.SOURCE,local.SHA)
    control = grid.fixed.load(CONTROL,CONTROL_SHA)
    if control["sources"][local.SOURCE]!=local.SHA or control["task"]!=src["task"]:
        raise ValueError("Control lineage differs")
    route_key = grid.base.stock.SOURCE
    extension = grid.fixed.load(*route_key)["extension_local_x_m"]
    jobs,failed = [],[]
    for c in src["cases"]:
        for t in c["candidates"]:
            if t["status"]!="sampled_positive_gaps":
                failed.append(dict(design_sha256=c["design_sha256"],target_sha256=c["target_sha256"],via_sha256=t["via_sha256"],
                                   changed_joint=t["changed_joint"],offset_rad=t["offset_rad"],status=t["status"],original_levels=t["levels"]))
                continue
            same = all(c[k]==control[k] for k in ("design_sha256","target_sha256")) and t["via_sha256"]==control["via_sha256"]
            jobs.append(({k:v for k,v in c.items() if k!="candidates"},t,extension,control if same else None))
    if len(jobs)!=28 or len(failed)!=28 or sum(j[-1] is not None for j in jobs)!=1:
        raise ValueError("Unexpected pass/fail roster")
    with ProcessPoolExecutor(max_workers=3) as pool:
        results=list(pool.map(analyze,jobs))
    return dict(schema="daedalus.arch_waypoint_gap_roster.v1",scope=__doc__,sources={CONTROL:CONTROL_SHA,local.SOURCE:local.SHA,**src["sources"]},
                task=src["task"],contract_sha256=src["contract_sha256"],checkpoint_file_sha256=src["checkpoint_file_sha256"],
                cases=results,coarse_failures=failed,original_omitted_controls=src["original_omitted_controls"])


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,separators=(",",":"),allow_nan=False))

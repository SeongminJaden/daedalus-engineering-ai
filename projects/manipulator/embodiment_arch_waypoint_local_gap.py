"""Nested local stock-gap measurements around the original worst passing detour.

Restrict to [36/64,38/64] of the first joint-linear leg. Original 65-point grid
observations remain unchanged; each new pose is measured once, retaining all
15 exact stock-pair records. Outside this neighborhood only the original coarse
samples exist. No continuous clearance bound, dynamics or hardware qualification.
"""
import json
from collections import Counter

from . import embodiment_arch_abstention_waypoint_roster as roster

SOURCE = "embodiment-arch-abstention-waypoint-roster-v1.json"
SHA = "d8db5fa26b97d6395c34c53011a02cc3d5292f2ab92bd461a50bf141afb09a6b"
LOW,HIGH = 36*8,38*8


def summarize(rows):
    records = []
    for idx,first in enumerate(rows[0]["pairs"]):
        values = [(r["global_index_512"],r["pairs"][idx]) for r in rows]
        if any(p["pair"] != first["pair"] for _,p in values):
            raise ValueError("Pair identities differ")
        gap = min(p["distance_mm"] for _,p in values)
        records.append(dict(pair=first["pair"],adjacent=first["adjacent"],minimum_mm=gap,
                            witness_indices_512=[i for i,p in values if p["distance_mm"]==gap],
                            status_counts=dict(Counter(p["status"] for _,p in values)),
                            largest_common_volume_mm3=max(p["common_volume_mm3"] for _,p in values)))
    return records


def study():
    grid = roster.single.mapping.grid
    src = grid.fixed.load(SOURCE,SHA)
    case, = [r for r in src["cases"] if r["forearm_change_m"]==0 and r["name"]=="x-6_z-6"]
    c, = [r for r in case["candidates"] if r["changed_joint"]=="j3_elbow" and r["offset_rad"]==-.25]
    leg = c["legs"][0]
    if (c["status"]!="sampled_positive_gaps" or
            min((p["distance_mm"],r["index"]) for r in leg for p in r["pairs"] if not p["adjacent"])!=(.58650754,37)):
        raise ValueError("Unexpected coarse control")
    route_file = grid.base.stock.SOURCE
    arm = grid.fixed.bc._changed_forearm_length(grid.fixed.bc.build_arm(),0.)
    arm.tool_offset_m += grid.fixed.load(*route_file)["extension_local_x_m"]
    arm.link("base_column").genome.section.outer_height_m=src["candidate_height_mm"]/1000
    digest = grid.fixed.bc._digest
    if digest(arm.model_dump(mode="json"))!=case["design_sha256"] or digest(c["via_rad"])!=c["via_sha256"]:
        raise ValueError("Changed geometry or waypoint")
    kernel = grid.base.stock.cad.require_kernel()
    rows = []
    for j in range(LOW,HIGH+1):
        u = j/512
        q = [(1-u)*a+u*b for a,b in zip(case["start_q_rad"],c["via_rad"],strict=True)]
        if j%8 == 0:
            parent = leg[j//8]
            if digest(q)!=parent["q_sha256"] or parent["fraction"]!=u:
                raise ValueError("Changed original sample")
            pairs = parent["pairs"]
        else:
            pairs = grid.approach.contacts(arm,q,kernel)
        rows.append(dict(global_index_512=j,fraction=u,q_sha256=digest(q),pairs=pairs))
    levels = []
    for den in (64,128,256,512):
        samples = [r for r in rows if r["global_index_512"]%(512//den)==0]
        stats = summarize(samples)
        witness = min((s for s in stats if not s["adjacent"]),key=lambda s:s["minimum_mm"])
        levels.append(dict(whole_leg_denominator=den,local_sample_count=len(samples),minimum_nonadjacent=witness,
                           pairs=stats))
    return dict(schema="daedalus.arch_waypoint_local_gap.v1",scope=__doc__,sources={SOURCE:SHA,**src["sources"]},
                task=src["task"],checkpoint_file_sha256=src["checkpoint_file_sha256"],contract_sha256=src["contract_sha256"],
                **{k:case[k] for k in ("name","pair_id","target_sha256","design_sha256","seed_sha256","gate")},
                leg_index=0,start_q_rad=case["start_q_rad"],via_rad=c["via_rad"],via_sha256=c["via_sha256"],
                parent_leg_sha256=digest(leg),rows=rows,levels=levels)


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))

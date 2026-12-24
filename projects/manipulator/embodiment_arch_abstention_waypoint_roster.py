"""Apply the fixed four-waypoint geometry screen to both arms and all seven refusals.

One complete prior four-candidate record is reused. The other candidates use the
same midpoint offsets, nested grids and 15 stock pairs per pose. Passing applies
only to sampled nonadjacent gaps; adjacent stock, unobserved motion, joint hardware,
dynamics and executed trajectories have no acceptance criterion here.
"""
from concurrent.futures import ProcessPoolExecutor
import json
import sys

from . import embodiment_arch_abstention_waypoint as single

SOURCE = "embodiment-arch-abstention-waypoint-v1.json"
SHA = "dd3c29a91df471266f6335721313e24f19ac1b2ad65c76f6d9949048b400c620"


def study(*, progress=False):
    fixed = single.mapping.grid.fixed
    control = fixed.load(SOURCE,SHA)
    parent = fixed.load(single.SOURCE,single.SHA)
    if (control["sources"][single.SOURCE] != single.SHA or control["task"] != parent["task"]
            or control["height_mm"] != parent["candidate_height_mm"]):
        raise ValueError("Different task or section")
    roster = fixed.load(*single.mapping.SOURCE)
    route = fixed.load(*single.mapping.grid.base.stock.SOURCE)
    cases, jobs, pending = [], [], []
    for r in parent["cases"]:
        design, = [d for d in roster["cases"] if d["design_sha256"] == r["design_sha256"]]
        if r["gate"]!="abstained" or fixed.bc._digest(design["seed_rad"])!=r["seed_sha256"]:
            raise ValueError("Different gate or seed")
        case = {k:r[k] for k in ("name","pair_id","design_sha256","forearm_change_m","target_sha256","goal_m","seed_sha256","gate")}
        case.update(start_q_rad=design["seed_rad"],end_q_rad=r["ik"]["retarget_q_rad"],
                    straight_control=dict(levels=r["levels"],samples_sha256=fixed.bc._digest(r["samples"])),candidates=[])
        cases.append(case)
        if (case["target_sha256"],case["design_sha256"]) == (control["target_sha256"], control["design_sha256"]):
            if any(case[k]!=control[k] for k in case if k!="candidates"):
                raise ValueError("Reused candidate lineage mismatch")
            case["candidates"] = control["candidates"]
            continue
        for joint in (1,2):
            for offset in (-.25,.25):
                jobs.append((joint,offset,r,design["seed_rad"],route["extension_local_x_m"]))
                pending.append(case)
    if len(cases)!=14 or len(jobs)!=52:
        raise ValueError("Unexpected candidate roster")
    with ProcessPoolExecutor(max_workers=5) as pool:
        for index,(case,candidate) in enumerate(zip(pending,pool.map(single.evaluate,jobs),strict=True),1):
            case["candidates"].append(candidate)
            if progress and index % 4 == 0:
                print(f"Finished {index} of {len(jobs)} new candidates",file=sys.stderr,flush=True)
    summaries = []
    for arm in (-.02,0.):
        arm_cases = [c for c in cases if c["forearm_change_m"]==arm]
        passed = [t for c in arm_cases for t in c["candidates"] if t["status"]=="sampled_positive_gaps"]
        counts = {}
        for c in arm_cases:
            for t in c["candidates"]:
                k = f'{t["changed_joint"]} {t["offset_rad"]:+.2f}'
                counts[k] = counts.get(k,0) + int(t["status"]=="sampled_positive_gaps")
        summaries.append(dict(forearm_change_m=arm,passed=len(passed),by_offset=counts,
                              targets_with_pass=sum(any(t["status"]=="sampled_positive_gaps" for t in c["candidates"]) for c in arm_cases),
                              minimum_among_passing_mm=min((l["nonadjacent"]["minimum_distance_mm"] for t in passed
                                                           for l in t["levels"][-1]["legs"]),default=None)))
    return dict(schema="daedalus.arch_abstention_waypoint_roster.v1",scope=__doc__,sources={SOURCE:SHA,**control["sources"]},
                task=parent["task"],checkpoint_file_sha256=parent["checkpoint_file_sha256"],contract_sha256=parent["contract_sha256"],
                candidate_height_mm=control["height_mm"],cases=cases,summaries=summaries,
                original_omitted_controls=parent["original_omitted_controls"])


if __name__ == "__main__":
    print(json.dumps(study(progress=True),sort_keys=True,separators=(",",":"),allow_nan=False))

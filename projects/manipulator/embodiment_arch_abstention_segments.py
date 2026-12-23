"""Nested endpoint/interior stock checks on the fourteen elbow-reflected IK routes.

The straight segment begins at the original saved arm seed, not the numerical IK
seed perturbation. Exact hollow-stock pair observations at sampled configurations
do not certify inter-sample clearance, fixture or hardware fit, or executable motion.
"""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_arch_abstention_postures as posture

SOURCE = "embodiment-arch-abstention-postures-v1.json"
SHA = "ce98967cb2135aa40d7fd32b49d3d5265728d044bd517b5b66176618db0b70ca"
GRIDS = (9,17,33,65)
mapping = posture.prior.mapping


def level(samples, count):
    selected = samples[::64//(count-1)]
    result = dict(points=count, sample_indices=[s["index"] for s in selected])
    for adjacent,label in ((False,"nonadjacent"),(True,"adjacent")):
        pairs = [p for s in selected for p in s["pairs"] if p["adjacent"]==adjacent]
        failed = [s["index"] for s in selected if any(p["adjacent"]==adjacent and p["status"]!="positive_gap" for p in s["pairs"])]
        result[label] = dict(counts=dict(Counter(p["status"] for p in pairs)),nonpositive_sample_indices=failed,
                             minimum_distance_mm=min(p["distance_mm"] for p in pairs))
    return result


def segment(job):
    case, extension, q0, seed_pairs, row = job
    fixed = mapping.grid.fixed
    arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(),case["forearm_change_m"])
    arm.tool_offset_m += extension
    if fixed.bc._digest(arm.model_dump(mode="json")) != case["design_sha256"] or fixed.bc._digest(q0) != case["seed_sha256"]:
        raise ValueError("Arm or trajectory start mismatch")
    chosen, = [a for a in row["attempts"] if a["name"]=="elbow_reflected"]
    if not chosen["qualifies"] or row["gate"]!="abstained":
        raise ValueError("Unqualified alternate or issued action")
    q1 = chosen["ik"]["retarget_q_rad"]
    kernel = mapping.grid.base.stock.cad.require_kernel()
    samples = []
    for i in range(65):
        u = i/64
        q = q0 if i==0 else q1 if i==64 else [(1-u)*a+u*b for a,b in zip(q0,q1,strict=True)]
        pairs = mapping.grid.approach.contacts(arm,q,kernel)
        if len(pairs)!=15 or sum(not p["adjacent"] for p in pairs)!=10:
            raise ValueError("Incomplete geometry roster")
        samples.append(dict(index=i,fraction=u,q_sha256=fixed.bc._digest(q),pairs=pairs))
    if samples[0]["pairs"] != seed_pairs or samples[-1]["pairs"] != chosen["stock"]["pairs"]:
        raise ValueError("CAD endpoint parity failure")
    return dict(**case,name=row["name"],target_sha256=row["target_sha256"],gate=row["gate"],
                numerical_seed_sha256=chosen["seed_sha256"],start_q_rad=q0,end_q_rad=q1,
                end_q_sha256=fixed.bc._digest(q1),samples=samples,levels=[level(samples,n) for n in GRIDS])


def study():
    load = mapping.grid.fixed.load
    parent = load(SOURCE,SHA)
    roster = load(*mapping.SOURCE)
    previous = load(*mapping.PARENT)
    route_key = mapping.grid.base.stock.SOURCE
    route = load(*route_key)
    jobs,omitted = [],[]
    for c in parent["cases"]:
        identity = {k:c[k] for k in ("pair_id","design_sha256","seed_sha256","forearm_change_m")}
        start, = [a for a in previous["cases"] if a["design_sha256"] == c["design_sha256"]]
        seed, = [a for a in roster["cases"] if a["design_sha256"] == c["design_sha256"]]
        if start["seed_sha256"] != c["seed_sha256"] or start["pair_id"] != c["pair_id"]:
            raise ValueError("Archived seed stock mismatch")
        for row in c["rows"]:
            if row["attempts"]:
                jobs.append((identity,route["extension_local_x_m"],seed["seed_rad"],start["seed_stock_pairs"],row))
            else:
                omitted.append(dict(**identity,name=row["name"],gate=row["gate"],status=row["source_status"],
                                    target_sha256=row["target_sha256"]))
    with ProcessPoolExecutor(max_workers=3) as pool:
        cases = list(pool.map(segment,jobs))
    return dict(schema="daedalus.arch_abstention_segments.v1",scope=__doc__,sources={
        SOURCE:SHA,**parent["sources"],mapping.PARENT[0]:mapping.PARENT[1]},task=parent["task"],
        checkpoint_file_sha256=parent["checkpoint_file_sha256"],contract_sha256=parent["contract_sha256"],
        cases=cases,omitted=omitted)


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,separators=(",",":"),allow_nan=False))

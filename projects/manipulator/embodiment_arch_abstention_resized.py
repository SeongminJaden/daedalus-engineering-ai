"""Pair 90 and 171.5625 mm base stock on fourteen abstained joint-linear segments.

Only the base-column outer section height changes. Each reflected-elbow endpoint
is solved again from the same numerical seed; the motion starts at the original
registered physical seed. All fifteen hollow-stock pairs are measured at each
of 65 poses. Positive sampled gaps alone do not establish swept or hardware clearance.
"""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_arch_abstention_segments as base

SOURCE = "embodiment-arch-abstention-segments-v1.json"
SHA = "37cc92dd6107a2698bb4a8e3ebe4d687852a14d4d738272044e697b90a4f18a7"
HEIGHT = 171.5625
mapping = base.mapping


def evaluate(job):
    old, candidate, target, extension, start_pairs = job
    fixed = mapping.grid.fixed
    arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(),old["forearm_change_m"])
    arm.tool_offset_m += extension
    if fixed.bc._digest(arm.model_dump(mode="json")) != old["design_sha256"]:
        raise ValueError("Baseline arm mismatch")
    arm.link("base_column").genome.section.outer_height_m = HEIGHT/1000
    q0 = candidate["seed_rad"]
    if fixed.bc._digest(arm.model_dump(mode="json")) != candidate["design_sha256"] or q0 != old["start_q_rad"]:
        raise ValueError("Candidate model or start differs")
    seed = dict(base.posture.seeds(q0))["elbow_reflected"]
    if fixed.bc._digest(seed) != old["numerical_seed_sha256"]:
        raise ValueError("Changed IK seed")
    original = target["direct_ik"]
    ik = fixed.bc.solve_position(arm,target["goal_m"],seed,original["position_tolerance_m"],original["output_limits_nm"],
                                 original["iterations_per_seed"],2700.)
    result = dict(name=old["name"],target_sha256=old["target_sha256"],goal_m=target["goal_m"],gate=target["status"],
                  forearm_change_m=old["forearm_change_m"],original_design_sha256=old["design_sha256"],
                  design_sha256=candidate["design_sha256"],pair_id=candidate["pair_id"],seed_sha256=old["seed_sha256"],
                  numerical_seed_sha256=old["numerical_seed_sha256"],original_endpoint_sha256=old["end_q_sha256"],
                  original_levels=old["levels"],ik=ik,samples=None,levels=None)
    if ik["position_status"] != "reached" or not ik["within_joint_limits"]:
        result["status"] = "ik_unresolved_or_outside_limits"
        return result
    q1 = ik["retarget_q_rad"]
    if q1 != old["end_q_rad"]:
        raise ValueError("Endpoints changed; cannot isolate stock on the same path")
    kernel = mapping.grid.base.stock.cad.require_kernel()
    samples = []
    for i,control in enumerate(old["samples"]):
        u = i/64
        q = q0 if i==0 else q1 if i==64 else [(1-u)*a+u*b for a,b in zip(q0,q1,strict=True)]
        if fixed.bc._digest(q) != control["q_sha256"]:
            raise ValueError("Mismatched sample pose")
        pairs = mapping.grid.approach.contacts(arm,q,kernel)
        if len(pairs)!=15 or sum(not p["adjacent"] for p in pairs)!=10:
            raise ValueError("Missing pair")
        for p,reference in zip(pairs,control["pairs"],strict=True):
            if p["pair"] != reference["pair"] or ("base_column" not in p["pair"] and p != reference):
                raise ValueError("Non-base solids changed")
        samples.append(dict(index=i,fraction=u,q_sha256=control["q_sha256"],pairs=pairs))
    if samples[0]["pairs"] != start_pairs:
        raise ValueError("Archived resized start contacts differ")
    levels = [base.level(samples,n) for n in base.GRIDS]
    result.update(status="sampled_nonadjacent_failure" if levels[-1]["nonadjacent"]["nonpositive_sample_indices"]
                  else "all_sampled_nonadjacent_gaps_positive",samples=samples,levels=levels)
    return result


def study():
    load = mapping.grid.fixed.load
    fixed = mapping.grid.fixed
    old = load(SOURCE,SHA)
    roster = load(*mapping.SOURCE)
    previous = load(*mapping.PARENT)
    sites = load(base.posture.MAP,old["sources"][base.posture.MAP])
    route_key = mapping.grid.base.stock.SOURCE
    route = load(*route_key)
    jobs = []
    for row in old["cases"]:
        candidate, = [c for c in roster["cases"] if c["height_mm"]==HEIGHT and c["forearm_change_m"]==row["forearm_change_m"]]
        arm, = [c for c in sites["cases"] if c["design_sha256"]==candidate["design_sha256"]]
        start, = [c for c in previous["cases"] if c["design_sha256"]==candidate["design_sha256"]]
        target, = [s for s in arm["sites"] if s["target_sha256"]==row["target_sha256"]]
        if (target["status"] != "abstained" or target["request"] is not None or target["response"] is not None
                or fixed.bc._digest(candidate["seed_rad"]) != row["seed_sha256"] or sites["task"] != old["task"]):
            raise ValueError("Gate, task or seed lineage mismatch")
        jobs.append((row,candidate,target,route["extension_local_x_m"],start["seed_stock_pairs"]))
    with ProcessPoolExecutor(max_workers=3) as pool:
        cases = list(pool.map(evaluate,jobs))
    return dict(schema="daedalus.arch_abstention_resized.v1",scope=__doc__,sources={SOURCE:SHA,**old["sources"]},
                design_variable="base_column.genome.section.outer_height_m",baseline_height_mm=90.,candidate_height_mm=HEIGHT,
                task=old["task"],checkpoint_file_sha256=old["checkpoint_file_sha256"],contract_sha256=old["contract_sha256"],
                cases=cases,original_omitted_controls=old["omitted"])


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,separators=(",",":"),allow_nan=False))

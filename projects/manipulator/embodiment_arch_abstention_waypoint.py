"""Four predeclared one-waypoint detours for one archived nominal arch target.

Perturb the joint midpoint on either shoulder or elbow. Both linear legs retain
the original endpoints. Only sampled nonadjacent stock gaps qualify candidates;
adjacent contacts stay visible. The finite search omits physical joint interfaces,
dynamics, path timing, and inter-sample guarantees. No policy calls or IK reruns.
"""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_arch_abstention_resized as resized

SOURCE = "embodiment-arch-abstention-resized-v1.json"
SHA = "b087df3441599e08ab0c82f57d6c1a86a0a4e9a0c51c4f30c275842ca39e7aa7"
SITE = "x-6_z-6"
mapping = resized.mapping


def evaluate(job):
    joint,delta,record,seed,extension = job
    fixed = mapping.grid.fixed
    arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(),record["forearm_change_m"])
    arm.tool_offset_m += extension
    arm.link("base_column").genome.section.outer_height_m = resized.HEIGHT/1000
    if fixed.bc._digest(arm.model_dump(mode="json")) != record["design_sha256"] or fixed.bc._digest(seed)!=record["seed_sha256"]:
        raise ValueError("Baseline identity mismatch")
    end = record["ik"]["retarget_q_rad"]
    via = [(a+b)/2 for a,b in zip(seed,end,strict=True)]
    via[joint] += delta
    result = dict(changed_joint=arm.actuated_joints()[joint].name,offset_rad=delta,via_rad=via,
                  via_sha256=fixed.bc._digest(via),levels=None,legs=None)
    if not all(arm.within_limits(q,tol=0.) for q in (seed,via,end)):
        return dict(**result,status="joint_limits")
    kernel = mapping.grid.base.stock.cad.require_kernel()
    legs = []
    levels = []
    for left,right in ((seed,via),(via,end)):
        samples = []
        for i in range(65):
            u = i/64
            q = left if i==0 else right if i==64 else [(1-u)*x+u*y for x,y in zip(left,right,strict=True)]
            if legs and i==0:
                pairs = legs[0][-1]["pairs"]
            else:
                pairs = mapping.grid.approach.contacts(arm,q,kernel)
            if len(pairs)!=15 or sum(not p["adjacent"] for p in pairs)!=10:
                raise ValueError("Incomplete contact roster")
            samples.append(dict(index=i,fraction=u,q_sha256=fixed.bc._digest(q),pairs=pairs))
        legs.append(samples)
    if legs[0][0]!=record["samples"][0] or legs[-1][-1]!=record["samples"][-1]:
        raise ValueError("Changed stock at path endpoints")
    for n in resized.base.GRIDS:
        checks = [resized.base.level(leg,n) for leg in legs]
        ok = all(not check["nonadjacent"]["nonpositive_sample_indices"] for check in checks)
        levels.append(dict(points_per_leg=n,passes=ok,legs=checks))
    result.update(legs=legs,levels=levels,status="sampled_positive_gaps" if levels[-1]["passes"] else "sampled_nonadjacent_failure")
    return result


def study():
    load = mapping.grid.fixed.load
    parent = load(SOURCE,SHA)
    record, = [r for r in parent["cases"] if r["forearm_change_m"]==0. and r["name"]==SITE]
    if record["status"]!="sampled_nonadjacent_failure" or record["gate"]!="abstained":
        raise ValueError("Expected failed straight control for abstained target")
    roster = load(*mapping.SOURCE)
    candidate, = [r for r in roster["cases"] if r["design_sha256"]==record["design_sha256"]]
    route = load(*mapping.grid.base.stock.SOURCE)
    jobs = [(j,d,record,candidate["seed_rad"],route["extension_local_x_m"]) for j in (1,2) for d in (-.25,.25)]
    with ProcessPoolExecutor(max_workers=3) as pool:
        trials = list(pool.map(evaluate,jobs))
    return dict(schema="daedalus.arch_abstention_waypoint.v1",scope=__doc__,sources={SOURCE:SHA,**parent["sources"]},
                task=parent["task"],checkpoint_file_sha256=parent["checkpoint_file_sha256"],contract_sha256=parent["contract_sha256"],
                **{k:record[k] for k in ("gate","name","goal_m","target_sha256","forearm_change_m","design_sha256","seed_sha256","pair_id")},
                height_mm=resized.HEIGHT,start_q_rad=candidate["seed_rad"],end_q_rad=record["ik"]["retarget_q_rad"],
                straight_control=dict(levels=record["levels"],samples_sha256=mapping.grid.fixed.bc._digest(record["samples"])),
                candidates=trials)


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,separators=(",",":"),allow_nan=False))

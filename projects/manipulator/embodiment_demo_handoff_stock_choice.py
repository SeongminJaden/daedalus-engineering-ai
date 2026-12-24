"""Require positive nonadjacent hollow-stock gaps on every saved handoff pose.

Exact OpenCascade body distances and intersection volumes use the source link
frames and kernel classification tolerances. All adjacent pairs are retained
separately. Discrete bare-link checks exclude intersample motion, ground,
mounts, end effectors, cables, enclosures and actual mechanism qualification.
"""
import json
from collections import Counter

from . import embodiment_demo_handoff_design_choice as choice
from . import embodiment_arch_interior_point_approach as stock

SOURCE = ("embodiment-demo-handoff-design-choice-v1.json",
          "589490daab3097b7b6e6b61cefa7f9c4b2ddd3f9965bbe37cf17076d834b14b7")


def study():
    prior = choice.prior
    sim = prior.sim
    design_results = prior.load(*SOURCE)
    handoff = prior.load(*choice.SOURCE)
    baseline = prior.load(prior.gate.PARENT, prior.gate.PARENT_SHA)
    kernel = stock.cad.require_kernel()
    if kernel.name!="build123d" or len({s["trajectory_group_id"] for s in (design_results,handoff,baseline)})!=1:
        raise ValueError("Unsupported kernel or different trajectory")
    poses, candidates, qualified = {}, [], []
    for candidate in design_results["candidates"]:
        design = candidate["design_sha256"]
        pair, = [c for c in handoff["cases"] if c["design_sha256"]==design]
        run, = [r for r in baseline["runs"] if r["trace_sha256"]==candidate["trace_sha256"]]
        arm = sim._changed_forearm_length(sim.build_arm(),candidate["change_m"])
        if sim._digest(arm.model_dump(mode="json"))!=design or pair["trace_sha256"]!=run["trace_sha256"]:
            raise ValueError("Different arm or clone trace")
        branches = {}
        for name,suffix in (("clone",run["rows"][pair["switch_tick"]:]),("teacher",pair["teacher_rows"])):
            rows = []
            counts = {False:Counter(),True:Counter()}
            for r,expected in zip([pair["boundary"],*suffix],candidate["branches"][name]["samples"],strict=True):
                q = r["q_rad"]
                if sim._digest(q)!=expected["q_sha256"] or (r["tick"],r["time_s"])!=(expected["tick"],expected["time_s"]):
                    raise ValueError("Different achieved state")
                key = sim._digest([design,q])
                if key not in poses:
                    pairs = stock.contacts(arm,q,kernel)
                    if len(pairs)!=15 or sum(not p["adjacent"] for p in pairs)!=10:
                        raise ValueError("Incomplete pair roster")
                    poses[key] = dict(design_sha256=design,q_rad=q,pairs=pairs)
                pairs = poses[key]["pairs"]
                for p in pairs:
                    counts[p["adjacent"]][p["status"]] += 1
                rows.append(dict(tick=r["tick"],pose_id=key,nonadjacent_pass=all(
                    p["status"]=="positive_gap" for p in pairs if not p["adjacent"])))
            branches[name] = dict(samples=rows,nonadjacent_counts=dict(counts[False]),adjacent_counts=dict(counts[True]),
                                  failed_ticks=[r["tick"] for r in rows if not r["nonadjacent_pass"]])
        passed = all(not b["failed_ticks"] for b in branches.values())
        if passed:
            qualified.append(candidate)
        candidates.append(dict(design_sha256=design,change_m=candidate["change_m"],branches=branches,sampled_pass=passed))
    cap = design_results["registered"]["cap_m"]
    return dict(schema="daedalus.demo_handoff_stock_choice.v1",scope=__doc__,kernel=kernel.name,
                sources={SOURCE[0]:SOURCE[1],**design_results["sources"]},poses=poses,candidates=candidates,
                tracking_only=design_results["registered"],with_sampled_stock=choice.choose(qualified,cap),
                **{k:design_results[k] for k in ("demo_id","split","trajectory_group_id","initial_q_rad")})


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,separators=(",",":"),allow_nan=False))

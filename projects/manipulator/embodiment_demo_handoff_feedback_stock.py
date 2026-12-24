"""Compare hollow link-stock contact at paired kinematic and feedback knots.

Each 20 Hz recorded plant configuration is measured using exact OpenCascade
solid distance and common volume; its reference uses the prior CAD archive at
the identical design, reference joints and tick. The intervening 400 Hz plant
states were not archived. No contact dynamics, swept path or hardware inference.
"""
import json
from collections import Counter

from . import embodiment_arch_interior_point_approach as geometry
from . import embodiment_demo_handoff_reference_feedback as feedback

SOURCE = ("embodiment-demo-handoff-reference-feedback-v1.json",
          "a6be3ab4e35c1ad4df02cc4aa0b741a29c28b014bc7e9405c23617472ec00c6c")


def summarize(rows, field):
    statuses = {False:Counter(),True:Counter()}
    closest = None
    failed = []
    for r in rows:
        pairs = r[field]
        if len(pairs)!=15 or sum(p["adjacent"] for p in pairs)!=5:
            raise ValueError("Unexpected stock-pair roster")
        for p in pairs:
            statuses[p["adjacent"]][p["status"]] += 1
            if not p["adjacent"] and (closest is None or p["distance_mm"]<closest["distance_mm"]):
                closest = dict(tick=r["tick"],pair=p["pair"],distance_mm=p["distance_mm"])
        if any(p["status"]!="positive_gap" for p in pairs if not p["adjacent"]):
            failed.append(r["tick"])
    return dict(first_minimum=closest,failed_ticks=failed,adjacent=dict(statuses[True]),nonadjacent=dict(statuses[False]))


def study():
    contract = feedback.demand.contract
    prior = contract.grid.repair.source.choice.prior
    sim = prior.sim
    logs = prior.load(*SOURCE)
    grid = prior.load(*contract.SOURCE)
    demand = prior.load(*feedback.SOURCE)
    if logs["trajectory_group_id"]!=grid["trajectory_group_id"] or logs["sources"][contract.SOURCE[0]]!=contract.SOURCE[1]:
        raise ValueError("Different task or CAD lineage")
    kernel = geometry.cad.require_kernel()
    cache, cases = {}, []
    for name,b in logs["branches"].items():
        refs = demand["branches"][name]["rows"]
        if sim._digest(refs)!=b["reference_sha256"]:
            raise ValueError("Changed joint reference")
        for h,run in zip(logs["model_order_height_mm"],b["runs"],strict=True):
            design, = [c for c in grid["cases"] if c["design_sha256"]==run["plant_sha256"]]
            arm = sim._changed_forearm_length(sim.build_arm(),-.02)
            arm.link("base_column").genome.section.outer_height_m = h/1000
            if sim._digest(arm.model_dump(mode="json"))!=run["plant_sha256"]:
                raise ValueError("Changed CAD assembly")
            rows = []
            for dynamic,ref,k in zip(run["rows"],refs,grid["branches"][name],strict=True):
                if (dynamic["time_s"]!=ref["time_s"] or dynamic["tick"]!=ref["tick"] or dynamic["tick"]!=k["tick"]
                        or grid["configs"][k["pose_id"]]!=ref["q_rad"]):
                    raise ValueError("Unmatched static and dynamic knots")
                q = dynamic["q_rad"]
                key = sim._digest([run["plant_sha256"],q])
                if key not in cache:
                    cache[key] = geometry.contacts(arm,q,kernel)
                actual = cache[key]
                planned = design["poses"][k["pose_id"]]
                if q==ref["q_rad"] and actual!=planned:
                    raise ValueError("Equal-state CAD measurements disagree")
                rows.append(dict(tick=dynamic["tick"],time_s=dynamic["time_s"],q_rad=q,
                                 state_id=key,source_state_sha256=sim._digest(dynamic),reference_pose_id=k["pose_id"],
                                 actual_pairs=actual,reference_pairs=planned))
            cases.append(dict(branch=name,height_mm=h,plant_sha256=run["plant_sha256"],rows=rows,
                              actual=summarize(rows,"actual_pairs"),reference=summarize(rows,"reference_pairs")))
    return dict(schema="daedalus.demo_handoff_feedback_stock.v1",scope=__doc__,sources={SOURCE[0]:SOURCE[1],**logs["sources"]},
                cases=cases,unique_achieved_poses=len(cache),
                **{k:logs[k] for k in ("controller_sha256","trajectory_group_id","split","clone_outside_hull_updates",
                                       "control_hz","plant_hz","payload_kg")})


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,separators=(",",":"),allow_nan=False))

"""Two independent IK endpoints on the registered extended-TCP arm/stock grid."""
import json
from itertools import product

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_arch_interior_point_approach as approach
from . import embodiment_arch_shoulder_bridge as base

fixed = base.fixed
LENGTH_CHANGES_M = (-.02, 0., .02)
HEIGHTS_MM = base.readiness.HEIGHTS_MM


def study():
    ik = fixed.load(*approach.lineage.SOURCE)
    path = fixed.load(*base.stock.SOURCE)
    heights = fixed.load(*base.PARENT)
    kernel = base.stock.cad.require_kernel()
    goals = {r["case"]:r["target_m"] for r in ik["rows"]}
    cases = []
    for delta,height in product(LENGTH_CHANGES_M, HEIGHTS_MM):
        original = fixed.bc._changed_forearm_length(fixed.bc.build_arm(),delta)
        original.tool_offset_m += path["extension_local_x_m"]
        original_id = fixed.bc._digest(original.model_dump(mode="json"))
        arm = original.model_copy(deep=True)
        arm.link("base_column").genome.section.outer_height_m = height / 1000
        digest = fixed.bc._digest(arm.model_dump(mode="json"))
        route = [r for r in path["rows"] if r["task"]==ik["parent_task"] and r["mode"]=="fresh_inference"
                 and r["design_sha256"]==original_id]
        case = dict(forearm_change_m=delta,height_mm=height,design_sha256=digest,parent_design_sha256=original_id,
                    seed_rad=None,seed_sha256=None,pair_id=None,sites=None,nonadjacent_clear=None)
        cases.append(case)
        if not route:
            case["status"] = "unassessed_no_exact_arm_registered_seed"
            continue
        row, = route
        control, = (c for c in heights["cases"] if c["pair_id"]==row["pair_id"] and c["mode"]==row["mode"]
                    and c["height_mm"]==height)
        if digest != control["design_sha256"]:
            raise ValueError("Resized stock lineage differs")
        site = row["sites"][approach.lineage.ik.SITE]
        seed = site["trial"]["updates"][-1]["q_after_rad"]
        if site["status"]!="reached" or site["goal_m"]!=goals["registered_site"]:
            raise ValueError("Missing registered site seed")
        case.update(seed_rad=seed,seed_sha256=fixed.bc._digest(seed),pair_id=row["pair_id"],sites=[])
        for name in ("registered_site","independent_probe","unreachable_control"):
            goal = goals[name]
            solution = fixed.bc.solve_position(arm,goal,seed,.0001,[10.]*6,70,2700.)
            q = solution["retarget_q_rad"]
            frames = forward_kinematics(arm,q)
            old = forward_kinematics(original,q)
            if not all(np.array_equal(frames.link_transforms[k],v) for k,v in old.link_transforms.items()) or not np.array_equal(frames.tool,old.tool):
                raise ValueError("Stock change alters kinematics")
            pairs = approach.contacts(arm,q,kernel) if solution["position_status"] == "reached" else None
            case["sites"].append(dict(name=name,target_m=goal,target_sha256=fixed.bc._digest(["arm_base","m",goal]),
                                      q_sha256=fixed.bc._digest(q),ik=solution,pairs=pairs))
        task = case["sites"][:2]
        case["nonadjacent_clear"] = all(s["pairs"] is not None and all(p["status"]=="positive_gap"
              for p in s["pairs"] if not p["adjacent"]) for s in task)
        case["status"] = "screened"
    return dict(schema="daedalus.arch_probe_stock_grid.v1",sources=dict([approach.lineage.SOURCE,base.stock.SOURCE,base.PARENT]),
                parent_task=ik["parent_task"],goals_m=goals,policy_contract_sha256=ik["parent_policy_contract_sha256"],
                scope="Arm-specific fresh-inference site-1 achieved joint state reused as seed for each direct "
                      "IK query independently. Height changes stock only. Fifteen exact stock pairs at each reached "
                      "IK endpoint. All adjacent overlaps retained; no mount, sweep, dynamic or physical assessment.",
                cases=cases)


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))

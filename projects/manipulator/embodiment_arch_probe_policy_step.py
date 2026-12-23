"""One training-domain-gated frozen action at paired held-out arch design states."""
import json
import math

import numpy as np
from scipy.spatial import ConvexHull
from core.assembly import forward_kinematics
from . import embodiment_arch_probe_stock_grid as grid
from . import embodiment_frozen_clone_adapter as clone
from .embodiment_cartesian_action_step import step

SOURCE = ("embodiment-arch-probe-stock-grid-v1.json",
          "840cf013abd2102549b8549cbf7344f395509b33e195e694e441e3bfedf524c2")


def study():
    fixed = grid.fixed
    src = fixed.load(*SOURCE)
    route = fixed.load(*grid.base.stock.SOURCE)
    train_source = (clone.bc.TRAIN, grid.approach.lineage.ik.TRAIN_FILE)
    train = fixed.load(*train_source)
    cp_source = (clone.bc.CHECKPOINT, clone.CHECKPOINT_FILE_SHA)
    cp = fixed.load(*cp_source)
    contract = clone.contract()
    clone.bc.verify(train)
    if (clone.bc._digest(contract) != src["policy_contract_sha256"] or cp["train_sha256"] != train["content_sha256"]
            or src["parent_task"]["split"]!="held_out"
            or any(e["task"]["split"]!="train" or e["task"]["family"]==src["parent_task"]["family"]
                   for e in train["episodes"])):
        raise ValueError("Training, split or policy lineage differs")
    inputs = [np.subtract(s["goal_xyz"],s["tool_xyz"]) for e in train["episodes"] for s in e["samples"]]
    planes = ConvexHull(np.unique(inputs,axis=0)).equations
    kernel = grid.base.stock.cad.require_kernel()
    cases = []
    for design in src["cases"]:
        record = {k:design[k] for k in ("forearm_change_m","height_mm","design_sha256","seed_sha256","pair_id")}
        record.update(source_status=design["status"],sites=None)
        cases.append(record)
        if design["sites"] is None:
            continue
        arm = clone.bc._changed_forearm_length(clone.bc.build_arm(),design["forearm_change_m"])
        arm.tool_offset_m += route["extension_local_x_m"]
        arm.link("base_column").genome.section.outer_height_m = design["height_mm"]/1000
        q = design["seed_rad"]
        if clone.bc._digest(arm.model_dump(mode="json")) != design["design_sha256"] or clone.bc._digest(q)!=design["seed_sha256"]:
            raise ValueError("Design or seed mismatch")
        tool = forward_kinematics(arm,q).tool_position().tolist()
        record.update(observed_xyz_m=tool, seed_stock_pairs=grid.approach.contacts(arm,q,kernel), sites=[])
        for site in design["sites"]:
            goal = site["target_m"]
            distance = float(max(planes[:,:3] @ np.subtract(goal,tool) + planes[:,3]))
            inside = distance <= 1e-12
            result = dict(name=site["name"],goal_m=goal,target_sha256=site["target_sha256"],
                          direct_ik_status=site["ik"]["position_status"],direct_ik_error_m=site["ik"]["retarget_error_m"],
                          direct_ik_pairs_sha256=clone.bc._digest(site["pairs"]) if site["pairs"] else None,
                          inside_training_displacement_hull=inside, max_signed_facet_distance_m=distance,
                          request=None,response=None,increment=None,achieved_xyz_m=None,error_m=None,pairs=None)
            record["sites"].append(result)
            if not inside or site["ik"]["position_status"]=="outside_reach_bound":
                result["status"] = "abstained"
                continue
            req = clone.make_request(tool,goal)
            res = clone.infer(req)
            inc = step(arm,q,res["tool_delta_xyz_m"],contract=contract["protocol"]["action"],
                       damping_m_per_rad=route["damping_m_per_rad"],step_limit_rad=route["step_limit_joint_norm_rad"])
            after = inc["q_after_rad"]
            achieved = forward_kinematics(arm,after).tool_position().tolist()
            result.update(status="evaluated",request=req,response=res,increment=inc,achieved_xyz_m=achieved,
                          error_m=math.dist(achieved,goal),pairs=grid.approach.contacts(arm,after,kernel))
    return dict(schema="daedalus.arch_probe_policy_step.v1",sources=dict([SOURCE,grid.base.stock.SOURCE,train_source,cp_source]),
                policy=contract,task=src["parent_task"],hull_tolerance_m=1e-12,
                goal_tolerance_m=route["goal_tolerance_m"],cases=cases,scope="One stateless clone update from each "
                "archived arm-specific seed; direct IK is a converged solver comparison. Training-hull membership "
                "only describes the displacement input. Static endpoint stock only; no dynamic or swept clearance.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))

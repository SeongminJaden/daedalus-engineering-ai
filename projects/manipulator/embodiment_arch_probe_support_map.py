"""Fixed X/Z target grid at the independent held-out arch probe, with gated frozen actions."""
import json
import math
from itertools import product

import numpy as np
from scipy.spatial import ConvexHull
from core.assembly import forward_kinematics
from . import embodiment_arch_probe_stock_grid as grid
from . import embodiment_frozen_clone_adapter as clone
from .embodiment_cartesian_action_step import step

SOURCE = ("embodiment-arch-probe-stock-grid-v1.json",
          "840cf013abd2102549b8549cbf7344f395509b33e195e694e441e3bfedf524c2")


PARENT = ("embodiment-arch-probe-policy-step-v1.json",
          "cf2b266d5d9b3264756fd03f45e0b17c26b08d963ed5b04482b0a59cfc963775")
CENTER_MM = (455,186,32)
OFFSETS_MM = (-6,0,6)


def stock(arm,q,kernel):
    pairs = grid.approach.contacts(arm,q,kernel)
    return dict(pairs=pairs,nonadjacent_clear=all(p["status"]=="positive_gap" for p in pairs if not p["adjacent"]))


def study():
    fixed = grid.fixed
    src = fixed.load(*SOURCE)
    parent = fixed.load(*PARENT)
    if parent["sources"][SOURCE[0]] != SOURCE[1]:
        raise ValueError("Parent design roster mismatch")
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
        record.update(observed_xyz_m=tool,sites=[])
        previous, = (c for c in parent["cases"] if c["design_sha256"]==design["design_sha256"])
        if previous["seed_sha256"] != design["seed_sha256"] or previous["observed_xyz_m"] != tool:
            raise ValueError("Parent state differs")
        probes = [(f"x{dx:+d}_z{dz:+d}",[(CENTER_MM[0]+dx)/1000,CENTER_MM[1]/1000,(CENTER_MM[2]+dz)/1000])
                  for dx,dz in product(OFFSETS_MM,repeat=2)]
        probes.append(("unreachable_control",src["goals_m"]["unreachable_control"]))
        for name,goal in probes:
            ik = clone.bc.solve_position(arm,goal,q,.0001,[10.]*6,70,2700.)
            direct = stock(arm,ik["retarget_q_rad"],kernel) if ik["position_status"]=="reached" else None
            distance = float(max(planes[:,:3] @ np.subtract(goal,tool) + planes[:,3]))
            inside = distance <= 1e-12
            result = dict(name=name,goal_m=goal,target_sha256=clone.bc._digest(["arm_base","m",goal]),
                          direct_ik=ik,direct_stock=direct,
                          inside_training_displacement_hull=inside, max_signed_facet_distance_m=distance,
                          request=None,response=None,increment=None,achieved_xyz_m=None,error_m=None,policy_stock=None)
            record["sites"].append(result)
            if name in ("x+0_z+0","unreachable_control"):
                ref = next(s for s in previous["sites"] if s["name"] == (
                    "independent_probe" if name=="x+0_z+0" else "unreachable_control"))
                if (distance != ref["max_signed_facet_distance_m"] or ik["retarget_error_m"]!=ref["direct_ik_error_m"]
                        or (direct and clone.bc._digest(direct["pairs"]) != ref["direct_ik_pairs_sha256"])):
                    raise ValueError("Archived center or far control differs")
            if not inside or ik["position_status"]=="outside_reach_bound":
                result["status"] = "abstained"
                continue
            req = clone.make_request(tool,goal)
            res = clone.infer(req)
            inc = step(arm,q,res["tool_delta_xyz_m"],contract=contract["protocol"]["action"],
                       damping_m_per_rad=route["damping_m_per_rad"],step_limit_rad=route["step_limit_joint_norm_rad"])
            after = inc["q_after_rad"]
            achieved = forward_kinematics(arm,after).tool_position().tolist()
            result.update(status="evaluated",request=req,response=res,increment=inc,achieved_xyz_m=achieved,
                          error_m=math.dist(achieved,goal),policy_stock=stock(arm,after,kernel))
    return dict(schema="daedalus.arch_probe_support_map.v1",center_mm=CENTER_MM, offsets_xz_mm=OFFSETS_MM, sources=dict([PARENT,SOURCE,grid.base.stock.SOURCE,train_source,cp_source]),
                policy=contract,task=src["parent_task"],hull_tolerance_m=1e-12,
                goal_tolerance_m=route["goal_tolerance_m"],cases=cases,scope="One stateless clone update from each "
                "archived arm-specific seed; direct IK is a converged solver comparison. Training-hull membership "
                "only describes the displacement input. Static endpoint stock only; no dynamic or swept clearance.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))

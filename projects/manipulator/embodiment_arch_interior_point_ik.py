"""One local XYZ probe on the previously evaluated extended-TCP held-out arch."""
import json
import math

from core.assembly import forward_kinematics
from . import embodiment_arch_route_stock as route
from .embodiment_heldout_policy_retarget import TRAIN_FILE

CONTROLS = ("embodiment-independent-point-transfer-v1.json",
            "de386d39812cf84a7dac595d7e166a8a2c0648a288c6e3fae623c3e3998f3a12")
TASK_ID = "e23960cfb1f5b4d2cd17145b425b6e047aff1c5b99d3ffd9905ae9c43631d338"
SITE = 1
TARGET_M = [.455, .186, .032]
FAR_M = [.850, .180, .020]


def study():
    fixed = route.local.base.fixed
    bc = fixed.bc
    archive = fixed.load(*route.SOURCE)
    controls = fixed.load(*CONTROLS)
    train = fixed.load(bc.TRAIN,TRAIN_FILE)
    bc.verify(train)
    if train["content_sha256"] != controls["training_content_sha256"] or any(
            e["task"]["split"] != "train" or e["task"]["family"] == "arch" for e in train["episodes"]):
        raise ValueError("Training source or family changed")
    forbidden = {tuple(p) for e in train["episodes"] for p in e["task"]["xyz_m"]}
    forbidden.update(tuple(p) for r in archive["rows"] for p in r["task"]["xyz_m"])
    if tuple(TARGET_M) in forbidden:
        raise ValueError("Probe repeats a registered arch or training point")
    records = [r for r in archive["rows"] if r["task"]["task_id"] == TASK_ID and r["mode"] == "fresh_inference"]
    reference, = (r for r in records if r["forearm_change_m"] == 0.)
    anchor = reference["task"]["xyz_m"][SITE]
    if anchor != [.455,.186,.029] or reference["sites"][SITE]["status"] != "reached":
        raise ValueError("Expected the reachable interior registration")
    seed = reference["sites"][SITE]["trial"]["updates"][-1]["q_after_rad"]
    rows = []
    for delta in (0.,-.02):
        row, = (r for r in records if r["forearm_change_m"] == delta)
        arm = bc._changed_forearm_length(bc.build_arm(),delta)
        arm.tool_offset_m += archive["extension_local_x_m"]
        if (row["task"] != reference["task"] or row["task"]["split"] != "held_out"
                or bc._digest(arm.model_dump(mode="json")) != row["design_sha256"]):
            raise ValueError("Design or held-out task differs")
        far, = (r for r in controls["rows"] if r["forearm_change_m"] == delta and r["goal_m"] == FAR_M)
        if far["direct_ik"]["position_status"] != "outside_reach_bound":
            raise ValueError("Expected an archived unreachable control")
        for name, goal in (("registered_site",anchor),("independent_probe",TARGET_M),("unreachable_control",FAR_M)):
            result = bc.solve_position(arm,goal,seed,.0001,[10.]*6,70,2700.)
            achieved = forward_kinematics(arm,result["retarget_q_rad"]).tool_position().tolist()
            rows.append(dict(case=name,target_m=goal,target_sha256=bc._digest(["arm_base","m",goal]),
                             design_sha256=row["design_sha256"],forearm_change_m=delta,pair_id=row["pair_id"],
                             achieved_m=achieved,residual_m=math.dist(goal,achieved),ik=result))
    return dict(schema="daedalus.arch_interior_point_ik.v1",sources=dict([route.SOURCE,CONTROLS,(bc.TRAIN,TRAIN_FILE)]),
                parent_policy_contract_sha256=archive["contract_sha256"],parent_task=reference["task"],
                seed_rad=seed,seed_sha256=bc._digest(seed),seed_source_pair=reference["pair_id"],seed_site=SITE,
                frame="arm base, metres",scope="Authored one-axis perturbation of a reused held-out-family "
                "waypoint. Direct IK with the same joint seed reset on both arms. The parent policy supplied "
                "the nominal seed only. No new split, training, policy inference, dynamics or collision screen.",
                rows=rows)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))

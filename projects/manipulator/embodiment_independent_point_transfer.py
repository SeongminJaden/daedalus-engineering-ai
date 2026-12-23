"""Four authored XYZ queries, each independently reset to an archive-matched Cartesian start."""
import json
import math
import numpy as np
from scipy.spatial import ConvexHull
from core.assembly import forward_kinematics
from . import embodiment_clone_increment_transfer as prior
from .embodiment_heldout_policy_retarget import TRAIN_FILE

# Synthetic unordered probes in arm-base metres; the last is a distant IK-only control.
POINTS = ((.453,.182,.025), (.454,.181,.024), (.452,.183,.025), (.850,.180,.020))
START = [.450,.180,.020]


def study(points=POINTS):
    clone, bc = prior.clone, prior.clone.bc
    checked = clone.contract()
    train = prior.load(bc.TRAIN, TRAIN_FILE)
    checkpoint = prior.load(bc.CHECKPOINT, clone.CHECKPOINT_FILE_SHA)
    bc.verify(train)
    if train["content_sha256"] != checkpoint["train_sha256"] or any(e["task"]["split"]!="train" for e in train["episodes"]):
        raise ValueError("Training identity or split mismatch")
    training_sites = {tuple(p) for e in train["episodes"] for p in e["task"]["xyz_m"]}
    points = [clone.xyz(list(p)).tolist() for p in points]
    if len(points)!=4 or len({tuple(p) for p in points})!=4 or any(tuple(p) in training_sites for p in points):
        raise ValueError("Expected four distinct targets disjoint from training points")
    features = [np.subtract(s["goal_xyz"], s["tool_xyz"]) for e in train["episodes"] for s in e["samples"]]
    planes = ConvexHull(np.unique(features, axis=0)).equations
    starts = prior.load(*prior.STARTS)
    rows = []
    for delta in (-.02,0.):
        arm = bc._changed_forearm_length(bc.build_arm(), delta)
        src, = (r for r in starts["rows"] if r["forearm_change_m"] == delta and r["goals_base_m"][0] == START)
        if not src["start_pass"] or bc._digest(arm.model_dump(mode="json")) != src["design_sha256"]:
            raise ValueError("Matched start or design mismatch")
        q = src["start_screen"]["retarget_q_rad"]
        tool = forward_kinematics(arm,q).tool_position().tolist()
        if tool != src["start_base_m"]:
            raise ValueError("Archived FK start mismatch")
        for goal in points:
            target_id = bc._digest(["arm_base", "m", goal])
            ik = bc.solve_position(arm,goal,q,.0001,[10.]*6,70,2700.)
            signed_distance = float(np.max(planes[:,:3] @ np.subtract(goal,tool) + planes[:,3]))
            action = None
            if signed_distance <= 1e-12:
                req = clone.make_request(tool, goal)
                res = clone.infer(req)
                step = prior.joint_step.step(arm,q,res["tool_delta_xyz_m"],contract=checked["protocol"]["action"],
                                             damping_m_per_rad=.01,step_limit_rad=.2)
                xyz = forward_kinematics(arm,step["q_after_rad"]).tool_position().tolist()
                err = math.dist(xyz,goal)
                action = dict(request=req,response=res,step=step,achieved_m=xyz,goal_error_m=err,within_1mm=err<=.001)
            rows.append(dict(target_id=target_id, goal_m=goal, design_sha256=src["design_sha256"],
                             forearm_change_m=delta, start_pair_id=src["pair_id"], seed_q_rad=q, tool_m=tool,
                             max_signed_training_facet_distance_m=signed_distance,
                             clone_status="evaluated" if action is not None else "outside_training_displacement_hull",
                             clone=action, direct_ik=ik))
    return dict(schema="daedalus.independent_point_transfer.v1", provenance="Newly authored independent synthetic "
                "evaluation points; common start overlaps training origins. No fit, no sequencing.",
                starts_file_sha256=prior.STARTS[1], training_file_sha256=TRAIN_FILE, training_content_sha256=train["content_sha256"],
                contract=checked, dataset_sha256=bc._digest(sorted(r["target_id"] for r in rows[:4])),
                hull_tolerance_m=1e-12, rows=rows)


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))

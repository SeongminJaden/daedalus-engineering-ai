"""Replicate the frozen secondary rotation objective on the gated held-out arch probe roster."""
import json
from core.assembly import forward_kinematics
from . import embodiment_arch_probe_support_map as support
from . import embodiment_clone_nullspace_rotation as control

MAP = ("embodiment-arch-probe-support-map-v1.json","201bc28a5b8efdb87a344e53e3cdad814e86c460784ae073d3566aadba5766f6")
DEVELOPMENT = ("embodiment-clone-nullspace-rotation-v1.json","0053d5ef824ae37550f1c05baa6bab16d7b46e448cc43f19ca8bb420ebfc7410")


def study():
    fixed = support.grid.fixed
    bc = support.clone.bc
    source = fixed.load(*MAP)
    dev = fixed.load(*DEVELOPMENT)
    sources = {**source["sources"], **dict([MAP, DEVELOPMENT])}
    def load(name):
        return fixed.load(name, sources[name])
    route = load(support.grid.base.stock.SOURCE[0])
    roster = load(support.SOURCE[0])
    train, cp = load(bc.TRAIN), load(bc.CHECKPOINT)
    bc.verify(train)
    bc.verify(cp)
    contract = support.clone.contract()
    task = source["task"]
    if (task not in list(bc.tasks("held_out")) or task["family"] == dev["family"] or
            any(e["task"]["family"] == task["family"] or e["task"]["split"] != "train" for e in train["episodes"]) or
            cp["train_sha256"] != train["content_sha256"] or source["policy"] != contract or
            dev["checkpoint_file_sha256"] != contract["checkpoint_file_sha256"] or
            dev["primary_damping_m_per_rad"] != route["damping_m_per_rad"] or
            dev["joint_step_cap_rad"] != route["step_limit_joint_norm_rad"] or
            dev["angular_damping"] != control.ANGULAR_DAMPING or dev["trial_scales"] != list(control.SCALES)):
        raise ValueError("Split, checkpoint or frozen controller mismatch")
    pairs = []
    for c in source["cases"]:
        if c["height_mm"] != 90 or c["forearm_change_m"] not in (-.02,0.):
            continue
        arm = bc._changed_forearm_length(bc.build_arm(),c["forearm_change_m"])
        arm.tool_offset_m += route["extension_local_x_m"]
        original, = (r for r in roster["cases"] if r["design_sha256"] == c["design_sha256"] and r["pair_id"] == c["pair_id"])
        q = original["seed_rad"]
        tool = forward_kinematics(arm,q).tool_position().tolist()
        if bc._digest(arm.model_dump(mode="json")) != c["design_sha256"] or bc._digest(q) != c["seed_sha256"] or tool != c["observed_xyz_m"]:
            raise ValueError("Arm or seed mismatch")
        sites = []
        for s in c["sites"]:
            record = {k:s[k] for k in ("name","goal_m","target_sha256","status","inside_training_displacement_hull",
                                       "max_signed_facet_distance_m")}
            permitted = s["inside_training_displacement_hull"] and s["direct_ik"]["position_status"] != "outside_reach_bound"
            if (s["status"] == "evaluated") != permitted or bc._digest(["arm_base","m",s["goal_m"]]) != s["target_sha256"]:
                raise ValueError("Gate or target mismatch")
            record.update(request_sha256=None,response_sha256=None,comparison=None)
            if not permitted:
                if s["status"] != "abstained" or any(s[k] is not None for k in ("request","response","increment")):
                    raise ValueError("Abstention contains a command")
            else:
                req = support.clone.make_request(tool,s["goal_m"])
                if req != s["request"]:
                    raise ValueError("Issued request differs")
                response = support.clone.infer(req)
                if response != s["response"]:
                    raise ValueError("Issued action differs")
                primary = support.step(arm,q,response["tool_delta_xyz_m"],contract=contract["protocol"]["action"],
                                       damping_m_per_rad=route["damping_m_per_rad"],step_limit_rad=route["step_limit_joint_norm_rad"])
                if primary != s["increment"]:
                    raise ValueError("Primary IK differs")
                record.update(request_sha256=req["request_sha256"],response_sha256=bc._digest(response),
                              comparison=control.compare(arm,primary,dev["joint_step_cap_rad"]))
            sites.append(record)
        pairs.append(dict(**{k:c[k] for k in ("pair_id","design_sha256","seed_sha256","forearm_change_m","height_mm")},sites=sites))
    return dict(schema="daedalus.arch_nullspace_rotation.v1",sources=sources,task=task,contract_sha256=bc._digest(contract),
                tcp_extension_m=route["extension_local_x_m"],pairs=pairs,
                scope="One reused synthetic held-out arch origin with an extended TCP; both family and TCP differ from "
                      "development. All ten probes per design are retained. Only the originally issued position actions "
                      "are replayed. Stabilization is an authored secondary IK objective. Independent poses, no carried "
                      "route, dynamic or hardware evidence.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))

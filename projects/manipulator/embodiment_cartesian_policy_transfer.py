"""Apply a frozen imitation policy to the independent registered Cartesian paths."""
import json
import math

import numpy as np
from core.assembly import forward_kinematics

from . import embodiment_cartesian_segment_transfer as segments
from . import embodiment_heldout_policy_retarget as learned


def replay(arm, record, weights, protocol):
    q = protocol["seed_rad"]
    rows = []
    for i,goal in enumerate(record["target_base_m"]):
        observed = forward_kinematics(arm,q).tool_position()
        command = observed + (np.asarray(goal)-observed) @ weights
        ik = learned.bc.solve_position(arm,command,q,protocol["tolerance_m"],protocol["limits_nm"],
                                       protocol["iterations_per_seed"],protocol["density_kg_m3"])
        if ik["success"]:
            q = ik["retarget_q_rad"]
        actual = forward_kinematics(arm,q).tool_position()
        err = math.dist(goal,actual)
        rows.append(dict(sample=i,goal_m=goal,observed_m=observed.tolist(),command_m=command.tolist(),
                         ik=ik,retained_q_rad=list(q),achieved_m=actual.tolist(),goal_error_m=err,
                         passes=bool(ik["success"] and err<=protocol["tolerance_m"])))
    return rows


def study():
    bc = learned.bc
    archive = segments.load(*segments.SOURCE)
    checkpoint = segments.load(bc.CHECKPOINT, learned.frozen.CHECKPOINT_FILE)
    train = segments.load(bc.TRAIN,learned.TRAIN_FILE)
    bc.verify(checkpoint)
    bc.verify(train)
    if train["content_sha256"] != checkpoint["train_sha256"] or bc.teacher()["gain"] != 1:
        raise ValueError("Policy provenance or teacher baseline changed")
    training = [ep["task"]["xyz_m"] for ep in train["episodes"]]
    controls = []
    for r in archive["records"]:
        if r["target_base_m"] in training:
            raise ValueError("Registered target sequence duplicated in training")
        arm = bc._changed_forearm_length(bc.build_arm(),r["forearm_delta_m"])
        if bc._digest(arm.model_dump(mode="json")) != r["design_sha256"]:
            raise ValueError("Changed design")
        policy_rows = {}
        for name,matrix in (("teacher",np.eye(3)),("clone",np.array(checkpoint["weights"]))):
            rows = replay(arm,r,matrix,archive["protocol"])
            if name=="teacher":
                for row,original in zip(rows,r["retarget"],strict=True):
                    if (row["ik"]["position_status"] != original["position_status"] or
                            row["ik"]["success"] != original["success"] or not np.allclose(
                            row["ik"]["retarget_q_rad"],original["retarget_q_rad"],rtol=0,atol=1e-10)):
                        raise ValueError("Frozen direct-target control differs")
            policy_rows[name]=dict(rows=rows,passed_sites=sum(row["passes"] for row in rows),
                                   all_pass=all(row["passes"] for row in rows))
        controls.append({**{k:r[k] for k in ("task","task_id","record_id","split","design_sha256","forearm_delta_m")},
                         "policies":policy_rows})
    return dict(schema="daedalus.cartesian_policy_transfer.v1", path_archive_sha256=segments.SOURCE[1],
                checkpoint_file_sha256=learned.frozen.CHECKPOINT_FILE, checkpoint_sha256=checkpoint["content_sha256"],
                train_file_sha256=learned.TRAIN_FILE,teacher_sha256=bc.TEACHER_HASH,protocol=archive["protocol"],
                records=controls,scope="One query per prescribed waypoint, same seed per arm and sequential IK. "
                "A rejected solve retains the last accepted state. Independent synthetic path sequences on their "
                "original splits; held-out path previously evaluated for IK. Static waypoint transfer only, "
                "no new training, trajectory execution, dynamics or hardware results.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))

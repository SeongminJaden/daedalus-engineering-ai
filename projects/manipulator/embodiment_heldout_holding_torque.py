"""Score six-joint gravity holding demand on the exact archived static beam poses."""
import json

import numpy as np
from core.assembly import gravity_vector, joint_torques, position_jacobian

from . import embodiment_heldout_policy_pareto as pareto


def study():
    structural = pareto.structure
    bc = structural.retarget.bc
    beam = structural.retarget.frozen.load(*pareto.SOURCE)
    ik = structural.retarget.frozen.load(*structural.SOURCE)
    limits = np.asarray(ik["output_limits_nm"])
    if beam["payload_com_tool_m"] != [0.,0.,0.] or beam["source_sha256"] != structural.SOURCE[1]:
        raise ValueError("Changed TCP or pose archive")
    cases = []
    for section in beam["cases"]:
        parent, = (p for p in ik["cases"] if p["design_sha256"] == section["source_design_sha256"])
        base = bc._changed_forearm_length(bc.build_arm(), parent["forearm_change_m"])
        arm = structural.section_arm(base, (50,70,section["wall_mm"]))
        names = [j.name for j in arm.actuated_joints()]
        if bc._digest(arm.model_dump(mode="json")) != section["design_sha256"] or names != parent["joint_names"]:
            raise ValueError("Design or joint order changed")
        rows = []
        for r in section["rows"]:
            src = parent["policies"][r["policy"]]["samples"][r["sample"]]
            q = src["ik"]["retarget_q_rad"]
            if bc._digest(src) != r["parent_row_sha256"] or bc._digest(q) != r["pose_sha256"]:
                raise ValueError("Changed IK result")
            holding = None
            if r["accepted"]:
                unloaded = joint_torques(arm, q, beam["density_kg_m3"])
                payload = -position_jacobian(arm,q).T @ (beam["payload_kg"]*gravity_vector())
                total = unloaded + payload
                if abs(total[names.index("j3_elbow")] - r["static_response"]["projected_elbow_holding_nm"]) > 1e-10:
                    raise ValueError("Elbow torque differs from independent root-wrench projection")
                margins = limits - np.abs(total)
                witness = int(np.argmin(margins))
                holding = dict(unloaded_nm=unloaded.tolist(), payload_increment_nm=payload.tolist(),
                               loaded_nm=total.tolist(), margins_nm=margins.tolist(), limiting_joint=names[witness],
                               minimum_margin_nm=float(margins[witness]), passes=bool(np.all(margins >= 0)))
            rows.append(dict(policy=r["policy"], sample=r["sample"], pose_sha256=r["pose_sha256"],
                             ik_status=r["ik_status"], holding=holding))
        cases.append(dict(length_m=section["length_m"], wall_mm=section["wall_mm"],
                          design_sha256=section["design_sha256"], joint_names=names, rows=rows))
    return dict(schema="daedalus.heldout_holding_torque.v1", structure_sha256=pareto.SOURCE[1],
                retarget_sha256=structural.SOURCE[1], trajectory_group_id=ik["trajectory_group_id"], split=ik["split"],
                output_limits_nm=limits.tolist(), payload_kg=beam["payload_kg"],
                scope="Exploratory static gravity on previously scored synthetic held-out goals. The 10 Nm limits "
                      "are the frozen illustrative output screen; no drive thermal, structural or tracking qualification.",
                cases=cases)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))

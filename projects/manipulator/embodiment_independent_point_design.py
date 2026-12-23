"""Matched static design demands at the archived independent-point direct IK solutions."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from physics.dynamics.equations import gravity_torques
from . import embodiment_clone_increment_transfer as prior

SOURCE = ("embodiment-independent-point-transfer-v1.json", "de386d39812cf84a7dac595d7e166a8a2c0648a288c6e3fae623c3e3998f3a12")
DENSITY = 2700.


def study():
    source = prior.load(*SOURCE)
    bc = prior.clone.bc
    cases = []
    for change in (-.02, 0.):
        arm = bc._changed_forearm_length(bc.build_arm(), change)
        design = bc._digest(arm.model_dump(mode="json"))
        link = arm.link("forearm")
        rows = []
        for r in source["rows"]:
            if r["forearm_change_m"] != change:
                continue
            if r["design_sha256"] != design or r["target_id"] != bc._digest(["arm_base", "m", r["goal_m"]]):
                raise ValueError("Design or target mismatch")
            ik = r["direct_ik"]
            row = dict(target_id=r["target_id"], goal_m=r["goal_m"], position_status=ik["position_status"],
                       static_hold_nm=None, q_rad=None, start_pair_id=r["start_pair_id"])
            if ik["position_status"] == "reached" and ik["within_joint_limits"]:
                q = ik["retarget_q_rad"]
                err = math.dist(forward_kinematics(arm,q).tool_position(),r["goal_m"])
                tau = gravity_torques(arm,q,DENSITY)
                if err > ik["position_tolerance_m"] or not np.allclose(tau,ik["static_holding_torque_nm"],rtol=0,atol=1e-12):
                    raise ValueError("Archived IK pose or static torque mismatch")
                row.update(static_hold_nm=tau.tolist(), q_rad=q, error_m=err)
            rows.append(row)
        ids = [r["target_id"] for r in rows]
        if len(set(ids)) != 4 or len(ids) != 4 or bc._digest(sorted(ids)) != source["dataset_sha256"]:
            raise ValueError("Incomplete target pairing")
        cases.append(dict(design_sha256=design, forearm_change_m=change,
                          modeled_link_mass_kg=arm.total_mass_kg(DENSITY), forearm_mass_kg=link.mass_kg(DENSITY),
                          forearm_length_m=link.length_m, section=link.genome.section.model_dump(mode="json"),
                          joint_names=[j.name for j in arm.actuated_joints()], rows=rows))
    common = sorted(set.intersection(*[{r["target_id"] for r in c["rows"] if r["static_hold_nm"] is not None}
                                       for c in cases]))
    if not common:
        raise ValueError("No shared reachable poses to compare")
    objectives = []
    for c in cases:
        c["reached_count"] = sum(r["static_hold_nm"] is not None for r in c["rows"])
        c["peak_abs_hold_nm"] = np.max(np.abs([r["static_hold_nm"] for r in c["rows"] if r["target_id"] in common]),axis=0).tolist()
        # Treat numerical zero torque below 1e-12 Nm as zero in the ordering only.
        objectives.append([-c["reached_count"], c["modeled_link_mass_kg"],
                           *(0. if v < 1e-12 else v for v in c["peak_abs_hold_nm"])])
    frontier = [c["design_sha256"] for c, v in zip(cases,objectives)
                if not any(all(a<=b for a,b in zip(other,v)) and any(a<b for a,b in zip(other,v)) for other in objectives)]
    return dict(schema="daedalus.independent_point_design.v1", source_sha256=SOURCE[1], dataset_sha256=source["dataset_sha256"],
                checkpoint_sha256=source["contract"]["checkpoint_sha256"], shared_reachable_target_ids=common,
                density_kg_m3=DENSITY, payload_kg=0., cases=cases, nondominated_designs=frontier,
                scope="Maximize reach count; minimize link stock mass and each joint's peak absolute gravity holding "
                      "torque across common reached targets. Pareto treats magnitudes below 1e-12 Nm as numerical zero. "
                      "No installed drives, joint hardware, material allowable or trajectory assessment.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))

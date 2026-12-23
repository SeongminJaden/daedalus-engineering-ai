"""Verify whether the archived base stock has a defined shoulder-to-column beam load path."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_arch_interior_wrench as registered
from . import embodiment_arch_base_hold_torque as gravity

HEIGHTS_MM = (90.,130.,171.5625)


def shoulder_geometry(arm, q):
    column = arm.link("base_column")
    shoulder, = (j for j in arm.actuated_joints() if j.parent == column.name)
    fk = forward_kinematics(arm, q)
    root = fk.link_transforms[column.name]
    local = root[:3,:3].T @ (fk.joint_origins[shoulder.name] - root[:3,3])
    distal = np.array([column.length_m,0.,0.])
    # The link-frame stock convention places height on Y and width on Z.
    sec = column.genome.section
    half_h,half_w = sec.outer_height_m/2,sec.outer_width_m/2
    closest = np.clip(local,[0.,-half_h,-half_w],[column.length_m,half_h,half_w])
    return dict(shoulder_local_m=local.tolist(),distal_center_local_m=distal.tolist(),
                shoulder_to_distal_center_m=float(np.linalg.norm(local-distal)),
                shoulder_to_outer_box_m=float(np.linalg.norm(local-closest)))


def study():
    stock = registered.path.prior.height.baseline
    fixed = stock.local.base.fixed
    src = fixed.load(*stock.SOURCE)
    costs = fixed.load(*gravity.COST)
    wrench = fixed.load(*registered.registered.WRENCH)["lineage"]
    mapped = {c["height_mm"]:c["mapped_designs"] for c in costs["cases"]}
    checks = []
    for r in src["rows"]:
        original = fixed.bc._changed_forearm_length(fixed.bc.build_arm(),r["forearm_change_m"])
        original.tool_offset_m += src["extension_local_x_m"]
        if fixed.bc._digest(original.model_dump(mode="json")) != r["design_sha256"]:
            raise ValueError("Extended TCP route design mismatch")
        for height in HEIGHTS_MM:
            arm = original.model_copy(deep=True)
            arm.link("base_column").genome.section.outer_height_m = height/1000
            design = fixed.bc._digest(arm.model_dump(mode="json"))
            if height in mapped and mapped[height][r["design_sha256"]] != design:
                raise ValueError("Height study design mismatch")
            sites = []
            for i, site in enumerate(r["sites"]):
                last = site["trial"]["updates"][-1]
                q = last["q_after_rad"]
                if forward_kinematics(arm,q).tool_position().tolist() != last["achieved_m"]:
                    raise ValueError("Reconstructed TCP differs")
                g = shoulder_geometry(arm,q)
                if g["shoulder_to_outer_box_m"] <= 0:
                    raise ValueError("Previously unrepresented attachment must be reviewed")
                sites.append(dict(site=i,q_sha256=fixed.bc._digest(q),source_status=site["status"],**g))
            checks.append(dict(height_mm=height,design_sha256=design,parent_design_sha256=r["design_sha256"],
                               pair_id=r["pair_id"],task_id=r["task"]["task_id"],mode=r["mode"],sites=sites,
                               compliance_m_per_n=None,displacement_m=None,status="unassessed_missing_load_path"))
    return dict(schema="daedalus.arch_base_compliance_readiness.v1",
                sources=dict([stock.SOURCE,gravity.COST,registered.registered.WRENCH]),
                wrench={k:wrench[k] for k in ("frame","force_n","free_couple_nm","offset_from_tcp_m")},
                density_kg_m3=costs["cases"][0]["density_kg_m3"],cases=checks,
                scope="Outer-box distance is a lower bound on distance to material. Joint frames alone do not "
                      "specify an offset bracket, load application footprint or proximal restraint. No TCP "
                      "compliance or displacement inferred. Intermediate height is a diagnostic on these same arms.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))

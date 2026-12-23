"""Paired gravity-only holding torques at carried arch states and quarter-point samples."""
import json
import numpy as np
from core.assembly import forward_kinematics, gravity_vector
from physics.dynamics.equations import gravity_torques
from . import embodiment_arch_interior_wrench as motion

ROSTER = ("embodiment-arch-interior-wrench-v1.json",
          "c21a3957fdbce41f443886718736d4dab452f921a1fcc82b9927c799b8adbbed")
COST = ("embodiment-arch-base-section-cost-v1.json",
        "bfb6ab47113d534ac1fba0ef53c46b67ad429319825c99337539b9e6f3b49c74")


def study():
    stock = motion.path.prior.height.baseline
    fixed = stock.local.base.fixed
    bc = fixed.bc
    roster = fixed.load(*ROSTER)
    costs = fixed.load(*COST)
    original, candidate = costs["cases"]
    density = original["density_kg_m3"]
    archive = fixed.load(*stock.SOURCE)
    ends = fixed.load(*motion.path.prior.height.SOURCE)["poses"]
    mids = fixed.load(*motion.INTERIOR)["interiors"]
    poses, models, routes = {}, {}, []
    for row,trace in zip(roster["routes"],archive["rows"],strict=True):
        if (row["pair_id"],row["mode"],row["task_id"]) != (trace["pair_id"],trace["mode"],trace["task"]["task_id"]):
            raise ValueError("Route or policy identity differs")
        a = bc._changed_forearm_length(bc.build_arm(),trace["forearm_change_m"])
        a.tool_offset_m += archive["extension_local_x_m"]
        b = a.model_copy(deep=True)
        b.link("base_column").genome.section.outer_height_m = candidate["height_mm"]/1000
        old, new = (bc._digest(arm.model_dump(mode="json")) for arm in (a,b))
        if (old != trace["design_sha256"] or new != row["design_sha256"]
                or candidate["mapped_designs"].get(old) != new):
            raise ValueError("Wall, base or extended TCP identity differs")
        if any(link.genome.material_id != original["material_id"] for link in a.links):
            raise ValueError("Cannot use one registered density for dissimilar materials")
        ma,mb = (arm.link("base_column").mass_kg(density) for arm in (a,b))
        if [ma,mb] != [c["properties"]["blank_mass_kg"] for c in costs["cases"]]:
            raise ValueError("Base mass closure failed")
        models[old] = dict(candidate_sha256=new,base_mass_kg=[ma,mb])
        routes.append(dict(**row,baseline_sha256=old,controller_contract_sha256=archive["contract_sha256"]))
        joints = a.actuated_joints()
        if joints[0].child != "base_column" or joints[0].parent is not None:
            raise ValueError("Expected the column attached directly to the root joint")
        for key in row["ordered_pose_ids"]:
            if key in poses:
                continue
            ref = roster["poses"][key]
            source, ident = (mids,new) if ref["kind"] == "interior" else (ends,old)
            q = source[key]["q_rad"]
            if (bc._digest([ident,q]) != key or bc._digest(q) != ref["q_sha256"] or ref["source_design_sha256"] != new):
                raise ValueError("Pose identity differs")
            fk, comp = (forward_kinematics(arm,q) for arm in (a,b))
            if not np.array_equal(fk.tool,comp.tool) or any(not np.array_equal(t,comp.link_transforms[n])
                                                           for n,t in fk.link_transforms.items()):
                raise ValueError("Geometry intervention moved FK")
            ta,tb = (gravity_torques(arm,q,density) for arm in (a,b))
            delta = tb-ta
            j = joints[0].name
            center = fk.link_transforms["base_column"] @ np.r_[a.link("base_column").com_local(),1.]
            independent = np.zeros(len(joints))
            independent[0] = -fk.joint_axes[j] @ np.cross(center[:3]-fk.joint_origins[j],(mb-ma)*gravity_vector())
            if not np.allclose(delta,independent,rtol=0,atol=1e-12):
                raise ValueError("Added mass gravitational moment disagrees with static dynamics")
            poses[key] = dict(kind=ref["kind"],q_sha256=ref["q_sha256"],baseline_nm=ta.tolist(),
                              candidate_nm=tb.tolist(),candidate_minus_baseline_nm=delta.tolist())
    peaks = {k:np.max(np.abs([v[k] for v in poses.values()]),axis=0).tolist()
             for k in ("baseline_nm","candidate_nm","candidate_minus_baseline_nm")}
    return dict(schema="daedalus.arch_base_hold_torque.v1",sources=dict([ROSTER,COST,stock.SOURCE,
                motion.path.prior.height.SOURCE,motion.INTERIOR]),joint_names=[j.name for j in joints],
                density_kg_m3=density,gravity_base_m_s2=gravity_vector().tolist(),payload_kg=0.,
                models=models,poses=poses,routes=routes,peak_absolute=peaks,
                scope="Rigid uniform stock and self-weight only. No previous external tool wrench is applied. "
                      "Interior states are joint-linear interpolations. No drive-body loads, torque ratings, "
                      "acceleration, strength or hardware assessment.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))

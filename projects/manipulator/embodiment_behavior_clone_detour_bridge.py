"""Axis reach and mass budget for two illustrative web-to-axis ribs."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_behavior_clone_detour_insert_clearance as inserts

SOURCE = ("embodiment-behavior-clone-detour-insert-clearance-v1.json",
          "04d42f904c524b999325f85dcd387c7c501a8988e2af17db33d4798d42975bbe")
RIB_AXIAL_MM = 3.
RIB_WIDTH_MM = 12.


def axes_check(arm, paths):
    joints = [next(j for j in arm.ordered_joints() if j.child == "forearm"),
              next(j for j in arm.ordered_joints() if j.parent == "forearm")]
    origins = np.array([[0., 0., 0.], [arm.link("forearm").length_m, 0., 0.]])
    directions = np.array([[0., 0., 1.], [1., 0., 0.]])
    pos_error = axis_error = 0.
    for qs in paths.values():
        for q in qs:
            pose = forward_kinematics(arm, q)
            frame = pose.link_transforms["forearm"]
            for j, origin, axis in zip(joints, origins, directions, strict=True):
                pos_error = max(pos_error, float(np.linalg.norm(
                    frame[:3,:3].T @ (pose.joint_origins[j.name] - frame[:3,3]) - origin)))
                axis_error = max(axis_error, float(np.linalg.norm(frame[:3,:3].T @ pose.joint_axes[j.name] - axis)))
    if max(pos_error, axis_error) > 1e-12:
        raise ValueError("Joint geometry differs from local bridge construction")
    return dict(joints=[j.name for j in joints], origins_m=origins.tolist(), axes=directions.tolist(),
                max_origin_error_m=pos_error, max_axis_vector_error=axis_error)


def screen(profile, case, density):
    w, h, t = profile
    bottom_depth = case["bore_mm"][1] / 2
    if not (bottom_depth > h > t > 0 and w > 2*t and w - 2*t >= RIB_WIDTH_MM):
        raise ValueError("Expected open channel below both axes with room for the rib")
    lip_depth = bottom_depth - h
    web_depth = bottom_depth - t
    # End section x equals joint origin x. Elbow line extends along z, wrist along x.
    wrist_lip = np.hypot(lip_depth, w/2 - t)
    mass_each = RIB_AXIAL_MM * RIB_WIDTH_MM * web_depth * density * 1e-6
    margin = case["margins"]["mass_g"] - 2*mass_each
    return dict(nearest_end_material_to_elbow_axis_mm=lip_depth,
                nearest_end_material_to_wrist_axis_mm=min(wrist_lip, web_depth),
                wrist_nearest_component="side_tip" if wrist_lip < web_depth else "web",
                rib_span_each_mm=web_depth, pair_rib_mass_g=2*mass_each,
                assembled_mass_g=case["assembled_mass_g"] + 2*mass_each,
                residual_mass_g=margin, passes_mass=bool(margin >= 0))


def study():
    prior = inserts.prior
    clearance = prior.fb.dynamics.load(*SOURCE)
    pairs = prior.fb.dynamics.load(*inserts.SOURCE)
    paths = prior.paths()
    if clearance["source_sha256"] != inserts.SOURCE[1] or clearance["pose_sha256"] != {
            n: prior.fb.bc._digest(qs) for n, qs in paths.items()}:
        raise ValueError("Input lineage mismatch")
    original = prior.grid.beam.replay.access.loaded.model.source.matched.inputs()[-2]
    rows = []
    for candidate in pairs["candidates"]:
        arm = prior.grid.beam.replay.structural.beam.section_arm(original, candidate["dimensions_mm"])
        digest = prior.fb.bc._digest(arm.model_dump(mode="json"))
        if digest != candidate["design_sha256"]:
            raise ValueError("Arm identity differs")
        axes = axes_check(arm, paths)
        for p in candidate["profiles"]:
            profile = p["channel_width_height_wall_mm"]
            (row,) = [r for r in clearance["rows"] if r["design_sha256"] == digest and r["channel_mm"] == profile]
            samples = row["samples_by_case"]
            passed = samples is not None and all(set(end["pose_counts"]) == {"separated"}
                       for both in samples.values() for end in both.values())
            cases = {key:screen(profile, case, pairs["density_kg_m3"]) for key,case in p["cases"].items()} if passed else None
            rows.append(dict(dimensions_mm=candidate["dimensions_mm"], channel_mm=profile, design_sha256=digest,
                             axis_check=axes, previous_failed=row["prior_failed"], cases=cases,
                             passes_all_mass_cases=all(r["passes_mass"] for r in cases.values()) if cases else None))
    return prior.fb.bc.seal(dict(schema="daedalus.bc_detour_bridge.v1", source_sha256=SOURCE[1],
        pair_sha256=inserts.SOURCE[1], rib_axial_mm=RIB_AXIAL_MM, rib_width_mm=RIB_WIDTH_MM,
        pose_sha256=clearance["pose_sha256"], density_kg_m3=pairs["density_kg_m3"], rows=rows,
        scope="Exact distances from each ideal channel end section to its infinite revolute axis are geometric "
        "lower bounds for a bridge reaching that axis. Illustrative solid ribs instead rise from the top center of "
        "each web to the joint origin, centered axially on its end plane. Includes prior hardware allowance only. "
        "No bosses, bearing engagement, hole pattern, added hardware, rib collision sweep, attachment strength, "
        "load path, dynamics or physical fit verified. Reaching an axis does not establish a functioning joint."))


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, indent=2, allow_nan=False))

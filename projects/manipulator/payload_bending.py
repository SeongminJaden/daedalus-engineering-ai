"""Root normal stress and transverse free-end displacement of the two arm tubes."""

import math

import numpy as np

from core.assembly import forward_kinematics, gravity_vector, transform_point


def _cantilever(link, distal_force, distal_moment, own_weight, modulus):
    """Local X along the tube, local Y along section height, local Z along width."""
    length = link.length_m
    props = link.genome.section_properties()
    fy, fz = distal_force[1:]
    my, mz = distal_moment[1:]
    wy, wz = own_weight[1:]
    # The tube carries its own weight uniformly along the span.
    root_my = my - length * (fz + wz / 2)
    root_mz = mz + length * (fy + wy / 2)
    root_stress = (abs(distal_force[0] + own_weight[0]) / props.area_m2
                   + abs(root_mz) / props.s_x_m3 + abs(root_my) / props.s_y_m3)
    dy = ((fy / 3 + wy / 8) * length**3 + mz * length**2 / 2) / (modulus * props.i_x_m4)
    dz = ((fz / 3 + wz / 8) * length**3 - my * length**2 / 2) / (modulus * props.i_y_m4)
    # Small-angle rotation about local Z is dy/dx, about Y it is -dz/dx.
    rz = ((fy / 2 + wy / 6) * length**2 + mz * length) / (modulus * props.i_x_m4)
    ry = (-(fz / 2 + wz / 6) * length**2 + my * length) / (modulus * props.i_y_m4)
    return root_stress, np.array([0., dy, dz]), np.array([0., ry, rz])


def beam_response(arm, poses, material, target_kg, tool_mass_kg, tool_com_m):
    """Sample gravity loads in the six-axis arm using its rigid forward kinematics."""
    gravity = gravity_vector()
    members = [arm.link(j.child) for j in arm.ordered_joints()]
    masses = {link.name: link.mass_kg(material.density_kg_m3) for link in members}
    peaks = {}
    tool_samples = {}
    for pose_name, q in poses.items():
        pose = forward_kinematics(arm, q)
        direct = np.zeros(3)
        from_rotation = np.zeros(3)
        # All forces are parallel to gravity. Accumulate distal mass and its
        # first moment in world coordinates, starting with payload and gripper.
        mass = target_kg + tool_mass_kg
        first_moment = (target_kg * pose.tool_position()
                        + tool_mass_kg * transform_point(pose.tool, tool_com_m))
        for link in reversed(members):
            frame = pose.link_transforms[link.name]
            if link.name in ("upper_arm", "forearm"):
                world_to_local = frame[:3, :3].T
                end = transform_point(frame, (link.length_m, 0., 0.))
                end_moment = np.cross(first_moment - mass * end, gravity)
                local_g = world_to_local @ gravity
                stress, translation, rotation = _cantilever(
                    link, mass * local_g, world_to_local @ end_moment,
                    masses[link.name] * local_g, material.axial_modulus_pa())
                displacement = np.linalg.norm(translation)
                direct += world_to_local.T @ translation
                from_rotation += np.cross(world_to_local.T @ rotation, pose.tool_position() - end)
                if not math.isfinite(stress) or not math.isfinite(displacement):
                    raise ValueError(f"Nonfinite beam response for {link.name}")
                peak = peaks.setdefault(link.name, {})
                for key, value in (("root_normal_stress_pa", stress),
                                   ("tip_transverse_deflection_m", displacement)):
                    if key not in peak or value > peak[key]:
                        peak[key] = float(value)
                        peak[key + "_pose"] = pose_name
            mass += masses[link.name]
            first_moment += masses[link.name] * transform_point(frame, link.com_local())
        total = direct + from_rotation
        magnitude = math.hypot(*total)
        if not math.isfinite(magnitude):
            raise ValueError(f"Nonfinite tool bending displacement at {pose_name}")
        tool_samples[pose_name] = dict(
            direct_world_m=direct.tolist(), from_rotation_world_m=from_rotation.tolist(),
            total_world_m=total.tolist(), magnitude_m=magnitude)
    peak_pose = max(tool_samples, key=lambda key: tool_samples[key]["magnitude_m"])
    return dict(beam_peaks=peaks, tool_bending=dict(
        poses=tool_samples, peak_pose=peak_pose, peak_m=tool_samples[peak_pose]["magnitude_m"]))


def beam_peaks(arm, poses, material, target_kg, tool_mass_kg, tool_com_m):
    """Return per-link maxima from the static bending calculation."""
    return beam_response(arm, poses, material, target_kg, tool_mass_kg, tool_com_m)["beam_peaks"]

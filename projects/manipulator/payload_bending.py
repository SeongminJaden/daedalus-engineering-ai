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
    return root_stress, math.hypot(dy, dz)


def beam_peaks(arm, poses, material, target_kg, tool_mass_kg, tool_com_m):
    """Sample gravity loads in the six-axis arm using its rigid forward kinematics."""
    gravity = gravity_vector()
    members = [arm.link(j.child) for j in arm.ordered_joints()]
    masses = {link.name: link.mass_kg(material.density_kg_m3) for link in members}
    peaks = {}
    for pose_name, q in poses.items():
        pose = forward_kinematics(arm, q)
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
                stress, displacement = _cantilever(
                    link, mass * local_g, world_to_local @ end_moment,
                    masses[link.name] * local_g, material.axial_modulus_pa())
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
    return peaks

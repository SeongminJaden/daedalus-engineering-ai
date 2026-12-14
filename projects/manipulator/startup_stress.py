"""Forearm root section loads at zero joint velocity."""

from itertools import product

import numpy as np

from core.assembly import forward_kinematics, geometric_jacobian, gravity_vector, transform_point
from physics.dynamics.equations import link_world_inertia


def forearm_startup_stress(arm, q, density, load, ranges):
    """Resolve gravity and rigid-body inertia of the outboard free body at its cut."""
    pose = forward_kinematics(arm,q)
    forearm = arm.link("forearm")
    section = forearm.genome.section
    props = forearm.genome.section_properties()
    root = pose.link_transforms["forearm"]
    axes = [j.name for j in arm.actuated_joints()]
    active = [axes.index(name) for name in ranges]
    # Column zero carries gravity; the other columns multiply signed accelerations.
    forces = np.zeros((3,1+len(active)))
    moments = np.zeros_like(forces)

    def accumulate(point,mass,jac,inertia=None):
        loads = np.column_stack((mass*gravity_vector(), -mass*jac[:3,active]))
        forces[:] += loads
        moments[:] += np.cross(point-root[:3,3],loads.T).T
        if inertia is not None:
            moments[:,1:] -= inertia @ jac[3:,active]

    chain = [joint.child for joint in arm.ordered_joints()]
    for name in chain[chain.index("forearm"):]:
        link = arm.link(name)
        point = transform_point(pose.link_transforms[name],link.com_local())
        accumulate(point,link.mass_kg(density),geometric_jacobian(arm,q,point,name),
                   link_world_inertia(arm,pose,link,density))
    for mass,center in (("tool_mass_kg","tool_com_m"),("payload_kg","payload_com_m")):
        point = transform_point(pose.tool,load[center])
        accumulate(point,load[mass],geometric_jacobian(arm,q,point))

    local_forces = root[:3,:3].T @ forces
    local_moments = root[:3,:3].T @ moments
    worst = None
    for values in product(*(sorted(set(bounds)) for bounds in ranges.values())):
        weights = np.array((1.,*values))
        force = local_forces @ weights
        moment = local_moments @ weights
        for sy,sz in product((-1,1),repeat=2):
            y = sy*section.outer_height_m/2
            z = sz*section.outer_width_m/2
            signed = force[0]/props.area_m2 - moment[2]*y/props.i_x_m4 + moment[1]*z/props.i_y_m4
            if worst is None or abs(signed)>worst["peak_pa"]:
                worst = dict(peak_pa=float(abs(signed)),signed_pa=float(signed),corner_yz_m=[y,z],
                             accelerations_rad_s2=dict(zip(ranges,values)),
                             root_force_local_n=force.tolist(),root_moment_local_nm=moment.tolist())
    return worst

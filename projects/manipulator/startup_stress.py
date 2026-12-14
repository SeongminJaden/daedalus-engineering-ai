"""Forearm root section loads at zero joint velocity."""

from itertools import product

import numpy as np

from core.assembly import forward_kinematics, geometric_jacobian, gravity_vector, transform_point
from physics.dynamics.equations import link_world_inertia
from physics.dynamics.inertia import hollow_rect_inertia


def _cut_wrench(arm,q,pose,density,load,active,member,station):
    """Affine external gravity and inertia wrench on the outboard free body."""
    root = pose.link_transforms[member]
    cut = transform_point(root,(station,0.,0.))
    # Column zero carries gravity; the other columns multiply signed accelerations.
    forces = np.zeros((3,1+len(active)))
    moments = np.zeros_like(forces)

    def accumulate(point,mass,jac,inertia=None):
        loads = np.column_stack((mass*gravity_vector(), -mass*jac[:3,active]))
        forces[:] += loads
        moments[:] += np.cross(point-cut,loads.T).T
        if inertia is not None:
            moments[:,1:] -= inertia @ jac[3:,active]

    chain = [joint.child for joint in arm.ordered_joints()]
    for name in chain[chain.index(member):]:
        link = arm.link(name)
        frame = pose.link_transforms[name]
        if name==member and station:
            length = link.length_m-station
            section = link.genome.section
            point = transform_point(frame,((link.length_m+station)/2,0.,0.))
            mass = link.mass_kg(density)*length/link.length_m
            inertia = hollow_rect_inertia(length,section.outer_width_m,section.outer_height_m,
                                          section.wall_thickness_m,density)
            inertia = frame[:3,:3] @ inertia @ frame[:3,:3].T
        else:
            point = transform_point(frame,link.com_local())
            mass = link.mass_kg(density)
            inertia = link_world_inertia(arm,pose,link,density)
        accumulate(point,mass,geometric_jacobian(arm,q,point,name),inertia)
    for mass,center in (("tool_mass_kg","tool_com_m"),("payload_kg","payload_com_m")):
        point = transform_point(pose.tool,load[center])
        accumulate(point,load[mass],geometric_jacobian(arm,q,point))

    return root[:3,:3].T @ forces, root[:3,:3].T @ moments


def forearm_startup_stress(arm,q,density,load,ranges):
    pose = forward_kinematics(arm,q)
    forearm = arm.link("forearm")
    section = forearm.genome.section
    props = forearm.genome.section_properties()
    axes = [j.name for j in arm.actuated_joints()]
    active = [axes.index(name) for name in ranges]
    local_forces,local_moments = _cut_wrench(arm,q,pose,density,load,active,"forearm",0.)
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

def startup_tcp_bending(arm,q,material,load,ranges,tcp):
    """Integrate both members' bending curvature to the same world working point."""
    pose = forward_kinematics(arm,q)
    target = transform_point(pose.tool,tcp)
    axes = [j.name for j in arm.actuated_joints()]
    active = [axes.index(name) for name in ranges]
    displacement = np.zeros((3,1+len(active)))
    modulus = material.axial_modulus_pa()
    for member in ("upper_arm","forearm"):
        link = arm.link(member)
        frame = pose.link_transforms[member]
        props = link.genome.section_properties()
        # Moment is at most cubic along a uniform accelerating member.
        for node,weight in zip((-np.sqrt(.6),0.,np.sqrt(.6)),(5/9,8/9,5/9)):
            station = link.length_m*(1+node)/2
            origin = transform_point(frame,(station,0.,0.))
            _,moment = _cut_wrench(arm,q,pose,material.density_kg_m3,load,active,member,station)
            curvature = moment.copy()
            curvature[0] = 0.
            curvature[1] /= modulus*props.i_y_m4
            curvature[2] /= modulus*props.i_x_m4
            world = frame[:3,:3] @ curvature
            displacement += weight*link.length_m/2*np.cross(world.T,target-origin).T
    worst = None
    for corner in product(*(sorted(set(bounds)) for bounds in ranges.values())):
        delta = displacement @ np.array((1.,*corner))
        magnitude = float(np.linalg.norm(delta))
        if worst is None or magnitude>worst["peak_m"]:
            worst = dict(peak_m=magnitude,world_vector_m=delta.tolist(),accelerations_rad_s2=dict(zip(ranges,corner)))
    return worst

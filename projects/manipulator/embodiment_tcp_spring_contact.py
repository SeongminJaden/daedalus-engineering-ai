"""Local frictionless TCP impact on an ideal unilateral spring at a specified arm posture."""
import json
import math
import numpy as np

from core.assembly import forward_kinematics
from core.assembly.kinematics import position_jacobian
from physics.dynamics.equations import mass_matrix
from . import embodiment_rail_wall_codesign as wall

SHA = "c764cd968249d1f6a34e922fa77b61ebc62f50d24346cef5b023057b6b0ff58d"
ARCHIVE = wall.ARCHIVE.with_name("embodiment-tcp-spring-contact-v1.json")


def impact(mass_kg, speed_m_s, stiffness_n_m, force_limit_n):
    """Positive normal points into the fixture. The fixture reaction has negative sign."""
    if (not all(math.isfinite(x) for x in (mass_kg,speed_m_s,stiffness_n_m,force_limit_n))
            or min(mass_kg,stiffness_n_m)<=0 or min(speed_m_s,force_limit_n)<0):
        raise ValueError("Expected positive mass/stiffness and nonnegative incident speed/force limit")
    frequency = math.sqrt(stiffness_n_m/mass_kg)
    peak = speed_m_s*math.sqrt(stiffness_n_m*mass_kg)
    rows = []
    for i in range(17):
        angle = math.pi*i/16
        depth = 0.0 if i in (0,16) else speed_m_s*math.sin(angle)/frequency
        v = speed_m_s*math.cos(angle)
        rows.append(dict(time_s=angle/frequency if speed_m_s else 0.,depth_m=depth,normal_speed_m_s=v,
                         reaction_n=-stiffness_n_m*depth,spring_energy_j=.5*stiffness_n_m*depth**2,
                         kinetic_energy_j=.5*mass_kg*v*v))
    return dict(samples=rows,peak_force_n=peak,force_pass=peak<=force_limit_n,
                threshold_reached_s=math.asin(force_limit_n/peak)/frequency if peak>0 and force_limit_n<=peak else None,
                maximum_incident_speed_m_s=force_limit_n/math.sqrt(stiffness_n_m*mass_kg),
                peak_depth_m=speed_m_s/frequency,incident_energy_j=.5*mass_kg*speed_m_s**2,
                separation_s=math.pi/frequency if speed_m_s else None)


def audit():
    pin = wall.source.radial.previous.pinned
    data = pin(wall.ARCHIVE,SHA)
    previous = pin(wall.rail.ARCHIVE,data["sources"][wall.rail.ARCHIVE.name])
    start = previous["cases"][wall.PART]["legs"][0]["start"]
    if wall.source.digest(start)!=previous["cases"][wall.PART]["start_sha256"]:
        raise ValueError("Invalid source posture")
    q = start["q_rad"]
    donor = wall.source.radial.bc._changed_forearm_length(wall.source.radial.bc.build_arm(),-.02)
    normal = np.array([0.,1.,0.])
    density, speed, stiffness, cap = 2700.,.030,1600.,1.5
    cases = {}
    for gauge in ("3.5","4.0"):
        arm = wall.source.transfer.wall.section_arm(donor,(40,80,float(gauge)))
        props = wall.source.transfer.wall.properties(arm)
        if props!=data["properties"][gauge]:
            raise ValueError("Arm design does not match source")
        jac = position_jacobian(arm,q)
        row = normal@jac
        matrix = mass_matrix(arm,q,density) + data["payload_kg"]*(jac.T@jac)
        shoulder, = [i for i,joint in enumerate(arm.actuated_joints()) if joint.name=="j2_shoulder"]
        matrix[shoulder,shoulder] += data["rotor_inertia_kg_m2"]
        response = np.linalg.solve(matrix,row)
        mobility = float(row@response)
        if not math.isfinite(mobility) or mobility<=1e-12:
            raise ValueError("No resolved normal mobility")
        mass = 1/mobility
        result = impact(mass,speed,stiffness,cap)
        cases[gauge] = dict(design_sha256=props["design_sha256"],forearm_mass_kg=props["beam"]["mass_kg"],
                            tcp_world_m=forward_kinematics(arm,q).tool_position().tolist(),
                            effective_mass_kg=mass,normal_jacobian_m_rad=row.tolist(),
                            initial_qd_rad_s=(response*mass*speed).tolist(),mass_matrix_kg_m2=matrix.tolist(),
                            peak_external_joint_torque_nm=(-row*result["peak_force_n"]).tolist(),impact=result)
    return dict(schema="daedalus.tcp_spring_contact.v1",wall_source_sha256=SHA,posture_source_sha256=data["sources"][wall.rail.ARCHIVE.name],
                q_rad=q,q_sha256=wall.source.digest(q),world_inward_unit_normal=normal.tolist(),incident_normal_speed_m_s=speed,
                stiffness_n_m=stiffness,illustrative_force_limit_n=cap,density_kg_m3=density,payload_kg=data["payload_kg"],
                drive=wall.PART,output_rotor_inertia_kg_m2=data["rotor_inertia_kg_m2"],cases=cases)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))

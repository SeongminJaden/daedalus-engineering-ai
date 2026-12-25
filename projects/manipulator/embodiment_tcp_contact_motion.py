"""Prescribed shoulder micro-motion into the archived TCP spring plane."""
import json
import numpy as np

from core.assembly import forward_kinematics, position_jacobian
from physics.dynamics.equations import inverse_dynamics
from . import embodiment_tcp_contact_holding as holding
from .embodiment_forward import point_terms

SHA = "e1e202d6bc7388b45ab0b2d09c5d33f5aec46b99e515d30b7eee04438d32d951"
ARCHIVE = holding.ARCHIVE.with_name("embodiment-tcp-contact-motion-v1.json")
DURATION_S = .100
AMPLITUDE_RAD = .0015
INTERVALS = 16


def command(q0, joint, t):
    u = t/DURATION_S
    if not 0<=u<=1:
        raise ValueError("Time outside prescribed motion")
    delta = np.zeros(len(q0))
    delta[joint] = AMPLITUDE_RAD
    return (q0+delta*u**3*(10-15*u+6*u**2),delta*(30*u**2*(1-u)**2)/DURATION_S,
            delta*60*u*(1-u)*(1-2*u)/DURATION_S**2)


def audit():
    source = holding.passive.wall.source
    pin = source.radial.previous.pinned
    parent = pin(holding.ARCHIVE,SHA)
    spring = pin(holding.passive.ARCHIVE,parent["source_sha256"][holding.passive.ARCHIVE.name])
    q0 = np.array(parent["q_rad"])
    if parent["posture_sha256"]!=spring["q_sha256"] or source.digest(q0.tolist())!=parent["posture_sha256"]:
        raise ValueError("Different contact posture")
    normal = np.array(spring["world_inward_unit_normal"])
    k = spring["stiffness_n_m"]
    rotor = spring["output_rotor_inertia_kg_m2"]
    payload = spring["payload_kg"]
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    catalog = holding.sizing.references()[spring["drive"]]
    if catalog!=parent["catalog_entry"] or catalog["ideal_output_rotor_inertia_kg_m2"]!=rotor:
        raise ValueError("Changed installed rotor reference")
    cases = {}
    for gauge, old in parent["cases"].items():
        arm = source.transfer.wall.section_arm(donor,(40,80,float(gauge)))
        if source.transfer.wall.properties(arm)["design_sha256"]!=old["design_sha256"]:
            raise ValueError("Incompatible stock design")
        shoulder = old["shoulder_index"]
        origin = forward_kinematics(arm,q0).tool_position()
        rows = []
        for i in range(INTERVALS+1):
            t = DURATION_S*i/INTERVALS
            q,v,a = command(q0,shoulder,t)
            tcp = forward_kinematics(arm,q).tool_position()
            depth = max(0.,float(normal@(tcp-origin)))
            force = -k*depth*normal
            arm_torque = inverse_dynamics(arm,q,v,a,spring["density_kg_m3"])
            matrix,g,bias = point_terms(arm,q,v,payload,(0.,0.,0.))
            load = matrix@a+g+bias
            reaction = -position_jacobian(arm,q).T@force
            rotor_nm = np.zeros(arm.dof)
            rotor_nm[shoulder] = rotor*a[shoulder]
            total = arm_torque + load + reaction + rotor_nm
            rows.append(dict(time_s=t,q_rad=q.tolist(),qd_rad_s=v.tolist(),qdd_rad_s2=a.tolist(),
                             tcp_m=tcp.tolist(),penetration_m=depth,external_force_n=force.tolist(),
                             mass_coriolis_gravity_arm_nm=arm_torque.tolist(),payload_nm=load.tolist(),
                             holding_against_contact_nm=reaction.tolist(),rotor_nm=rotor_nm.tolist(),
                             total_required_nm=total.tolist(),joint_limits_pass=bool(arm.within_limits(q,tol=0.))))
        if not np.allclose(rows[0]["total_required_nm"],old["gravity_payload_holding_nm"],rtol=0,atol=1e-12):
            raise ValueError("Initial stationary holding result changed")
        i = max(range(len(rows)),key=lambda j:abs(rows[j]["total_required_nm"][shoulder]))
        peak = abs(rows[i]["total_required_nm"][shoulder])
        force_peak = k*max(r["penetration_m"] for r in rows)
        cases[gauge] = dict(design_sha256=old["design_sha256"],shoulder_index=shoulder,samples=rows,
                            peak_abs_joint_nm=np.max(abs(np.array([r["total_required_nm"] for r in rows])),axis=0).tolist(),
                            shoulder_peak_nm=peak,shoulder_peak_index=i,shoulder_rated_fraction=peak/catalog["nominal_torque_nm"],
                            shoulder_within_rated=peak<=catalog["nominal_torque_nm"],sampled_peak_force_n=force_peak,
                            sampled_force_pass=force_peak<=spring["illustrative_force_limit_n"],other_joint_ratings=None)
    return dict(schema="daedalus.tcp_contact_motion.v1",source_sha256=SHA,posture_sha256=parent["posture_sha256"],
                spring_source_sha256=parent["source_sha256"][holding.passive.ARCHIVE.name],duration_s=DURATION_S,
                shoulder_increment_rad=AMPLITUDE_RAD,stiffness_n_m=k,normal_world=normal.tolist(),payload_kg=payload,
                force_limit_n=spring["illustrative_force_limit_n"],rotor_inertia_kg_m2=rotor,
                shoulder_rated_nm=catalog["nominal_torque_nm"],cases=cases,closed_loop_tracking=None,thermal_duty=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))

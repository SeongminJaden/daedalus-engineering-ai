"""Contact-loaded equivalent-static forearm at achieved refined controller samples."""
import json
import numpy as np
from core.assembly import forward_kinematics
from core.assembly.kinematics import position_jacobian
from . import embodiment_lateral_rotor_replay as rotor
from . import embodiment_bayonet_contact_timestep as timestep
from .embodiment_fixture_distributed import loads
from .embodiment_fixture_curvature import tip_response
from .embodiment_fixture_stress import corners
from .embodiment_cartesian_shelf_structure import section

SHA = "c1d22cb23f0bd069f80592b2acbf9ec47c5457bb7323ecef7fde12f45e3dea01"
ARCHIVE = timestep.ARCHIVE.with_name("embodiment-bayonet-contact-structure-v1.json")


def contact_load(arm,q,v,a,payload,reaction):
    load = loads(arm,q,v,a,payload,[0.,0.,0.])
    fk = forward_kinematics(arm,q)
    frame = fk.link_transforms["forearm"]
    rot,root = frame[:3,:3],frame[:3,3]
    tip = root + rot[:,0]*arm.link("forearm").length_m
    tcp = fk.tool_position()
    local_force = rot.T@reaction
    for key,increment in (("distal_force_n",local_force),("total_root_force_n",local_force),
                          ("distal_tip_moment_nm",rot.T@np.cross(tcp-tip,reaction)),
                          ("total_root_moment_nm",rot.T@np.cross(tcp-root,reaction))):
        load[key] = (np.asarray(load[key])+increment).tolist()
    projected = -float(fk.joint_axes["j3_elbow"]@rot@load["total_root_moment_nm"])
    return load,projected


def audit():
    source = timestep.source
    pin = source.radial.previous.pinned
    data = pin(timestep.ARCHIVE,SHA)
    previous = timestep.parent.touch
    released = pin(previous.ARCHIVE,timestep.parent.drift.SHA)
    move = pin(previous.transition.ARCHIVE,previous.SHA)
    if data["identity"]!=released["identity"] or data["identity"]!=move["identity"] or data["state_sha256"]!=released["case"]["state_sha256"]:
        raise ValueError("Changed design or release")
    trace = data["refined"]["trace"]
    if source.digest(trace)!=data["refined"]["trace_sha256"] or data["refined"]["status"]!="completed":
        raise ValueError("Missing or changed contact trace")
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,3.5))
    if source.transfer.wall.properties(arm)["design_sha256"]!=data["identity"]["arm_sha256"]:
        raise ValueError("Different arm")
    props = section(arm)
    beam = tuple(props[k] for k in ("length_m","ei_y_nm2","ei_z_nm2"))
    names = [j.name for j in arm.actuated_joints()]
    elbow = names.index("j3_elbow")
    solve = rotor.plant(names.index("j2_shoulder"),data["identity"]["inertia_kg_m2"])
    normal = np.asarray(released["case"]["normal_world"])
    measure = previous.transition.commission.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    cad = [measure(trace[t]) for t in (0,75,150,225,300)]
    rows = []
    for tick,r in enumerate(trace):
        q,v = map(np.asarray,(r["q_rad"],r["qd_rad_s"]))
        reaction = -normal*r["force_n"]
        external = position_jacobian(arm,q).T@reaction
        for side,index in (("incoming",tick-1),("outgoing",tick)):
            if index<0 or trace[index]["command"] is None:
                continue
            motor = np.asarray(trace[index]["command"]["applied_nm"])
            accel = solve(arm,q,v,motor+external,2700.)
            load,projected = contact_load(arm,q,v,accel,rotor.loaded.MASS,reaction)
            error = abs(projected-motor[elbow])
            if error>1e-8:
                raise ValueError("Contact-loaded root moment disagrees with applied elbow torque")
            stress = corners(arm.link("forearm"),load["total_root_force_n"],load["total_root_moment_nm"])
            _,displacement = tip_response(*beam,load)
            rows.append(dict(tick=tick,side=side,command_tick=index,qdd_rad_s2=accel.tolist(),
                             root_force_n=load["total_root_force_n"],root_moment_nm=load["total_root_moment_nm"],
                             stress_pa=max(map(abs,stress.values())),tip_displacement_m=float(np.linalg.norm(displacement)),
                             elbow_projection_error_nm=float(error)))
    stress = max(rows,key=lambda r:r["stress_pa"])
    displacement = max(rows,key=lambda r:r["tip_displacement_m"])
    limits = move["limits"]
    return dict(schema="daedalus.bayonet_contact_structure.v1",sources=[SHA,timestep.parent.drift.SHA,previous.SHA],
                task_sha256=data["task_sha256"],identity=data["identity"],trace_sha256=data["refined"]["trace_sha256"],
                blocked_drives=data["blocked_drives"],payload_kg=rotor.loaded.MASS,section=props,limits=limits,
                rows=rows,stress_witness=stress,deflection_witness=displacement,cad=cad,
                stress_pass=stress["stress_pa"]<=limits["stress_limit_pa"],
                displacement_pass=displacement["tip_displacement_m"]<=limits["displacement_limit_m"],
                stock_sample_pass=all(len(r["pairs"])==10 and all(p["status"]=="positive_gap" for p in r["pairs"]) for r in cad))


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))

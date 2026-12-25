"""Fixed-posture holding demand over each archived scalar contact-force range."""
import json

import numpy as np
from core.assembly.kinematics import position_jacobian
from core.assembly.statics import gravity_vector, joint_torques
from . import embodiment_lateral_shoulder_sizing as sizing
from . import embodiment_tcp_delay_governor as governor

SHA = "e4f33ac26a0471e4693084d3f9ad1ed171826762b7cf88c16da8a0a76e5f59da"
ARCHIVE = governor.ARCHIVE.with_name("embodiment-tcp-contact-holding-v1.json")
passive = governor.delay.parent.passive


def screen(row, gravity, normal_row, shoulder, drive):
    force = row["sampled_peak_force_n"]
    if not np.isfinite(force) or force<0:
        raise ValueError("Invalid compressive contact magnitude")
    # External reaction = -normal * force; the holding actuator opposes it.
    at_peak = gravity+normal_row*force
    peak_abs = np.maximum(np.abs(gravity),np.abs(at_peak))
    governing_force = np.where(np.abs(gravity)>=np.abs(at_peak),0.,force)
    return dict(source_trace_sha256=row["trace_sha256"],request_n=row["request_n"],governed_target_n=row["governed_target_n"],
                sampled_peak_force_n=force,contact_cap_pass=row["cap_pass"],raw_task_pass=row["raw_task_pass"],
                governed_task_pass=row["governed_task_pass"],trip_latched=row["trip_latched"],
                contact_increment_nm=(normal_row*force).tolist(),holding_at_peak_force_nm=at_peak.tolist(),
                worst_abs_holding_nm=peak_abs.tolist(),governing_contact_force_n=governing_force.tolist(),
                shoulder_rated_fraction=float(peak_abs[shoulder]/drive["nominal_torque_nm"]),
                shoulder_peak_fraction=float(peak_abs[shoulder]/drive["peak_torque_nm"]),
                shoulder_within_rated=bool(peak_abs[shoulder]<=drive["nominal_torque_nm"]))


def audit():
    source = passive.wall.source
    pin = source.radial.previous.pinned
    study = pin(governor.ARCHIVE,SHA)
    delay = pin(governor.delay.ARCHIVE,study["parent_sha256"])
    parent = pin(governor.delay.parent.ARCHIVE,delay["parent_sha256"])
    contact = pin(passive.ARCHIVE,parent["source_sha256"])
    if contact["q_sha256"]!=source.digest(contact["q_rad"]) or study["protocol"]["posture_sha256"]!=contact["q_sha256"]:
        raise ValueError("Incompatible contact posture")
    drive = sizing.references()[contact["drive"]]
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    q = contact["q_rad"]
    normal = np.array(contact["world_inward_unit_normal"])
    cases = {}
    for wall,prior in contact["cases"].items():
        arm = source.transfer.wall.section_arm(donor,(40,80,float(wall)))
        if source.transfer.wall.properties(arm)["design_sha256"]!=prior["design_sha256"]:
            raise ValueError("Different stock design")
        names = [j.name for j in arm.actuated_joints()]
        idx = names.index("j2_shoulder")
        normal_row = normal@position_jacobian(arm,q)
        if normal_row.tolist()!=prior["normal_jacobian_m_rad"]:
            raise ValueError("Different load application point or normal")
        gravity = joint_torques(arm,q,contact["density_kg_m3"],contact["payload_kg"]*gravity_vector())
        rows = []
        for r in study["rows"]:
            if r["wall_mm"]==wall:
                if r["design_sha256"]!=prior["design_sha256"]:
                    raise ValueError("Governor condition uses a different arm")
                rows.append(dict(screen(r,gravity,normal_row,idx,drive),condition=r["condition"],delay_ms=r["delay_ms"],
                                 ceiling_n=r["ceiling_n"],mode="governor"))
        for r in delay["cases"][wall]["runs"]:
            if r["controller"]=="direct":
                rows.append(dict(screen(r,gravity,normal_row,idx,drive),condition=r["condition"],delay_ms=r["delay_ms"],
                                 ceiling_n=None,mode="unguarded"))
        cases[wall] = dict(joints=names,shoulder_index=idx,design_sha256=prior["design_sha256"],gravity_payload_holding_nm=gravity.tolist(),
                           normal_jacobian_m_rad=normal_row.tolist(),rows=rows,other_joint_ratings=None)
    return dict(schema="daedalus.tcp_contact_holding.v1",posture_sha256=contact["q_sha256"],q_rad=q,normal_world=normal.tolist(),
                gravity_m_s2=gravity_vector().tolist(),payload_kg=contact["payload_kg"],density_kg_m3=contact["density_kg_m3"],
                drive_id=contact["drive"],catalog_entry=drive,cases=cases,dynamic_torque=None,thermal_duty=None,
                source_sha256={governor.ARCHIVE.name:SHA,governor.delay.ARCHIVE.name:study["parent_sha256"],
                               governor.delay.parent.ARCHIVE.name:delay["parent_sha256"],passive.ARCHIVE.name:parent["source_sha256"],
                               "drivetrain/sourced.py":sizing.drive.CATALOG_SHA})


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))

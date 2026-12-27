"""Signed requested-torque attribution at archived AK70 states; no integration."""
import json

import numpy as np
from physics.dynamics.equations import coriolis_matrix, gravity_torques, mass_matrix
from . import embodiment_section_drive_task_choice as choice
from .embodiment_behavior_clone_payload_terms import terms as payload_terms

fmt = choice.fmt
SOURCE = ("embodiment-section-drive-task-choice-v1.json",
          "6f9ef2e228ae9d81676460b1bc4de71a2e0365f1223f516e81d912283f4d3757")
TOL_NM = 1e-10


def components(arm, q, v, reference, shoulder, inertia, payload):
    ref, speed, acc = reference
    position_pd = 36 * (ref - q)
    speed_pd = 12 * (speed - v)
    pm, pg, pv = payload_terms(arm, q, v, payload)
    matrix = mass_matrix(arm, q, 2700.) + pm
    rotor = np.zeros_like(q)
    rotor[shoulder] = inertia * (acc + position_pd + speed_pd)[shoulder]
    return dict(arm_gravity=gravity_torques(arm, q, 2700.), payload_gravity=pg,
                arm_velocity=coriolis_matrix(arm, q, v, 2700.) @ v, payload_velocity=pv,
                trajectory_acceleration=matrix @ acc, position_feedback=matrix @ position_pd,
                speed_feedback=matrix @ speed_pd, shoulder_rotor=rotor)


def verify_request(terms, expected):
    residual = float(np.max(np.abs(sum(terms.values()) - expected)))
    if not np.isfinite(residual) or residual > TOL_NM:
        raise ValueError("Torque components do not reconstruct signed archived request")
    return residual


def attribute(doc, arm, release, design, mass, cap):
    enc = choice.sections.pair.drain.enc
    reference = enc.route.drain.loaded.timed.prior.mass_plant.loaded.reference
    joints = [j.name for j in arm.actuated_joints()]
    shoulder = joints.index("j2_shoulder")
    run = doc["run"]
    choice.panel.verify_trace(run, release)
    target = doc["ik"]["retarget_q_rad"]
    max_residual, peak = 0., None
    knots = [release["reference_q_rad"], target]
    rows = run["trace"]
    if [r["tick"] for r in rows] != list(range(65)) or rows[-1]["command"] is not None:
        raise ValueError("Different task horizon")
    for row in rows[:-1]:
        ref = reference(knots, [64], row["tick"])
        if not np.array_equal(ref[0], row["reference_q_rad"]):
            raise ValueError("Changed commanded joint reference")
        command = row["command"]
        if any(command["gravity_correction_nm"]):
            raise ValueError("Unexpected changed-plant gravity correction")
        terms = components(arm, np.array(row["q_rad"]), np.array(row["qd_rad_s"]), ref,
                           shoulder, design["inertia_kg_m2"], mass)
        request = np.array(command["requested_nm"])
        max_residual = max(max_residual, verify_request(terms, request))
        i = int(np.argmax(abs(request)))
        if peak is None or abs(request[i]) > abs(peak["requested_nm"]):
            peak = dict(tick=row["tick"], time_s=row["time_s"], joint=joints[i],
                        requested_nm=float(request[i]), applied_nm=command["applied_nm"][i],
                        terms_nm={k:float(v[i]) for k,v in terms.items()})
    if abs(peak["requested_nm"]) != run["peak_requested_nm"]:
        raise ValueError("Peak witness differs from archived peak")
    peak["margin_nm"] = cap - abs(peak["requested_nm"])
    return dict(trace_sha256=run["trace_sha256"], reference_sha256=run["source_reference_sha256"],
                commands_verified=64, scalar_torques_verified=64*len(joints), max_residual_nm=max_residual, peak=peak)


def report(root=fmt.ROOT):
    decision = fmt.read(root, *SOURCE)
    if decision["choices"][0]["selected"] != "ak70_3.5_mm":
        raise ValueError("Different selected design")
    enc_doc, drain_doc = [fmt.read(root, *choice.panel.PINS[k]) for k in ("ak70","drain")]
    selected = decision["options"]["ak70_3.5_mm"]
    p = enc_doc["plan"]
    source = choice.sections.pair.drain
    state = source.release(enc_doc)
    geo = source.enc.cam.seq.prior.static.dowel.sim.source.transfer.wall
    bc = source.enc.cam.seq.prior.static.dowel.sim.source.radial.bc
    arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02), p["section_mm"])
    if (geo.properties(arm) != enc_doc["properties"] or selected["design"] != p["design"]
            or drain_doc["start"] != state or decision["load_kg"] != p["payload_kg"]):
        raise ValueError("Changed archived plant or release")
    by_task = {}
    cap = p["caps"]["requested_torque_nm"]
    for task, doc in (("encoder", enc_doc), ("drain", drain_doc)):
        if doc["run"]["trace_sha256"] != selected["evidence"][task]["trace_sha256"]:
            raise ValueError("Changed chosen trajectory")
        by_task[task] = attribute(doc, arm, state, p["design"], p["payload_kg"], cap)
    return dict(schema="daedalus.ak70_task_torque_terms.v1", sources=dict((SOURCE,choice.panel.PINS["ak70"],
                choice.panel.PINS["drain"])), design=p["design"],load_kg=p["payload_kg"],cap_nm=cap,
                reconstruction_tolerance_nm=TOL_NM, tasks=by_task,
                scope="Signed ideal computed-torque demand on saved controller samples. Arm and point-payload "
                      "inertia act on reference acceleration and both joint feedback terms. No integration, "
                      "contact, measured friction, hardware torque or causal redesign result.")


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, indent=2, allow_nan=False))

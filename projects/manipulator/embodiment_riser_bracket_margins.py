"""Paired limb, payload and bracket static holding loads on frozen riser poses."""
import json

import numpy as np
from core.assembly import forward_kinematics, gravity_vector, joint_torques, position_jacobian
from . import embodiment_riser_bracket_gravity as prior
from .embodiment_fixture_slope_load import DENSITY

PARENT = "embodiment-riser-bracket-gravity-v1.json"
PARENT_SHA = "64a923527726cd0181c97dc6f8f5f987e712c11b77fcd1127ef962a05d2524d4"


def components(arm, q, payload, bracket):
    tool = forward_kinematics(arm, q).tool
    def point_holding(body):
        mass, local = body
        point = tool[:3, 3] + tool[:3, :3] @ local
        return position_jacobian(arm, q, point).T @ (-mass * gravity_vector())
    return (joint_torques(arm, q, DENSITY), point_holding(payload), point_holding(bracket))


def summarize(values, rating):
    baseline = values[:, 0] + values[:, 1]
    augmented = baseline + values[:, 2]
    assessed = rating is not None and np.isfinite(rating) and rating > 0
    def witness(i):
        return dict(tick=int(i), time_s=i/192, links_nm=values[i, 0], payload_nm=values[i, 1],
                    bracket_nm=values[i, 2], baseline_nm=baseline[i], augmented_nm=augmented[i],
                    baseline_margin_nm=rating-abs(baseline[i]) if assessed else None,
                    augmented_margin_nm=rating-abs(augmented[i]) if assessed else None)
    b, a = (np.argmax(abs(col)) for col in (baseline, augmented))
    loss = np.abs(augmented)-np.abs(baseline)
    return dict(output_limit_nm=rating if assessed else None, baseline_peak=witness(b), augmented_peak=witness(a),
                maximum_paired_margin_loss_nm=float(loss.max()) if assessed else None,
                maximum_paired_loss_witness=witness(np.argmax(loss)) if assessed else None,
                status=("pass" if abs(augmented[a]) <= rating else "fail") if assessed else "unassessed")


def study():
    fb = prior.attachment.sampled.feedback
    fixture = fb.runner.fixture
    source = fixture.load(PARENT, PARENT_SHA)
    hist = fixture.load(prior.attachment.PARENT, source["pose_source_sha256"])
    clearance = fixture.load(prior.attachment.interpolation.PARENT, hist["parent_sha256"])
    expected = fixture.load(prior.attachment.sampled.PARENT, clearance["parent_sha256"])
    poses, final = [], []
    def capture(tick, q):
        if tick != len(poses):
            raise ValueError("Unexpected tracked pose tick")
        poses.append(list(q))
    replay = fb.study(observe_pose=capture, observe_final_pose=lambda tick, q: final.append((tick, q)))
    last, = final
    capture(*last)
    if (len(poses) != source["pose_count"] or fixture.digest(poses) != source["extended_pose_history_sha256"]
        or fixture.digest(poses[:-1]) != source["original_pose_history_sha256"] or json.loads(json.dumps(replay)) != expected):
        raise ValueError("Tracked history or feedback changed")
    loads = fixture.load(fb.PARENT, replay["parent_sha256"])
    _, _, base = next(t for t in fb.runner.cmds.qualification.frozen_arms() if t[0] == "candidate")
    arm = fb.loads.prior.ep.peak.beam.section_arm(base, loads["section_mm"])
    payload = loads["physical_payload_kg"], loads["payload_com_tool_m"]
    bracket = source["bracket_mass_kg"], source["center_tool_m"]
    data = np.asarray([components(arm, q, payload, bracket) for q in poses])
    if not np.isfinite(data).all() or source["gravity_world_m_s2"] != gravity_vector().tolist():
        raise ValueError("Static load or gravity mismatch")
    axes = {}
    for i, (joint, limit) in enumerate(zip(arm.actuated_joints(), loads["output_torque_limits_nm"], strict=True)):
        increment = data[:, 2, i]
        peak = source["peak_by_joint"][joint.name]
        if not np.allclose([increment.min(), increment.max(), increment[peak["tick"]]],
                           [peak["min_nm"], peak["max_nm"], peak["signed_peak_nm"]], rtol=0, atol=1e-14):
            raise ValueError("Bracket increment differs from frozen Jacobian check")
        axes[joint.name] = summarize(data[:, :, i], limit)
    return dict(schema="daedalus.riser_bracket_margins.v1", parent_sha256=PARENT_SHA,
                registered_loads_sha256=replay["parent_sha256"], original_pose_history_sha256=fixture.digest(poses[:-1]),
                extended_pose_history_sha256=fixture.digest(poses), pose_count=len(poses), gravity_world_m_s2=gravity_vector().tolist(),
                link_density_kg_m3=DENSITY, link_masses_kg={l.name:l.mass_kg(DENSITY) for l in arm.links},
                payload_mass_kg=payload[0], payload_center_tool_m=payload[1], bracket_mass_kg=bracket[0],
                bracket_center_tool_m=bracket[1], by_joint=axes,
                scope="Sampled static holding headroom against registered simulation output torque limits. "
                      "No actuator thermal rating, moving-load headroom, added-mass feedback or hardware qualification.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))

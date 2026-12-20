"""Incremental static holding torque from the nominal bracket at frozen tracked poses."""
import json

import numpy as np
from core.assembly import gravity_vector
from core.assembly.kinematics import forward_kinematics, position_jacobian

from . import embodiment_riser_attachment as attachment

PARENT = "embodiment-riser-bracket-inertia-v1.json"
PARENT_SHA = "5d09037eda315ac9e108620e212c8a17b2b378fc6a375fb0b64e8590fdbe5ecc"
STEP_RAD = 1e-5


def torques(arm, q, local_center, mass_kg):
    def world_center(configuration):
        tool = forward_kinematics(arm, configuration).tool
        return tool[:3, 3] + tool[:3, :3] @ local_center

    q = np.asarray(q, dtype=float)
    holding_force = -mass_kg * gravity_vector()
    holding = position_jacobian(arm, q, world_center(q)).T @ holding_force
    # U = -m g_world · p. Difference positions before taking the dot product.
    check = np.array([holding_force @ (world_center(q + offset) - world_center(q - offset)) / (2 * STEP_RAD)
                      for offset in np.eye(len(q)) * STEP_RAD])
    return holding, check


def study():
    feedback = attachment.sampled.feedback
    fixture = feedback.runner.fixture
    inertia = fixture.load(PARENT, PARENT_SHA)
    history = fixture.load(attachment.PARENT, attachment.PARENT_SHA)
    clearance = fixture.load(attachment.interpolation.PARENT, history["parent_sha256"])
    reference = fixture.load(attachment.sampled.PARENT, clearance["parent_sha256"])
    poses = []

    def capture(tick, q):
        if tick != len(poses):
            raise ValueError("Unexpected pose sample index")
        poses.append(list(q))

    terminal = []
    replay = feedback.study(observe_pose=capture, observe_final_pose=lambda tick, q: terminal.append((tick, q)))
    final, = terminal
    capture(*final)
    full_digest = fixture.digest(poses)
    prefix_digest = fixture.digest(poses[:-1])
    if (len(poses) != 769 or full_digest != history["extended_pose_history_sha256"]
        or prefix_digest != history["original_pose_history_sha256"] or json.loads(json.dumps(replay)) != reference):
        raise ValueError("Tracked poses or archived feedback changed")
    _, _, base = next(t for t in feedback.runner.cmds.qualification.frozen_arms() if t[0] == "candidate")
    source = fixture.load(feedback.PARENT, replay["parent_sha256"])
    arm = feedback.loads.prior.ep.peak.beam.section_arm(base, source["section_mm"])
    bracket = inertia["cases"]["nominal"]
    center = bracket["center_tool_m"]
    samples, gradients = map(np.array, zip(*(torques(arm, q, center, bracket["mass_kg"]) for q in poses)))
    error = float(np.max(np.abs(samples-gradients)))
    if not np.isfinite(error) or error > 1e-10:
        raise ValueError("Potential energy gradient disagrees with holding torque")
    peaks = {}
    for i, joint in enumerate(arm.actuated_joints()):
        col = samples[:, i]
        tick = int(np.argmax(np.abs(col)))
        peaks[joint.name] = dict(min_nm=float(col.min()), max_nm=float(col.max()), tick=tick,
                                 time_s=tick/192, q_rad=poses[tick], signed_peak_nm=float(col[tick]),
                                 energy_gradient_nm=float(gradients[tick, i]))
    return dict(schema="daedalus.riser_bracket_gravity.v1", parent_sha256=PARENT_SHA,
                pose_source_sha256=attachment.PARENT_SHA, extended_pose_history_sha256=full_digest,
                original_pose_history_sha256=prefix_digest, pose_count=len(poses), sample_frequency_hz=192,
                gravity_world_m_s2=gravity_vector().tolist(), source_inertia_gravity_m_s2=inertia["gravity_m_s2"], bracket_mass_kg=bracket["mass_kg"],
                center_tool_m=center, peak_by_joint=peaks, max_gradient_difference_nm=error,
                central_difference_step_rad=STEP_RAD,
                scope="Signed incremental actuator holding torque for the bracket alone under gravity at sampled "
                      "rigid poses. The original trajectory and payload are unchanged. No dynamic response with "
                      "the added bracket, actuator margin, intersample extrema or mount strength assessed.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))

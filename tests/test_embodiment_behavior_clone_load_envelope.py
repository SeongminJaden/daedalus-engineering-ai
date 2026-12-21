import json
from pathlib import Path

import numpy as np
from scipy.optimize import linprog

from core.assembly import forward_kinematics, gravity_vector, joint_torques
from projects.manipulator import embodiment_behavior_clone_load_envelope as model


def test_archive_and_separation():
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-behavior-clone-load-envelope-v1.json"
    result = model.study()
    assert result == json.loads(path.read_text())
    assert result["unknown_offsets_decision"] == "abstain"
    for case, expected in zip(result["cases"][:2], (0.1376543, 0.05568237), strict=True):
        assert case["decision"] == "separated"
        assert case["certified_half_width_m"] == 0.1
        assert abs(case["differential_torque_separation_margin_nm"] - expected) < 1e-7


def test_fixed_radius_first_moment_problem():
    result = model.study()
    case = result["cases"][2]
    source = model.fb.dynamics.load(model.SOURCE, model.SOURCE_SHA)
    parent = model.fb.dynamics.load(model.previous.SOURCE, source["source_sha256"])
    arm = model.access.loaded.model.source.matched.inputs()[-2]
    q = np.array(result["q_rad"])
    fk = forward_kinematics(arm, q)
    axes = [next(i for i, joint in enumerate(arm.actuated_joints()) if joint.name == name)
            for name in result["channels"]]
    section = model.access.tare.beam.section_arm
    tares = [joint_torques(section(arm, (50, 70, w)), q, model.access.loaded.model.source.DENSITY)[axes]
             for w in (2, 3)]
    def moment(center):
        p = fk.tool_position() + fk.tool[:3, :3] @ center
        return np.array([-fk.joint_axes[name] @ np.cross(p - fk.joint_origins[name], gravity_vector())
                         for name in result["channels"]])
    base = moment(np.zeros(3))
    grad = np.column_stack([moment(axis) - base for axis in np.eye(3)])
    low, high = case["mass_limits_kg"]
    radius = case["first_ambiguous_box_half_width_m"]
    error = result["per_reading_error_nm"]
    offsets = np.array(parent["calibrated_offsets_nm"])
    for tare, witness in zip(tares, case["witness_by_wall"].values(), strict=True):
        m = witness["mass_kg"]
        center = np.array(witness["load_center_tool_m"])
        noise = np.array(witness["sensor_error_nm"])
        assert low <= m <= high and max(abs(center)) <= radius + 1e-13
        assert max(abs(noise)) <= error + 1e-13
        assert np.allclose(tare + m * moment(center) + offsets + noise, case["common_raw_nm"],
                           rtol=0, atol=1e-12)

    # Independent feasibility problem with separate masses and first moments for both walls.
    for r, feasible in ((radius, True), (radius - 1e-6, False)):
        physics = np.column_stack((base, -base, grad, -grad))
        rows = list(np.vstack((physics, -physics)))
        limits = list(np.r_[tares[1]-tares[0], tares[0]-tares[1]] + 2*error)
        for wall in range(2):
            for axis in range(3):
                for sign in (-1, 1):
                    row = np.zeros(8)
                    row[wall] = -r
                    row[2 + 3*wall + axis] = sign
                    rows.append(row)
                    limits.append(0)
        solved = linprog(np.zeros(8), A_ub=rows, b_ub=limits,
                         bounds=[(low, high)]*2 + [(None, None)]*6,
                         options={"primal_feasibility_tolerance": 1e-10})
        assert solved.status == (0 if feasible else 2)

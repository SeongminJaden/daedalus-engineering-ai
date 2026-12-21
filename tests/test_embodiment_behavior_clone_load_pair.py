import json
from pathlib import Path

import numpy as np
from core.assembly import forward_kinematics, gravity_vector, joint_torques, position_jacobian
from projects.manipulator import embodiment_behavior_clone_load_pair as model


def test_archive_and_physical_witness_at_both_poses():
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-behavior-clone-load-pair-v1.json"
    result = model.study()
    assert result == json.loads(path.read_text())
    assert result["archived_witness"]["common_reading_possible_by_pose"] == [True, False]
    assert result["full_envelope_status"] == "ambiguous"
    assert result["minimax_gap"]["upper_nm"] < 1e-10
    access = model.envelope.access
    original = access.loaded.model.source.matched.inputs()[-2]
    predictions = []
    for w in result["closest_models"]:
        assert .2 <= w["mass_kg"] <= .3
        assert max(abs(np.array(w["center_tool_m"]))) <= .1
        arm = access.tare.beam.section_arm(original,(50,70,w["wall_mm"]))
        row = []
        for q in result["q_rad"]:
            fk = forward_kinematics(arm,q)
            p = fk.tool_position() + fk.tool[:3,:3] @ w["center_tool_m"]
            torque = joint_torques(arm,q,access.loaded.model.source.DENSITY)
            torque -= position_jacobian(arm,q,point_world=p).T @ (w["mass_kg"]*gravity_vector())
            row.extend(torque[1:3])
        predictions.append(row)
    np.testing.assert_allclose(predictions, result["minimizing_replay"]["ideal_torques_nm"],atol=1e-12,rtol=0)
    np.testing.assert_allclose(*predictions,atol=1e-12,rtol=0)


def test_same_mass_required_for_all_rows():
    # Either row alone can agree. They require opposite mass differences.
    coeff = np.array([[1.,0,0,0],[1.,0,0,0]])
    _, gap = model.minimize_gap(np.array([.05,-.05]),coeff,[.2,.3],.1)
    assert .049999999 < gap["lower_nm"] <= .05 <= gap["upper_nm"] < .050000001

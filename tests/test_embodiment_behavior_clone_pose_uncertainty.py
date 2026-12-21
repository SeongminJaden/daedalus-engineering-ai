from pathlib import Path
import json
import numpy as np

from core.assembly import forward_kinematics, gravity_vector, joint_torques, position_jacobian
from projects.manipulator import embodiment_behavior_clone_pose_uncertainty as experiment


def test_pose_perturbation_and_directional_controls():
    result = experiment.study()
    archive = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-pose-uncertainty-v1.json"
    assert result == json.loads(archive.read_text())
    assert result["ticks"] == [0,60,36]
    assert result["nominal_gap_nm"] > result["overlap_threshold_nm"]
    assert result["trials"][0]["minimax_upper_nm"] > .002
    assert result["ambiguity_witness_bound_deg"] == .025
    q, q0 = np.array(result["actual_q_rad"]), np.array(result["nominal_q_rad"])
    lower, upper = np.array(result["joint_limits_rad"]).T
    assert np.all((q >= lower) & (q <= upper))
    assert np.max(np.rad2deg(abs(q-q0))) <= .025+1e-13


def test_reconstruct_common_reading_from_fixed_physical_load():
    result = experiment.study()
    access = experiment.PAIR.envelope.access
    original = access.loaded.model.source.matched.inputs()[-2]
    for model in result["models"]:
        m = model["mass_kg"]
        center = model["center_tool_m"]
        assert .2 <= m <= .3 and max(abs(np.array(center))) <= .1
        arm = access.tare.beam.section_arm(original,(50,70,model["wall_mm"]))
        ideal = []
        for q in result["actual_q_rad"]:
            fk = forward_kinematics(arm,q)
            point = fk.tool_position()+fk.tool[:3,:3]@center
            j = position_jacobian(arm,q,point_world=point)
            tau = joint_torques(arm,q,access.loaded.model.source.DENSITY)-j.T@(m*gravity_vector())
            ideal.extend(tau[1:3])
        np.testing.assert_allclose(ideal,model["ideal_nm"],atol=1e-12,rtol=0.)
        assert max(abs(np.subtract(result["common_offset_corrected_readings_nm"],ideal))) < .001

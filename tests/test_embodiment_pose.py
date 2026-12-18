import numpy as np
import pytest

from projects.manipulator import embodiment_pose as pilot


@pytest.fixture(scope="module")
def results():
    return pilot.study()["targets"]


def test_loaded_pairs_share_frame_and_offset_mass(results):
    for target in results[:2]:
        assert target["comparison_run"]
        centers = []
        for design in target["designs"]:
            ik = design["ik"]
            assert ik["solved"] and ik["within_joint_limits"]
            transform = np.array(ik["tool_base_transform"])
            np.testing.assert_allclose(transform[:3, :3], target["target_base_rotation"], atol=1e-7)
            center = (transform @ [*pilot.COM, 1])[:3]
            np.testing.assert_allclose(center, target["expected_center_base_m"], atol=1e-7)
            centers.append(center)
            benign, clipped = design["holds"]
            assert sum(benign["clipped_steps_by_joint"]) == 0
            assert benign["peak_position_error_m"] < 1e-6
            assert clipped["clipped_steps_by_joint"][1] == 40
            assert clipped["rms_position_error_m"] > .01
        assert np.linalg.norm(centers[0]-centers[1]) <= pilot.COM_TOL


def test_failed_control_keeps_both_solves(results):
    target = results[-1]
    assert not target["comparison_run"]
    assert len(target["designs"]) == 2
    for design in target["designs"]:
        assert not design["ik"]["solved"]
        assert design["ik"]["position_error_m"] > .2
        assert design["holds"] == []


def test_center_failure_alone_blocks_hold(monkeypatch):
    def perturbed(arm, position, rotation):
        return dict(solved=True, payload_center_base_m=[3., 4., 5.])
    monkeypatch.setattr(pilot, "solve", perturbed)
    target = pilot.study()["targets"][0]
    assert not target["initial_centers_matched"]
    assert not target["comparison_run"]

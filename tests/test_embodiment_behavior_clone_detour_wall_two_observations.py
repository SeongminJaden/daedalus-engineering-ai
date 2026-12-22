import json
from pathlib import Path
import numpy as np
import pytest
from projects.manipulator import embodiment_behavior_clone_detour_wall_two_observations as study


def test_joint_projection_uses_both_samples():
    grid = np.array([np.full((2,6), mass) for mass in study.lut.GRID_KG])
    mass, error = study.project(grid, [np.full(6,.22), np.full(6,.24)])
    assert mass == pytest.approx(.23)
    assert error == pytest.approx(np.sqrt(12)*.01)
    with pytest.raises(ValueError):
        study.project(np.zeros_like(grid), grid[0])


def test_pre_adoption_observations_and_torques():
    archive = json.loads((Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-wall-two-observations-v1.json").read_text())
    runs = study.matrix.load(*study.swap.SOURCE)["exact_runs"]
    for case, row in archive["rows"].items():
        run = runs[case]
        assert row["applied_nm"] == [c["applied_nm"] for c in run["commands"][:2]]
        q = np.array(run["motion"]["control_tick_q_rad"][1:3])
        np.testing.assert_array_equal(row["observations_rad"], np.rint(q/.0001)*.0001)
        assert row["two_error_g"] == pytest.approx(1000*(row["two_interval_kg"]-.275))

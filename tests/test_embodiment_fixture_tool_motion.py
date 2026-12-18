import json

import numpy as np

from projects.manipulator.embodiment_fixture_tool_motion import ROOT, paired


def test_signed_lever_cancellation_and_finite_rotation():
    end = np.eye(4)
    tool = end.copy()
    tool[0,3] = .25
    theta = .001
    rotation = np.array([0.,0.,theta])
    bend = np.array([0.,-.25*theta,0.])
    row = paired(end,tool,(rotation,bend),(np.zeros(3),bend))
    assert row["motion"]["linear_tool_displacement_m"] == 0.
    np.testing.assert_allclose(row["motion"]["finite_tool_displacement_base_m"],
                               [.25*(np.cos(theta)-1),.25*(np.sin(theta)-theta),0.],atol=1e-17)
    np.testing.assert_allclose(row["difference_base_m"],-bend)
    assert row["magnitude_change_m"] == -row["difference_m"]


def test_archive_covers_expected_samples_and_contains_paired_witnesses():
    cells = json.loads((ROOT/"embodiment-fixture-tool-motion-v1.json").read_bytes())["cases"]
    assert len(cells)==8
    assert sum(c["sites"] for c in cells)==864
    for c in cells:
        assert c["max_linear_vs_finite_m"] < 1e-11
        for witness in c["peaks"].values():
            delta = np.subtract(witness["motion"]["linear_tool_displacement_base_m"],
                                witness["gravity"]["linear_tool_displacement_base_m"])
            np.testing.assert_allclose(delta,witness["difference_base_m"],atol=1e-20)

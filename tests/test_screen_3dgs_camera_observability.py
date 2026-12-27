import json
from pathlib import Path

import numpy as np
import pytest
from scipy.spatial.transform import Rotation

from scripts import screen_3dgs_camera_observability as study


def test_analytic_jacobian_matches_pose_and_focal_perturbations():
    local = np.array([[.08, -.03, .7], [-.05, .04, .9], [.02, .01, 1.1]])
    rig = dict(fx=110., fy=105.)
    def pixels(delta):
        t, w, f = delta[:3], delta[3:6], delta[6]
        moved = Rotation.from_rotvec(-w).apply(local-t)
        return np.column_stack((rig["fx"]*np.exp(f)*moved[:, 0]/moved[:, 2],
                                rig["fy"]*np.exp(f)*moved[:, 1]/moved[:, 2])).ravel()
    epsilon = 1e-4
    numerical = np.column_stack([(pixels(np.eye(7)[i]*study.SCALES*epsilon) -
                                  pixels(-np.eye(7)[i]*study.SCALES*epsilon))/(2*epsilon)
                                 for i in range(7)])
    np.testing.assert_allclose(study.jacobian(local, rig), numerical, rtol=1e-6, atol=1e-8)


def test_archived_spectrum_and_unobservable_repeated_point():
    result = study.audit()
    archive = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-3dgs-camera-observability-v1.json"
    expected = json.loads(archive.read_bytes())
    for view, groups in result["views"].items():
        for group, row in groups.items():
            assert row["rank"] == expected["views"][view][group]["rank"] == 7
            np.testing.assert_allclose(row["singular_px_per_scaled_step"],
                                       expected["views"][view][group]["singular_px_per_scaled_step"], rtol=1e-8)
    degenerate = study.spectrum(np.repeat([[0., 0., 1.]], 10, axis=0), dict(fx=110., fy=110.))
    assert degenerate["rank"] < 7 and degenerate["condition"] is None
    with pytest.raises(ValueError, match="near plane"):
        study.jacobian([[0, 0, 0]], dict(fx=110., fy=110.))

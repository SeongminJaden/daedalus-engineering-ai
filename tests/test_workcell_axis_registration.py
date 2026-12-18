import json

import numpy as np
import pytest

from scripts.workcell_axis_registration import ROOT, ROSTER, load, predict, rigid, study
from scripts.select_clearance_mesh import minimum_radius


def test_prediction_excludes_own_box_and_recovers_rigid_motion():
    points = np.indices((3, 3)).reshape(2, -1).T * .07
    shifted = points @ np.array([[0., -1.], [1., 0.]]) + [.04, .08]
    groups = np.zeros(9)
    np.testing.assert_allclose(predict(points, shifted, groups), shifted, atol=1e-12)
    bad = shifted.copy()
    bad[4] += .01
    np.testing.assert_allclose(predict(points, bad, groups)[4], shifted[4], atol=1e-12)
    with pytest.raises(ValueError, match="reflected"):
        rigid(points, shifted * [-1, 1])
    with pytest.raises(ValueError, match="Degenerate"):
        rigid(points[:3], shifted[:3])


def test_identity_and_independent_tray_control():
    report = study((ROOT/"complex-workcell-001.glb").read_bytes(), candidate=True)
    assert not report["matches_web_400"]
    assert all(row["cleared"] == 36 for row in report["methods"].values())
    control = report["synthetic_perfect_centers_tray_3_shift_x_um_100"]
    assert control["tray_other_8"]["cleared"] == 36
    assert control["other_35"]["cleared"] == 0


def test_archived_fitted_commands_against_projected_triangles():
    archive = json.loads((ROOT/"workcell-axis-registration-v1.json").read_bytes())
    contacts = json.loads((ROOT/"workcell-bore-contacts-v1.json").read_bytes())
    assert archive["visual_sha256"] == contacts["visual_sha256"]
    scene = load((ROOT/"workcell-bushing-collision-v1.glb").read_bytes())
    mesh = next(iter(scene.geometry.values()))
    keys = sorted(ROSTER)
    origin = mesh.bounds.mean(axis=0)[[0, 2]]
    translations = np.array([scene.graph[k][0][[0, 2], 3] for k in keys])
    def positions(axis):
        offsets = {c["name"]:c["offset_xz_m"] for c in contacts["cases"] if c["axis"] == axis}
        return origin + translations + np.array([offsets[k] for k in keys])
    for key, groups in (("other_35", np.zeros(36)), ("tray_other_8", np.arange(36)//9)):
        commands = predict(positions("source"), positions("visual"), groups)
        for name, axis in zip(keys, commands-translations, strict=True):
            gap = (minimum_radius(mesh.triangles[:, :, [0, 2]]-axis) - .00998)*1e6
            assert gap == pytest.approx(archive["methods"][key]["gap_um"][name], abs=1e-6)

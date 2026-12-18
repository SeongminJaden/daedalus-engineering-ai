from io import BytesIO
import json
from zipfile import ZipFile

import numpy as np
import pytest
import trimesh

from scripts.dowel_rotation import ARCHIVE, margins, study


def test_square_corner_and_invalid_bore():
    square = np.array([[6., 6.], [-6., 6.], [-6., -6.], [6., -6.]])
    gauge, profile = margins(square, np.zeros(2), square*.8, [0, 45])
    assert gauge == pytest.approx(1000)
    np.testing.assert_allclose(profile, [1200, 1000*(6-4.8*np.sqrt(2))])
    with pytest.raises(ValueError, match="convex"):
        margins(np.vstack((square, [1, 2])), np.zeros(2), square, [0])


def test_pair_sweep_and_actual_wall_triangles():
    result = study()
    archived = json.loads(ARCHIVE.with_name("dowel-rotation-v1.json").read_text())
    for name, row in result["trials"].items():
        expected = archived["trials"][name]
        assert row["glb_sha256"] == expected["glb_sha256"]
        np.testing.assert_allclose(row["paired_margin_um"], expected["paired_margin_um"], atol=1e-5, rtol=0)
    fine, coarse = (result["trials"][key] for key in ("fine", "coarse"))
    assert fine["positive_samples"] == 3600
    assert coarse["positive_samples"] == 321
    assert coarse["ideal_pair_um"] < -46
    # Cross-check the sign switch against inward triangle normals and CAD axes.
    with ZipFile(ARCHIVE) as z:
        mesh = trimesh.load_scene(BytesIO(z.read("dowel-coarse.glb")), file_type="glb")
    plate = mesh.geometry["dowel-plate"]
    for index in (0, 7, 8, 86):
        angle = np.deg2rad(index/10)
        c, s = np.cos(angle), np.sin(angle)
        values = []
        for i, y in enumerate((-30.04, 30.04)):
            axis = np.array([0, y])
            pin = mesh.geometry[f"dowel-{i}"].vertices[:, :2]*1000
            points = (pin-axis) @ [[c, s], [-s, c]] + axis
            walls = plate.triangles_center*1000
            mask = (np.linalg.norm(walls[:, :2]-axis, axis=1)<6) & (abs(plate.face_normals[:, 2])<1e-7)
            separation = points[None, :, :]-walls[mask, None, :2]
            values.append(np.einsum("ijk,ik->ij", separation, plate.face_normals[mask,:2]).min()*1000)
        assert min(values) == pytest.approx(coarse["paired_margin_um"][index], abs=.001)

from io import BytesIO
import json
from zipfile import ZipFile

import numpy as np
import pytest
import trimesh

from scripts.dowel_depth import ARCHIVE, parts, profile, study


def scene():
    with ZipFile(ARCHIVE) as archive:
        return trimesh.load_scene(BytesIO(archive.read("dowel-fine.glb")), file_type="glb", process=False)


def test_internal_constriction_misses_midplane():
    report = study()
    evidence = json.loads(ARCHIVE.with_name("dowel-depth-v1.json").read_text())
    assert report["input_sha256"] == evidence["input_sha256"]
    for key in ("fine", "synthetic_ridge"):
        for row, expected in zip(report[key]["pins"], evidence[key]["pins"]):
            assert len(row["bands_um"]) == 14
            np.testing.assert_allclose(row["bands_um"], expected["bands_um"], atol=1e-5)
            assert row["full_um"] == min(row["bands_um"])
    negative, positive = report["synthetic_ridge"]["pins"]
    assert negative["full_um"] == report["fine"]["pins"][0]["full_um"]
    assert positive["mid_band_um"] > 9 and positive["full_um"] < -10
    assert negative["entry_mm"] is None
    lo, hi = positive["entry_mm"]
    # Linear wall taper from the top face to the displaced row.
    expected_depth = 3.5*negative["full_um"]/(negative["full_um"]-positive["full_um"])
    assert lo <= expected_depth <= hi and hi-lo < .0001
    assert positive["limiting_z_mm"] == pytest.approx(3.5)


def test_node_transform_baked_or_instanced():
    control = scene()
    moved = trimesh.Scene()
    translation = np.array([.002, .003, -.001])
    for name, mesh in control.geometry.items():
        moved.add_geometry(mesh.copy().apply_translation(-translation), node_name=name,
                           transform=trimesh.transformations.translation_matrix(translation))
    assert profile(*parts(moved))["pins"][1]["full_um"] == pytest.approx(9.61041, abs=.0001)
    moved.graph.update(frame_to="dowel-1", matrix=np.eye(4), geometry=moved.graph["dowel-1"][1])
    with pytest.raises(ValueError):
        parts(moved)


def test_lost_identity_and_open_wall():
    model = scene()
    model.geometry["dowel-plate"].update_faces(np.arange(1, 2036))
    with pytest.raises(ValueError, match="topology"):
        parts(model)
    with pytest.raises(ValueError, match="named parts"):
        parts(trimesh.Scene(model.to_geometry()))

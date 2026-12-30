import io
from zipfile import ZipFile

import numpy as np
import pytest
import trimesh

from scripts.web_terminal_access import build, margins, shared_window


def test_polygon_clearances_and_obj_roundtrip():
    blob = build()
    expected = np.array([3.5, 3.5, 3.25, 2.90]) * np.cos(np.pi/128) - 3
    np.testing.assert_allclose(margins(blob), expected, atol=1e-6)
    mesh = trimesh.load_scene(io.BytesIO(blob), file_type='glb').to_mesh()
    buf = io.BytesIO()
    with ZipFile(buf, 'w') as archive:
        archive.writestr('merged.obj', mesh.export(file_type='obj'))
    np.testing.assert_allclose(margins(buf.getvalue()), expected, atol=1e-5)


def test_missing_terminal_is_unresolved():
    scene = trimesh.load_scene(io.BytesIO(build()), file_type='glb')
    scene.delete_geometry(next(iter(scene.geometry)))
    with pytest.raises(ValueError, match='four closed contours'):
        margins(scene.export(file_type='glb'))


def test_rigid_pair_window_against_section_distances():
    blob = build()
    left, right = shared_window(blob)
    room = 3.25 - 3 / np.cos(np.pi/128)
    np.testing.assert_allclose([left, right], [-room, room-.35], atol=1e-6)
    assert min(margins(blob, -.175)) > .074
    for shift in (left, right):
        assert abs(min(margins(blob, shift))) < 1e-6
    for shift in (left-.001, right+.001, 0):
        assert min(margins(blob, shift)) < 0

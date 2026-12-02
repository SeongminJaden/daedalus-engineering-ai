"""Conversion controls: analytic asymmetric solid, invalid topology, overwrite."""
import json
from pathlib import Path

import numpy as np
import pytest
import trimesh

from scripts.prepare_beta_asset import prepare


def source(tmp_path):
    mesh = trimesh.creation.box(extents=[20, 30, 40])
    mesh.apply_translation([10, 20, 30])
    path = tmp_path / 'box.stl'
    mesh.export(path)
    return path


def test_units_axis_and_analytic_volume(tmp_path):
    path = source(tmp_path)
    result = prepare(path, tmp_path / 'bundle', unit='mm', up_axis='z',
                     licence='Apache-2.0', source_id='analytic-box')
    # Independent reference: (x, y, z) -> (x, z, -y), millimetres -> metres.
    np.testing.assert_allclose(result['bounds_m'], [[0, .01, -.035], [.02, .05, -.005]], atol=1e-8)
    assert result['signed_volume_m3'] == pytest.approx(.02 * .03 * .04, rel=1e-5)
    assert result['triangles'] == 12
    assert result['aeropyle_tested'] is False
    assert (tmp_path / 'bundle/source.stl').read_bytes() == path.read_bytes()
    assert json.loads((tmp_path / 'bundle/manifest.json').read_text()) == result


def test_metres_are_not_rescaled(tmp_path):
    result = prepare(source(tmp_path), tmp_path / 'bundle', unit='m', up_axis='y',
                     licence='Apache-2.0', source_id='unit-control')
    assert result['signed_volume_m3'] == pytest.approx(24000)


def test_open_mesh_refused(tmp_path):
    mesh = trimesh.creation.box()
    mesh.update_faces(np.arange(len(mesh.faces) - 1))
    path = tmp_path / 'open.stl'
    mesh.export(path)
    with pytest.raises(ValueError, match='closed'):
        prepare(path, tmp_path / 'bundle', unit='m', up_axis='y',
                licence='Apache-2.0', source_id='open-control')


def test_existing_bundle_preserved(tmp_path):
    path = source(tmp_path)
    out = tmp_path / 'bundle'
    out.mkdir()
    marker = out / 'marker'
    marker.write_text('user data')
    with pytest.raises(FileExistsError):
        prepare(path, out, unit='mm', up_axis='z', licence='Apache-2.0', source_id='box')
    assert marker.read_text() == 'user data'

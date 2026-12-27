import json
from pathlib import Path

import numpy as np
import pytest

from scripts import review_workcell_material_surface as surface
from scripts import study_workcell_packed_material as material


def fixture():
    tri = np.array([[[0., 0., 0.], [1., 0., 0.], [0., 1., 0.]]])
    uv = np.array([[[.1, .1], [.8, .1], [.1, .8]]])
    image = np.array([[[10, 30, 50], [20, 80, 90]],
                      [[30, 100, 140], [40, 160, 200]]], dtype=np.uint8)
    return tri, uv, image, image, (1., 1., 1.)


def subdivide(a):
    x, y, z = a[0]
    xy, yz, zx = (x+y)/2, (y+z)/2, (z+x)/2
    return np.array([[x, xy, zx], [xy, y, yz], [zx, yz, z], [xy, yz, zx]])


def test_subdivision_preserves_surface_fields_and_winding():
    src = fixture()
    dst = (subdivide(src[0]), subdivide(src[1]), *src[2:])
    result = surface.direction(src, dst, 32, True)
    assert result["scored"] == 32 and result["max_distance_m"] < 1e-12
    assert result["max_absolute_error"] == pytest.approx([0., 0., 0.])
    flipped = (dst[0][:, ::-1], dst[1][:, ::-1], *dst[2:])
    assert surface.direction(src, flipped, 32, True)["oriented_matches"] == 0
    shifted = (dst[0]+[0., 0., .001], *dst[1:])
    assert surface.direction(src, shifted, 32, True)["within_distance"] == 0


def test_coincident_conflicting_materials_are_ambiguous():
    src = fixture()
    tris = np.repeat(src[0], 2, axis=0)
    uv = np.repeat(src[1], 2, axis=0)
    uv[1] = [.75, .75]
    result = surface.direction(src, (tris, uv, *src[2:]), 32, True)
    assert result["ambiguous"] > 0 and result["scored"] < 32


def test_registered_identity_surface_archive():
    source, _ = material.build()
    actual = surface.review(source, source)
    recorded = json.loads((Path(__file__).resolve().parents[1] /
                           "docs/physical_ai/workcell-material-surface-v1.json").read_text())
    assert actual == recorded
    assert all(n["source_to_candidate"]["scored"] == 32 for n in actual["nodes"].values())

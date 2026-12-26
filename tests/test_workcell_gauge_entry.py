import json
import os
from pathlib import Path

import numpy as np
import pytest

from scripts.check_workcell_gauge_entry import audit, first_intrusion


def test_face_interior_extremum_and_edge_intersection():
    plane = np.array([[[-2., -1., -2.], [2., 1., -2.], [0., 0., 2.]]])
    hit = first_intrusion(plane, [0,0,0], [0,1,0], .5, -2)
    assert hit["status"] == "surface_intrusion"
    assert hit["depth_m"] == pytest.approx(1.75)
    assert hit["witness_m"] == pytest.approx([.5, .25, 0])
    edge = np.array([[[.4, 0., -1.], [.4, 1., 1.], [2., 0., 0.]]])
    hit = first_intrusion(edge, [0,0,0], [0,1,0], .5, -2)
    assert hit["status"] == "surface_intrusion"
    assert np.linalg.norm(np.array(hit["witness_m"])[[0,2]]) <= .5+1e-12
    assert first_intrusion(edge+np.array([3.,0.,0.]), [0,0,0], [0,1,0], .5, -2)["depth_m"] is None
    with pytest.raises(ValueError, match="Start"):
        first_intrusion(plane, [0,0,0], [0,1,0], .5, 0)


def test_registered_entry():
    path = os.getenv("GAUGE_ENTRY_REPORT")
    r = json.loads(Path(path).read_text()) if path else audit()
    assert r["node"] == "bushing-2-2"
    assert r["results"]["source"]["status"] == r["results"]["14"]["status"] == "no_surface_intrusion"
    assert r["results"]["12"]["status"] == "surface_intrusion"
    assert r["results"]["12"]["depth_m"] > 0
    from scripts.check_workcell_gauge_entry import SOURCE, source_bytes, quantize, load, mesh_at
    import trimesh
    blob, _ = quantize(source_bytes(SOURCE), 12)
    mesh = mesh_at(load(blob), r["node"])
    hit = r["results"]["12"]
    point = np.array(hit["witness_m"])
    face = mesh.triangles[hit["face_index"]]
    bary = trimesh.triangles.points_to_barycentric(face[None, :, :], point[None, :])[0]
    assert np.all(bary >= -1e-8) and np.allclose(bary @ face, point, atol=1e-10)
    axis, origin = np.array(r["axis"]), np.array(r["origin_m"])
    radial = point-origin-((point-origin) @ axis)*axis
    assert np.linalg.norm(radial) == pytest.approx(r["radius_m"], abs=1e-9)
    assert -((point-origin) @ axis)-r["start_coordinate_m"] == pytest.approx(hit["depth_m"])

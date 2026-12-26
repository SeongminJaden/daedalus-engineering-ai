import numpy as np
import pytest

from scripts.check_workcell_gauge_envelope import audit, surface_envelope


def test_disconnected_surfaces_envelope():
    tri = np.array([[[-.1, y, -.1], [.1, y, -.1], [0, y, .1]]
                    for y in (0., -2.)])
    result = surface_envelope(tri, [0, 0, 0], [0, 1, 0], .5, -1)
    assert result["first_m"] == pytest.approx(1)
    assert result["last_m"] == pytest.approx(3)
    assert result["span_m"] == pytest.approx(2)
    miss = surface_envelope(tri + [2, 0, 0], [0, 0, 0], [0, 1, 0], .5, -1)
    assert miss["first_m"] is miss["last_m"] is None


def test_registered_envelope():
    report = audit()
    r = report["results"]
    assert r["source"]["status"] == r["14"]["status"] == "no_surface_intrusion"
    assert 0 < r["12"]["first_m"] <= r["12"]["last_m"]
    assert r["12"]["span_m"] == pytest.approx(r["12"]["last_m"]-r["12"]["first_m"])

    from scripts.check_workcell_gauge_entry import SOURCE, ROOT, source_bytes, quantize, load, mesh_at
    import json
    import trimesh
    entry = json.loads((ROOT / "complex-workcell-gauge-entry-v1.json").read_text())
    mesh = mesh_at(load(quantize(source_bytes(SOURCE), 12)[0]), report["node"])
    hit = r["12"]
    point = np.array(hit["last_witness_m"])
    face = mesh.triangles[hit["last_face_index"]]
    bary = trimesh.triangles.points_to_barycentric(face[None, :, :], point[None, :])[0]
    assert np.all(bary >= -1e-8) and np.allclose(bary @ face, point, atol=1e-10)
    delta = point - np.array(entry["origin_m"])
    axis = np.array(entry["axis"])
    assert np.linalg.norm(delta - (delta @ axis)*axis) <= entry["radius_m"] + 1e-9
    assert -(delta @ axis) - entry["start_coordinate_m"] == pytest.approx(hit["last_m"])

import io

import numpy as np
import pytest
import trimesh

from scripts.prepare_mirrored_jaws import build, jaw, measure


def test_mirrored_instance_and_baked_control_have_equal_world_geometry():
    assert jaw().is_volume
    world = []
    for mode in ("mirrored", "baked", "unmirrored"):
        blob = build(mode)
        mesh = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False).to_mesh()
        world.append(sorted(map(tuple, np.round(mesh.vertices, 7))))
        record = measure(blob)
        assert record["gap_mm"]["stem"] == pytest.approx(44)
        assert record["gap_mm"]["tip"] == pytest.approx(37 if mode == "unmirrored" else 30)
    assert world[0] == world[1] and world[0] != world[2]


def test_opposing_support_area_changes_if_one_jaw_winding_is_inverted():
    pytest.importorskip("shapely")
    from scripts.prepare_mirrored_jaws import contact_pads

    scene = trimesh.load_scene(io.BytesIO(build("baked")), file_type="glb", process=False)
    mesh = scene.to_mesh()
    pads = contact_pads(mesh)
    assert pads["gap_mm"] == pytest.approx(30)
    assert pads["opposed_area_mm2"] == pytest.approx(120)
    assert pads["opposed_yz_bounds_mm"] == pytest.approx([-6, 30, 6, 40])
    right = np.all(mesh.triangles[:, :, 0] > 0, axis=1)
    faces = mesh.faces.copy()
    faces[right] = faces[right, ::-1]
    mesh.faces = faces
    bad = contact_pads(mesh)
    assert bad["gap_mm"] == pads["gap_mm"]
    assert bad["opposed_area_mm2"] == 0


def test_convex_proxy_fills_recess_before_actual_shoulder():
    from scripts.measure_jaw_entry import entry

    records = entry(build("baked"))
    assert records["29"] == {"mesh_z_mm": None, "hull_z_mm": None}
    assert records["32"]["mesh_z_mm"] == pytest.approx(30)
    # Convex throat tapers from 44 to 30 mm over the first 30 mm of travel.
    assert records["32"]["hull_z_mm"] == pytest.approx(30 * (44 - 32) / (44 - 30))

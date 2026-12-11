"""Paired controls for selecting the bin-3 floor of a workcell GLB."""
from pathlib import Path

import pytest

pytest.importorskip("shapely", reason="optional planar workcell audit")
from scripts.measure_tray_node_selection import compare_control, selected_footprint
from scripts.prepare_animated_slide import encode, parse

FIXTURES = Path(__file__).resolve().parents[1] / "docs/physical_ai/tray-seat-control-001"


def test_equal_area_lateral_shift_and_vertical_control(tmp_path):
    source = FIXTURES / "flush.glb"
    raised = compare_control(source, FIXTURES / "raised.glb")
    assert raised["gained_mm2"] == raised["lost_mm2"] == 0
    for plane in ("xy", "yz"):
        side = compare_control(source, FIXTURES / "raised.glb", plane)
        assert side["projection"] == plane
        assert side["gained_mm2"] == pytest.approx(240., abs=.001)
        assert side["lost_mm2"] == pytest.approx(240., abs=.001)
    doc, data = parse(source.read_bytes())
    floor, = [n for n in doc["nodes"] if n["name"] == "bin-3"]
    floor["translation"] = [.001, 0., 0.]
    shifted = tmp_path / "shift.glb"
    shifted.write_bytes(encode(doc, data))
    result = compare_control(source, shifted)
    for k in ("lost_mm2", "gained_mm2"):
        assert result[k] == pytest.approx(240., abs=.001)


def test_ambiguous_names_do_not_produce_a_geometry_measurement():
    doc, data = parse((FIXTURES / "flush.glb").read_bytes())
    for node in doc["nodes"]:
        node["name"] = "bin-3"
    with pytest.raises(ValueError, match="found 2"):
        selected_footprint(encode(doc, data), "bin-3")


def test_nested_selection_keeps_parent_transform_but_excludes_parent_mesh(tmp_path):
    source = FIXTURES / "flush.glb"
    doc, data = parse(source.read_bytes())
    floor = next(i for i, n in enumerate(doc["nodes"]) if n["name"] == "bin-3")
    bench = next(i for i, n in enumerate(doc["nodes"]) if n["name"] == "bench")
    # Both leaves instance the original floor mesh. Only one is under bin-3.
    doc["nodes"][floor]["name"] = "floor leaf"
    sibling = len(doc["nodes"])
    doc["nodes"].append(dict(doc["nodes"][floor], name="sibling", translation=[.4, 0, 0]))
    group = len(doc["nodes"])
    doc["nodes"].append(dict(name="bin-3", children=[floor]))
    doc["nodes"][bench].update(children=[group, sibling], translation=[.001, 0, 0])
    doc["scenes"][0]["nodes"] = [bench]
    scene = tmp_path / "transformed.glb"
    scene.write_bytes(encode(doc, data))
    result = compare_control(source, scene)
    assert result["candidate"]["triangles"] == result["source"]["triangles"]
    assert result["candidate"]["primitives"] == 1
    assert result["gained_mm2"] == pytest.approx(240., abs=.001)
    assert result["lost_mm2"] == pytest.approx(240., abs=.001)


def test_square_aperture_can_be_limited_between_hull_edge_angles():
    import math
    from shapely.affinity import rotate, translate
    from shapely.geometry import box
    from scripts.measure_tray_node_selection import square_opening

    rect = translate(rotate(box(0, 0, 3, 1), 13), 720, -500)
    result = square_opening(rect)
    assert result["side_mm"] == pytest.approx(4 / math.sqrt(2))
    assert result["yaw_deg"] == pytest.approx(58)
    assert square_opening(box(0, 0, 2, 2))["side_mm"] == pytest.approx(2)


def test_four_wall_model_resolves_both_sides_of_the_box_width():
    pytest.importorskip("mujoco")
    import trimesh
    from scripts.replay_tray_apertures import contacts_at_openings

    box = trimesh.creation.box(extents=[.200, .010, .240])
    narrow, wide = contacts_at_openings(box.vertices, 0, [239.9, 240.1])
    assert narrow["touched_walls"] == ["zmax", "zmin"]
    assert wide["touched_walls"] == []


def test_connected_patch_welds_exact_seams_but_preserves_small_gaps():
    import trimesh
    from scripts.measure_tray_components import connected_patches

    # The first two triangles share positions but have independent vertex IDs.
    # The third starts one micrometre beyond the square's right edge.
    vertices = [(0,0,0), (.001,0,0), (0,0,.001),
                (.001,0,0), (.001,0,.001), (0,0,.001),
                (.001001,0,0), (.002001,0,0), (.001001,0,.001)]
    mesh = trimesh.Trimesh(vertices, [[0,1,2], [3,4,5], [6,7,8]], process=False)
    _, patches = connected_patches(mesh)
    assert [patch.area for patch, _ in patches] == pytest.approx([1, .5])


def test_touching_flap_preserves_box_volume_but_opens_selected_patch():
    import numpy as np
    import trimesh
    from scripts.audit_mesh_seams import incidence, shell_volumes
    from scripts.measure_tray_components import connected_patches

    cube = trimesh.creation.box(extents=(.01, .01, .01))
    # Join the flap only at one existing vertex; its other two edges leave
    # the box surface, so it forms a separate edge-connected shell.
    mesh = trimesh.Trimesh(
        np.vstack([cube.vertices, [[.020, .012, .018], [.025, .010, .015]]]),
        np.vstack([cube.faces, [[0, 8, 9]]]), process=False)
    vertices, parts = connected_patches(mesh)
    (_, faces), = parts
    assert incidence(faces)["single"] == 3
    volumes = shell_volumes(vertices, faces)
    assert volumes["excluded_components"] == 1
    assert volumes["signed_mm3"] == pytest.approx([1000])


def test_missing_bottom_passes_three_silhouettes_but_fails_shell_check(tmp_path):
    import trimesh
    from scripts.measure_tray_node_selection import selected_mesh

    source = FIXTURES / "flush.glb"
    mesh, _ = selected_mesh(source.read_bytes(), "bin-3")
    mesh.update_faces(mesh.face_normals[:, 1] > -.99)
    assert len(mesh.faces) == 10
    scene = trimesh.Scene()
    scene.add_geometry(mesh, node_name="bin-3")
    candidate = tmp_path / "open_floor.glb"
    scene.export(candidate)
    for plane in ("xz", "xy", "yz"):
        report = compare_control(source, candidate, plane, opening=plane == "xz", shells=True)
        assert report["gained_mm2"] == pytest.approx(0, abs=1e-6)
        assert report["lost_mm2"] == pytest.approx(0, abs=1e-6)
        assert report["source"]["edge_incidence"]["single"] == 0
        assert report["candidate"]["edge_incidence"]["single"] == 4
        assert report["candidate"]["shell_volumes"]["signed_mm3"] == []
        if plane == "xz":
            assert report["source"]["square_opening"] == report["candidate"]["square_opening"]


def test_convex_mass_proxy_bridges_the_gap_between_two_boxes():
    import numpy as np
    import trimesh
    from scripts.measure_tray_components import convex_proxy

    cube = trimesh.creation.box(extents=(.01, .01, .01))
    vertices = np.vstack([cube.vertices, cube.vertices + [.02, 0, 0]])
    proxy = convex_proxy(vertices)
    assert proxy["volume_mm3"] == pytest.approx(3000)
    assert proxy["centroid_mm"] == pytest.approx([10, 0, 0], abs=1e-9)

import numpy as np
import pytest
import trimesh

from scripts.check_merged_workcell import cable_gaps, check, section, SOURCE_NAME
from scripts.check_complex_workcell_bore_resolution import ROOT, PINS


def test_merged_source_against_registered_ranges():
    report = check(ROOT / SOURCE_NAME)
    assert report['sha256'] == PINS[SOURCE_NAME]
    assert len(set(report['source_axes'])) == 36
    assert report['midpoint_z_gaps_mm'] == pytest.approx([3.] * 7, abs=.0001)
    values = report['nominal_clearance_um']
    assert len(values) == 36
    assert min(values) == pytest.approx(19.77158, abs=.0001)
    assert max(values) == pytest.approx(19.78765, abs=.0001)
    assert min(report['bounds_clearance_um']) == pytest.approx(19.78447, abs=.0001)


def test_merged_interference_and_absent_axis():
    blank = trimesh.creation.annulus(r_min=.00995, r_max=.018, height=.03, sections=128)
    blank.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2, [1, 0, 0]))
    blank.apply_translation([0, .766, 0])
    interference, absent = section(blank, np.array([[0., 0.], [.1, 0.]]))
    assert interference == pytest.approx((9.95*np.cos(np.pi/128)-9.98)*1000)
    assert absent is None


def test_cable_gaps_reject_missing_and_clipped_contours():
    boxes = [trimesh.creation.box([.02, .006, .006]).apply_translation(
        [.575, .767, .040 + .009*i]) for i in range(8)]
    assert cable_gaps(trimesh.util.concatenate(boxes[:-1])) is None
    boxes[-1].apply_translation([0, 0, -.001])
    assert cable_gaps(trimesh.util.concatenate(boxes)) == pytest.approx([3.] * 6 + [2.])
    boxes[-1].apply_translation([0, .007, 0])
    assert cable_gaps(trimesh.util.concatenate(boxes)) is None


@pytest.mark.parametrize("extents", [(.08, .003, .002), (.1, .004, .1)])
def test_crossing_or_enclosing_obstruction_is_unresolved(extents):
    ring = trimesh.creation.annulus(r_min=.01, r_max=.018, height=.03, sections=128)
    ring.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2, [1, 0, 0]))
    ring.apply_translation([0, .766, 0])
    bar = trimesh.creation.box(extents).apply_translation([0, .766, 0])
    axis = np.array([[0., 0.]])
    assert section(trimesh.util.concatenate([ring, bar]), axis) == [None]
    bar.apply_translation([0, 0, extents[2] / 2 + .039])
    assert section(trimesh.util.concatenate([ring, bar]), axis) == section(ring, axis)


@pytest.mark.parametrize("scale, shift", [(1000, 0), (1, .002)])
def test_wrong_world_frame_stops_before_sectioning(tmp_path, scale, shift):
    box = trimesh.creation.box([1.320, .826, .960])
    box.apply_translation([.580 + shift, .413, -.360])
    box.apply_scale(scale)
    candidate = tmp_path / "candidate.low.glb"
    box.export(candidate)
    with pytest.raises(ValueError, match="units and registration"):
        check(candidate)


def test_web_stl_registration_and_missing_axes(tmp_path):
    # The frame corners fix the scene bounds without touching the gauge plane.
    markers = [trimesh.creation.box([1, 1, 1]).apply_translation(c)
               for c in ([-79.5, -119.5, .5], [1239.5, 839.5, 825.5])]
    radius = 10.
    ring = trimesh.creation.annulus(r_min=radius, r_max=18, height=30, sections=128)
    # Source axis 0 is at (X, Z) = (-10, -550) mm.
    ring.apply_translation([-10, 550, 766])
    assembly = trimesh.util.concatenate([*markers, ring])
    path = tmp_path / 'cell.stl'
    assembly.export(path)
    gaps = check(path)['nominal_clearance_um']
    assert gaps[0] == pytest.approx((radius * np.cos(np.pi / 128) - 9.980) * 1000, abs=.05)
    assert gaps[1:] == [None] * 35
    assembly.apply_scale(.001)
    assembly.export(path)
    with pytest.raises(ValueError, match="units and registration"):
        check(path)


@pytest.mark.parametrize("merge", [False, True])
def test_draco_workcell_section_signs(tmp_path, merge):
    """Local codec controls for a candidate with or without part boundaries."""
    from scripts.prepare_animated_slide import parse

    scene = trimesh.load_scene(ROOT / SOURCE_NAME, process=False)
    for mesh in scene.geometry.values():
        mesh.visual = trimesh.visual.ColorVisuals(mesh=mesh)
    model = scene.to_mesh() if merge else scene
    blob = model.export(file_type="glb", extension_draco=True)
    doc, _ = parse(blob)
    codec = "KHR_draco_mesh_compression"
    assert codec in doc["extensionsRequired"]
    primitives = [p for mesh in doc["meshes"] for p in mesh["primitives"]]
    assert len(primitives) == (1 if merge else 147)
    assert all(codec in p["extensions"] for p in primitives)
    path = tmp_path / "local-draco.glb"
    path.write_bytes(blob)
    assert len(trimesh.load_scene(path, process=False).to_mesh().faces) == 499146
    report = check(path)
    for key in ("nominal_clearance_um", "bounds_clearance_um"):
        gaps = report[key]
        assert len(gaps) == 36
        if merge:
            assert all(-36 < gap < -22 for gap in gaps)
        else:
            assert all(18 < gap < 19 for gap in gaps)
    assert report["midpoint_z_gaps_mm"] == pytest.approx([3.] * 7, abs=.07)

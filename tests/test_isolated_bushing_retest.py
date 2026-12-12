from pathlib import Path

import pytest

trimesh = pytest.importorskip("trimesh")

from scripts.retest_isolated_bushing import compare


def test_projection_detects_an_obstruction_between_sampled_sections(tmp_path):
    evidence = Path(__file__).resolve().parents[1] / "docs/physical_ai"
    source = evidence / "isolated-bushing-415-source.glb"
    mesh = trimesh.load_scene(source, process=False).to_mesh()
    tab = trimesh.creation.box(extents=[.002, .0005, .001])
    tab.apply_translation([.81095, .756, -.55])
    candidate = tmp_path / "obstructed.glb"
    trimesh.util.concatenate([mesh, tab]).export(candidate)

    report = compare(evidence, candidate)
    assert report["passes"] == dict(tilt=True, sampled_pin_clearance=True, full_depth_pin_clearance=False)
    assert report["candidate"]["minimum_sampled_clearance_um"] == pytest.approx(16.958, abs=.01)
    assert report["candidate"]["full_depth_clearance_um"] == pytest.approx(-30., abs=.01)
    for side, expected in (("top", 33.75), ("bottom", 12.75)):
        lower, upper = report["candidate"]["first_contact_travel_mm"][side]
        assert lower <= expected <= upper
        assert upper-lower <= .001
    assert report["source"]["first_contact_travel_mm"] == {"top": None, "bottom": None}

import json
from pathlib import Path

import numpy as np

from scripts import web_indexer_fixture as indexer
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_complex_workcell_motion import build


def test_indexer_motion_and_archive():
    source = indexer.fixture()
    rotations, points = indexer.poses(source)
    np.testing.assert_allclose(points[0], np.array(indexer.PIVOT)+indexer.OFFSET, atol=1e-7)
    assert np.isclose(np.degrees((rotations[0].inv()*rotations[-1]).magnitude()), 60)
    assert indexer.compare(source, source)["status"] == "within_screen"
    result = indexer.compare(indexer.freeze(source), source)
    assert result["status"] == "outside_screen"
    assert np.isclose(result["samples"][-1]["witness_error_mm"], 50)
    archive = Path("docs/physical_ai/web-indexer-control-v1.json")
    assert json.loads(archive.read_bytes())["frozen"] == result


def test_existing_pin_channels_preserved():
    base, _ = build()
    original, raw = parse(base)
    doc, data = parse(indexer.fixture())
    assert data[:len(raw)] == raw
    assert doc["animations"][0]["channels"][:2] == original["animations"][0]["channels"]
    assert doc["animations"][0]["samplers"][:2] == original["animations"][0]["samplers"]


def test_missing_witness_unresolved():
    source = indexer.fixture()
    doc, raw = parse(source)
    next(n for n in doc["nodes"] if n.get("name") == indexer.WITNESS)["name"] = "other"
    assert indexer.compare(encode(doc, raw), source)["status"] == "unresolved"


def test_glb_geometry_loads_at_authored_frames():
    import io
    import trimesh
    scene = trimesh.load_scene(io.BytesIO(indexer.fixture()), file_type="glb", process=False)
    for name in ("indexer-column", "indexer-pedestal", indexer.DRIVE, indexer.WITNESS):
        assert name in scene.graph.nodes_geometry
    transform, _ = scene.graph[indexer.WITNESS]
    np.testing.assert_allclose(transform[:3, 3], np.array(indexer.PIVOT)+indexer.OFFSET)

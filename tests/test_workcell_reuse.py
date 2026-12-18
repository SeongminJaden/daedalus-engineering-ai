import json
import pytest

from scripts.prepare_animated_slide import parse
from scripts.workcell_reuse import ROOT, audit, compact, load, study


def test_round_trip_and_task_checks():
    blob, result = study()
    assert result == json.loads((ROOT/"workcell-reuse-001.json").read_bytes())
    original = (ROOT/"complex-workcell-001.glb").read_bytes()
    assert parse(blob)[0]["materials"] == parse(original)[0]["materials"]
    assert result["shared_bytes"] < len(original)/4
    assert blob == (ROOT/"workcell-reuse-001.glb").read_bytes()
    assert result["expanded_triangles"] == 167370 and result["unique_triangles"] == 15738
    assert result["closed_bushings"] == 36 and result["min_pin_gap_um"] > 0
    assert sum(row["both"] for row in result["patch_checks"].values()) == 1080
    groups = result["placements"]
    assert len(groups["cable-0"]) == len(groups["cable-1"]) == 4
    assert set(groups["cable-0"]).isdisjoint(groups["cable-1"])
    assert len(groups["pin-00-0"]) == 48


def test_near_match_keeps_distinct_geometry():
    scene = load((ROOT/"complex-workcell-001.glb").read_bytes())
    scene.geometry["bushing-3-8"].vertices[0, 1] += .000001
    decoded = load(compact(scene))
    assert decoded.graph["bushing-3-8"][1] != decoded.graph["bushing-0-0"][1]
    with pytest.raises(ValueError, match="individual meshes"):
        compact(decoded)


def test_wrong_cable_colour_is_rejected():
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    candidate = load(compact(load(raw)))
    tf, _ = candidate.graph["cable-1"]
    candidate.graph.update(frame_to="cable-1", matrix=tf, geometry="cable-0")
    with pytest.raises(ValueError, match="colours"):
        audit(load(raw), candidate)

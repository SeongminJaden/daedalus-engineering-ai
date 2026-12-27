import numpy as np
import pytest

from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_workcell_tag_turn import build, report


def test_workcell_tag_turn_is_deterministic_and_preserves_payload():
    blob = build()
    assert blob == build()
    r = report(blob)
    assert r["source_triangles"] > 400000
    assert r["angles_deg"] == [0, 0, 30, 60, 90]
    assert r["maximum_tag_vertex_displacement_m"][0] == 0
    assert r["maximum_tag_vertex_displacement_m"][-1] == pytest.approx(.1, abs=1e-6)
    assert r["texture_quarter_turn"]["changed_pixels"] == 5120
    assert r["projected_landmark_shift_px"][-1] > 50
    assert not r["live_novelty_verified"]


def test_changed_pivot_is_rejected():
    doc, raw = parse(build())
    pivot = next(n for n in doc["nodes"] if n.get("name") == "tag17-pivot")
    child = doc["nodes"][pivot["children"][0]]
    pivot["translation"][0] += .01
    child["translation"][0] -= .01
    with pytest.raises(ValueError, match="pivot"):
        report(encode(doc, raw))

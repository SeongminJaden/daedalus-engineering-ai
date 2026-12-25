import json
from pathlib import Path

from scripts.audit_web_visibility_resolution import audit


def test_sparse_grid_misses_partial_occlusion():
    result = audit()
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-visibility-resolution-v1.json"
    assert result == json.loads(path.read_text())
    a, b, c = result["rows"]
    assert a["shifted_visible"] == 25 and a["shifted_occluded"] == 0
    assert b["shifted_occluded"] == 7 and c["shifted_occluded"] == 11
    assert all(r["source_visible"] == 0 for r in result["rows"])
    for row in result["rows"]:
        assert sum(row[k] for k in ("shifted_visible", "shifted_occluded", "target_misses",
                                    "outside_frame")) == row["rays"]

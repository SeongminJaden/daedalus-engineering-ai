import json
from pathlib import Path
import pytest
pytest.importorskip("build123d")
from projects.manipulator import embodiment_independent_all_stock as m


def test_archive_and_all_pair_counts():
    result = m.study()
    archive = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-independent-all-stock-v1.json"
    assert result == json.loads(archive.read_text())
    for case in result["cases"]:
        rows = case["rows"]
        assert len(rows)==40 and len({(r["endpoint"],tuple(r["pair"])) for r in rows})==40
        assert len({tuple(r["pair"]) for r in rows}) == 10
        assert sum(r["baseline"]["status"]=="positive_material_overlap" for r in rows)==4
        assert case["candidate_endpoint_screen_pass"] and not any(r["newly_intersecting"] for r in rows)
        assert all(r["candidate"]["common_volume_mm3"]==0 and r["candidate"]["distance_mm"]>0 for r in rows)

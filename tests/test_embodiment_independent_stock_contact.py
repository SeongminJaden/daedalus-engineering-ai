import json
from pathlib import Path
import pytest
pytest.importorskip("build123d")
from projects.manipulator import embodiment_independent_stock_contact as m


def test_material_common_volume_and_empty_bore_control():
    k = m.require_kernel()
    tube = m.build_solid(.1,.04,.06,.002,k,link_frame=True)
    assert m.measure(tube,tube)["common_volume_mm3"] == pytest.approx(100*(40*60-36*56))
    insert = m.build_solid(.1,.03,.04,.002,k,link_frame=True)
    empty = m.measure(tube,insert)
    assert empty["status"] == "positive_gap" and empty["distance_mm"] == pytest.approx(3.)
    assert empty["common_volume_mm3"] == 0


def test_archived_endpoints_and_actual_intersections():
    r = m.study()
    p = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-independent-stock-contact-v1.json"
    assert json.loads(json.dumps(r)) == json.loads(p.read_text())
    for case in r["cases"]:
        assert len(case["endpoints"]) == 4
        assert all(e["status"]=="positive_material_overlap" and e["distance_mm"]==0 for e in case["endpoints"])

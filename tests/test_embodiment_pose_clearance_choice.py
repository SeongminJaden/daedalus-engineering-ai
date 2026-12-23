import json
from pathlib import Path
import pytest
pytest.importorskip("build123d")
from projects.manipulator import embodiment_pose_clearance_choice as m


def test_regenerated_candidates_and_separate_witness():
    r=m.study()
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-pose-clearance-choice-v1.json"
    assert r==json.loads(path.read_text())
    a,b,c=r["candidates"]
    assert all(x["nominal_pass"] for x in (a,b,c))
    assert [x["sufficient"] for x in (a,b,c)]==[False,True,True]
    assert a["witnessed_failures"][0]["distance_mm"]<1
    assert b["nominal_source"]=="new_cad" and a["base_stock_mass_kg"]<b["base_stock_mass_kg"]<c["base_stock_mass_kg"]
    for x in (a,b,c):
        assert x["nominal_gap_mm"]-x["gap_lower_bound_mm"]==pytest.approx(.009000005)

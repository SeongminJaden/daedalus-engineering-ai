import numpy as np
import pytest

from scripts.audit_web_screen_clearance import audit, compare, triangle_gap
from scripts.prepare_web_occlusion_workcell import prepare


def test_triangle_gap_parallel_crossing_and_degenerate():
    a = np.array([[0,0,0],[1,0,0],[0,1,0]],dtype=float)
    assert triangle_gap(a,a+[0,0,.2]) == pytest.approx(.2)
    b = [[.2,.2,-1],[.2,.2,1],[.8,.2,1]]
    assert triangle_gap(a,b) == 0
    with pytest.raises(ValueError,match="Degenerate"):
        triangle_gap(a,[[0,0,0]]*3)


def test_screened_and_omitted_workcell():
    source, omitted = prepare()
    r = audit(source,times=(.5,))
    assert r["status"] == "measured" and len(r["rows"]) == 2
    assert all(x["surface_gap_mm"] > 0 for x in r["rows"])
    assert audit(omitted,times=(.5,))["status"] == "unresolved"

def test_source_comparison_and_time_bounds():
    source, _ = prepare()
    result = compare(source,times=(.5,))
    assert all(row["difference_mm"] == 0 for row in result["rows"])
    with pytest.raises(ValueError,match="distinct"):
        audit(source,times=(.5,.5))

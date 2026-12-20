import json
import pytest
import trimesh

from scripts.separator_intervals import DATA
from scripts.separator_probes import SPAN, control, required, study


def test_vertex_tangency_and_empty_section():
    m=trimesh.Trimesh(vertices=[[0,0,0],[1,1,.003],[0,1,0]],faces=[[0,1,2]],process=False)
    assert required(m,0,[1])==pytest.approx(6)
    assert required(m,0,[.5])==pytest.approx(3)
    with pytest.raises(ValueError,match="Missing"):
        required(m,0,[2])


def test_equal_plane_counts_and_snap():
    r=study(control())
    assert json.loads(json.dumps(r))==json.loads((DATA/"separator-probes-control-v1.json").read_bytes())
    for row in r["rows"]:
        xs=row["x_m"]
        assert len(set(xs))==len(xs)==8 and min(xs)>=SPAN[0] and max(xs)<=SPAN[1]
        if row["step_mm"]:
            for x in xs:
                i=x*1000/row["step_mm"]
                assert i==pytest.approx(round(i))
        assert len(row["false_clear_openings_mm"])==(7 if row["rule"]=="uniform" else 0)
    assert r["rows"][1]["underestimate_mm"]==pytest.approx(0)


def test_unmodified_geometry():
    r=study((DATA/"jacket-separator-001.glb").read_bytes())
    assert all(not row["false_clear_openings_mm"] for row in r["rows"])

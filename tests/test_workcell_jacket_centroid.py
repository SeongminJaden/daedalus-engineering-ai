import json

import pytest

from scripts import workcell_jacket_centroid as s


def test_triangle_uniform_area_and_order_independence():
    triangle = s.np.array([[[1,2],[1,8]],[[1,2],[4,2]],[[4,2],[1,8]]])
    for edges in (triangle,triangle[::-1,::-1]):
        assert s.measure(edges)==pytest.approx(dict(area_mm2=9,centroid_z_mm=4,midpoint_z_mm=5))
    with pytest.raises(ValueError):
        s.measure(triangle[:2])
    with pytest.raises(ValueError):
        s.measure(s.np.concatenate((triangle,triangle+10)))


def test_opposing_spacing_changes_at_peak():
    data = json.loads((s.DATA/"workcell-jacket-centroid-v1.json").read_bytes())
    prior = json.loads((s.DATA/"workcell-jacket-pitch-peak-v1.json").read_bytes())
    for key in ("source","export"):
        assert data[key]["sha256"]==prior[key]["sha256"]
        for r in data[key]["sections"]:
            for label in ("midpoint","centroid"):
                x = label+"_z_mm"
                assert r[label+"_spacing_mm"]==pytest.approx(r["cable_4"][x]-r["cable_7"][x])
    source,export = [data[k]["sections"][1] for k in ("source","export")]
    assert export["x_mm"]==prior["export"]["with_vertices"]["x_mm"]==source["x_mm"]
    assert export["midpoint_spacing_mm"]<source["midpoint_spacing_mm"]
    assert export["centroid_spacing_mm"]>source["centroid_spacing_mm"]

import json

import pytest

from scripts import workcell_jacket_pitch_peak as s


def test_only_interior_crossings_of_segments_in_window():
    edges = [((340,0),(350,10)),((340,10),(350,0)),((344,0),(344,7))]
    assert list(s.crossings(edges))==[345]
    assert not list(s.crossings([edges[0],((340,10),(343,7))]))
    assert not list(s.crossings([edges[0],((340,0),(350,-10))]))


def test_peak_and_projected_pitch_witness():
    data = json.loads((s.DATA/"workcell-jacket-pitch-peak-v1.json").read_bytes())
    base = json.loads((s.DATA/"workcell-jacket-pitch-v1.json").read_bytes())
    for key in ("source","export"):
        row = data[key]
        assert row["sha256"]==base[key]["sha256"]
        assert row["grid"]["residual_mm"]==base[key]["max_residual_mm"]
        assert row["with_vertices"]==row["with_crossings"]
    peak = data["export"]["with_vertices"]
    assert peak["residual_mm"]>data["export"]["grid"]["residual_mm"]
    z = peak["centers_mm"]
    assert peak["first_cable"]==3
    assert peak["residual_mm"]==pytest.approx((27-(z[4]-z[7]))/2)

import json

from scripts import workcell_jacket_crop as s


def test_linear_capacity_tangency_and_endpoints():
    def limit(a,b):
        assert abs(a+b-2*s.CENTER)<1e-9
        return 3-(b-a)/10
    assert s.bracket(limit,3.1)["status"]=="interference_at_center_plane"
    assert s.bracket(limit,2.5)["status"]=="fits_through_5_mm"
    r=s.bracket(limit,2.6)
    assert r["fits_mm"]<=4<r["interferes_mm"]


def test_archive_brackets_and_monotonicity():
    d=json.loads((s.DATA/"workcell-jacket-crop-v1.json").read_bytes())
    prior=json.loads((s.DATA/"workcell-jacket-placement-band-v1.json").read_bytes())
    for k in ("source","export"):
        assert d[k]["sha256"]==prior[k]["sha256"]
        assert d[k]["full_capacity_mm"]==prior[k]["samples"][2]["width_mm"]
        assert [r["width_mm"] for r in d[k]["rows"]]==list(s.WIDTHS)
    assert all(r["status"]=="fits_through_5_mm" for r in d["source"]["rows"])
    previous=5
    for row in d["export"]["rows"][1:]:
        assert row["capacity_at_fit_mm"]>=row["width_mm"]>row["capacity_at_interference_mm"]
        assert 0<row["interferes_mm"]-row["fits_mm"]<.0001
        assert row["interferes_mm"]<previous
        previous=row["fits_mm"]

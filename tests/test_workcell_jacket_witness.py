import json

import pytest

from scripts import workcell_jacket_witness as s


def test_flat_extrema_and_separate_components():
    mesh = s.trimesh.creation.box(extents=(1,1,1))
    assert s.loci(mesh,[-.1,.2],True)==(500.,[[-100.,200.]])
    assert s.closest([[1,4],[6,9]],[[5,7]])==(0,6,6)
    assert s.closest([[1,2],[8,10]],[[4,5]])==(2,2,4)


def test_archived_surface_extrema_recover_full_conflicts():
    report = json.loads((s.DATA/"workcell-jacket-witness-v1.json").read_bytes())
    full = json.loads((s.DATA/"workcell-jacket-span-v1.json").read_bytes())["export"]
    row = full["rows"][1]
    assert report["export_sha256"]==full["sha256"]
    assert [c["blades"] for c in report["cases"]]==row["full"]["conflicts"]
    for c in report["cases"]:
        limits = [row["gaps"][i]["shift_limits_mm"] for i in c["blades"]]
        assert min(b for a,b in limits)-max(a for a,b in limits)==pytest.approx(c["limiting_width_mm"])
        assert s.closest(c["lower_x_mm"],c["upper_x_mm"])==(c["length_mm"],*c["witness_x_mm"])
    worst = max(report["cases"],key=lambda c:c["shift_deficit_mm"])
    assert worst["length_mm"]<5 and worst["limiting_width_mm"]==pytest.approx(row["full"]["width_mm"])
    assert report["control"]["source"]["translated_max_width_mm"]>2.60
    assert report["control"]["export"]["translated_max_width_mm"]==pytest.approx(worst["limiting_width_mm"])

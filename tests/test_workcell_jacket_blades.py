import json

import pytest

from scripts import workcell_jacket_blades as s


def test_shared_shift_can_correct_rigid_translation():
    tracks = {i:[100-9*i+.25,106-9*i+.25] for i in range(3,8)}
    report = s.summarize([dict(gaps=s.screen(tracks))])
    assert report["best_shift_mm"]==.25
    assert report["translated_max_width_mm"]==3
    assert report["fixed_max_width_mm"]==2.5


def test_individual_fit_does_not_imply_shared_clearance():
    data = json.loads((s.DATA/"workcell-jacket-blades-v1.json").read_bytes())
    prior = json.loads((s.DATA/"workcell-jacket-centroid-v1.json").read_bytes())
    for k in ("source","export"):
        row = data[k]
        assert row["sha256"]==prior[k]["sha256"]
        assert [r["x_mm"] for r in row["sections"]]==[r["x_mm"] for r in prior[k]["sections"]]
        for blade in row["independent"]:
            for r in row["sections"]:
                g, = [g for g in r["gaps"] if g["first_cable"]==blade["first_cable"]]
                z = g["center_mm"]+blade["shift_mm"]
                assert g["lower_mm"]<z-1.45 and z+1.45<g["upper_mm"]
        for case in row["widths"]:
            margins = []
            for r in row["sections"]:
                for g in r["gaps"]:
                    z = g["center_mm"]+row["best_shift_mm"]
                    margins.append(min(z-g["lower_mm"],g["upper_mm"]-z)-case["width_mm"]/2)
            assert min(margins)==pytest.approx(case["translated_clearance_mm"])
    assert data["export"]["translated_max_width_mm"]<2.90<data["source"]["fixed_max_width_mm"]

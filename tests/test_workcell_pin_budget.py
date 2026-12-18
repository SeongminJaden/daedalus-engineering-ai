import json

from scripts.workcell_pin_budget import ARCHIVE, strict_limit, study


def test_tangency_fails():
    assert strict_limit(19960, 30, 10, 25) == 19959


def test_every_station_and_next_micrometre():
    report = study()
    assert report == json.loads(ARCHIVE.with_name("workcell-pin-budget-v1.json").read_text())
    data = json.loads(ARCHIVE.read_text())
    for name, row in report["representations"].items():
        gaps = data[name]["bushings"]["radial_gap_um"]
        assert len(gaps) == 36
        radius = (row["max_nominal_surface_only_um"] + 10) / 2 + 25
        assert all(9980 + gap > radius for gap in gaps.values())
        assert 9980 + gaps[row["limiting_site"]] <= radius + .5
    assert report["representations"]["candidate"]["closed_sites"] == 0

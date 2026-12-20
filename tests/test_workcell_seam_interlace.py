import json

from scripts.check_workcell_parent import ROOT
from scripts.workcell_seam_interlace import FIELD_UM, LAYOUTS, PITCH, SIZE, study


def test_equal_cost_and_distinct_rays():
    assert [n*PITCH*1e6 for n in SIZE] == list(FIELD_UM)
    for shifts in LAYOUTS.values():
        rays = {(i+x, j+z) for x, z in shifts for i in range(SIZE[0]) for j in range(SIZE[1])}
        assert len(shifts) == 4 and len(rays) == 32
        assert all(-.5 < x < .5 and -.5 < z < .5 for x, z in shifts)


def test_recovery_depends_on_direction_and_precision():
    report = study()
    assert json.loads(json.dumps(report)) == json.loads((ROOT / "workcell-seam-interlace-v1.json").read_bytes())
    for key, expected in [("horizontal", 8), ("square", 4), ("vertical", 2)]:
        rows = [r for r in report["results"] if r["layout"] == key]
        assert len({r["center_shift_um"] for r in rows}) == 8
        assert sum(r["reference_hits"] > 0 for r in rows) == expected
        assert sum(r["reference_hits"] for r in rows) == 16
        for r in rows:
            assert r["rays_per_image"] == 32
            assert r["checks"]["world32"] == dict(missed=r["reference_hits"], spurious=0)
            assert r["checks"]["subtract64"] == dict(missed=0, spurious=0)

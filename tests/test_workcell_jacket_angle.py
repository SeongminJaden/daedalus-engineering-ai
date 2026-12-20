from itertools import product
import json
from math import cos, radians, sin

import pytest

from scripts.workcell_jacket_angle import DATA, X, Z, padding, study, witness


def test_rotation_enclosure():
    for angle in (-.1,-.05,0,.05,.1):
        dx,dz = padding(.1)
        c,s = cos(radians(angle)),sin(radians(angle))
        for x,z in product((-1.75,1.75),(-14.774,14.774)):
            assert abs(x*c-z*s-x) <= dx+1e-13
            assert abs(x*s+z*c-z) <= dz+1e-13
    for value in (-1,2,float("nan")):
        with pytest.raises(ValueError):
            padding(value)


def test_archive_reconstructs_valid_overlap():
    data = json.loads((DATA/"workcell-jacket-angle-v1.json").read_bytes())
    assert all(r["status"] == "clear" for r in data["source"]["rows"])
    rows = data["export"]["rows"]
    assert rows[3]["bound_deg"] == .025 and rows[3]["lower_bound_mm"] > 0
    assert rows[4]["bound_deg"] == .026 and rows[4]["hits"][0]["cable"] == 5
    for row in rows[4:]:
        for h in row["hits"]:
            assert abs(h["rotation_deg"]) <= row["bound_deg"]
            assert abs(h["axial_shift_mm"]) <= 1 and abs(h["lateral_error_mm"]) <= .010
            assert abs(h["center_error_mm"]) <= .002
            u,v = h["local_x_mm"],h["local_z_mm"]
            assert abs(u) < 1.75 and abs(v-h["blade_offset_mm"]-h["center_error_mm"]) < 1.272
            t = radians(h["rotation_deg"])
            x = X+h["axial_shift_mm"]+u*cos(t)-v*sin(t)
            z = Z+h["lateral_error_mm"]+u*sin(t)+v*cos(t)
            assert [x,z] == pytest.approx(h["surface_xz_mm"],rel=0,abs=1e-10)
    assert witness(X+10,Z+13.5,13.5,1,.025) is None


def test_local_source_control():
    report = study(DATA/"complex-workcell-001.glb")
    assert "job" not in report
    assert report["candidate"] == report["source"]

import json
from math import radians, cos, sin

import pytest

from scripts.workcell_jacket_redesign import BASE, DATA, X, Z, compare, covers, study


def test_open_exclusions_preserve_tangency():
    assert not covers([(-60,-20),(-20,10)])
    assert not covers([(-50,10)])
    assert not covers([(-60,0)])
    assert covers([(-20,10),(-60,-19)])
    with pytest.raises(ValueError):
        compare([],2541)


def test_width_boundary_and_grid_witnesses():
    result = study()
    assert json.loads(json.dumps(result)) == json.loads((DATA/"workcell-jacket-redesign-v1.json").read_bytes())
    wide,thick,thin,_ = result["rows"]
    assert wide["status"] == thick["status"] == "excluded_in_domain"
    assert thin["status"] == "clear_at_base"
    assert thin["base_margin_lower_um"] == pytest.approx(.2021954934)
    hits = result["rotation_controls"][1]["hits"]
    for command in range(-50,1):
        overlaps = []
        for h in hits:
            theta = radians(h["rotation_deg"])
            x,z = h["surface_xz_mm"]
            u = h["local_x_mm"]
            v = (z-Z-(command-BASE)/1000-h["lateral_error_mm"]-u*sin(theta))/cos(theta)
            dx = x-X-u*cos(theta)+v*sin(theta)
            overlaps.append(abs(dx)<=1 and abs(v-h["blade_offset_mm"]-h["center_error_mm"])<1.270)
        assert any(overlaps)


def test_local_source_pair():
    data = study(DATA/"complex-workcell-001.glb")
    assert data["comparison"] == "candidate"
    assert all(r["status"] == "clear_at_base" for r in data["rows"])

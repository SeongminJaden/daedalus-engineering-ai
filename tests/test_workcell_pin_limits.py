import json

import numpy as np
import pytest

from scripts.workcell_pin_limits import PARENT, limits, load, read, study
from scripts.workcell_ring_center import ROOT, approach


def test_limits_reproduce_original_incident():
    doc = study()
    assert doc == json.loads((ROOT/"workcell-pin-limits-400.json").read_bytes())
    previous = json.loads(read("workcell-instance-precision-400.json",PARENT))
    for row,r in zip(doc["rows"],previous["rows"],strict=True):
        assert row["name"] == r["name"]
        assert row["slip_um"] == pytest.approx(19960+2*r["native_um"],abs=1e-7)
        assert row["rigid_min_um"]>19960 and row["rigid_contacts"]==0
    assert sum(r["slip_contacts"] for r in doc["rows"])==2192


def test_native_sweeps_bracket_each_limiting_diameter():
    previous = json.loads(read("workcell-instance-precision-400.json",PARENT))
    source = load(read("complex-workcell-001.glb",previous["source_sha256"]))
    for row in study()["rows"]:
        mesh = source.geometry[row["name"]]
        for k in ("slip","rigid"):
            offset = row[k+"_worst_command_m"]-mesh.bounds.mean(axis=0)[[0,2]]
            diameter = row[k+"_min_um"]
            assert approach(mesh,offset,radius_mm=(diameter-.04)/2000) is None
            assert approach(mesh,offset,radius_mm=(diameter+.04)/2000) is not None
    with pytest.raises(ValueError):
        limits(mesh,np.array([[123.,123.]]))

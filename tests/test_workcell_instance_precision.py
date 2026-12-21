import json

import numpy as np
import pytest

from scripts.workcell_instance_precision import study
from scripts.workcell_ring_center import ROOT, load, read, approach


def test_source_replay_and_vertex_bound():
    d = study()
    assert d == json.loads((ROOT/"workcell-instance-precision-400.json").read_bytes())
    assert [r["name"] for r in d["rows"]] == [f"bushing-2-{i}" for i in range(9)]
    for r in d["rows"]:
        assert not r["decision_changed"]
        assert abs(r["change_um"]) <= r["max_vertex_shift_um"] < abs(r["prototype_um"])
        assert (r["native_um"]>0) == (r["contact_mm"] is None)
    assert sum(r["native_um"]<0 for r in d["rows"]) == 3


def test_closest_clear_site_changes_with_pin_radius():
    d = study()
    r = min(d["rows"],key=lambda row:abs(row["native_um"]))
    assert r["native_um"] == pytest.approx(.09401444,abs=1e-6)
    mesh = load(read("complex-workcell-001.glb",d["source_sha256"])).geometry[r["name"]]
    local = np.array(r["command_xz_m"])-mesh.bounds.mean(axis=0)[[0,2]]
    assert approach(mesh,local,radius_mm=9.98008) is None
    assert approach(mesh,local,radius_mm=9.98011) is not None

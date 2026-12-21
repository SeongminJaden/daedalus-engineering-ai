from itertools import product
import json

import numpy as np
import pytest

from scripts.workcell_cable_registration import ROOT, contacts, scene


def test_envelopes_contain_translated_sweeps():
    tri = np.array([[[.4, .771, .08], [.4, .771, .09], [.4, .772, .09]]])
    error = np.array([.0005, .00005, .001])
    (a, b), = contacts(tri, .085, .7701, margins=-error)
    (c, d), = contacts(tri, .085, .7701, margins=error)
    for signs in product((-1, 1), repeat=3):
        (x, y), = contacts(tri-error*signs, .085, .7701)
        assert c-1e-12 <= x <= a+1e-12 and b-1e-12 <= y <= d+1e-12
    with pytest.raises(ValueError):
        contacts(tri, .085, .7701, margins=(-.001, 0, 0))


def test_clear_source_and_contact_witness():
    d = json.loads((ROOT/"workcell-web-400-cable-registration.json").read_bytes())
    parent = json.loads((ROOT/"workcell-web-400-cable-sweep.json").read_bytes())
    tri = scene(ROOT/"complex-workcell-001.glb", parent["sha256"]["source"])
    error = np.array(d["xyz_error_um"])*1e-6
    for i in range(8):
        assert not contacts(tri, .103-i*.009, .7701, margins=error)
    export = d["cases"]["export"]
    assert [r["cable"] for r in export if r["possible_s"]] == [2]
    (a, b), = export[2]["certain_s"]
    assert (b-a)*250 == pytest.approx(10.5602)
    x, y, z = parent["isolated"]["export"]["vertex_m"]
    assert abs(z-.085)+error[2] < .002 and .7701+error[1] < y < .7801-error[1]
    assert a < (x-.025)/.25 < b

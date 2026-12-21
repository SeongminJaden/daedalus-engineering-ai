import json
from itertools import product

import numpy as np

from scripts import workcell_instance_localization as model
from scripts.workcell_instance_labels import ROOT


def test_ties_and_coincident_sites():
    xz = np.array([[0,0],[3,4],[0,0],[100,100]])
    np.testing.assert_allclose(model.margins(xz,["p","p","q","r"]),[25/14,25/14,np.inf,np.inf])
    assert model.margins(xz,["p"]*4)[0] == 0


def test_against_all_box_corners():
    data = model.study()
    assert data == json.loads((ROOT/"workcell-instance-localization-v1.json").read_text())
    prior = model.archive("workcell-instance-labels-v1.json",model.PARENT)
    mesh = {n:g["label"] for g in prior["cases"]["shared"]["mesh"]["groups"] for n in g["sites"]}
    names,x,z = zip(*model.sites())
    coords = 1000*np.column_stack((x,z))
    for mode,case in data["cases"].items():
        keys = [mesh[n] if mode=="coordinates_and_mesh" else "*" for n in names]
        candidates = np.equal.outer(keys,keys)
        np.fill_diagonal(candidates,False)
        for row in case["rows"]:
            uncertain = np.zeros(len(names),bool)
            for corner in product((-1,1),repeat=2):
                offset = np.array(corner)*row["error_mm"]
                dist = np.linalg.norm(coords[:,None,:]+offset-coords,axis=2)
                uncertain |= (candidates & (dist<=np.linalg.norm(offset)+1e-9)).any(axis=1)
            assert row["uncertified"] == list(np.array(names)[uncertain])
            assert row["guaranteed"] == sum(~uncertain)
        first = min(r["width_px"] for r in case["rows"] if not r["uncertified"])
        assert first == (915 if mode=="coordinates" else 401)

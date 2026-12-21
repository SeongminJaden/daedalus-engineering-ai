import json
import math

import numpy as np

from scripts.workcell_ring_center import ROOT, CONTACT_SHA256, load, read, approach
from scripts.workcell_visual_reference import study


def test_registered_tray_decisions():
    doc = study()
    assert doc == json.loads((ROOT/"workcell-visual-reference-400.json").read_bytes())
    assert len(doc["cases"]) == 16
    for r in doc["cases"]:
        assert sum(r["accepted_by_tray"]) == r["accepted"]
        assert r["accepted_clear"]+r["accepted_contacts"] == 9*r["accepted"]
        if r["scene"]=="source":
            assert r["accepted"] == (1024 if r["case"]=="rigid_motion" else 0)
            assert r["accepted_contacts"]==0


def test_false_acceptance_triangle_sweep():
    doc = study()
    w, = doc["failures"]
    assert (w["width_px"],w["tray"],w["method"]) == (2048,2,"median")
    assert math.dist(w["marker_residual_um"],w["bore_estimate_um"]) <= doc["threshold_um"]
    contacts = json.loads(read("workcell-bore-contacts-v1.json",CONTACT_SHA256))
    mesh = next(iter(load(read("workcell-bushing-collision-v1.glb",contacts["collision_sha256"])).geometry.values()))
    hits = [approach(mesh,np.array(offset)) is not None for offset in w["offsets_m"]]
    assert hits == [gap <= 0 for gap in w["gaps_um"]] == [True]*3+[False]*6

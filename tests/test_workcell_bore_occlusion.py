from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import pytest

from scripts import workcell_bore_occlusion as model


def test_partial_circle_and_degeneracy():
    center = np.array([25.,-10.])
    rim = center+19000*model.UNIT
    for sign in (-1,1):
        np.testing.assert_allclose(model.fit(rim[sign*model.UNIT[:,0]<.5]),center,atol=1e-7)
    with pytest.raises(ValueError):
        model.fit([[0,0],[1,0],[2,0]])


def test_visibility_pairs():
    root = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    data = json.loads((root/"workcell-bore-occlusion-v1.json").read_bytes())
    parent = (root/"workcell-bore-registration-v1.json").read_bytes()
    assert data["parent_sha256"]==model.PARENT==sha256(parent).hexdigest()
    for key,count in (("full",3),("hide_positive_x",2),("hide_negative_x",1)):
        layout = data["cases"][key]
        assert layout["spokes"]==(64 if key=="full" else 43)
        sites = layout["sites"]
        assert sites.keys()==json.loads(parent)["cases"].keys()
        observations = {k:r["observed_um"] for k,r in sites.items()}
        for name,r in sites.items():
            np.testing.assert_array_equal(model.registration.estimate(observations,name),r["estimated_um"])
            assert r["early"]["phase_fraction"]==0
            if r["late"]["phase_fraction"]:
                assert r["late"]["error_lower_mm"]>.05
        assert sum(r["late"]["phase_fraction"]>0 for r in sites.values())==count

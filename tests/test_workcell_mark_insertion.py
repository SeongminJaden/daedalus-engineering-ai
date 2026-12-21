import json

import numpy as np
import pytest

from scripts.workcell_mark_insertion import displacement, study
from scripts.workcell_ring_center import ROOT, CONTACT_SHA256, load, read, approach


def test_rigid_registration_ignores_scale():
    arms = np.array([[1.,0.],[0.,1.]])
    # Move nominal endpoints (-1,0) and (1,0) to (2,1) and (2,5).
    errors = np.array([[[3.,1.],[1.,5.]], [[.1,.2],[.1,.2]]])
    delta = displacement(errors, 2., arms)
    np.testing.assert_allclose(arms+delta[0],[[2,4],[1,3]])
    np.testing.assert_allclose(arms+delta[1],arms+[.1,.2])
    with pytest.raises(ValueError):
        displacement(np.array([[[1.,0.],[-1.,0.]]]),2.,arms)


def test_replay_worst_cases_with_triangle_sweep():
    doc = study()
    assert doc == json.loads((ROOT/"workcell-mark-insertion-400.json").read_bytes())
    assert doc["decisions_per_case"] == 9216
    assert [r["total_contacts"] for r in doc["cases"]] == [32,52,0,0,0,0]
    contacts = json.loads(read("workcell-bore-contacts-v1.json",CONTACT_SHA256))
    scene = load(read("workcell-bushing-collision-v1.glb",contacts["collision_sha256"]))
    mesh = next(iter(scene.geometry.values()))
    for row in doc["cases"]:
        assert row["accepted_contacts"] == 0
        worst = row["worst"]
        assert (approach(mesh,np.array(worst["offset_m"])) is None) == (worst["gap_um"]>0)

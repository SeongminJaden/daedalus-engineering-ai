import json
import numpy as np
import pytest
from physics.dynamics.equations import mass_matrix,coriolis_matrix,gravity_torques
from projects.manipulator import embodiment_behavior_clone_model_matrix as m


def test_new_cell_direct_and_missing_effects():
    _,_,pair,_,thick,thin,_=m.matched.inputs()
    q=np.array(pair["policies"]["learned"]["knots"][0]["q_rad"])
    v=np.array([.3,.4,-.2,.15,.7,-.55])
    a=np.array([1.,-2.,.3,.7,-.5,.9])
    expected=mass_matrix(thin,q,2700.)@a+coriolis_matrix(thin,q,v,2700.)@v+gravity_torques(thick,q,2700.)
    np.testing.assert_allclose(m.matched.fb.requested_torque(thin,q,v,a,thick),expected,atol=1e-12)
    e=m.effects({"33":3,"34":5,"43":6,"44":10})
    assert e["interaction"]==2 and e["interaction"]==e["gravity_update_at_3mm_inertia"]-e["gravity_update_at_4mm_inertia"]
    assert m.effects({"33":3,"34":None,"43":6,"44":10})["interaction"] is None


def test_four_cells_linkage_and_status():
    fb=m.matched.fb
    doc=json.loads((fb.bc.ROOT/"embodiment-behavior-clone-model-matrix-v1.json").read_text())
    fb.bc.verify(doc)
    assert doc["plant_sha256"]==doc["mass_and_velocity_model_sha256"]!=doc["gravity_model_sha256"]
    for r in doc["comparisons"]:
        i=0 if r["plant_hz"]==192 else 1
        new=doc["new_cases"][r["policy"]]["runs"][i]
        assert r["status"]["34"]==new["checks"]
        for key,metric in r["metrics"].items():
            assert metric["values"]["34"]==new[m.METRICS[key]]*1e6
            assert metric["effects"]==m.effects(metric["values"])
            assert metric["effects"]["interaction"]==pytest.approx(metric["effects"]["gravity_update_at_3mm_inertia"]-metric["effects"]["gravity_update_at_4mm_inertia"])

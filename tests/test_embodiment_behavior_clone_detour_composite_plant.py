import json
from pathlib import Path
import numpy as np
from physics.dynamics.equations import coriolis_matrix,gravity_torques,mass_matrix
from physics.dynamics.inertia import link_inertia
from projects.manipulator import embodiment_behavior_clone_detour_composite_plant as model


def test_stock_identity_and_independent_coriolis_energy_derivative():
    arm=model.prior.grid.beam.replay.access.loaded.model.source.matched.inputs()[-2]
    q=np.array([.2,-.4,.5,.3,.1,-.5])
    v=np.array([.3,-.1,.7,-.4,.3,.2])
    link=arm.link("forearm")
    stock=dict(mass_kg=link.mass_kg(2700),center_of_mass_m=link.com_local(),inertia_com_kg_m2=link_inertia(link,2700))
    M,G,C=model.plant_terms(arm,q,v,stock,.25)
    pm,pg,pc=model.point_terms(arm,q,v,.25,(0.,0.,0.))
    ref=mass_matrix(arm,q,2700)+pm
    ref[0,0]+=model.prior.grid.beam.replay.access.loaded.model.yaw_delta(arm.link("base_column"),2700)
    np.testing.assert_allclose(M,ref,atol=1e-14)
    np.testing.assert_allclose(G,gravity_torques(arm,q,2700)+pg,atol=1e-14)
    np.testing.assert_allclose(C,coriolis_matrix(arm,q,v,2700)@v+pc,atol=1e-14)
    case=model.prior.fb.dynamics.load(*model.SOURCE)["candidates"][0]["cases"]["nominal"]
    def body(qs):
        return model.body_terms(arm,qs,v,case["mass_kg"],case["center_of_mass_m"],case["inertia_com_kg_m2"])
    h=1e-5
    dm=[(body(q+h*e)[0]-body(q-h*e)[0])/(2*h) for e in np.eye(arm.dof)]
    independent=np.tensordot(v,dm,axes=1)@v-.5*np.array([v@d@v for d in dm])
    np.testing.assert_allclose(body(q)[2],independent,atol=1e-10)


def test_archive_and_component_validation():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-composite-plant-v1.json"
    doc=model.study()
    assert doc==json.loads(path.read_text()) and len(doc["rows"])==9
    for row in doc["rows"]:
        assert len(row["samples"])==8
        for s in row["samples"]:
            assert s["gravity_check_error_nm"]<1e-8 and s["energy_check_error_j"]<1e-11

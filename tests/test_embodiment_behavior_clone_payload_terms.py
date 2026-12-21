import json

import numpy as np
import pytest

from projects.manipulator import embodiment_behavior_clone_payload_terms as m


def test_loaded_aligned_forward_inverse_and_zero_payload():
    _,_,pair,_,_,arm,_=m.model.source.matched.inputs()
    q=np.array(pair["policies"]["learned"]["knots"][0]["q_rad"])
    v=np.linspace(.35,-.15,6)
    a=np.linspace(-.8,.5,6)
    rho=m.static.RHO
    delta=m.model.yaw_delta(arm.link("base_column"),rho)
    base=m.model.torque(arm,q,v,a,None,delta=delta)
    for mass in (0.,.25):
        kw=dict(delta=delta,payload_kg=mass)
        t=m.torque(arm,q,v,a,None,**kw)
        np.testing.assert_allclose(m.acceleration(arm,q,v,t,rho,**kw),a,atol=2e-12)
        M,g,c=m.terms(arm,q,v,mass)
        np.testing.assert_allclose(t-base,M@a+g+c,atol=1e-13)
        assert np.linalg.eigvalsh(M).min()>=-1e-14
        if mass==0:
            np.testing.assert_array_equal(t,base)
        else:
            np.testing.assert_allclose(m.terms(arm,q,2*v,mass)[2],4*c,atol=1e-14)
    with pytest.raises(ValueError):
        m.terms(arm,q,v,-.1)


def test_independent_entry_checks():
    archive=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-payload-terms-v1.json").read_text())
    m.fb.bc.verify(archive)
    assert archive==m.study()
    assert len({(r["plant_hz"],r["schedule"]) for r in archive["rows"]})==6
    for row in archive["rows"]:
        assert row["kinetic_energy_j"]>0 and row["min_eigenvalue_kg_m2"]>=-1e-14
        assert row["gravity_holding_nm"][0]==pytest.approx(0.,abs=1e-14)

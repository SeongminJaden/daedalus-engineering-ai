import json

import numpy as np
from physics.dynamics.equations import coriolis_matrix, gravity_torques, mass_matrix
from projects.manipulator import embodiment_behavior_clone_gravity_transfer as m


def test_term_decomposition_matches_independent_nonzero_acceleration_and_velocity():
    fb=m.matched.fb
    _,_,pair,_,thick,thin,_=m.matched.inputs()
    q=np.array(pair["policies"]["teacher"]["knots"][0]["q_rad"])
    v=np.array([.7,-.5,.2,.4,-.1,.3])
    a=np.array([1.4,2.,-1.,.3,.4,-.8])
    hybrid=fb.requested_torque(thick,q,v,a,thin)
    thick_mass=mass_matrix(thick,q,2700.)@a
    thick_bias=coriolis_matrix(thick,q,v,2700.)@v
    np.testing.assert_allclose(hybrid,thick_mass+thick_bias+gravity_torques(thin,q,2700.),atol=1e-13)
    assert np.max(abs(thick_bias-coriolis_matrix(thin,q,v,2700.)@v))>1e-6
    assert np.max(abs(hybrid-fb.requested_torque(thin,q,v,a)))>1e-4
    z=np.zeros(6)
    np.testing.assert_allclose(fb.requested_torque(thick,q,z,z,thin),gravity_torques(thin,q,2700.),atol=1e-13)


def test_preserved_comparison_and_refinement():
    fb=m.matched.fb
    doc=json.loads((fb.bc.ROOT/"embodiment-behavior-clone-gravity-transfer-v1.json").read_text())
    fb.bc.verify(doc)
    assert doc["gravity_model_sha256"]==doc["plant_sha256"]!=doc["mass_and_velocity_model_sha256"]
    for label,name,digest in (("versus_matched",m.prior.SOURCE,doc["matched_sha256"]),
                              ("versus_unchanged",m.SOURCE,doc["unchanged_sha256"])):
        base=fb.dynamics.load(name,digest)
        for i,row in enumerate(doc["comparisons"]):
            for n,metrics in row[label].items():
                a,b=base["cases"][n]["runs"][i],doc["cases"][n]["runs"][i]
                assert a["plant_dt_s"]==b["plant_dt_s"]==1/row["plant_hz"]
                for key,value in metrics.items():
                    assert value==b[key]-a[key]

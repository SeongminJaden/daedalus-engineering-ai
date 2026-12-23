import json
import numpy as np
import pytest
from core.assembly import forward_kinematics
from physics.dynamics.inertia import link_inertia
from projects.manipulator import embodiment_demo_pose_wall as m


def test_section_hash_mass_and_inertia_change_together():
    for change in (-.02,0.):
        original=m.demo._changed_forearm_length(m.demo.build_arm(),change)
        thick,thin=m.design(change,4),m.design(change,3)
        digest=lambda arm:m.demo._digest(arm.model_dump(mode="json"))
        assert digest(original)==digest(thick)!=digest(thin)
        link=thin.link("forearm")
        area=.05*.07-(.05-.006)*(.07-.006)
        assert link.mass_kg(2700.)==pytest.approx(2700.*area*link.length_m)
        assert np.all(np.diag(link_inertia(link,2700.))<np.diag(link_inertia(thick.link("forearm"),2700.)))


def test_same_targets_and_seed_states_and_failed_knots():
    src=m.payload.load(m.base.tracking.PARENT,m.base.tracking.SHA)
    for case in src["cases"]:
        for k,r in zip(src["knots"],case["records"],strict=True):
            q=r["solution"]["q_rad"]
            thick,thin=[m.design(case["change_m"],w) for w in (4,3)]
            assert m.knot_check(thin,k,r)["status"]=="accepted"
            np.testing.assert_array_equal(forward_kinematics(thick,q).tool,forward_kinematics(thin,q).tool)
    assert m.knot_check(thin,k,dict(status="blocked_after_failure"))["q_rad"] is None


def test_replay_loaded_and_unloaded_peak_witnesses():
    directory=m.base.tracking.parent.source.DATA
    doc=json.loads((directory/"embodiment-demo-pose-wall-v1.json").read_bytes())
    src=m.payload.load(m.base.tracking.PARENT,m.base.tracking.SHA)
    for c in doc["cases"]:
        arm=m.design(c["change_m"],c["wall_mm"])
        source=next(x for x in src["cases"] if x["change_m"]==c["change_m"])
        for mass,metrics in c["by_mass_kg"].items():
            assert metrics["count"]==195
            for key,w in metrics["peaks"].items():
                i=w["interval"]
                x,y=[np.array(r["solution"]["q_rad"]) for r in source["records"][i:i+2]]
                dt=src["knots"][i+1]["t_s"]-src["knots"][i]["t_s"]
                q,v,a=m.base.state(x,y,w["fraction"],dt)
                M,g,b=m.payload.point_terms(arm,q,v,float(mass),m.payload.TCP)
                tau=m.base.inverse_dynamics(arm,q,v,a,2700.)+M@a+g+b
                actual=m.beam.response(arm,c["section"],(q,v,a),float(mass),tau,2)
                assert w[key]==pytest.approx(abs(tau[1]) if key=="shoulder_abs_nm" else actual[key],rel=1e-12)

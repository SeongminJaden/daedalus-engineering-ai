import json
import numpy as np

from projects.manipulator import embodiment_behavior_clone_feedback as m


def test_knot_endpoints_and_rest():
    knots=np.arange(24).reshape(4,6)*.01
    for i,q in enumerate(knots):
        pos,vel,acc=m.reference(knots,i*24)
        np.testing.assert_allclose(pos,q)
        np.testing.assert_array_equal(vel,np.zeros(6))
        np.testing.assert_array_equal(acc,np.zeros(6))


def test_clipping_and_interrupted_endpoint(monkeypatch):
    arm=m.bc.build_arm()
    knots=np.tile(m.bc.SEED,(4,1))
    applied=[]
    def accelerate(arm,q,v,tau,density):
        applied.append(tau.copy())
        return np.full(6,1e7)
    monkeypatch.setattr(m,"forward_dynamics",accelerate)
    r=m.simulate(arm,knots,[0,0,0],2,limit_nm=.01)
    assert r["termination"]=="joint_travel" and not r["passes"]
    assert max(abs(applied[0]))<=.01 and r["clipped_updates"]==1
    assert r["endpoint_goal_error_m"] is None and not r["checks"]["endpoint"]


def test_both_arms_of_policy_comparison_share_clock():
    doc=json.loads((m.bc.ROOT/"embodiment-behavior-clone-feedback-v1.json").read_text())
    m.bc.verify(doc)
    assert set(doc["results"])=={"teacher","learned"}
    for result in doc["results"].values():
        for variant,count in (("coarse",1),("fine",2)):
            r=result[variant]
            assert [s["time_s"] for s in r["samples"]]==[i/m.HZ for i in range(73)]
            assert r["plant_dt_s"]==1/(count*m.HZ)
            assert r["passes"]==all(r["checks"].values())
        a,b=result["coarse"],result["fine"]
        for k,v in result["fine_minus_coarse"].items():
            assert v==b[k]-a[k]

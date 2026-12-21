import json
import numpy as np
import pytest
from projects.manipulator import embodiment_behavior_clone_fixed_access as m


def test_matched_clock_and_aligned_witnesses():
    doc=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-fixed-access-v1.json").read_text())
    m.fb.bc.verify(doc)
    assert doc==m.study()
    direct,via=(doc["routes"][n] for n in ("direct","via_original"))
    for index in (0,-1):
        assert direct["knots_rad"][index]==via["knots_rad"][index]
    _,_,_,_,_,arm,_=m.model.source.matched.inputs()
    for row in (direct,via):
        knots=np.array(row["knots_rad"])
        dt=row["segment_duration_s"]
        assert dt*(len(knots)-1)==doc["duration_s"]
        site=row["sampled_worst"]["torque_nm"]
        seg=min(int(site["time_s"]/dt),len(knots)-2)
        q,v,a=m.fb.dynamics.quintic(knots[seg],knots[seg+1],(site["time_s"]-dt*seg)/dt,dt)
        tau=m.fb.dynamics.inverse_dynamics(arm,q,v,a,2700.)
        tau[0]+=m.model.yaw_delta(arm.link("base_column"),2700.)*a[0]
        assert 10.-abs(tau).max()==pytest.approx(site["margin"])
        assert row["passes"]==(row["continuous_travel_margin_rad"]>=0 and not row["sampled_failures"])


def test_rests_at_via_and_ends():
    q=np.array([1.,2.])
    for u in (0.,1.):
        p,v,a=m.fb.dynamics.quintic(q,-q,u,1.)
        np.testing.assert_array_equal(p,q if u==0 else -q)
        np.testing.assert_array_equal(v,[0.,0.])
        np.testing.assert_array_equal(a,[0.,0.])

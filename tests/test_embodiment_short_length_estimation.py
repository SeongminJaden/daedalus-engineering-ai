import numpy as np
import pytest
from projects.manipulator import embodiment_short_length_estimation as pilot


def nominal():
    factory=pilot.factorial.factory
    return factory._changed_forearm_length(factory.build_arm(),-.02)


def test_arbitrary_offset_and_translation_invariance():
    arm=nominal()
    test_offset=.000217
    changed=pilot.factorial.factory._changed_forearm_length(arm,test_offset)
    rows=[pilot.observe(changed,q) for q in pilot.FIT_Q]
    fit=pilot.estimate(arm,rows)
    assert fit["delta_m"]==pytest.approx(test_offset,abs=1e-14)
    shifted=[dict(row,tcp_m=np.array(row["tcp_m"])+[.1,-.06,.02]) for row in rows]
    assert pilot.estimate(arm,shifted)["delta_m"]==pytest.approx(test_offset,abs=1e-14)
    assert pilot.CHECK_Q not in pilot.FIT_Q
    estimated=pilot.factorial.factory._changed_forearm_length(arm,fit["delta_m"])
    np.testing.assert_allclose(pilot.observe(estimated,pilot.CHECK_Q)["tcp_m"],
                               pilot.observe(changed,pilot.CHECK_Q)["tcp_m"],rtol=0,atol=1e-14)


def test_unobservable_wrist_only_motion():
    arm=nominal()
    q=list(pilot.FIT_Q[0])
    r=q.copy()
    r[-1]+=.3
    with pytest.raises(ValueError,match="Unobservable"):
        pilot.estimate(arm,[pilot.observe(arm,q),pilot.observe(arm,r)])


def test_invalid_measurement_limit_and_missing_observation():
    arm=nominal()
    with pytest.raises(ValueError,match="two"):
        pilot.estimate(arm,[])
    for q,x in [([100.]*6,[0.]*3),([0.]*6,[0.,float("nan"),0.])]:
        with pytest.raises(ValueError,match="Invalid"):
            pilot.estimate(arm,[dict(q_rad=q,tcp_m=x)])
    obs=[pilot.observe(arm,q) for q in pilot.FIT_Q]
    for row in obs:
        pose=pilot.forward_kinematics(arm,row["q_rad"])
        row["tcp_m"]-=pose.link_transforms["forearm"][:3,0]
    with pytest.raises(ValueError,match="nonpositive"):
        pilot.estimate(arm,obs)
